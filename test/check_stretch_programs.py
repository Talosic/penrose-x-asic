"""Offline firmware structure/encoding checks, not hardware simulation."""
import importlib.util
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("a",root/"software/assemble.py")
a=importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
expected={"jtag_reset":14,"jtag_dr8":28,"onewire_presence":4,"uart_tx_115200":12}
for name,count in expected.items():
    p=json.loads((root/"software/examples"/f"{name}.json").read_text())
    assert len(p)==count<=32, (name,len(p))
    assert p[-1]["op"]=="halt"
    assert all(d["next"]==i+1 for i,d in enumerate(p[:-1]))
    records=a.commands(p,0x69)
    for i,d in enumerate(p):
        r=records[19*i:19*(i+1)]
        assert r[:2]==[[0,i&15],[1,i>>4]] and r[-1]==[3,0]
        assert all(c==2 for c,n in r[2:18])
        assert sum(n<<(4*j) for j,(c,n) in enumerate(r[2:18]))==a.encode(d)
    assert records[-3:]==[[4,9],[4,6],[5,0]]
    print(f"PASS {name}: {count} descriptors, {len(records)} host records")
print("PASS: structural and assembler checks only; no RTL execution.")
