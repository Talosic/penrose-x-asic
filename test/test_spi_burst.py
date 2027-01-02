"""Independent, sampled-edge SPI peer; complete multi-byte CS frames."""
import random,sys
from pathlib import Path
import cocotb
from test import Host
from test_final_challenge import load
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"software"))
from spi_burst import firmware,plan

def bits(b,lsb):
    return [(b>>i)&1 for i in (range(8) if lsb else range(7,-1,-1))]

class Peer(Host):
    def __init__(self,dut):
        super().__init__(dut);self.enabled=False;self.cycle=0
    async def prepare(self,mode,lsb,expected_tx,response):
        self.enabled=False
        await self.reset()
        self.idle=mode>>1;self.phase=mode&1
        self.expected=[b for x in expected_tx for b in bits(x,lsb)]
        self.response=[b for x in response for b in bits(x,lsb)]
        self.samples=[];self.edge_times=[];self.rise_cs=0;self.fall_cs=0
        self.active=False;self.seen=False;self.prev_sck=self.idle;self.cycle=0
        self.d.uio_in.value=self.response[0]<<3
        self.enabled=True
    def observe(self):
        oe=self.oe();g=self.gpio()
        if not self.seen:
            if oe&7!=7:return
            assert (g>>2)&1,"CS asserted without idle preamble"
            assert (g>>1)&1==self.idle
            self.seen=True
        assert oe&15==7,"SPI directions changed"
        sck=(g>>1)&1;cs=(g>>2)&1
        if not cs and not self.active:
            self.active=True;self.fall_cs+=1
            assert self.fall_cs==1 and sck==self.idle
        if cs and self.active:
            assert sck==self.idle
            assert len(self.samples)==len(self.expected)
            self.active=False;self.rise_cs+=1
        if self.active and sck!=self.prev_sck:
            self.edge_times.append(self.cycle)
            leading=sck!=self.idle
            if leading!=bool(self.phase):  # sampling edge
                n=len(self.samples)
                assert n<len(self.expected)
                bit=g&1
                assert bit==self.expected[n],(n,bit,self.expected[n])
                self.samples.append(bit)
            elif len(self.samples)<len(self.response):
                self.d.uio_in.value=self.response[len(self.samples)]<<3
        elif not self.active:
            assert sck==self.idle,"clock transition with CS high"
        self.prev_sck=sck
    async def tick(self,n=1):
        for _ in range(n):
            await super().tick()
            self.cycle+=1
            if self.enabled:self.observe()

@cocotb.test()
async def uninterrupted_chip_select_frames(dut):
    rng=random.Random(20270103)
    h=Peer(dut)
    for mode in range(4):
        for lsb in (False,True):
            tx=[0x03,0x12,0x34,0,255,0xa5]+[rng.randrange(256) for _ in range(10)]
            rx=[rng.randrange(256) for _ in tx]
            start,shift,end=firmware(mode,lsb,8)
            assert plan(mode,lsb,tx,8)["descriptor_counts"]==[3,25,2]
            await h.prepare(mode,lsb,tx,rx)
            await load(h,start);await h.start();await h.done()
            assert h.active and not h.samples
            await load(h,shift)
            for i,(send,expect) in enumerate(zip(tx,rx)):
                before=len(h.edge_times)
                await h.start(send);await h.done()
                assert h.active and len(h.samples)==8*(i+1)
                assert await h.rx()==expect
                e=h.edge_times[before:]
                assert len(e)==16
                # The programmed first-to-second edge is 8 periods. A
                # separate one-tick sample descriptor can extend the other half.
                diffs=[b-a for a,b in zip(e,e[1:])]
                assert all(d in (8,9) for d in diffs),diffs
            await load(h,end);await h.start();await h.done()
            assert h.fall_cs==1 and h.rise_cs==1
            assert h.samples==h.expected and len(h.edge_times)==256
    dut._log.info("8 complete 16-byte frames; 128 full-duplex byte exchanges; 2048 edges; all modes and bit orders; one uninterrupted CS per frame")
