"""Compile a JSON program into host opcode/nibble records (full raw ISA)."""
import argparse,json
from pathlib import Path
OPS={'emit':0,'wait_high':1,'wait_low':2,'branch_high':3,'tx_lsb':4,'tx_msb':5,'rx_lsb':6,'rx_msb':7,'od_msb':8,'halt':9,'branch_rx':10,'od_lsb':11}
def bounded(x,n):
    x=int(x,0) if isinstance(x,str) else int(x)
    if not 0<=x<1<<n: raise ValueError(f'{x} does not fit {n} bits')
    return x
def encode(d):
    ticks=int(d.get('ticks',1))
    if not 1<=ticks<=65536:raise ValueError('ticks must be 1..65536')
    op=OPS[d['op']]
    return ((ticks-1)|bounded(d.get('gpio',0),8)<<16|bounded(d.get('gpio_mask',0),8)<<24|
            bounded(d.get('oe',0),8)<<32|bounded(d.get('oe_mask',0),8)<<40|
            bounded(d.get('pin',0),3)<<48|op<<51|bounded(d.get('next',0),5)<<55)
def commands(program,tx):
    if not 1<=len(program)<=32:raise ValueError('1..32 descriptors')
    out=[]
    for i,d in enumerate(program):
        w=encode(d)
        out.extend([[0,i&15],[1,i>>4]])
        out.extend([2,(w>>(4*j))&15] for j in range(16))
        out.append([3,0])
    out.extend([[4,tx&15],[4,tx>>4],[5,0]])
    return out
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('program',type=Path);ap.add_argument('--tx',default='0xa5');args=ap.parse_args()
    program=json.loads(args.program.read_text());print(json.dumps(commands(program,bounded(args.tx,8)),indent=2))
