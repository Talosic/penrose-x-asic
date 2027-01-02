#!/usr/bin/env python3
"""Challenge the existing ISA formal assertions against isolated core mutants."""
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
BASE="d5ceec48702d57276a80c79f6d7bddf5ab4cc184"
CORE="src/penrose_core.v"
PROPS="formal/penrose_isa_properties.sv"
TOP="formal/penrose_formal_top.sv"
ICG="test/penrose_icg_sim.v"
AUDIT="test/run_mutation_audit.py"

def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args])

def frozen():
    subprocess.run(["git","-C",str(ROOT),"diff","--exit-code",BASE,"--","src","info.yaml"],check=True)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def run(cmd, cwd, path, timeout):
    with path.open("wb") as out:
        p=subprocess.Popen(cmd,cwd=cwd,stdout=out,stderr=subprocess.STDOUT,
                           start_new_session=True)
        try:
            return p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try: os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            p.wait()
            return None

def verdict(code, log, trace):
    if code is None: return "TIMEOUT"
    if code==0 and "Status: PASSED" in log:
        return "NO_COUNTEREXAMPLE"
    if (code==1 and "Status: FAILED" in log and
        re.search(r"Assert(?:ion)? failed",log,re.I) and trace):
        return "DETECTED"
    return "INFRA_ERROR"

def inputs():
    sys.dont_write_bytecode=True
    # This is the existing user-reviewed, exact single-edit mutation list.
    spec=importlib.util.spec_from_file_location("penrose_mutation_definitions",ROOT/AUDIT)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    mutants=[(name,old,new) for name,file,old,new,_ in module.M if file==CORE]
    if len(mutants)!=20 or len({n for n,_,_ in mutants})!=20:
        raise SystemExit("Expected the existing 20 core mutation definitions")
    original=git("show",BASE+":"+CORE).decode()
    if (ROOT/CORE).read_bytes()!=original.encode():
        raise SystemExit("Production core differs from frozen revision")
    for name,old,new in mutants:
        if not re.fullmatch(r"[a-zA-Z0-9_]+",name) or original.count(old)!=1 or old==new:
            raise SystemExit(f"Exact single-edit preflight failed: {name}")
    props=(ROOT/PROPS).read_text()
    top=(ROOT/TOP).read_text()
    icg=(ROOT/ICG).read_text()
    if original.count("endmodule")!=1 or "assert" not in props:
        raise SystemExit("Unexpected core or ISA properties")
    return original,props,top,icg,mutants

def check_one(name,core,props,top,icg,e,depth,timeout):
    trace=e/(name+".vcd")
    with tempfile.TemporaryDirectory(prefix="penrose-isa-") as tmp:
        w=Path(tmp)
        # Only the DUT is mutated; the assertion block is inserted afterward.
        (w/"core.sv").write_text(core.replace("endmodule",props+"\nendmodule"))
        (w/"top.sv").write_text(top)
        (w/"icg.v").write_text(icg)
        synth=("read_verilog -formal -sv icg.v core.sv top.sv; "
               "prep -top penrose_formal_top; flatten; memory_map; "
               "clk2fflogic; opt; write_smt2 -wires model.smt2")
        rc=run(["yosys","-Q","-T","-p",synth],w,e/(name+".yosys.log"),timeout)
        if rc is None: return "SYNTH_TIMEOUT"
        if rc!=0 or not (w/"model.smt2").is_file(): return "SYNTH_ERROR"
        log=e/(name+".smtbmc.log")
        rc=run(["yosys-smtbmc","--presat","-s","z3","-t",str(depth),
                "--dump-vcd","counterexample.vcd","model.smt2"],w,log,timeout)
        result=verdict(rc,log.read_text(errors="replace"),
                       (w/"counterexample.vcd").is_file() and
                       (w/"counterexample.vcd").stat().st_size>0)
        if (w/"counterexample.vcd").is_file():
            shutil.copyfile(w/"counterexample.vcd",trace)
        return result

def hashes(e):
    files=sorted(p for p in e.iterdir() if p.is_file() and p.name!="SHA256SUMS.txt")
    (e/"SHA256SUMS.txt").write_text("".join(f"{digest(p.read_bytes())}  {p.name}\n" for p in files))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run",action="store_true")
    ap.add_argument("--depth",type=int,default=40)
    ap.add_argument("--timeout",type=int,default=180)
    ap.add_argument("--output",type=Path,default=ROOT/"docs/verification/isa_negative_controls")
    a=ap.parse_args()
    if a.depth<16 or a.timeout<10: ap.error("depth >=16, timeout >=10 required")
    frozen()
    core,props,top,icg,mutants=inputs()
    print("PASS: 20 exact single-edit core mutations; same independent property block",flush=True)
    if a.dry_run: return
    for t in ("yosys","yosys-smtbmc","z3"):
        if not shutil.which(t): raise SystemExit("Missing tool: "+t)
    e=a.output.resolve()
    e.mkdir(parents=True,exist_ok=True)
    if any(e.iterdir()): raise SystemExit("Evidence directory not empty; use --output for a new campaign")
    manifest=dict(hardware_revision=BASE,checkout=git("rev-parse","HEAD").decode().strip(),
        global_steps=a.depth,timeout_seconds_per_command=a.timeout,
        files={f:digest((ROOT/f).read_bytes()) for f in (CORE,PROPS,TOP,ICG,AUDIT)},
        mutations=[dict(name=n,before=o,after=m,sha256=digest(core.replace(o,m,1).encode())) for n,o,m in mutants])
    (e/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    try:
        baseline=check_one("baseline",core,props,top,icg,e,a.depth,a.timeout)
        print("Baseline:",baseline,flush=True)
        if baseline!="NO_COUNTEREXAMPLE":
            raise SystemExit("Baseline not established; no mutation score")
        rows=[]
        with (e/"summary.csv").open("w",newline="") as f:
            writer=csv.writer(f)
            writer.writerow(["mutant","status","global_steps"])
            for n,o,m in mutants:
                r=check_one(n,core.replace(o,m,1),props,top,icg,e,a.depth,a.timeout)
                rows.append(r)
                writer.writerow([n,r,a.depth]); f.flush()
                print(n,r,flush=True)
        detected=rows.count("DETECTED")
        survivors=rows.count("NO_COUNTEREXAMPLE")
        unresolved=len(rows)-detected-survivors
        print(f"FINAL: {detected}/20 detected; {survivors} no counterexample within bound; {unresolved} unresolved.",flush=True)
    finally:
        hashes(e)
        frozen()
        print("Frozen ASIC unchanged; no commit or push performed.",flush=True)

if __name__=="__main__":
    main()
