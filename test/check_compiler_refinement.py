"""End-to-end independent checker regression; no hardware changes."""
from pathlib import Path
import copy
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"software"))
from protocol_optimize import optimize
from assemble import commands
from verify_firmware_image import parse_host, verify
from check_graph_optimizer import make_spec

def ensure(ok, why):
    if not ok: raise AssertionError(why)

def reject(fn):
    try: fn()
    except ValueError: return
    raise AssertionError("corrupted input was accepted")

def compile_and_check(source,tx=0xa5):
    _,words,cert=optimize(source)
    records=commands(words,tx)
    image=parse_host(records,tx)
    return cert,records,image,verify(source,cert,image)

def state(name,action="drive",**kw):
    return dict(name=name,action=action,**kw)

def main():
    all_ops=set(); obligations=0
    for seed in range(256):
        src=make_spec(8,seed)
        c,records,image,result=compile_and_check(src,seed)
        ensure(result["physical_descriptors"]==22, "unexpected quotient")
        all_ops.update(result["opcodes"]); obligations+=result["segment_obligations"]
    print("PASS 256 generated timed graphs, each 40 -> 22 descriptors")
    src={"clock_hz":50000000,"pins":{"d":0,"in":1,"out":2},"states":[
        state("a","drive",ticks=65537,drive={"d":1}),
        state("b","wait",pin="in",level=1),
        state("c","wait",pin="in",level=0),
        state("branch","branch",pin="in",true="h",false="d"),
        state("d","shift_out",pin="out",order="lsb"),
        state("e","shift_out",pin="out",order="msb"),
        state("f","shift_in",pin="in",order="lsb"),
        state("g","shift_in",pin="in",order="msb"),
        state("h","open_drain_shift",pin="d",order="lsb"),
        state("i","open_drain_shift",pin="d",order="msb"),
        state("j","branch_rx",true="l",false="k"),
        state("k","drive",duration_ns=30,max_error_ns=10,drive={"d":"z"}),
        state("l","halt")
    ]}
    c,records,image,result=compile_and_check(src)
    all_ops.update(result["opcodes"]); obligations+=result["segment_obligations"]
    ensure(all_ops==set(range(12)), "opcode coverage incomplete")
    print("PASS all 12 opcodes, both branch outcomes, long hold split, rounding tie")
    cyclic={"clock_hz":50000000,"pins":{"d":0},"allow_cycles":True,
            "states":[state("a",drive={"d":1},next="b"),state("b",drive={"d":1},next="a")]}
    _,_,_,result=compile_and_check(cyclic)
    ensure(result["physical_descriptors"]==1,"expected cyclic quotient")
    obligations+=result["segment_obligations"]
    print("PASS cyclic quotient (safety/trace preservation only)")
    base=make_spec()
    c,records,image,result=compile_and_check(base)
    raw_count=0
    for pc in range(len(image)):
        for bit in range(64):
            bad=list(image); bad[pc]^=1<<bit
            reject(lambda:verify(base,c,bad))
            raw_count+=1
    print(f"PASS {raw_count} single-bit serialized descriptor corruptions rejected")
    host_count=0
    for i in range(len(records)):
        for bit in range(7):
            bad=[r.copy() for r in records]
            bad[i][0 if bit>=4 else 1]^=1<<(bit-4 if bit>=4 else bit)
            reject(lambda:verify(base,c,parse_host(bad,0xa5)))
            host_count+=1
    print(f"PASS {host_count} single-bit canonical host-record corruptions rejected")
    bad=copy.deepcopy(c); bad["relation"]["a_bit0"]="initialize"
    reject(lambda:verify(base,bad,image))
    bad=copy.deepcopy(c); bad["state_addresses"][c["relation"][base["states"][0]["name"]]]=1
    reject(lambda:verify(base,bad,image))
    print("PASS corrupted mapping and entry address rejected")
    print(json.dumps(dict(graphs=258,segment_obligations=obligations,
                          opcodes=len(all_ops),descriptor_bit_flips=raw_count,
                          host_record_bit_flips=host_count),sort_keys=True))
    print("PASS: independent refinement checks")

if __name__=="__main__":main()
