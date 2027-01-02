"""Adapt the passing ablation bench for flat cell netlists and VCD windows."""
import re,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
t=Path(sys.argv[1])
s=(root/"test/tb_clock_ablation.v").read_text()
s,n=re.subn(r'^always @\(posedge [rbe]\.engine\.(?:ctrl_clk|timer_clk)\).*$','',s,flags=re.M)
assert n==6,n
s,n=re.subn(r'task begin_window;.*?endtask\s*task end_window\(input \[8\*32-1:0\] label\);.*?endtask',
'''time start_ns;
task begin_window;
begin start_ns=$time; end
endtask
task end_window(input [8*32-1:0] label);
begin $display("WINDOW,%0s,%0d,%0d",label,start_ns,$time); end
endtask''',s,flags=re.S)
assert n==1,n
s=s.replace("integer j;\ninitial begin",'''integer j;
initial begin
    $dumpfile("mapped_activity.vcd");
    $dumpvars(0,tb_clock_ablation);
end
initial begin''')
(t/"mapped_tb.v").write_text(s)
(t/"latch_map.v").write_text(r"""module \$_DLATCH_P_ (input E,D, output Q);
  sg13cmos5l_dlhq_1 _TECHMAP_REPLACE_ (.D(D),.GATE(E),.Q(Q));
endmodule
module \$_DLATCH_N_ (input E,D, output Q);
  wire inv_e = ~E;
  sg13cmos5l_dlhq_1 _TECHMAP_REPLACE_ (.D(D),.GATE(inv_e),.Q(Q));
endmodule
""")
print("PASS: isolated mapped-testbench and latch techmap generated.")
