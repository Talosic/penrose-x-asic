"""Pin-level peer models for new firmware-only demonstrations."""
import cocotb
from test import Host
from test_extension import load_program

@cocotb.test()
async def usb_ls_handshake_waveforms(dut):
    h=Host(dut)
    await h.reset()
    for name,pid in (("usb_ls_ack",0xd2),("usb_ls_nak",0x5a),("usb_ls_stall",0x1e)):
        await load_program(h,name)
        await h.start()
        for _ in range(120):
            if h.oe()&3==3 and h.gpio()&3==1:
                break
            await h.tick()
        else:
            raise AssertionError("USB sync start not seen")
        prev=2
        decoded=[]
        for i in range(16):
            state=h.gpio()&3
            assert state in (1,2) and h.oe()&3==3
            decoded.append(int(state==prev))
            prev=state
            ticks=((i+1)*100+1)//3-(i*100+1)//3
            for _ in range(ticks):
                assert h.gpio()&3==state and h.oe()&3==3
                await h.tick()
        assert decoded[:8]==[0]*7+[1]
        got=sum(b<<i for i,b in enumerate(decoded[8:]))
        assert got==pid and ((got>>4)^(got&15))==15
        for state,ticks in [(0,67),(2,33)]:
            for _ in range(ticks):
                assert h.gpio()&3==state and h.oe()&3==3
                await h.tick()
        await h.done()
        assert h.oe()==0
    dut._log.info("3 low-speed USB digital handshake waveforms; NRZI, PID, EOP checked")

@cocotb.test()
async def swd_request_turnaround_ack(dut):
    h=Host(dut)
    await h.reset()
    await load_program(h,"swd_request_ack")
    for ap,rnw,addr,ack in [(0,1,0,1),(1,0,4,2),(1,1,8,4),(0,0,12,1)]:
        a2=(addr>>2)&1; a3=(addr>>3)&1
        bits=[1,ap,rnw,a2,a3,ap^rnw^a2^a3,0,1]
        request=sum(b<<i for i,b in enumerate(bits))
        dut.uio_in.value=0
        await h.start(request)
        for _ in range(20):
            if h.oe()&3==3:
                break
            await h.tick()
        else:
            raise AssertionError("SWD outputs not enabled")
        old=h.gpio()&1; rises=0
        assert old==0
        for _ in range(300):
            await h.tick()
            g=h.gpio(); oe=h.oe(); clk=g&1
            if clk and not old:
                if rises<8:
                    assert oe&3==3 and (g>>1)&1==bits[rises]
                else:
                    assert oe&3==1, "SWDIO not released"
                rises+=1
            if old and not clk and 9<=rises<=11:
                dut.uio_in.value=((ack>>(rises-9))&1)<<1
            old=clk
            if h.status()&0x20:
                break
        assert rises==12
        await h.done()
        assert (await h.rx())>>5==ack
        assert h.oe()==0
    dut._log.info("4 SWD requests with parity, turnaround, OK/WAIT/FAULT ACK capture; no data phase")

@cocotb.test()
async def can_identifier_arbitration(dut):
    h=Host(dut)
    await h.reset(2)
    await load_program(h,"can_arbitration")
    bits=[0]+[(0x2aa>>i)&1 for i in range(10,-1,-1)]+[0]
    for loss in [None]+[i for i,b in enumerate(bits) if b]:
        dut.uio_in.value=2
        await h.start()
        for _ in range(30):
            if h.oe()&1 and not h.gpio()&1:
                break
            await h.tick()
        else:
            raise AssertionError("CAN SOF not seen")
        for i,b in enumerate(bits):
            bus=b if i!=loss else 0
            dut.uio_in.value=bus<<1
            for _ in range(50):
                assert h.oe()&1 and h.gpio()&1==b, (loss,i,h.gpio(),h.oe())
                await h.tick()
            if i==loss:
                break
        await h.done()
        assert h.oe()==0 and h.gpio()&1==1
    dut._log.info("CAN arbitration prefix: winning path + every recessive-bit loss position; ideal transceiver")

@cocotb.test()
async def onewire_read_byte_slots(dut):
    h=Host(dut)
    await h.reset(1)
    await load_program(h,"onewire_read_byte")
    for value in (0,255,0xa5,0x3c):
        dut.uio_in.value=1
        await h.start()
        for _ in range(20):
            if h.oe()&1:
                break
            await h.tick()
        else:
            raise AssertionError("1-Wire read slot not seen")
        for i in range(8):
            bit=(value>>i)&1
            for t in range(3500):
                expected_oe=int(t<300)
                assert h.oe()==expected_oe
                assert not (h.gpio()&h.oe()&1)
                dut.uio_in.value=int(not expected_oe and (bit or t>=3000))
                await h.tick()
        await h.done()
        assert h.oe()==0 and await h.rx()==value
    dut._log.info("4 1-Wire read bytes, 32 slots; ideal open-drain bus")

@cocotb.test()
async def dht_pulse_width_byte(dut):
    h=Host(dut)
    await h.reset()
    await load_program(h,"dht_style_rx_byte")
    for value in (0,255,0xa5,0x3c):
        dut.uio_in.value=0
        await h.start()
        await h.tick(2500)
        for i in range(7,-1,-1):
            dut.uio_in.value=1
            await h.tick(3500 if (value>>i)&1 else 1300)
            dut.uio_in.value=0
            await h.tick(2500)
            assert h.oe()==0
        await h.done()
        assert await h.rx()==value
    dut._log.info("4 DHT-style pulse-width bytes; not full sensor frame/checksum")
