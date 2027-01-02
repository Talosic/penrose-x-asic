// Actual latch bank, in the full-wrapper proof. An arbitrary constant index
// checks every possible word without replicating 32 wide assertions.
(* anyconst *) reg [4:0] sp_index;
reg sp_seen=0;
always @(posedge clk) begin
    sp_seen<=1;
    // A qualified write has been presented throughout the preceding low phase.
    if (rst_n && wr && !busy && addr==sp_index)
        assert(mem[sp_index]==cfg);
    if (sp_seen) begin
        // No word may change between consecutive busy observations.
        if (busy && $past(busy))
            assert(mem[sp_index]==$past(mem[sp_index]));
        // Marking loaded is checked at the next observable rising edge.
        if ($past(rst_n && wr && !busy && addr==sp_index))
            assert(loaded[sp_index]);
        if ($past(!rst_n))
            assert(!loaded[sp_index]);
    end
end
