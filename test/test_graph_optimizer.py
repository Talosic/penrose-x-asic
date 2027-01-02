"""External observations of the optimized two-mode transfer, all 512 inputs."""
import json
from pathlib import Path
import cocotb
from test import Host
from test_extension import load_program

@cocotb.test()
async def optimized_two_mode_exhaustive_bytes(dut):
    h=Host(dut); await h.reset()
    await load_program(h,"optimizer_two_mode")
    root=Path(__file__).resolve().parents[1]
    spec=json.loads((root/"software/protocol_specs/optimizer_two_mode.json").read_text())
    setup=next(s["ticks"] for s in spec["states"] if s["name"]=="a_bit0")
    high=next(s["ticks"] for s in spec["states"] if s["name"]=="a_rise0")
    for mode in (0,1):
        dut.uio_in.value=mode<<3
        await h.tick(4)
        for value in range(256):
            await h.start(value)
            for _ in range(30):
                if h.oe()&7==7:break
                await h.tick()
            else:raise AssertionError("output enable missing")
            previous=0; rises=[]; falls=[]; bits=[]; observed_mode=[]
            for cycle in range(300):
                gpio=h.gpio(); oe=h.oe()
                if h.status()&0x20:
                    assert not h.status()&0x10 and oe==0
                    break
                assert not h.status() & 0x10, "Unexpected fault"

                if oe == 0:
                    assert len(rises) == len(falls) == 8, "Premature output release"
                    await h.done()
                    assert h.oe() == 0
                    break

                assert oe&7==7 and not oe&8
                clock=gpio&1
                if clock and not previous:
                    rises.append(cycle);bits.append((gpio>>1)&1);observed_mode.append((gpio>>2)&1)
                if previous and not clock:falls.append(cycle)
                previous=clock
                await h.tick()
            else:raise AssertionError("completion timeout")
            assert bits==[(value>>i)&1 for i in range(7,-1,-1)],(mode,value,bits)
            assert observed_mode==[mode]*8
            assert len(rises)==len(falls)==8
            assert [f-r for r,f in zip(rises,falls)]==[high]*8
            assert [r-f for r,f in zip(rises[1:],falls[:-1])]==[setup]*7
            await h.done()
    dut._log.info("512 mode/byte cases; 4096 rising and 4096 falling edges; exact inter-edge timing")
