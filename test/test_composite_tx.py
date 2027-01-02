"""Check each external cycle of concurrent static SPI TX and runtime UART TX."""
import sys
from pathlib import Path
import cocotb
from test import Host,encode
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"software"))
from compile_composite_tx import firmware
from assemble import commands
from verify_firmware_image import parse_host,verify

class Monitor(Host):
    def __init__(self,dut):
        super().__init__(dut); self.samples=None
    async def tick(self,n=1):
        for _ in range(n):
            await super().tick()
            if self.samples is not None:
                self.samples.append((self.oe(),self.gpio()&15))

async def load(h,p):
    for i,d in enumerate(p):
        await h.cmd(0,i&15);await h.cmd(1,i>>4)
        word=encode(d)
        for j in range(16):await h.cmd(2,(word>>(j*4))&15)
        await h.cmd(3,0)

def reference(spi,uart):
    # Independent external waveform calculation (no compiler state traversal).
    values=[9] # preamble: UART high, CS high, SCK/MOSI low
    uart_bits=[0]+[(uart>>i)&1 for i in range(8)]+[1]
    for t in range(82):
        u=uart_bits[min(t//8,9)]
        m=(spi>>(7-min(t//10,7)))&1
        k=int(t<80 and t%10>=5)
        cs=int(t>=81)
        values.append(u|(m<<1)|(k<<2)|(cs<<3))
    return values

@cocotb.test()
async def concurrent_uart_spi_transmit(dut):
    h=Monitor(dut); cases=0; compared=0; edges=0; counts=set()
    for spi in (0,255,0x55,0xaa,0x81,0x7e,0x96,0x69):
        await h.reset()
        spec,p,report=firmware(spi)
        counts.add(len(p))
        names=[s["name"] for s in spec["states"]]
        cert=dict(source_states=len(names),quotient_states=len(names),
                  physical_descriptors=len(p),relation={n:n for n in names},
                  state_addresses=report["state_addresses"])
        verify(spec,cert,parse_host(commands(p,0xa5),0xa5))
        await load(h,p)
        for uart in range(256):
            h.samples=[]
            await h.start(uart)
            await h.done(150)
            records=h.samples;h.samples=None
            active=[g for oe,g in records if oe]
            assert all(oe in (0,15) for oe,g in records)
            expected=reference(spi,uart)
            assert active==expected,(spi,uart,len(active),len(expected))
            assert h.oe()==0 and not h.status()&0x10
            rising=[g for old,g in zip(active,active[1:]) if not old&4 and g&4 and not g&8]
            assert len(rising)==8
            assert [(g>>1)&1 for g in rising]==[(spi>>i)&1 for i in range(7,-1,-1)]
            cases+=1;compared+=len(active);edges+=len(rising)
    assert cases==2048
    dut._log.info(f"COMPOSITION,{cases},{compared},{edges},{min(counts)},{max(counts)}")
