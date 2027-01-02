"""Deterministic firmware-only protocol examples; no RTL generation."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent/"examples"

def d(op="emit",ticks=1,**kw):
    return dict(op=op,ticks=ticks,**kw)

def finish(p):
    for i,x in enumerate(p):
        x.setdefault("next",i+1 if i+1<len(p) else 0)
    assert len(p)<=32
    return p

def save(name,p):
    p=finish(p)
    (HERE/(name+".json")).write_text(json.dumps(p,indent=2)+"\n")
    print(name,len(p))

def usb(pid):
    p=[d(ticks=100,gpio=2,gpio_mask=3,oe=3,oe_mask=255)]
    level=2
    bits=[0]*7+[1]+[(pid>>i)&1 for i in range(8)]
    for i,b in enumerate(bits):
        if not b: level=3-level
        ticks=((i+1)*100+1)//3-(i*100+1)//3
        p.append(d(ticks=ticks,gpio=level,gpio_mask=3))
    p += [d(ticks=67,gpio=0,gpio_mask=3),
          d(ticks=33,gpio=2,gpio_mask=3),
          d("halt",oe=0,oe_mask=255)]
    return p

def swd():
    p=[d(ticks=8,gpio=0,gpio_mask=3,oe=3,oe_mask=255)]
    for _ in range(8):
        p += [d("tx_lsb",8,pin=1,gpio=0,gpio_mask=1),
              d(ticks=8,gpio=1,gpio_mask=1)]
    p += [d(ticks=8,gpio=0,gpio_mask=1,oe=1,oe_mask=3),
          d(ticks=8,gpio=1,gpio_mask=1)]
    for _ in range(3):
        p += [d(ticks=8,gpio=0,gpio_mask=1),
              d("rx_lsb",8,pin=1,gpio=1,gpio_mask=1)]
    p += [d("halt",gpio=0,gpio_mask=3,oe=0,oe_mask=255)]
    return p

CAN_ID=0x2aa
def can():
    p=[d(ticks=5,gpio=1,gpio_mask=1,oe=1,oe_mask=255)]
    for b in [0]+[(CAN_ID>>i)&1 for i in range(10,-1,-1)]+[0]:
        if b==0:
            p.append(d(ticks=50,gpio=0,gpio_mask=1))
        else:
            p += [d(ticks=25,gpio=1,gpio_mask=1),
                  d("branch_high",25,pin=1,next=len(p)+3),
                  d("halt",gpio=1,gpio_mask=1,oe=0,oe_mask=255,next=0)]
    p += [d("halt",gpio=1,gpio_mask=1,oe=0,oe_mask=255)]
    return p

def onewire():
    p=[]
    for _ in range(8):
        p += [d(ticks=300,gpio=0,gpio_mask=1,oe=1,oe_mask=255),
              d(ticks=450,oe=0,oe_mask=1),
              d("rx_lsb",2750,pin=0)]
    return p+[d("halt",oe=0,oe_mask=255)]

def dht():
    p=[]
    for _ in range(8):
        p += [d("wait_high",2000,pin=0,oe=0,oe_mask=255),
              d("rx_msb",1,pin=0),d("wait_low",1,pin=0)]
    return p+[d("halt",oe=0,oe_mask=255)]

if __name__=="__main__":
    for name,pid in (("usb_ls_ack",0xd2),("usb_ls_nak",0x5a),("usb_ls_stall",0x1e)):
        save(name,usb(pid))
    save("swd_request_ack",swd())
    save("can_arbitration",can())
    save("onewire_read_byte",onewire())
    save("dht_style_rx_byte",dht())
