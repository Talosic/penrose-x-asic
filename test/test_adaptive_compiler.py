"""Independent external checks of firmware emitted by the higher-level compiler."""
import cocotb
from test import Host
from test_extension import load_program

@cocotb.test()
async def compiled_i2s_word(dut):
    h=Host(dut); await h.reset()
    await load_program(h,"compiler_i2s_word")
    for value in (0,255,0xa5,0x3c):
        await h.start(value)
        for _ in range(20):
            if h.oe()&7==7:break
            await h.tick()
        else:raise AssertionError("I2S outputs not enabled")
        assert h.gpio()&3==2
        old=0; samples=[]
        for _ in range(220):
            await h.tick()
            g=h.gpio(); clk=g&1
            if clk and not old:
                samples.append(((g>>1)&1,(g>>2)&1))
            old=clk
            if h.status()&0x20:break
        await h.done()
        assert len(samples)==9,samples
        assert samples[0][0]==0
        assert [b for _,b in samples[1:]]==[(value>>i)&1 for i in range(7,-1,-1)]
        assert [ws for ws,_ in samples[1:]]==[0]*7+[1]
        assert h.oe()==0
    dut._log.info("4 compiler-generated I2S-style left-word cases; WS and MSB-first framing")

@cocotb.test()
async def compiled_dmx_prefix(dut):
    h=Host(dut); await h.reset()
    await load_program(h,"compiler_dmx_prefix")
    for value in (0xa5,0x00,0xff):
        await h.start(value)
        for _ in range(30):
            if h.oe()&1 and not h.gpio()&1:break
            await h.tick()
        else:raise AssertionError("DMX-style break not observed")
        timeline=[(0,5000),(1,600),(0,1800),(1,400),(0,200)]
        timeline += [((value>>i)&1,200) for i in range(8)]
        timeline += [(1,400),(1,55000)]
        for bit,ticks in timeline:
            for _ in range(ticks):
                assert h.oe()&1 and h.gpio()&1==bit
                await h.tick()
        await h.done()
        assert h.oe()==0
    dut._log.info("3 DMX-style prefixes: break, MAB, zero start code, one 250-kbaud 8N2 slot; no PHY/compliance claim")

@cocotb.test()
async def compiled_manchester_octet(dut):
    h=Host(dut); await h.reset()
    await load_program(h,"compiler_manchester_octet")
    await h.start()
    for _ in range(30):
        if h.oe()&1 and h.gpio()&1:break
        await h.tick()
    else:raise AssertionError("Manchester first half-bit not observed")
    decoded=0
    for i in range(8):
        first=h.gpio()&1
        for _ in range(3):
            assert h.oe()&1 and h.gpio()&1==first
            await h.tick()
        for _ in range(2):
            assert h.oe()&1 and h.gpio()&1==1-first
            await h.tick()
        decoded=(decoded<<1)|first
    await h.done()
    assert decoded==0xa6 and h.oe()==0
    dut._log.info("Manchester digital octet: 5 cycles/bit (10 Mb/s nominal); 3/2-cycle halves, not Ethernet compliance")

@cocotb.test()
async def compiled_custom_event_graph(dut):
    h=Host(dut); await h.reset()
    await load_program(h,"compiler_event_choice")
    for choice in (0,1,1,0):
        dut.uio_in.value=choice<<1
        await h.start()
        for _ in range(40):
            await h.tick()
            assert h.status()&0x40 and not h.status()&0x20
            assert h.gpio()&1==0
        dut.uio_in.value=(choice<<1)|4
        await h.done()
        assert h.gpio()&1==choice and h.oe()==0
    dut._log.info("4 custom named-graph cases, both branch outcomes and external wait")
