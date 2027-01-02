"""Offline compiler regression and negative resource checks."""
import copy
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"software"))
from protocol_compile import compile_spec
from assemble import commands
for f in sorted((ROOT/"software/protocol_specs").glob("compiler_*.json")):
    spec=json.loads(f.read_text())
    words,report=compile_spec(spec)
    assert words==json.loads((ROOT/"software/examples"/f.name).read_text())
    assert report["all_reachable_targets_loaded"] and report["termination_if_all_waits_resolve"]
    assert len(commands(words,0))==19*len(words)+3
    print(f"PASS {f.stem}: {len(words)} words, reproducible compiled image")
base={"clock_hz":50_000_000,"pins":{"p":0},"states":[
    {"name":"a","action":"drive","ticks":1,"drive":{"p":1}},
    {"name":"end","action":"halt","ticks":1}]}
def reject(name,modify):
    q=copy.deepcopy(base);modify(q)
    try: compile_spec(q)
    except ValueError as e:print(f"PASS rejects {name}: {e}")
    else:raise AssertionError(f"accepted unsupported {name}")
reject("uncertified clock",lambda q:q.update(clock_hz=100_000_000))
reject("duplicate pin",lambda q:q["pins"].update(other=0))
reject("ninth GPIO",lambda q:q["pins"].update(other=8))
reject("unloaded branch target",lambda q:q["states"][0].update(next="missing"))
reject("sub-cycle pulse",lambda q:(q["states"][0].pop("ticks"),q["states"][0].update(duration_ns=1)))
reject("exact 50 ns request",lambda q:(q["states"][0].pop("ticks"),q["states"][0].update(duration_ns=50)))
reject("descriptor overflow",lambda q:q["states"][0].update(ticks=65536*32))
reject("unbounded loop without opt-in",lambda q:q["states"][0].update(next="a"))
reject("nonadjacent false target",lambda q:q["states"][0].update(action="branch",pin="p",drive={},true="end",false="a"))
q=copy.deepcopy(base);q["states"][0]["ticks"]=65537
words,report=compile_spec(q)
assert [x["ticks"] for x in words]==[65536,1,1] and words[1]["gpio_mask"]==0
print("PASS long pure hold split into exact timer-bounded chunks")
q=copy.deepcopy(base);q["states"][0]["next"]="a";q["allow_cycles"]=True
_,report=compile_spec(q)
assert not report["acyclic"] and not report["termination_if_all_waits_resolve"]
print("PASS opted-in loop is explicitly marked not proven terminating")
