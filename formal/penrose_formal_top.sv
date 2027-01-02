// Free-running formal reference clock with stable inputs around rising edges.
// Direct core interface: does not formally verify the nibble host wrapper.
module penrose_formal_top;
    reg clk=0;
    reg [3:0] phase=0;
    (* anyseq *) reg rst_n, wr, start;
    (* anyseq *) reg [4:0] addr;
    (* anyseq *) reg [63:0] cfg;
    (* anyseq *) reg [7:0] tx_data,pins;
    wire [7:0] gpio,oe,rx;
    wire busy,done,fault;
    always @($global_clock) begin
        clk <= !clk;
        if (phase != 15) phase <= phase+1;
        if (phase < 4) assume(!rst_n);
        // Core stimuli change only at low clock states.
        if (clk) assume($stable({rst_n,wr,start,addr,cfg,tx_data,pins}));
    end
    penrose_temporal #(.LATCH(1),.SYNC(1)) dut (
        .clk(clk),.rst_n(rst_n),.wr(wr),.addr(addr),.cfg(cfg),
        .start(start),.tx_data(tx_data),.pins(pins),
        .gpio(gpio),.oe(oe),.rx(rx),.busy(busy),.done(done),.fault(fault));
endmodule
