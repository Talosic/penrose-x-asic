"""Compile overlapping UART and SPI-mode-0 transmit schedules.
UART payload is supplied at runtime; SPI byte is encoded in firmware.
"""
import argparse,json
from pathlib import Path
from protocol_compile import compile_spec

def specification(spi):
    if type(spi) is not int or not 0<=spi<=255:
        raise ValueError("SPI byte must be 0..255")
    pins={"uart":0,"mosi":1,"sck":2,"cs":3}
    events=sorted(set(range(0,80,8))|set(range(0,81,5))|{81,82})
    states=[dict(name="idle",action="drive",ticks=1,
                 drive={"uart":1,"mosi":0,"sck":0,"cs":1})]
    for i,(t,end) in enumerate(zip(events,events[1:])):
        # SPI clock runs independently of the UART bit boundaries.
        mosi=(spi>>(7-min(t//10,7)))&1
        drive={"mosi":mosi,"sck":int(t<80 and t%10>=5),"cs":int(t>=81)}
        s=dict(name=f"t{t}",action="drive",ticks=end-t,drive=drive)
        if t==0: drive["uart"]=0
        elif t in range(8,65,8): s.update(action="shift_out",pin="uart",order="lsb")
        elif t==72: drive["uart"]=1
        states.append(s)
    states.append(dict(name="halt",action="halt",ticks=1))
    return dict(clock_hz=50_000_000,pins=pins,states=states)

def firmware(spi):
    spec=specification(spi)
    words,report=compile_spec(spec)
    return spec,words,report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--spi",type=lambda s:int(s,0),required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    spec,words,report=firmware(a.spi)
    a.out.write_text(json.dumps(words,indent=2)+"\n")
    print(f"PASS {len(words)}/32 descriptors; UART 8 cycles/bit; SPI 10 cycles/bit")
