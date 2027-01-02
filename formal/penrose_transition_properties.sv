
// Reference transition model for the frozen PENROSE-X core.

reg ref_past_valid = 0;

reg [31:0] ref_loaded;
reg [4:0] ref_pc;
reg [15:0] ref_timer;
reg [7:0] ref_tx, ref_rx, ref_gpio, ref_oe;
reg ref_busy, ref_done, ref_fault;

wire [3:0] ref_op = d[54:51];
wire ref_input = sampled[d[50:48]];

wire ref_valid =
    loaded[pc] &&
    d[63:60] == 0 &&
    ref_op <= 11;

wire ref_ready =
    !(ref_op == 1 && !ref_input) &&
    !(ref_op == 2 && ref_input);

wire ref_execute =
    rst_n && busy && timer == 0 &&
    ref_valid && ref_ready;

integer ref_i;

always @* begin

    ref_loaded = loaded;
    ref_pc = pc;
    ref_timer = timer;
    ref_tx = tx;
    ref_rx = rx;
    ref_gpio = gpio;
    ref_oe = oe;
    ref_busy = busy;
    ref_done = 0;
    ref_fault = fault;

    if (!rst_n) begin
        ref_loaded = 0;
        ref_pc = 0;
        ref_timer = 0;
        ref_tx = 0;
        ref_rx = 0;
        ref_gpio = 0;
        ref_oe = 0;
        ref_busy = 0;
        ref_fault = 0;

    end else begin

        if (wr && !busy)
            ref_loaded[addr] = 1;

        if (!busy && start && !wr) begin
            ref_busy = 1;
            ref_fault = 0;
            ref_pc = 0;
            ref_timer = 0;
            ref_tx = tx_data;
            ref_rx = 0;

        end else if (busy) begin

            if (timer != 0)
                ref_timer = timer - 16'd1;

            else if (!ref_valid) begin
                ref_busy = 0;
                ref_fault = 1;
                ref_oe = 0;

            end else if (ref_ready) begin

                ref_pc = d[59:55];
                ref_timer = d[15:0];

                // Independent bitwise mask interpretation.
                for (ref_i = 0; ref_i < 8; ref_i = ref_i + 1) begin
                    if (d[24 + ref_i])
                        ref_gpio[ref_i] = d[16 + ref_i];

                    if (d[40 + ref_i])
                        ref_oe[ref_i] = d[32 + ref_i];
                end

                case (ref_op)

                    3: if (!ref_input)
                           ref_pc = pc + 5'd1;

                    4: begin
                        ref_gpio[d[50:48]] = tx[0];
                        ref_tx = tx >> 1;
                    end

                    5: begin
                        ref_gpio[d[50:48]] = tx[7];
                        ref_tx = tx << 1;
                    end

                    6: ref_rx =
                           (rx >> 1) |
                           (ref_input ? 8'h80 : 8'h00);

                    7: ref_rx =
                           (rx << 1) |
                           (ref_input ? 8'h01 : 8'h00);

                    8: begin
                        ref_gpio[d[50:48]] = 0;
                        ref_oe[d[50:48]] = !tx[7];
                        ref_tx = tx << 1;
                    end

                    9: begin
                        ref_busy = 0;
                        ref_done = 1;
                    end

                    10: if (!rx[0])
                            ref_pc = pc + 5'd1;

                    11: begin
                        ref_gpio[d[50:48]] = 0;
                        ref_oe[d[50:48]] = !tx[0];
                        ref_tx = tx >> 1;
                    end

                    default: begin end

                endcase
            end
        end
    end
end

always @(posedge clk) begin

    ref_past_valid <= 1;

    if (ref_past_valid) begin
        assert(loaded == $past(ref_loaded));
        assert(pc == $past(ref_pc));
        assert(timer == $past(ref_timer));
        assert(tx == $past(ref_tx));
        assert(rx == $past(ref_rx));
        assert(gpio == $past(ref_gpio));
        assert(oe == $past(ref_oe));
        assert(busy == $past(ref_busy));
        assert(done == $past(ref_done));
        assert(fault == $past(ref_fault));
    end

    // Reachability of every supported opcode.
    cover(ref_execute && ref_op == 0);
    cover(ref_execute && ref_op == 1);
    cover(ref_execute && ref_op == 2);
    cover(ref_execute && ref_op == 3);
    cover(ref_execute && ref_op == 4);
    cover(ref_execute && ref_op == 5);
    cover(ref_execute && ref_op == 6);
    cover(ref_execute && ref_op == 7);
    cover(ref_execute && ref_op == 8);
    cover(ref_execute && ref_op == 9);
    cover(ref_execute && ref_op == 10);
    cover(ref_execute && ref_op == 11);

    // Both outcomes of conditional branches.
    cover(ref_execute && ref_op == 3 && ref_input);
    cover(ref_execute && ref_op == 3 && !ref_input);
    cover(ref_execute && ref_op == 10 && rx[0]);
    cover(ref_execute && ref_op == 10 && !rx[0]);

    // Both kinds of external-event stalls.
    cover(rst_n && busy && timer == 0 &&
          ref_valid && ref_op == 1 && !ref_input);

    cover(rst_n && busy && timer == 0 &&
          ref_valid && ref_op == 2 && ref_input);

end

