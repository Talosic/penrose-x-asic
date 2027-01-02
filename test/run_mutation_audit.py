#!/usr/bin/env python3
"""Curated seeded RTL fault campaign. Uses only a disposable git-archive checkout."""
import argparse, csv, hashlib, json, os, pathlib, shutil, signal, subprocess, tempfile
import xml.etree.ElementTree as ET

R = pathlib.Path(__file__).resolve().parents[1]
E = R / "docs/verification/mutation_audit"
CORE = "src/penrose_core.v"
HOST = "src/project.v"
BASE = "d5ceec48702d57276a80c79f6d7bddf5ab4cc184"
ALL = "test,test_extension,test_protocol_stretch,test_final_challenge,test_protocol_frontier,test_adaptive_compiler,test_graph_optimizer,test_unseen_protocols,test_pin_safety"
N = {"test":4,"test_extension":4,"test_protocol_stretch":3,"test_final_challenge":3,
     "test_protocol_frontier":5,"test_adaptive_compiler":4,"test_graph_optimizer":1,"test_unseen_protocols":1,"test_pin_safety":1}
F="test_final_challenge"; T="test"; X="test_extension"; P="test_protocol_frontier"
# Each entry is one exact replacement in the frozen RTL; target tests are
# predeclared, not altered after observing the mutant. These are deliberately
# injected faults, not known bugs in PENROSE-X.
M = [
("timer_off_by_one",CORE,"timer<=duration;","timer<=duration+1'b1;",F),
("timer_decrement_two",CORE,"timer<=timer-1'b1;","timer<=timer-2'd2;",F),
("gpio_mask_ignored",CORE,"gpio<=(gpio & ~gm)|(gv & gm);","gpio<=gv;",F),
("oe_mask_ignored",CORE,"oe<=(oe & ~em)|(ev & em);","oe<=ev;",F),
("tx_lsb_wrong_end",CORE,"gpio[pin]<=tx[0];","gpio[pin]<=tx[7];",F),
("tx_msb_wrong_end",CORE,"gpio[pin]<=tx[7];","gpio[pin]<=tx[0];",F),
("tx_lsb_no_advance",CORE,"tx<={1'b0,tx[7:1]};","tx<=tx;",T),
("rx_lsb_wrong_order",CORE,"RX_LSB: rx<={p,rx[7:1]};","RX_LSB: rx<={rx[6:0],p};",F),
("rx_msb_wrong_order",CORE,"RX_MSB: rx<={rx[6:0],p};","RX_MSB: rx<={p,rx[7:1]};",F),
("branch_pin_reversed",CORE,"BRANCH_H: if(!p)","BRANCH_H: if(p)",F),
("branch_rx_reversed",CORE,"BRANCH_RX: if(!rx[0])","BRANCH_RX: if(rx[0])",F),
("open_drain_wrong_polarity",CORE,"oe[pin]<=!tx[7];","oe[pin]<=tx[7];",F),
("open_drain_drives_high",CORE,"OD_MSB: begin gpio[pin]<=0;","OD_MSB: begin gpio[pin]<=1;",F),
("halt_no_completion",CORE,"HALT: begin busy<=0;done<=1;end","HALT: begin busy<=0;done<=0;end",T),
("fault_retains_oe",CORE,"busy<=0;fault<=1;oe<=0;","busy<=0;fault<=1;oe<=oe;",F),
("unloaded_descriptor_accepted",CORE,"if(!loaded[pc] || d[63:60]!=0 || op>OD_LSB)","if(d[63:60]!=0 || op>OD_LSB)",X),
("wrong_program_counter",CORE,"pc<=target;","pc<=pc+1'b1;",F),
("wait_high_polarity",CORE,"wire ready_descriptor = (op!=WAIT_H || p)","wire ready_descriptor = (op!=WAIT_H || !p)",X),
("start_does_not_clear_rx",CORE,"tx<=tx_data;rx<=0;","tx<=tx_data;rx<=rx;",F),
("loaded_bitmap_wrong_word",CORE,"if(write_ok) loaded[addr]<=1;","if(write_ok) loaded[addr^5'd1]<=1;",T),
("host_ack_inverted",HOST,"ack<=toggle_sync;","ack<=!toggle_sync;",T),
("host_payload_nibbles_reversed",HOST,"tx<={nib,tx[7:4]};","tx<={tx[3:0],nib};",T),
("host_stage_nibbles_reversed",HOST,"stage<={nib,stage[63:4]};","stage<={stage[59:0],nib};",T),
("host_rx_nibbles_swapped",HOST,"read_high?rx[7:4]:rx[3:0]","read_high?rx[3:0]:rx[7:4]",T),
("host_oe_not_disabled",HOST,"assign uio_oe=reset_n?oe:8'b0;","assign uio_oe=oe;","test_pin_safety"),
("host_start_blocked",HOST,"begin start<=1;done_sticky<=0;end","begin start<=0;done_sticky<=0;end",T),
]
# Intentionally select one of the two TX_LSB/OD_LSB sites precisely.
M[6]=("tx_lsb_no_advance",CORE,"TX_LSB: begin gpio[pin]<=tx[0];tx<={1'b0,tx[7:1]};end",
       "TX_LSB: begin gpio[pin]<=tx[0];tx<=tx;end",T)

def git(*args):
    return subprocess.check_output(["git","-C",str(R),*args])
def checksum(data): return hashlib.sha256(data).hexdigest()
def run(root, label, modules):
    t=root/"test"
    shutil.rmtree(t/"sim_build",ignore_errors=True)
    (t/"results.xml").unlink(missing_ok=True)
    env=dict(os.environ)
    env['PWD']=str(t.resolve())
    for k in ("COCOTB_TEST_MODULES","COCOTB_TESTCASE","COCOTB_TEST_FILTER","TESTCASE","GATES","SIM_BUILD","COCOTB_RESULTS_FILE"):
        env.pop(k,None)
    with (E/(label+".log")).open("wb") as log:
        try:
            p=subprocess.Popen(["make","GATES=no","COCOTB_TEST_MODULES="+modules],cwd=t,env=env,
                               stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            p.wait(timeout=240)
        except subprocess.TimeoutExpired:
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.wait()
            return "TIMEOUT",0,0,0
    xml=t/"results.xml"
    if not xml.is_file():return "INFRA_ERROR",0,0,0
    shutil.copyfile(xml,E/(label+".xml"))
    try: cases=ET.parse(xml).findall(".//testcase")
    except ET.ParseError:return "INFRA_ERROR",0,0,0
    expected=sum(N[k] for k in modules.split(","))
    fail=sum(c.find("failure") is not None for c in cases)
    invalid=sum(c.find("error") is not None or c.find("skipped") is not None for c in cases)
    if len(cases)!=expected or invalid:return "INFRA_ERROR",len(cases),fail,invalid
    if fail and p.returncode!=0:return "KILLED",len(cases),fail,0
    if not fail and p.returncode==0:return "PASSED",len(cases),0,0
    return "INFRA_ERROR",len(cases),fail,0

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--dry-run",action="store_true")
    a=ap.parse_args()
    subprocess.run(["git","-C",str(R),"diff","--exit-code",BASE,"--","src","info.yaml"],check=True)
    originals={f:git("show","HEAD:"+f).decode() for f in (CORE,HOST)}
    for name,f,old,new,mod in M:
        if originals[f].count(old)!=1: raise SystemExit(f"Exact-match preflight failed: {name}")
    print(f"PASS: {len(M)} exact single-edit mutation definitions",flush=True)
    if a.dry_run:return
    E.mkdir(parents=True,exist_ok=True)
    if (E/"summary.csv").exists():raise SystemExit("Existing evidence found; archive it before rerunning.")
    (E/"manifest.json").write_text(json.dumps({"source_revision":git("rev-parse","HEAD").decode().strip(),
        "hardware_revision":BASE,"source_sha256":{f:checksum(s.encode()) for f,s in originals.items()},
        "method":"targeted module, full regression on survivors; compile errors/timeouts are not kills",
        "mutations":[dict(id=n,file=f,before=o,after=m,target=t) for n,f,o,m,t in M]},indent=2)+"\n")
    with tempfile.TemporaryDirectory(prefix="penrose-mut-") as tmp:
        root=pathlib.Path(tmp)
        archive=root/"snapshot.tar"
        with archive.open("wb") as af:subprocess.run(["git","-C",str(R),"archive","HEAD"],stdout=af,check=True)
        subprocess.run(["tar","-xf",str(archive),"-C",str(root)],check=True)
        archive.unlink()
        baseline=run(root,"baseline",ALL)
        print("Baseline:",baseline,flush=True)
        if baseline!=("PASSED",26,0,0):raise SystemExit("Baseline failed. Mutation score unavailable.")
        rows=[]
        for name,f,old,new,mod in M:
            path=root/f
            path.write_text(originals[f].replace(old,new,1))
            result=run(root,name,mod)
            scope=mod
            if result[0]=="PASSED":
                result=run(root,name+"_full",ALL);scope=ALL
            path.write_text(originals[f])
            status,tests,failures,errors=result
            status="SURVIVED" if status=="PASSED" else status
            row=[name,status,scope,tests,failures,errors]
            rows.append(row)
            print(",".join(map(str,row)),flush=True)
            with (E/"summary.csv").open("w",newline="") as outfile:
                writer=csv.writer(outfile);writer.writerow(["mutation","status","tests_run_modules","tests","failures","errors"]);writer.writerows(rows)
    killed=sum(r[1]=="KILLED" for r in rows)
    survived=sum(r[1]=="SURVIVED" for r in rows)
    unresolved=len(rows)-killed-survived
    print(f"FINAL: {killed}/{len(M)} killed; {survived} survived; {unresolved} unresolved.",flush=True)
    paths=sorted(p for p in E.iterdir() if p.is_file() and p.name!="SHA256SUMS.txt")
    (E/"SHA256SUMS.txt").write_text("".join(f"{checksum(p.read_bytes())}  {p.name}\n" for p in paths))
    subprocess.run(["git","-C",str(R),"diff","--exit-code",BASE,"--","src","info.yaml"],check=True)
    print("Frozen ASIC unchanged. No commit or push performed.",flush=True)
if __name__=="__main__":main()
