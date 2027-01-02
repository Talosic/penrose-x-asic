"""Build isolated variants from the exact production RTL. Never edit src/."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"software"))
from assemble import encode
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
core=(ROOT/"src/penrose_core.v").read_text()
wrap=(ROOT/"src/project.v").read_text()

def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)

for mode in ("root","busy","event"):
    c=replace(core,"module penrose_temporal #","module penrose_temporal_"+mode+" #")
    w=replace(wrap,"module tt_um_pranav_maheshwaran_penrose_x(","module wrapper_"+mode+"(")
    w=replace(w,"penrose_temporal #","penrose_temporal_"+mode+" #")
    if mode=="root":
        c=replace(c,".GATE(run_controller)",".GATE(1'b1)")
        c=replace(c,".GATE(run_timer)",".GATE(1'b1)")
    if mode=="busy":
        c=replace(c,"assign run_controller = !rst_n || write_ok || accept_start || done || ctrl_event;",
                  "assign run_controller = !rst_n || write_ok || accept_start || done || busy;")
        c=replace(c,"wire run_timer = !rst_n || accept_start || (busy && timer!=0) || commit;",
                  "wire run_timer = !rst_n || accept_start || busy;")
    (out/(mode+".v")).write_text(c+"\n"+w)
uart=json.loads((ROOT/"software/examples/uart_tx.json").read_text())
wait=[dict(op="wait_high",pin=3,next=1,ticks=1),
      dict(op="emit",gpio=2,gpio_mask=2,oe=2,oe_mask=2,next=2,ticks=8),
      dict(op="halt",oe=0,oe_mask=255)]
def task(name,words):
    return "task load_"+name+";\nbegin\n"+"\n".join(f"  load_word(5'd{i},64'h{encode(d):016x});" for i,d in enumerate(words))+"\nend\nendtask\n"
(out/"programs.vh").write_text(task("uart",uart)+task("wait",wait))
print("PASS: three source variants generated; identical wrapper, storage and ISA")
