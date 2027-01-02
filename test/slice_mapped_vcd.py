"""Slice Icarus VCD at exact ns window boundaries, preserving preceding values."""
import re,sys
from pathlib import Path
src,log,out=map(Path,sys.argv[1:4])
out.mkdir(exist_ok=True)
windows={}
for l in log.read_text().splitlines():
    if l.startswith("WINDOW,"):
        _,name,a,b=l.split(",");windows[name]=(int(a)*1000,int(b)*1000)
assert len(windows)==6,windows
windows={k:v for k,v in windows.items() if k in ("uart_16_transactions","idle_1000","external_wait_1000")}
with src.open() as f:
    header=[]
    for line in f:
        header.append(line)
        if "$enddefinitions" in line:break
    h="".join(header)
    assert re.search(r"\$timescale\s+1\s*ps\s+\$end",h), "Expected 1ps Icarus VCD time unit"
    vals={}; now=0; opened={}; completed=set()
    def start_and_finish(t):
        for k,(a,b) in windows.items():
            if k not in opened and k not in completed and t>=a:
                assert t<=b
                g=(out/(k+".vcd")).open("w")
                g.write(h+"#0\n$dumpvars\n"+"".join(v+"\n" for v in vals.values())+"$end\n")
                opened[k]=g
            if k in opened and t>=b:
                g=opened.pop(k);g.write(f"#{b-a}\n");g.close();completed.add(k)
            elif k in opened:
                opened[k].write(f"#{t-a}\n")
    for raw in f:
        line=raw.strip()
        if not line:continue
        if line.startswith("#"):
            now=int(line[1:]);start_and_finish(now);continue
        if line.startswith("$"):continue
        if line[0] in "01xXzZ":key=line[1:]
        elif line[0] in "bBrR":key=line.split()[-1]
        else:raise ValueError(line[:100])
        vals[key]=line
        for g in opened.values():g.write(line+"\n")
    start_and_finish(max(b for a,b in windows.values()))
    assert len(completed)==3,completed
print("PASS: three independent VCD activity windows.")
