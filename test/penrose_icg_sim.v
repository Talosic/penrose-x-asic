// RTL simulation only. Not included in synthesis source_files.
// Actual CMOS5L ICG has been checked separately in the wrapper smoke test.
module sg13cmos5l_lgcp_1(output wire GCLK,input wire CLK,GATE);
reg held;
always @* if (!CLK) held=GATE;
assign GCLK=CLK & held;
endmodule
