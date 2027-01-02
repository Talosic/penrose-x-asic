"""Post-freeze synthetic protocol family. Deterministic, not a blind third-party test."""
import json,random,sys
from pathlib import Path
from protocol_compile import compile_spec
from assemble import commands
SEED=20270102
COUNT=32

def contracts():
    rng=random.Random(SEED)
    for i in range(COUNT):
        mapping=rng.sample(range(8),6)
        yield dict(id=i,pins=dict(zip(("clock","tx","rx","marker","select","ready"),mapping)),
                   idle=i%2,tx_order=("msb","lsb")[(i//2)%2],
                   rx_order=("msb","lsb")[(i//4)%2],ready_level=(i//8)%2,
                   setup=[rng.randint(5,15) for _ in range(8)],
                   active=[rng.randint(5,15) for _ in range(8)],
                   wait_cycles=rng.randint(20,45))

def specification(c):
    def state(name,action="drive",ticks=1,**kw):return dict(name=name,action=action,ticks=ticks,**kw)
    idle=c["idle"]
    st=[state("init",ticks=5,drive={"clock":idle,"tx":0,"marker":0}),
        state("wait","wait",1,pin="ready",level=c["ready_level"]),
        state("choice","branch",1,pin="select",true="one",false="zero"),
        state("zero",ticks=4,drive={"marker":0},next="send0"),
        state("one",ticks=4,drive={"marker":1},next="send0")]
    for i in range(8):
        st += [state(f"send{i}","shift_out",c["setup"][i],pin="tx",order=c["tx_order"],drive={"clock":idle}),
               state(f"sample{i}","shift_in",c["active"][i],pin="rx",order=c["rx_order"],drive={"clock":1-idle})]
    st += [state("finish",ticks=5,drive={"clock":idle}),state("halt","halt")]
    return dict(clock_hz=50_000_000,pins=c["pins"],states=st)

def build():
    entries=[]
    for c in contracts():
        spec=specification(c)
        image,report=compile_spec(spec)
        assert len(image)==23
        assert report["acyclic"] and report["all_reachable_targets_loaded"]
        assert report["external_waits"] and report["termination_if_all_waits_resolve"]
        assert len(commands(image,0))==23*19+3
        entries.append(dict(contract=c,specification=spec,firmware=image))
    return dict(seed=SEED,entries=entries)

if __name__=="__main__":
    corpus=build()
    p=Path(__file__).with_name("unseen_protocol_corpus.json")
    if "--write" in sys.argv:
        p.write_text(json.dumps(corpus,indent=2)+"\n")
    else:
        assert json.loads(p.read_text())==corpus,"Archived corpus mismatch"
    print(f"PASS: {len(corpus['entries'])} reproducible specifications, 23 descriptors each, seed={SEED}")
