`timescale 1ns/1ps
module tb_clock_ablation;
reg clk=0,ena=1,rst_n=0;
reg [7:0] ui_in=0,uio_in=0;
wire [7:0] u_root,o_root,e_root,u_busy,o_busy,e_busy,u_event,o_event,e_event;
wrapper_root r(.clk(clk),.rst_n(rst_n),.ena(ena),.ui_in(ui_in),.uio_in(uio_in),.uo_out(u_root),.uio_out(o_root),.uio_oe(e_root));
wrapper_busy b(.clk(clk),.rst_n(rst_n),.ena(ena),.ui_in(ui_in),.uio_in(uio_in),.uo_out(u_busy),.uio_out(o_busy),.uio_oe(e_busy));
wrapper_event e(.clk(clk),.rst_n(rst_n),.ena(ena),.ui_in(ui_in),.uio_in(uio_in),.uo_out(u_event),.uio_out(o_event),.uio_oe(e_event));
always #10 clk=~clk;
integer root=0,rc=0,rt=0,bc=0,bt=0,ec=0,et=0,checks=0;
integer sroot,src,srt,sbc,sbt,sec,setm;
reg toggle=0;
always @(posedge r.engine.ctrl_clk) rc=rc+1;
always @(posedge r.engine.timer_clk) rt=rt+1;
always @(posedge b.engine.ctrl_clk) bc=bc+1;
always @(posedge b.engine.timer_clk) bt=bt+1;
always @(posedge e.engine.ctrl_clk) ec=ec+1;
always @(posedge e.engine.timer_clk) et=et+1;
always @(posedge clk) begin
    root=root+1;
    #1;
    if(rst_n)begin
        if ({u_root,o_root,e_root} !== {u_busy,o_busy,e_busy} ||
            {u_root,o_root,e_root} !== {u_event,o_event,e_event})
            $fatal(1,"External trace mismatch at cycle %0d",root);
        checks=checks+1;
    end
end
task command(input [2:0] c,input [3:0] n);
integer timeout;
begin
    @(negedge clk); ui_in={toggle,c,n};
    repeat(2) @(negedge clk);
    toggle=~toggle;ui_in={toggle,c,n};
    timeout=0;
    while(u_event[7]!==toggle)begin
        @(negedge clk);timeout=timeout+1;
        if(timeout>40)$fatal(1,"Host ACK timeout");
    end
    if(u_event[4])$fatal(1,"Host or engine fault");
end
endtask
task load_word(input [4:0] a,input [63:0] w);
integer j;
begin
    command(0,a[3:0]);command(1,{3'b0,a[4]});
    for(j=0;j<16;j=j+1)command(2,(w>>(4*j))&15);
    command(3,0);
end
endtask
`include "programs.vh"
task begin_window;
begin
    sroot=root;src=rc;srt=rt;sbc=bc;sbt=bt;sec=ec;setm=et;
end
endtask
task end_window(input [8*32-1:0] label);
begin
    $display("ACTIVITY,%0s,%0d,%0d,%0d,%0d,%0d,%0d,%0d",label,root-sroot,rc-src,rt-srt,bc-sbc,bt-sbt,ec-sec,et-setm);
end
endtask
task finish_transaction;
integer timeout;
begin
    timeout=0;
    while(u_event[5]!==1'b1)begin
        @(negedge clk);timeout=timeout+1;
        if(timeout>1000 || u_event[4])$fatal(1,"Transaction failed");
    end
    repeat(2) @(negedge clk);
end
endtask
task start_byte(input [7:0] payload);
begin
    command(4,payload[3:0]);command(4,payload[7:4]);command(5,0);
end
endtask
integer j;
initial begin
    repeat(6) @(negedge clk);rst_n=1;
    repeat(4) @(negedge clk);
    begin_window;load_uart;end_window("program_uart");
    begin_window;
    for(j=0;j<16;j=j+1)begin start_byte(j*17);finish_transaction;end
    end_window("uart_16_transactions");
    begin_window;repeat(1000) @(negedge clk);end_window("idle_1000");
    begin_window;load_wait;end_window("program_wait");
    uio_in=0;
    start_byte(0);
    repeat(10) @(negedge clk);
    if(!u_event[6] || u_event[5])$fatal(1,"Wait not stalled");
    begin_window;repeat(1000) @(negedge clk);
    if(!u_event[6] || u_event[5])$fatal(1,"Wait ended early");
    end_window("external_wait_1000");
    begin_window;uio_in=8'h08;finish_transaction;end_window("external_wait_resume");
    $display("PASS external cycle comparisons: %0d",checks);
    $finish;
end
initial begin #20000000;$fatal(1,"Watchdog");end
endmodule
