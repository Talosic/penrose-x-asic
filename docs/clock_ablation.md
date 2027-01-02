# Matched clock-gating ablation experiment

Three copies of the frozen 32x64-bit latch-storage core and identical host wrapper
receive precisely the same transactions, 50 MHz clock, reset and pin inputs.
Only the two controller/timer enables differ:

- Root: both domain clocks run every root cycle.
- Busy-gated: controller and timer run when busy (and during applicable idle
  service/reset/start conditions).
- Event-gated: exact submitted selective clock activation.

The test compares all 24 externally observed digital output/status bits at
each sampled cycle and counts clock edges in the controller and timer separately.
Windows include UART programming, sixteen UART TX transactions, idle, programming
a wait program, a 1000-cycle external-event stall and resume. The UART program
is the existing repository example. The external-wait program is a synthetic
wait/emit/halt sequence. The experiment is a functional matched-ablation and
clock activity comparison, not a measurement of watts or joules; it does not
weight unequal domain capacitances, account for ICG overhead, or include all
clock-tree, synchronizer, latch and wrapper activity. Zero edges in these two
domains does not imply zero total subsystem power. All variants retain the same
capacity/ISA. No production hardware files are changed.

Run: `bash test/run_clock_ablation.sh`. PASS: 5,291 external cycle comparisons. Combined controller and timer clock-edge activity decreased by 85.29% relative to always-clocked operation.
