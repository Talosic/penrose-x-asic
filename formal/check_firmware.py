"""Exhaustive reachable-CFG proof for the 7 finite frontier firmware programs.

Proves every branch outcome reaches a HALT without leaving the loaded program;
wait liveness requires the corresponding external input event. This is a
program-level proof, not RTL equivalence.
"""
import json
from functools import lru_cache
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"software"))
from assemble import encode

NAMES=("usb_ls_ack","usb_ls_nak","usb_ls_stall","swd_request_ack",
       "can_arbitration","onewire_read_byte","dht_style_rx_byte")

def verify(p):
    assert 1<=len(p)<=32
    for d in p:
        assert encode(d)>>60==0
    active=set()
    visited=set()
    @lru_cache(None)
    def visit(pc):
        assert 0<=pc<len(p), (pc,"unloaded target")
        assert pc not in active, (pc,"cyclic path")
        active.add(pc); visited.add(pc)
        d=p[pc]; op=d["op"]
        duration=int(d.get("ticks",1))
        if op=="halt":
            assert d.get("oe_mask",0)==255 and d.get("oe",0)==0, (pc,"HALT does not release")
            result=(1,1)
        else:
            edges={d.get("next",0)}
            if op in ("branch_high","branch_rx"):
                edges.add((pc+1)%32)
            children=[visit(q) for q in edges]
            result=(1+max(n for n,_ in children),duration+max(t for _,t in children))
        active.remove(pc)
        return result
    steps,cycles=visit(0)
    return len(visited),steps,cycles,any(p[i]["op"].startswith("wait_") for i in visited)

if __name__=="__main__":
    for name in NAMES:
        p=json.loads((ROOT/"software/examples"/(name+".json")).read_text())
        reachable,steps,cycles,wait=verify(p)
        print(f"PASS {name}: {reachable}/{len(p)} reachable words, longest path {steps} descriptors, "
              f"{cycles} cycles (excluding initial host handshake and wait stalls); "
              f"{'conditional on external events' if wait else 'no wait-dependent liveness'}")
    print("PASS: all reachable branch outcomes terminate and HALT releases outputs")
