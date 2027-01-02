// Independent reference for digital state transitions.
// Included only in a temporary formal copy of the core.

reg ip_seen = 0;

wire [63:0] ip_word = mem[pc];
wire [3:0] ip_opcode = ip_word[54:51];
wire [2:0] ip_pin = ip_word[50:48];

wire ip_valid =
    loaded[pc] &&
    ip_word[63:60] == 0 &&
    ip_opcode < 12;

wire ip_ready =
    (ip_opcode != 1 || sampled[ip_pin]) &&
    (ip_opcode != 2 || !sampled[ip_pin]);

reg [7:0] ip_gpio, ip_oe, ip_rx, ip_tx;
reg [4:0] ip_pc;
reg [15:0] ip_timer;
reg [31:0] ip_loaded;
reg ip_busy, ip_done, ip_fault;

always @* begin

    ip_gpio = gpio;
    ip_oe = oe;
    ip_rx = rx;
    ip_tx = tx;
    ip_pc = pc;
    ip_timer = timer;
    ip_loaded = loaded;
    ip_busy = busy;
    ip_done = 0;
    ip_fault = fault;

    if (!rst_n) begin

        ip_gpio = 0;
        ip_oe = 0;
        ip_rx = 0;
        ip_tx = 0;
        ip_pc = 0;
        ip_timer = 0;
        ip_loaded = 0;
        ip_busy = 0;
        ip_done = 0;
        ip_fault = 0;

    end else begin

        if (wr && !busy)
            ip_loaded[addr] = 1;

        if (start && !busy && !wr) begin

            ip_busy = 1;
            ip_fault = 0;
            ip_pc = 0;
            ip_rx = 0;
            ip_tx = tx_data;
            ip_timer = 0;

        end else if (busy) begin

            if (timer != 0) begin

                ip_timer = timer - 16'd1;

            end else if (!ip_valid) begin

                ip_busy = 0;
                ip_fault = 1;
                ip_oe = 0;

            end else if (ip_ready) begin

                ip_timer = ip_word[15:0];
                ip_pc = ip_word[59:55];

                ip_gpio =
                    (gpio & ~ip_word[31:24]) |
                    (ip_word[23:16] & ip_word[31:24]);

                ip_oe =
                    (oe & ~ip_word[47:40]) |
                    (ip_word[39:32] & ip_word[47:40]);

                case (ip_opcode)

                    3: if (!sampled[ip_pin])
                        ip_pc = pc + 5'd1;

                    4: begin
                        ip_gpio[ip_pin] = tx[0];
                        ip_tx = tx >> 1;
                    end

                    5: begin
                        ip_gpio[ip_pin] = tx[7];
                        ip_tx = tx << 1;
                    end

                    6: ip_rx =
                        (rx >> 1) |
                        (sampled[ip_pin] ? 8'h80 : 0);

                    7: ip_rx =
                        (rx << 1) |
                        (sampled[ip_pin] ? 8'h01 : 0);

                    8: begin
                        ip_gpio[ip_pin] = 0;
                        ip_oe[ip_pin] = !tx[7];
                        ip_tx = tx << 1;
                    end

                    9: begin
                        ip_busy = 0;
                        ip_done = 1;
                    end

                    10: if (!rx[0])
                        ip_pc = pc + 5'd1;

                    11: begin
                        ip_gpio[ip_pin] = 0;
                        ip_oe[ip_pin] = !tx[0];
                        ip_tx = tx >> 1;
                    end

                    default: begin end

                endcase
            end
        end
    end
end

always @(posedge clk) begin
    ip_seen <= 1;

    if (ip_seen) begin

        assert(gpio == $past(ip_gpio));
        assert(oe == $past(ip_oe));
        assert(rx == $past(ip_rx));
        assert(tx == $past(ip_tx));
        assert(pc == $past(ip_pc));
        assert(timer == $past(ip_timer));
        assert(loaded == $past(ip_loaded));
        assert(busy == $past(ip_busy));
        assert(done == $past(ip_done));
        assert(fault == $past(ip_fault));

    end

    cover(rst_n && busy && timer != 0);
    cover(rst_n && busy && timer == 0 && !ip_valid);
    cover(rst_n && busy && timer == 0 &&
          ip_valid && !ip_ready);
end

genvar ip_i;

generate
    for (ip_i = 0; ip_i < 12; ip_i = ip_i + 1) begin: isa_cover
        always @(posedge clk)
            cover(rst_n && busy && timer == 0 &&
                  ip_valid && ip_ready &&
                  ip_opcode == ip_i);
    end
endgenerate
