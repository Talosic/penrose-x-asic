// Full Tiny Tapeout wrapper with arbitrary digital inputs.
// Reset asserted for first four global steps; inputs stable around rising edge.
module penrose_host_top;
    reg clk=0;
    reg [3:0] phase=0;
    (* anyseq *) reg rst_n,ena;
    (* anyseq *) reg [7:0] ui_in,uio_in;
    wire [7:0] uo_out,uio_out,uio_oe;
    always @($global_clock) begin
        clk <= !clk;
        if (phase != 15) phase <= phase+1;
        if (phase < 4) assume(!rst_n);
        if (clk) assume($stable({rst_n,ena,ui_in,uio_in}));
    end
    tt_um_pranav_maheshwaran_penrose_x dut (
        .clk(clk),.rst_n(rst_n),.ena(ena),.ui_in(ui_in),.uio_in(uio_in),
        .uo_out(uo_out),.uio_out(uio_out),.uio_oe(uio_oe));
endmodule
