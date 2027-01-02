`default_nettype none
// Research core: identical external contract for FF and low-phase latch memory.
module penrose_temporal #(parameter LATCH=0, parameter SYNC=0)(
 input wire clk,rst_n,wr,input wire [4:0] addr,input wire [63:0] cfg,
 input wire start,input wire [7:0] tx_data,pins,
 output reg [7:0] gpio,oe,rx,output reg busy,done,fault);

wire ctrl_clk;

wire run_controller;

sg13cmos5l_lgcp_1 controller_gate (
    .CLK(clk),
    .GATE(run_controller),
    .GCLK(ctrl_clk)
);



 reg [31:0] loaded;
 reg [4:0] pc;
 reg [15:0] timer;
 reg [7:0] tx;
 wire write_ok = rst_n && wr && !busy;

 wire [63:0] d;

 wire memory_read = rst_n && busy && timer == 0;

 wire [5:0] memory_addr =
     write_ok ? {1'b0, addr} : {1'b0, pc};

 RM_IHPSG13_1P_64x64_c2_bm_bist descriptor_memory (
     .A_CLK(~clk),
     .A_MEN(write_ok || memory_read),
     .A_WEN(write_ok),
     .A_REN(memory_read && !write_ok),
     .A_ADDR(memory_addr),
     .A_DIN(cfg),
     .A_DLY(1'b1),
     .A_DOUT(d),
     .A_BM(64'hffffffffffffffff),
     .A_BIST_CLK(1'b0),
     .A_BIST_EN(1'b0),
     .A_BIST_MEN(1'b0),
     .A_BIST_WEN(1'b0),
     .A_BIST_REN(1'b0),
     .A_BIST_ADDR(6'b0),
     .A_BIST_DIN(64'b0),
     .A_BIST_BM(64'b0)
 );

 wire [7:0] sampled;
 generate if(SYNC) begin: sync_inputs
  reg [7:0] meta,pin_sync;
  always @(posedge clk) if(!rst_n) begin meta<=0;pin_sync<=0;end
  else begin meta<=pins;pin_sync<=meta;end
  assign sampled=pin_sync;
 end else begin: direct_inputs
  assign sampled=pins;
 end endgenerate

 wire [15:0] duration=d[15:0];
 wire [7:0] gv=d[23:16],gm=d[31:24],ev=d[39:32],em=d[47:40];
 wire [2:0] pin=d[50:48];
 wire [3:0] op=d[54:51];
 wire [4:0] target=d[59:55];
 wire p=sampled[pin];
 localparam EMIT=0, WAIT_H=1, WAIT_L=2, BRANCH_H=3,
 TX_LSB=4, TX_MSB=5, RX_LSB=6, RX_MSB=7,
 OD_MSB=8, HALT=9, BRANCH_RX=10, OD_LSB=11;
 wire valid_descriptor = loaded[pc] && d[63:60]==0 && op<=OD_LSB;
 wire ready_descriptor = (op!=WAIT_H || p) && (op!=WAIT_L || !p);
 wire accept_start = start && !busy && !wr;
 wire commit = busy && timer==0 && valid_descriptor && ready_descriptor;
 wire ctrl_event = busy && timer==0 && (!valid_descriptor || ready_descriptor);
 assign run_controller = !rst_n || write_ok || accept_start || done || ctrl_event;
 wire timer_clk;
 wire run_timer = !rst_n || accept_start || (busy && timer!=0) || commit;
 sg13cmos5l_lgcp_1 timer_gate(.CLK(clk),.GATE(run_timer),.GCLK(timer_clk));
 always @(posedge timer_clk) begin
  if(!rst_n || accept_start) timer<=0;
  else if(busy && timer!=0) timer<=timer-1'b1;
  else if(commit) timer<=duration;
 end
 always @(posedge ctrl_clk) begin
  if(!rst_n) begin
   loaded<=0;pc<=0;tx<=0;rx<=0;gpio<=0;oe<=0;
   busy<=0;done<=0;fault<=0;
  end else begin
   done<=0;
   if(write_ok) loaded[addr]<=1;
   if(start && !busy && !wr) begin
    busy<=1;fault<=0;pc<=0;tx<=tx_data;rx<=0;
   end else if(busy) begin
    if(timer!=0) begin end
    else if(!loaded[pc] || d[63:60]!=0 || op>OD_LSB) begin
     busy<=0;fault<=1;oe<=0;
    end else if((op!=WAIT_H || p) && (op!=WAIT_L || !p)) begin
     gpio<=(gpio & ~gm)|(gv & gm);
     oe<=(oe & ~em)|(ev & em);

     pc<=target;
     case(op)
      BRANCH_H: if(!p) pc<=pc+1'b1;
      BRANCH_RX: if(!rx[0]) pc<=pc+1'b1;
      TX_LSB: begin gpio[pin]<=tx[0];tx<={1'b0,tx[7:1]};end
      TX_MSB: begin gpio[pin]<=tx[7];tx<={tx[6:0],1'b0};end
      RX_LSB: rx<={p,rx[7:1]};
      RX_MSB: rx<={rx[6:0],p};
      OD_MSB: begin gpio[pin]<=0;oe[pin]<=!tx[7];tx<={tx[6:0],1'b0};end
      OD_LSB: begin gpio[pin]<=0;oe[pin]<=!tx[0];tx<={1'b0,tx[7:1]};end
      HALT: begin busy<=0;done<=1;end
      default: begin end
     endcase
    end
   end
  end
 end
endmodule
`default_nettype wire
