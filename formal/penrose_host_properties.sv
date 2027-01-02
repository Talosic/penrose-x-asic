// Inserted into a temporary wrapper copy only. Reference uses current wrapper
// state and synchronized command as inputs; storage properties are separate.
reg hp_seen = 0;
reg [6:0] hp_meta,hp_sync;
reg hp_tmeta,hp_tsync,hp_ack;
reg [4:0] hp_addr,hp_count;
reg [63:0] hp_stage;
reg [7:0] hp_tx;
reg hp_selected,hp_half,hp_wr,hp_start,hp_read,hp_done,hp_error;
wire hp_event = toggle_sync != ack;
wire hp_can_addr_high = !busy && selected && count==0 && nib<2;
wire hp_can_nibble = !busy && selected && count<16;
wire hp_can_write = !busy && selected && count==16;
wire hp_can_start = !busy && !selected && !tx_half;

always @* begin
    hp_meta=ui_in[6:0]; hp_sync=data_meta;
    hp_tmeta=ui_in[7]; hp_tsync=toggle_meta;
    hp_ack=toggle_sync;
    hp_addr=addr;hp_count=count;hp_stage=stage;hp_tx=tx;
    hp_selected=selected;hp_half=tx_half;
    hp_wr=0;hp_start=0;hp_read=read_high;
    hp_done=done_sticky|done;hp_error=host_error;
    if (!reset_n) begin
        hp_meta=0;hp_sync=0;hp_tmeta=0;hp_tsync=0;hp_ack=0;
        hp_addr=0;hp_count=0;hp_stage=0;hp_tx=0;
        hp_selected=0;hp_half=0;hp_read=0;hp_done=0;hp_error=0;
    end else if (hp_event) begin
        case (cmd)
            0: if (!busy) begin
                   hp_addr=nib;hp_stage=0;hp_count=0;hp_selected=1;
               end else hp_error=1;
            1: if (hp_can_addr_high) begin
                   hp_addr=(addr & 5'h0f) | (nib[0]?5'h10:5'h00);
               end else hp_error=1;
            2: if (hp_can_nibble) begin
                   hp_stage=(stage>>4) | ({60'b0,nib}<<60);
                   hp_count=count+5'd1;
               end else hp_error=1;
            3: if (hp_can_write) begin
                   hp_wr=1;hp_selected=0;
               end else hp_error=1;
            4: if (!busy) begin
                   hp_tx=(tx>>4) | ({4'b0,nib}<<4);
                   hp_half=~tx_half;
               end else hp_error=1;
            5: if (hp_can_start) begin
                   hp_start=1;hp_done=0;
               end else hp_error=1;
            6: hp_read=nib[0];
            7: begin
                   hp_error=0;
                   if (!busy) begin
                       hp_selected=0;hp_count=0;hp_half=0;hp_tx=0;
                   end
               end
        endcase
    end
end

always @(posedge clk) begin
    hp_seen<=1;
    if (hp_seen) begin
        assert({data_meta,data_sync,toggle_meta,toggle_sync,ack} ==
               $past({hp_meta,hp_sync,hp_tmeta,hp_tsync,hp_ack}));
        assert({addr,count,stage,tx,selected,tx_half} ==
               $past({hp_addr,hp_count,hp_stage,hp_tx,hp_selected,hp_half}));
        assert({wr,start,read_high,done_sticky,host_error} ==
               $past({hp_wr,hp_start,hp_read,hp_done,hp_error}));
        assert(count<=16);
        assert(!(wr && start));
        if (wr) assert($past(reset_n && hp_event && cmd==3 && hp_can_write));
        if (start) assert($past(reset_n && hp_event && cmd==5 && hp_can_start));
        if ($past(reset_n && busy))
            assert(!wr && !start && stage==$past(stage) && addr==$past(addr));
    end
    // Check pin and status multiplexing separately from sequential state.
    assert(uio_oe==(reset_n?oe:8'h00));
    assert(uio_out==(ena?gpio:8'h00));
    assert(uo_out==(ena?{ack,busy,done_sticky,(fault||host_error),
                         read_high?rx[7:4]:rx[3:0]}:8'h00));
    cover(reset_n && hp_event && cmd==0 && !busy);
    cover(reset_n && hp_event && cmd==1 && hp_can_addr_high);
    cover(reset_n && hp_event && cmd==2 && hp_can_nibble);
    cover(reset_n && hp_event && cmd==3 && hp_can_write);
    cover(reset_n && hp_event && cmd==4 && !busy);
    cover(reset_n && hp_event && cmd==5 && hp_can_start);
    cover(reset_n && hp_event && cmd==6);
    cover(reset_n && hp_event && cmd==7);
    cover(reset_n && hp_event && busy && cmd==3);
    cover(reset_n && hp_event && busy && cmd==5);
end
