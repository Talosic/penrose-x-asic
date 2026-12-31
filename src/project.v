`default_nettype none
// Host: stable opcode/nibble on ui[6:0]; toggle ui[7]; wait for uo[7].
module tt_um_pranav_maheshwaran_penrose_x(
 input wire [7:0] ui_in, output wire [7:0] uo_out,
 input wire [7:0] uio_in, output wire [7:0] uio_out,
 output wire [7:0] uio_oe, input wire ena,clk,rst_n);
 wire reset_n=rst_n && ena;
 reg [6:0] data_meta,data_sync;
 reg toggle_meta,toggle_sync,ack;
 reg [4:0] addr;
 reg [63:0] stage;
 reg [4:0] count;
 reg selected;
 reg [7:0] tx;
 reg tx_half;
 reg wr,start,read_high,done_sticky,host_error;
 wire [7:0] gpio,oe,rx;
 wire busy,done,fault;
 wire [2:0] cmd=data_sync[6:4];
 wire [3:0] nib=data_sync[3:0];

 penrose_temporal #(.LATCH(1),.SYNC(1)) engine(
  .clk(clk),.rst_n(reset_n),.wr(wr),.addr(addr),.cfg(stage),
  .start(start),.tx_data(tx),.pins(uio_in),
  .gpio(gpio),.oe(oe),.rx(rx),.busy(busy),.done(done),.fault(fault)
 );
 assign uio_out=ena?gpio:8'b0;
 assign uio_oe=reset_n?oe:8'b0;
 assign uo_out=ena?{ack,busy,done_sticky,(fault||host_error),read_high?rx[7:4]:rx[3:0]}:8'b0;

 always @(posedge clk) begin
  if(!reset_n) begin
   data_meta<=0;data_sync<=0;toggle_meta<=0;toggle_sync<=0;ack<=0;
   addr<=0;stage<=0;count<=0;selected<=0;tx<=0;tx_half<=0;
   wr<=0;start<=0;read_high<=0;done_sticky<=0;host_error<=0;
  end else begin
   data_meta<=ui_in[6:0];data_sync<=data_meta;
   toggle_meta<=ui_in[7];toggle_sync<=toggle_meta;
   wr<=0;start<=0;
   if(done) done_sticky<=1;
   if(toggle_sync!=ack) begin
    ack<=toggle_sync;
    case(cmd)
     0: if(!busy) begin addr<={1'b0,nib};stage<=0;count<=0;selected<=1;end
        else host_error<=1;
     1: if(!busy && selected && count==0 && nib[3:1]==0) addr[4]<=nib[0];
        else host_error<=1;
     2: if(!busy && selected && count<16) begin stage<={nib,stage[63:4]};count<=count+1'b1;end
        else host_error<=1;
     3: if(!busy && selected && count==16) begin wr<=1;selected<=0;end
        else host_error<=1;
     4: if(!busy) begin tx<={nib,tx[7:4]};tx_half<=!tx_half;end
        else host_error<=1;
     5: if(!busy && !selected && !tx_half) begin start<=1;done_sticky<=0;end
        else host_error<=1;
     6: read_high<=nib[0];
     7: begin host_error<=0;if(!busy) begin selected<=0;count<=0;tx_half<=0;tx<=0;end end
    endcase
   end
  end
 end
endmodule
`default_nettype wire
