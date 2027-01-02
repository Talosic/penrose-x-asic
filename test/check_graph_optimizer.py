"""Deterministic compiler-only tests; does not claim RTL or physical verification."""
import copy,json,random,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"software"))
from protocol_optimize import optimize,verify_certificate
from protocol_compile import compile_spec

def s(name,action="drive",ticks=4,**kw):
    return dict(name=name,action=action,ticks=ticks,**kw)

def make_spec(width=8, seed=0):
    rng=random.Random(seed)
    setup,high=rng.randint(3,9),rng.randint(3,9)
    states=[s("initialize",ticks=8,drive={"clock":0,"data":0,"mode":0}),
            s("choose","branch",4,pin="select",true="b_marker",false="a_marker")]
    for prefix,mode in (("a",0),("b",1)):
        states.append(s(prefix+"_marker",ticks=8,drive={"mode":mode},next=prefix+"_bit0"))
        for i in range(width):
            states += [s(f"{prefix}_bit{i}","shift_out",setup,pin="data",order="msb",drive={"clock":0}),
                       s(f"{prefix}_rise{i}",ticks=high,drive={"clock":1},
                         next=f"{prefix}_bit{i+1}" if i+1<width else prefix+"_end")]
        states += [s(prefix+"_end",ticks=4,drive={"clock":0}),
                   s(prefix+"_halt","halt",1)]
    return dict(clock_hz=50_000_000,pins={"clock":0,"data":1,"mode":2,"select":3},states=states)

def reject(f):
    try:f()
    except ValueError:return
    raise AssertionError("invalid input accepted")

if __name__=="__main__":
    source=make_spec();reduced,words,cert=optimize(source)
    assert cert["source_states"]==40 and len(words)==22,cert
    reject(lambda:compile_spec(source))
    for seed in range(256):
        spec=make_spec(8,seed)
        r,w,c=optimize(spec)
        assert len(w)==22 and verify_certificate(spec,r,c,w)
    print("PASS 256 generated timed graphs: 40 virtual states -> 22 physical descriptors")
    print("PASS original compiler rejects 40-state input; quotient fits without RTL changes")
    for kind in ("label","edge","image","relation"):
        r,w,c=copy.deepcopy((reduced,words,cert))
        if kind=="label":r["states"][0]["ticks"]+=1
        elif kind=="edge":r["states"][0]["next"]=r["states"][2]["name"]
        elif kind=="image":w[0]["ticks"]+=1
        else:c["relation"]["a_bit0"]="initialize"
        reject(lambda:verify_certificate(source,r,c,w))
    print("PASS four certificate tampering cases rejected")
    q=copy.deepcopy(source);q["states"][0]["next"]="nonexistent"
    reject(lambda:optimize(q))
    q=copy.deepcopy(source);q["phase_continuous"]=True
    reject(lambda:optimize(q))
    q=make_spec(16);reject(lambda:optimize(q))
    print("PASS invalid edge, unsupported phase schedule and physical capacity overflow rejected")
    # Cyclic quotient: two identical loop states with identical action.
    q={"clock_hz":50000000,"pins":{"p":0},"allow_cycles":True,"states":[
        s("a",drive={"p":1},next="b"),s("b",drive={"p":1},next="a")]}
    rr,ww,cc=optimize(q)
    assert len(ww)==1 and ww[0]["next"]==0 and verify_certificate(q,rr,cc,ww)
    print("PASS cyclic graph quotient; no liveness or termination claim")
    for file,obj in ((ROOT/"software/protocol_specs/optimizer_two_mode.json",source),
                     (ROOT/"software/examples/optimizer_two_mode.json",words),
                     (ROOT/"software/protocol_specs/optimizer_two_mode_reduced.json",reduced),
                     (ROOT/"software/protocol_specs/optimizer_two_mode_certificate.json",cert)):
        assert json.loads(file.read_text())==obj,file
    print("PASS archived example and certificate reproducible")
