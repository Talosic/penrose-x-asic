"""Generate a host-orchestrated SPI burst; runtime data changes, CS stays asserted."""
import argparse,json
from assemble import commands

def build(seq):
    assert 1<=len(seq)<=32
    return [dict(op=op,next=(i+1)%len(seq),**fields) for i,(op,fields) in enumerate(seq)]

def firmware(mode,lsb=False,half_ticks=8):
    if mode not in range(4) or not 4<=half_ticks<=65535:raise ValueError("mode 0..3; half_ticks 4..65535")
    idle=(mode>>1)&1;phase=mode&1
    def emit(clock,cs,mask=6,drive=False,ticks=half_ticks):
        f=dict(gpio=2*clock+4*cs,gpio_mask=mask,ticks=ticks)
        if drive:f.update(oe=7,oe_mask=15)
        return "emit",f
    start=build([emit(idle,1,7,True),emit(idle,0),("halt",{})])
    end=build([emit(idle,1),("halt",{})])
    shift=[]
    active=1-idle
    for _ in range(8):
        # Launch data with clock at idle (phase 0) or its leading edge (phase 1).
        shift += [("tx_lsb" if lsb else "tx_msb",dict(pin=0,gpio_mask=2,gpio=2*(active if phase else idle),ticks=half_ticks))]
        shift += [emit(idle if phase else active,0,2,ticks=half_ticks)]
        # The synchronized peer bit is stable for half_ticks before sampling.
        # For phase 0 this instruction also returns SCK to its idle level.
        shift += [("rx_lsb" if lsb else "rx_msb",dict(pin=3,gpio_mask=2,gpio=2*idle,ticks=1))]
    shift=build(shift+[("halt",{})])
    return start,shift,end

def plan(mode,lsb,tx,half_ticks):
    if not tx or any(not 0<=b<=255 for b in tx):raise ValueError("nonempty bytes expected")
    start,shift,end=firmware(mode,lsb,half_ticks)
    steps=[]
    def load(p):return commands(p,0)[:-3]
    def run(b):return [[4,b&15],[4,b>>4],[5,0]]
    steps.append(dict(name="assert_cs",records=load(start)+run(0),wait_done=True))
    steps.append(dict(name="load_shift",records=load(shift),wait_done=False))
    for b in tx:
        steps.append(dict(name="byte",records=run(b),wait_done=True,read_rx=True))
    steps.append(dict(name="release_cs",records=load(end)+run(0),wait_done=True))
    return dict(mode=mode,bit_order="lsb" if lsb else "msb",half_ticks=half_ticks,
                host_contract="Handshake each record. Wait for done when specified; if read_rx issue command 6 with 0 then 1 and combine low/high nibbles. Abort on fault. Inter-byte pauses permitted.",
                descriptor_counts=[len(start),len(shift),len(end)],steps=steps)

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--mode",type=int,default=0)
    a.add_argument("--lsb",action="store_true")
    a.add_argument("--half-ticks",type=int,default=8)
    a.add_argument("bytes",nargs="+",type=lambda s:int(s,0))
    p=a.parse_args()
    print(json.dumps(plan(p.mode,p.lsb,p.bytes,p.half_ticks),indent=2))
