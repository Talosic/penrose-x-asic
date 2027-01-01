"""Offline structural and descriptor-encoding checks (NOT RTL simulation)."""
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("assembler",ROOT/"software/assemble.py")
a=importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
names=("spi1","spi2","ps2_rx_byte","event_branch")
for name in names:
    ds=json.loads((ROOT/"software/examples"/f"{name}.json").read_text())
    assert 1<=len(ds)<=32
    for d in ds:
        assert d["op"] in a.OPS
        if d["op"]!="halt":
            assert 0<=d.get("next",0)<len(ds)
    records=a.commands(ds,0xa5)
    for i,d in enumerate(ds):
        r=records[19*i:19*(i+1)]
        assert r[:2]==[[0,i&15],[1,i>>4]] and r[-1]==[3,0]
        assert all(c==2 for c,n in r[2:18])
        w=sum(n<<(4*j) for j,(c,n) in enumerate(r[2:18]))
        assert w==a.encode(d)
        assert w>>60==0
    assert records[-3:]==[[4,5],[4,10],[5,0]]
    print(f"PASS {name}: {len(ds)} descriptors, {len(records)} host records")
    if name in ("spi1","spi2"):
        mode=int(name[-1]); idle=mode>>1
        tx= [d for d in ds if d["op"]=="tx_msb"]
        rx= [d for d in ds if d["op"]=="rx_msb"]
        assert len(tx)==len(rx)==8
        assert all(d["gpio"]>>1 == (idle^(mode&1)) for d in tx)
        assert all(d["gpio"]>>1 == (idle^int(not(mode&1))) for d in rx)
    if name=="ps2_rx_byte":
        assert [d["op"] for d in ds]==["emit","wait_low","wait_high"]+["wait_low","rx_lsb","wait_high"]*8+["wait_low","wait_high"]*2+["halt"]
    if name=="event_branch":
        assert ds[2]["op"]=="branch_high" and ds[2]["next"]==4
        assert ds[3]["gpio"]==1 and ds[4]["gpio"]==2 and ds[3]["next"]==ds[4]["next"]==5
print("PASS: offline structure and encoding only. Run cocotb for hardware behavior.")
