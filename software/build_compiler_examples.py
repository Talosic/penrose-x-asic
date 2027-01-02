"""Generate human-readable high-level state graphs and compiled firmware."""
from pathlib import Path
import json
from protocol_compile import compile_spec

ROOT=Path(__file__).resolve().parent
def save(name,pins,states,**extra):
    spec=dict(clock_hz=50_000_000,pins=pins,states=states,**extra)
    words,report=compile_spec(spec)
    (ROOT/"protocol_specs"/(name+".json")).write_text(json.dumps(spec,indent=2)+"\n")
    (ROOT/"examples"/(name+".json")).write_text(json.dumps(words,indent=2)+"\n")
    print(name,len(words),report["termination_if_all_waits_resolve"])

def s(name,action="drive",ticks=1,**kw):return dict(name=name,action=action,ticks=ticks,**kw)

# I2S-style framing: left word, one clock delay after WS falls, last bit
# transitions WS to next channel. Not continuous stereo/audio operation.
p=[s("idle",ticks=8,drive={"sck":0,"ws":1,"sd":0}),
   s("ws_fall",ticks=8,drive={"ws":0}),
   s("dummy_clock",ticks=8,drive={"sck":1})]
for i in range(8):
    drive={"sck":0}
    if i==7:drive["ws"]=1
    p += [s(f"data{i}","shift_out",8,pin="sd",order="msb",drive=drive),
          s(f"rise{i}",ticks=8,drive={"sck":1})]
p += [s("halt","halt")]
save("compiler_i2s_word",{"sck":0,"ws":1,"sd":2},p)

# DMX-style digital break, MAB, zero start-code slot and one 8N2 data slot.
p=[s("idle",ticks=10,drive={"tx":1}),
   s("break",ticks=5000,drive={"tx":0}),
   s("mab",ticks=600,drive={"tx":1}),
   s("start_code",ticks=1800,drive={"tx":0}),
   s("start_code_stop",ticks=400,drive={"tx":1}),
   s("data_start",ticks=200,drive={"tx":0})]
for i in range(8):p.append(s(f"data{i}","shift_out",200,pin="tx",order="lsb"))
p += [s("stop",ticks=400,drive={"tx":1}),s("mark",ticks=55000,drive={"tx":1}),s("halt","halt")]
for state in p:
    if state["action"]!="halt":state["duration_ns"]=state.pop("ticks")*20
save("compiler_dmx_prefix",{"tx":0},p)

# Manchester digital octet at nominal 10 Mb/s; 50 ns half-bit timing quantized
# with a 10 ns budget. External PHY and line jitter compliance are not shown.
p=[dict(name="idle",action="drive",duration_ns=100,drive={"line":0})]
for i,b in enumerate([(0xa6>>j)&1 for j in range(7,-1,-1)]):
    for k,v in enumerate((b,1-b)):
        p.append(dict(name=f"bit{i}_half{k}",action="drive",duration_ns=50,drive={"line":v}))
p.append(dict(name="halt",action="halt",ticks=1))
save("compiler_manchester_octet",{"line":0},p,phase_continuous=True,max_error_ns=10)

# Custom protocol: external ready, conditional response, exact delay,
# output release; shows named graph compilation rather than fixed peripheral.
p=[s("initialize",ticks=4,drive={"result":0}),
   s("ready","wait",1,pin="ready",level=1),
   s("decision","branch",1,pin="choice",true="yes",false="no"),
   s("no",ticks=17,drive={"result":0},next="halt"),
   s("yes",ticks=17,drive={"result":1},next="halt"),
   s("halt","halt")]
save("compiler_event_choice",{"result":0,"choice":1,"ready":2},p)
