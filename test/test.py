import json
from pathlib import Path
import cocotb
from cocotb.triggers import Timer

HERE=Path(__file__).resolve().parent
OPS={'emit':0,'wait_high':1,'wait_low':2,'branch_high':3,'tx_lsb':4,'tx_msb':5,'rx_lsb':6,'rx_msb':7,'od_msb':8,'halt':9,'branch_rx':10,'od_lsb':11}
def encode(d):
    return ((d.get('ticks',1)-1)|(d.get('gpio',0)<<16)|(d.get('gpio_mask',0)<<24)|
            (d.get('oe',0)<<32)|(d.get('oe_mask',0)<<40)|(d.get('pin',0)<<48)|
            (OPS[d['op']]<<51)|(d.get('next',0)<<55))

class Host:
    def __init__(self,dut): self.d=dut;self.toggle=0
    async def tick(self,n=1):
        for _ in range(n):
            self.d.clk.value=0
            await Timer(10,unit='ns')
            self.d.clk.value=1
            await Timer(10,unit='ns')
    def status(self): return int(self.d.uo_out.value)
    def gpio(self): return int(self.d.uio_out.value)
    def oe(self): return int(self.d.uio_oe.value)
    async def reset(self,pins=0):
        self.toggle=0
        self.d.ena.value=1;self.d.rst_n.value=0;self.d.ui_in.value=0
        self.d.uio_in.value=pins
        await self.tick(4)
        self.d.rst_n.value=1;await self.tick(2)
        assert self.oe()==0 and self.status()==0
    async def cmd(self,c,n):
        self.d.ui_in.value=(self.toggle<<7)|(c<<4)|n
        await self.tick(2)
        self.toggle^=1
        self.d.ui_in.value=(self.toggle<<7)|(c<<4)|n
        for _ in range(40):
            await self.tick()
            if self.status()>>7==self.toggle:return
        raise AssertionError('host acknowledgement timeout')
    async def load(self,name):
        program=json.loads((HERE/'protocol_examples'/f'{name}.json').read_text())
        for i,d in enumerate(program):
            await self.cmd(0,i&15);await self.cmd(1,i>>4)
            w=encode(d)
            for j in range(16):await self.cmd(2,(w>>(4*j))&15)
            await self.cmd(3,0)
        assert not self.status()&0x10
    async def start(self,tx=0):
        await self.cmd(4,tx&15);await self.cmd(4,tx>>4)
        await self.cmd(5,0)
        for _ in range(12):
            if self.status()&0x40:return
            await self.tick()
        raise AssertionError('start timeout')
    async def done(self,limit=300):
        for _ in range(limit):
            if self.status()&0x20:
                assert not self.status()&0x10
                return
            await self.tick()
        raise AssertionError('completion timeout')
    async def rx(self):
        await self.cmd(6,0);lo=self.status()&15
        await self.cmd(6,1);hi=self.status()&15
        return hi*16+lo

@cocotb.test()
async def uart_transmit(dut):
    h=Host(dut);await h.reset();await h.load('uart_tx')
    for value in (0xa5,0x00,0xff,0x53):
        await h.start(value);await h.tick()
        for bit in [0]+[(value>>i)&1 for i in range(8)]+[1]:
            for _ in range(8):
                assert h.oe()&1 and (h.gpio()&1)==bit
                await h.tick()
        await h.done()
    dut.ena.value=0;await h.tick();assert h.oe()==0

@cocotb.test()
async def uart_receive(dut):
    h=Host(dut);await h.reset(1);await h.load('uart_rx')
    for value in (0x96,0x00,0xff,0x6c):
        dut.uio_in.value=1
        await h.start();await h.tick(4)
        for bit in [0]+[(value>>i)&1 for i in range(8)]+[1]:
            dut.uio_in.value=bit
            await h.tick(8)
        await h.done()
        assert await h.rx()==value

@cocotb.test()
async def spi_modes(dut):
    h=Host(dut)
    for mode in (0,3):
        await h.reset()
        await h.load(f'spi{mode}')
        for tx,rx in ((0xa5,0x69),(0x00,0xff),(0xff,0x00)):
            dut.uio_in.value=((rx>>7)&1)<<3
            await h.start(tx);await h.tick()
            assert h.oe()&7==7
            assert not h.gpio()&4
            old=(h.gpio()>>1)&1
            assert old==int(mode==3)
            count=0
            for _ in range(250):
                await h.tick()
                gpio=h.gpio()
                if gpio&4:break
                now=(gpio>>1)&1
                if now and not old:
                    assert count<8
                    assert (gpio&1)==((tx>>(7-count))&1)
                    count+=1
                    if count<8:dut.uio_in.value=((rx>>(7-count))&1)<<3
                old=now
            assert count==8 and h.gpio()&4
            await h.done()
            assert await h.rx()==rx

@cocotb.test()
async def i2c_byte_ack_and_stretch(dut):
    h=Host(dut)
    for tx in (0xa5,0x00,0xff):
        await h.reset(3);await h.load('i2c_byte')
        await h.start(tx);await h.tick()
        assert h.oe()&3==1, 'START must pull SDA low with SCL released'
        prev_oe=h.oe()&3
        prev_scl=1
        stretch=0;rises=0;ack_started=False;after_ack_fall=False
        for _ in range(600):
            oe=h.oe()&3
            assert not (h.gpio()&oe&3), 'open drain must never drive high'
            if rises==8 and oe&2:ack_started=True
            if rises==9 and oe&2:after_ack_fall=True
            if (prev_oe&2) and not (oe&2) and rises<9:stretch=3
            if oe&2:scl=0
            elif stretch:scl=0;stretch-=1
            else:scl=1
            ack=ack_started and not after_ack_fall
            sda=int(not (oe&1) and not ack)
            dut.uio_in.value=(scl<<1)|sda
            if scl and not prev_scl:
                if rises<8:assert sda==((tx>>(7-rises))&1)
                elif rises==8:assert sda==0
                rises+=1
            prev_scl=scl;prev_oe=oe
            await h.tick()
            if h.status()&0x20:break
        assert h.status()&0x20 and not h.status()&0x10
        assert rises>=9 and h.oe()&3==0
        assert await h.rx()==0, 'ACK expected'
