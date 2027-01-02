"""Compile a named timed state graph into the frozen PENROSE-X descriptor ISA.

All rounding uses exact rational arithmetic. Explicit false fall-through is
required; no hidden instructions or timing penalties are inserted.
"""
import argparse
import json
from fractions import Fraction
from pathlib import Path
from assemble import encode, commands

CAPACITY=32
CLOCK=50_000_000
MAX_TICKS=65536

def require(condition,msg):
    if not condition: raise ValueError(msg)

def rational(x):
    require(not isinstance(x,bool),"boolean is not a time")
    return Fraction(str(x))

def nearest(x):
    return (2*x.numerator+x.denominator)//(2*x.denominator)

def compile_spec(spec):
    require(spec.get("clock_hz")==CLOCK,"only verified nominal 50 MHz target")
    pins=spec["pins"]
    require(all(isinstance(i,int) and not isinstance(i,bool) and 0<=i<8
                for i in pins.values()) and len(set(pins.values()))==len(pins),
            "pins must be unique physical GPIO indices 0..7")
    states=spec["states"]
    require(0<len(states)<=CAPACITY,"state count exceeds hardware capacity")
    names=[s["name"] for s in states]
    require(len(set(names))==len(names),"duplicate state name")
    require(spec.get("entry",names[0])==names[0],"entry must be first state")
    emitted=[]
    mapping={}
    fixups=[]
    timing=[]
    cumulative=Fraction(0)
    used_quantized=0
    # Phase-continuous rounding only on an unconditionally sequential schedule.
    phase=spec.get("phase_continuous",False)
    if phase:
        require(all(s["action"] in ("drive","shift_out","shift_in","open_drain_shift","halt") for s in states),
                "phase-continuous mode requires a straight-line timed schedule")
    for i,s in enumerate(states):
        name=s["name"]; action=s["action"]
        mapping[name]=len(emitted)
        require(action in ("drive","shift_out","shift_in","open_drain_shift","wait","branch","branch_rx","halt"),f"{name}: unsupported action")
        require(set(s).issubset({"name","action","ticks","duration_ns","max_error_ns","drive","pin","order","level","next","true","false"}),f"{name}: unknown state field")
        require(not ("ticks" in s and "duration_ns" in s),f"{name}: specify ticks OR duration")
        if "ticks" in s:
            require(isinstance(s["ticks"],int) and not isinstance(s["ticks"],bool),f"{name}: ticks must be integer")
            requested=Fraction(s["ticks"])
        elif "duration_ns" in s:
            requested=rational(s["duration_ns"])*CLOCK/1_000_000_000
        else:
            requested=Fraction(1)
        require(requested>0,f"{name}: duration must be positive")
        if phase:
            cumulative+=requested
            total=nearest(cumulative)
            ticks=total-used_quantized
            used_quantized=total
        else:
            ticks=nearest(requested)
        require(ticks>=1,f"{name}: duration below one clock period")
        require(ticks<=CAPACITY*MAX_TICKS,f"{name}: duration exceeds total instruction capacity")
        error=abs(Fraction(ticks)-requested)*1_000_000_000/CLOCK
        budget=rational(s.get("max_error_ns",spec.get("max_error_ns",0)))
        require(error<=budget,f"{name}: timing quantization error {error} ns > {budget} ns")
        timing.append({"state":name,"requested_ns":str(requested*1_000_000_000/CLOCK),"ticks":ticks,
                       "absolute_error_ns":str(error)})
        gpio=gm=oe=em=0
        drive=s.get("drive",{})
        for pin,val in drive.items():
            require(pin in pins,f"{name}: unknown pin {pin}")
            bit=1<<pins[pin]
            require(val in (0,1,"z") and not isinstance(val,bool),f"{name}: drive must be 0, 1 or z")
            em|=bit
            if val!="z":
                gm|=bit; oe|=bit
                if val: gpio|=bit
        op="emit"; pinidx=0
        if action in ("shift_out","shift_in","open_drain_shift","wait","branch"):
            pin=s.get("pin")
            require(pin in pins,f"{name}: missing/unknown operation pin")
            require(pin not in drive,f"{name}: pin overlaps explicit drive")
            pinidx=pins[pin]; bit=1<<pinidx
            em|=bit
            if action=="shift_out": oe|=bit
        if action in ("shift_out","shift_in","open_drain_shift"):
            order=s.get("order")
            require(order in ("lsb","msb"),f"{name}: explicit shift order required")
            op={"shift_out":"tx","shift_in":"rx","open_drain_shift":"od"}[action]+"_"+order
        elif action=="wait":
            require(s.get("level") in (0,1),f"{name}: wait level required")
            op="wait_high" if s["level"] else "wait_low"
        elif action=="branch": op="branch_high"
        elif action=="branch_rx": op="branch_rx"
        elif action=="halt":
            require(not drive or all(v=="z" for v in drive.values()),f"{name}: HALT must release")
            require(ticks==1,f"{name}: HALT does not wait")
            op="halt"; em=255; oe=0
        target=s.get("next",names[i+1] if i+1<len(names) else None)
        if phase and action!="halt":
            require(i+1<len(names) and target==names[i+1],f"{name}: phase schedule must be sequential")
        if action in ("branch","branch_rx"):
            target=s.get("true")
            require(i+1<len(names) and s.get("false")==names[i+1],
                    f"{name}: false target must be physically next; avoids hidden cycles")
        elif action=="halt": target=None
        require(action=="halt" or target in names,f"{name}: missing/unknown target")
        require(ticks<=MAX_TICKS or action=="drive",f"{name}: only pure drive/hold may exceed timer range")
        first=True
        while ticks:
            n=min(MAX_TICKS,ticks); ticks-=n
            a=len(emitted)
            word=dict(op=op,ticks=n,gpio=gpio if first else 0,gpio_mask=gm if first else 0,
                      oe=oe if first else 0,oe_mask=em if first else 0,pin=pinidx)
            if ticks: word["next"]=a+1
            else: fixups.append((a,target))
            emitted.append(word); first=False
    require(len(emitted)<=CAPACITY,f"requires {len(emitted)} descriptors; capacity 32")
    for a,t in fixups: emitted[a]["next"]=mapping[t] if t is not None else 0
    for word in emitted: encode(word)
    # Exhaustively traverse all reachable branch successors. Detect cycles.
    visited=set(); active=set(); cycles_found=False
    def explore(pc):
        nonlocal cycles_found
        require(0<=pc<len(emitted),f"unloaded target {pc}")
        if pc in active: cycles_found=True; return
        if pc in visited:return
        active.add(pc); visited.add(pc)
        d=emitted[pc]
        if d["op"]!="halt":
            explore(d["next"])
            if d["op"] in ("branch_high","branch_rx"): explore((pc+1)%32)
        active.remove(pc)
    explore(0)
    require(not cycles_found or spec.get("allow_cycles",False),"reachable cyclic control flow; opt in explicitly")
    require(any(emitted[i]["op"]=="halt" for i in visited) or cycles_found,"no reachable halt")
    report={"clock_hz":CLOCK,"descriptor_count":len(emitted),"descriptor_capacity":CAPACITY,
            "reachable_descriptors":len(visited),"state_addresses":mapping,
            "all_reachable_targets_loaded":True,"acyclic":not cycles_found,
            "external_waits":any(emitted[i]["op"].startswith("wait_") for i in visited),
            "termination_if_all_waits_resolve":not cycles_found,
            "timing":timing,"phase_continuous":phase}
    return emitted,report

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("spec",type=Path); ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--report",type=Path); ap.add_argument("--host",type=Path)
    ap.add_argument("--tx",default="0")
    args=ap.parse_args()
    words,report=compile_spec(json.loads(args.spec.read_text()))
    args.out.write_text(json.dumps(words,indent=2)+"\n")
    if args.report: args.report.write_text(json.dumps(report,indent=2)+"\n")
    if args.host: args.host.write_text(json.dumps(commands(words,int(args.tx,0)),indent=2)+"\n")
    print(f"PASS {args.spec.name}: {len(words)}/{CAPACITY} descriptors; "
          f"closed reachable CFG; acyclic={report['acyclic']}")
if __name__=="__main__":main()
