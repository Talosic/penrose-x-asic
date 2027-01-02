"""Independent source-to-host-image checker for the frozen PENROSE-X ISA.

No import from assembler, compiler, or optimizer. Accepts canonical host
records produced for a fresh, reset, idle chip; rejects unsupported schedules.
"""
import argparse
import json
from fractions import Fraction
from pathlib import Path

def require(ok, why):
    if not ok:
        raise ValueError(why)

def integer(x, low, high):
    return type(x) is int and low <= x <= high

def parse_host(records, tx):
    """Check the exact loading sequence and reconstruct physical RAM words."""
    require(integer(tx, 0, 255), "invalid payload")
    require(isinstance(records, list) and (len(records)-3) % 19 == 0,
            "invalid host record count")
    count = (len(records)-3)//19
    require(1 <= count <= 32, "physical capacity")
    require(all(isinstance(r, list) and len(r)==2 and
                integer(r[0],0,7) and integer(r[1],0,15) for r in records),
            "invalid host command")
    image = []
    for addr in range(count):
        block = records[19*addr:19*(addr+1)]
        require(block[:2] == [[0,addr%16],[1,addr//16]], "address order")
        require(block[-1] == [3,0] and all(r[0]==2 for r in block[2:18]),
                "descriptor loading sequence")
        # The wrapper shifts the incoming nibble into bits 63:60.
        word = 0
        for _, nibble in block[2:18]:
            word = (nibble << 60) | (word >> 4)
        image.append(word)
    require(records[-3:] == [[4,tx%16],[4,tx//16],[5,0]],
            "payload/start sequence")
    return image

def state_segments(s, spec):
    """Reference lowering: action -> ordered (duration and mask) segments."""
    allowed = {"name","action","ticks","duration_ns","max_error_ns","drive",
               "pin","order","level","next","true","false"}
    require(set(s)<=allowed, "unknown state field")
    require(not ("ticks" in s and "duration_ns" in s), "ambiguous duration")
    if "ticks" in s:
        require(type(s["ticks"]) is int, "invalid ticks")
        requested = Fraction(s["ticks"])
    else:
        require(type(s.get("duration_ns",20)) is not bool, "invalid duration")
        requested = Fraction(str(s.get("duration_ns",20)))/20
    require(requested>0, "non-positive duration")
    # Nearest integer, positive ties rounded upward.
    ticks = (requested+Fraction(1,2)).__floor__()
    budget = Fraction(str(s.get("max_error_ns",spec.get("max_error_ns",0))))
    require(1<=ticks<=32*65536 and 20*abs(requested-ticks)<=budget,
            "unrepresentable timing")
    pins=spec["pins"]
    gm=gv=em=ev=0
    drive=s.get("drive",{})
    for key,val in drive.items():
        require(key in pins and (type(val) is int and val in (0,1) or val=="z"),
                "invalid explicit pin drive")
        bit=1<<pins[key]
        em |= bit
        if val!="z":
            gm |= bit
            ev |= bit
            if val==1: gv |= bit
    action=s["action"]
    pin=0
    if action in ("shift_out","shift_in","open_drain_shift","wait","branch"):
        key=s.get("pin")
        require(key in pins and key not in drive, "invalid operation pin")
        pin=pins[key]
        em |= 1<<pin
        if action=="shift_out": ev |= 1<<pin
    if action=="drive": op=0
    elif action=="wait":
        require(s.get("level") in (0,1), "invalid wait level")
        op=1 if s["level"] else 2
    elif action=="branch": op=3
    elif action=="branch_rx": op=10
    elif action in ("shift_out","shift_in","open_drain_shift"):
        require(s.get("order") in ("lsb","msb"), "invalid shift order")
        op={"shift_out":(4,5),"shift_in":(6,7),"open_drain_shift":(11,8)}[action][s["order"]=="msb"]
    elif action=="halt":
        require(ticks==1 and all(v=="z" for v in drive.values()), "invalid halt")
        op=9; em=255; ev=0
    else: raise ValueError("unsupported action")
    require(ticks<=65536 or op==0, "non-drive timer overflow")
    segments=[]
    while ticks:
        n=min(ticks,65536)
        segments.append((n-1,gv,gm,ev,em,pin,op))
        ticks-=n
        gv=gm=ev=em=0
    return segments

def decode(w):
    require(integer(w,0,(1<<64)-1) and w>>60==0, "invalid descriptor")
    return ((w&65535),(w>>16)&255,(w>>24)&255,(w>>32)&255,
            (w>>40)&255,(w>>48)&7,(w>>51)&15,(w>>55)&31)

def verify(source, certificate, image):
    """Check a finite inductive simulation relation against actual bit fields."""
    require(source.get("clock_hz")==50_000_000 and not source.get("phase_continuous"),
            "unsupported clock/phase mode")
    pins=source["pins"]
    require(all(integer(v,0,7) for v in pins.values()) and
            len(set(pins.values()))==len(pins), "invalid pin map")
    states=source["states"]
    names=[s["name"] for s in states]
    require(1<=len(names)<=4096 and all(isinstance(n,str) and n for n in names)
            and len(set(names))==len(names), "invalid state names")
    require(source.get("entry",names[0])==names[0], "invalid entry")
    require(1<=len(image)<=32, "invalid image length")
    relation=certificate["relation"]; addresses=certificate["state_addresses"]
    require(set(relation)==set(names) and set(relation.values())==set(addresses),
            "incomplete mapping")
    require(all(integer(v,0,len(image)-1) for v in addresses.values()) and
            len(set(addresses.values()))==len(addresses), "invalid addresses")
    start={n:addresses[relation[n]] for n in names}
    require(start[names[0]]==0, "entry not at descriptor zero")
    require(certificate["source_states"]==len(names) and
            certificate["quotient_states"]==len(addresses) and
            certificate["physical_descriptors"]==len(image), "incorrect counts")
    edges={}; used=set(); checked=0
    for i,s in enumerate(states):
        n=names[i]; a=start[n]; action=s["action"]
        segments=state_segments(s,source)
        if action=="halt":
            require(not any(k in s for k in ("next","true","false")), "halt successor")
            targets=()
        elif action in ("branch","branch_rx"):
            require("next" not in s, "ambiguous branch")
            targets=(s.get("true"),s.get("false"))
        else:
            require("true" not in s and "false" not in s, "unexpected branch")
            targets=(s.get("next",names[i+1] if i+1<len(names) else None),)
        require(all(t in start for t in targets), "unknown successor")
        edges[n]=targets
        for j,fields in enumerate(segments):
            pc=a+j
            require(pc<len(image), "segment falls outside image")
            raw=decode(image[pc])
            require(raw[:7]==fields, f"{n}: action/timing mismatch at {pc}")
            last=j==len(segments)-1
            expected=(start[targets[0]] if targets else 0) if last else pc+1
            require(raw[7]==expected, f"{n}: explicit successor mismatch")
            if last and len(targets)==2:
                require((pc+1)%32==start[targets[1]], f"{n}: false successor mismatch")
            if j>0:
                require(pc not in addresses.values(), "continuation overlaps entry")
            used.add(pc); checked+=1
    reached=set(); pending=[names[0]]
    while pending:
        n=pending.pop()
        if n not in reached:
            reached.add(n); pending.extend(edges[n])
    require(reached==set(names), "unreachable source state")
    require(used==set(range(len(image))), "unaccounted physical descriptor")
    # Reject cycles unless explicitly permitted by the source.
    if not source.get("allow_cycles",False):
        indegree=dict.fromkeys(names,0)
        for targets in edges.values():
            for target in targets: indegree[target]+=1
        queue=[n for n in names if indegree[n]==0]
        done=0
        while queue:
            n=queue.pop(); done+=1
            for target in edges[n]:
                indegree[target]-=1
                if indegree[target]==0: queue.append(target)
        require(done==len(names), "cycle without opt-in")
    return {"source_states":len(names),"physical_descriptors":len(image),
            "segment_obligations":checked,
            "opcodes":sorted({decode(w)[6] for w in image})}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path); p.add_argument("certificate",type=Path)
    p.add_argument("host_records",type=Path); p.add_argument("--tx",type=lambda x:int(x,0),default=0xa5)
    a=p.parse_args()
    read=lambda path:json.loads(path.read_text())
    print(json.dumps(verify(read(a.source),read(a.certificate),
                            parse_host(read(a.host_records),a.tx)),indent=2))

if __name__=="__main__":main()
