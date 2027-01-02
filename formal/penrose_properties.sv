// Inserted in a temporary copy of penrose_temporal, never in src/.
reg formal_previous_cycle = 0;
always @(posedge clk) begin
    formal_previous_cycle <= 1;
    if (formal_previous_cycle) begin
        if (!$past(rst_n)) begin
            assert(!busy && !done && !fault && oe==0 && gpio==0 && rx==0);
            assert(timer==0 && loaded==0 && pc==0);
        end
        if ($past(rst_n && busy && timer==0 && !valid_descriptor)) begin
            assert(!busy && fault && oe==0);
        end
        if ($past(rst_n && busy && timer!=0)) begin
            assert(timer==$past(timer)-16'd1);
            assert(busy && pc==$past(pc) && gpio==$past(gpio) && oe==$past(oe) && rx==$past(rx));
        end
        if ($past(rst_n && busy && timer==0 && valid_descriptor && !ready_descriptor)) begin
            assert(busy && timer==0 && pc==$past(pc));
            assert(gpio==$past(gpio) && oe==$past(oe) && rx==$past(rx));
        end
        if ($past(rst_n && commit)) begin
            assert(timer==$past(duration));
            if ($past(op)==OD_MSB) begin
                assert(gpio[$past(pin)]==0 && oe[$past(pin)]==!$past(tx[7]));
            end
            if ($past(op)==OD_LSB) begin
                assert(gpio[$past(pin)]==0 && oe[$past(pin)]==!$past(tx[0]));
            end
            if ($past(op)==HALT) begin
                assert(!busy && done);
            end
        end
    end
    // Check reachability separately; a proof alone can be vacuous.
    cover(rst_n && busy && timer==0 && !valid_descriptor);
    cover(rst_n && busy && timer!=0);
    cover(rst_n && busy && timer==0 && valid_descriptor && !ready_descriptor);
    cover(rst_n && commit && op==OD_MSB);
    cover(rst_n && commit && op==OD_LSB);
    cover(rst_n && commit && op==HALT);
end
