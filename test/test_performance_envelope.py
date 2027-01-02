"""Pin-observed digital performance characterization, nominal 50 MHz."""
import cocotb
from test import Host, encode

class Meter(Host):
    def __init__(self,dut):
        super().__init__(dut)
        self.cycles=0
        self.capture=None
    async def tick(self,n=1):
        for _ in range(n):
            await super().tick()
            self.cycles+=1
            if self.capture is not None:
                self.capture.append((self.cycles,self.oe()&1,self.gpio()&1,self.status()))

def descriptor(op,ticks=1,next=0,**kw):
    return dict(op=op,ticks=ticks,next=next,**kw)

async def load(h,program):
    before=h.cycles
    for i,d in enumerate(program):
        await h.cmd(0,i&15); await h.cmd(1,i>>4)
        w=encode(d)
        for j in range(16): await h.cmd(2,(w>>(4*j))&15)
        await h.cmd(3,0)
    assert not h.status()&0x10
    return h.cycles-before

@cocotb.test()
async def host_load_scaling(dut):
    h=Meter(dut)
    for count in (1,2,8,16,32):
        await h.reset()
        program=[descriptor("emit",gpio=0,gpio_mask=1,oe=1,oe_mask=1,next=i+1)
                 for i in range(count-1)]
        program.append(descriptor("halt",oe=0,oe_mask=255))
        cycles=await load(h,program)
        assert cycles>0
        dut._log.info(f"PERF,HOST_LOAD,{count},{19*count},{cycles}")
        # Confirm the loaded image executes, including all 32 addresses.
        await h.start()
        await h.done(100)
        assert not h.status()&0x10

@cocotb.test()
async def continuous_digital_toggle(dut):
    h=Meter(dut)
    for half in (1,2,4,8,16,64):
        await h.reset()
        p=[descriptor("emit",half,1,gpio=1,gpio_mask=1,oe=1,oe_mask=1),
           descriptor("emit",half,0,gpio=0,gpio_mask=1,oe=1,oe_mask=1)]
        await load(h,p)
        h.capture=[]
        await h.start()
        await h.tick(half*66+10)
        records=h.capture; h.capture=None
        active=[(t,g) for t,e,g,s in records if e]
        assert active and len(active)>half*64
        edges=[t for (t,g),(_,old) in zip(active[1:],active[:-1]) if g!=old]
        assert len(edges)>=64
        assert all(b-a==half for a,b in zip(edges,edges[1:]))
        assert h.status()&0x40 and not h.status()&0x10
        dut._log.info(f"PERF,TOGGLE,{half},{len(edges)},{50_000_000/(2*half):.6f}")
        # Stop the deliberately nonterminating two-descriptor loop by disable.
        dut.ena.value=0
        await h.tick(3)
        assert h.oe()==0

@cocotb.test()
async def uart_tx_rate_sweep(dut):
    h=Meter(dut)
    for ticks in (1,2,4,8,16):
        await h.reset()
        p=[descriptor("emit",ticks,1,gpio=0,gpio_mask=1,oe=1,oe_mask=1)]
        p.extend(descriptor("tx_lsb",ticks,i+2,pin=0,oe=1,oe_mask=1)
                 for i in range(8))
        p.append(descriptor("emit",ticks,10,gpio=1,gpio_mask=1,oe=1,oe_mask=1))
        p.append(descriptor("halt",oe=0,oe_mask=255))
        load_cycles=await load(h,p)
        latencies=[]; elapsed=[]
        for payload in range(256):
            begin=h.cycles
            h.capture=[]
            await h.start(payload)
            await h.done(10*ticks+100)
            records=h.capture; h.capture=None
            active=[(t,g) for t,e,g,s in records if e]
            expected=[bit for bit in [0]+[(payload>>i)&1 for i in range(8)]+[1]
                      for _ in range(ticks)]
            assert [g for t,g in active]==expected,(ticks,payload,len(active),len(expected))
            assert all(b[0]-a[0]==1 for a,b in zip(active,active[1:]))
            assert h.oe()==0
            latencies.append(active[0][0]-begin)
            elapsed.append(h.cycles-begin)
        dut._log.info(f"PERF,UART_TX,{ticks},256,{50_000_000/ticks:.6f},{load_cycles},{min(latencies)},{max(latencies)},{min(elapsed)},{max(elapsed)}")
