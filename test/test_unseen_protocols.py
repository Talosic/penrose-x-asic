"""Verify compiled firmware against the contract (not compiler or RTL state)."""
import sys,json
from pathlib import Path
import cocotb
from test import Host

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"software"))
from assemble import commands

def ordered_bits(value,order):
    return [(value>>i)&1 for i in (range(8) if order=="lsb" else range(7,-1,-1))]

@cocotb.test()
async def post_freeze_serial_family(dut):
    corpus=json.loads((ROOT/"software/unseen_protocol_corpus.json").read_text())
    h=Host(dut)
    cases=0
    observations=0
    for e in corpus["entries"]:
        c=e["contract"]; p=c["pins"]; idle=c["idle"]
        outmask=sum(1<<p[k] for k in ("clock","tx","marker"))
        def pin(name):return (h.gpio()>>p[name])&1
        def inputs(mode,ready,bit):return (mode<<p["select"])|(ready<<p["ready"])|(bit<<p["rx"])
        await h.reset()
        for cmd,nib in commands(e["firmware"],0)[:-3]:
            await h.cmd(cmd,nib)
        assert not h.status()&0x10
        for mode in (0,1):
            for tx,rx in ((0,255),(255,0),(0xa5,0x96),(0x3c,0x69)):
                txbits=ordered_bits(tx,c["tx_order"]);rxbits=ordered_bits(rx,c["rx_order"])
                dut.uio_in.value=inputs(mode,1-c["ready_level"],rxbits[0])
                await h.tick(4)
                await h.start(tx)
                for _ in range(30):
                    if h.oe()==outmask:break
                    await h.tick()
                else:raise AssertionError("initial output enable missing")
                for _ in range(c["wait_cycles"]):
                    assert h.oe()==outmask and pin("clock")==idle and pin("marker")==0
                    assert h.status()&0x40 and not h.status()&0x30
                    await h.tick()
                dut.uio_in.value=inputs(mode,c["ready_level"],rxbits[0])
                prev=idle; active_edges=[]; idle_edges=[]
                for cycle in range(400):
                    assert not h.status()&0x10
                    if h.oe()==0:
                        assert len(active_edges)==len(idle_edges)==8
                        await h.done()
                        break
                    assert h.oe()==outmask
                    clk=pin("clock")
                    if clk!=prev:
                        observations+=1
                        if clk!=idle:
                            i=len(active_edges)
                            assert i<8 and pin("tx")==txbits[i] and pin("marker")==mode
                            active_edges.append(cycle)
                            if i<7:dut.uio_in.value=inputs(mode,c["ready_level"],rxbits[i+1])
                        else:
                            idle_edges.append(cycle)
                        prev=clk
                    await h.tick()
                else:raise AssertionError("completion timeout")
                assert len(active_edges)==len(idle_edges)==8
                assert [b-a for a,b in zip(active_edges,idle_edges)]==c["active"]
                assert [b-a for a,b in zip(idle_edges[:-1],active_edges[1:])]==c["setup"][1:]
                assert await h.rx()==rx,(c["id"],mode,tx,rx)
                assert h.oe()==0
                cases+=1
    assert cases==256 and observations==4096
    dut._log.info("32 new contracts; 256 full-duplex byte cases; 4096 clock edges; ready stalls, pin mapping, marker and timing verified")
