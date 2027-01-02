# Digital performance envelope

Characterize the unchanged production RTL and exact archived mapped netlist at
a nominal 50 MHz simulated root clock. Use the real host wrapper and external
pin observations rather than internal implementation signals.

* Host loading: 1, 2, 8, 16 and 32 descriptors; 19 command records per
  descriptor. Measure actual root-clock cycles for the existing request/ack
  driver, excluding reset and subsequent execution. This is the measured
  driver overhead, not the theoretical fastest possible host.
* Continuous GPIO: two-descriptor cyclic program with half-periods of 1, 2,
  4, 8, 16 and 64 cycles. Check at least 64 edges and every edge interval;
  externally disable to terminate. One-cycle half-period is a 25 MHz nominal
  digital clock, subject to successful test execution.
* UART-style 8N1 transmit: all 256 byte values at bit periods 1, 2, 4, 8 and 16
  cycles. Independently compare every output-enabled root-cycle sample
  against the expected start, payload and stop bits. Measure host payload +
  start latency to first driven sample and to sticky completion, with
  firmware already loaded. Targets range from 3.125 to 50 Mbit/s logical
  serialization. A 50 Mbit/s one-cycle bit period is not a claim of a
  standards-compliant physical UART link or reliable external RX at that rate.

Reproduce:

    bash test/run_performance_envelope.sh

Requires the existing cocotb test environment, IHP PDK, and archived mapped
netlist. Results are written under docs/verification/performance_envelope/.
All numerical claims are conditional on successful execution of the tests.
These are functional digital simulation results, not measurements of silicon,
pad/mux bandwidth, board signal integrity or timing-annotated performance.
The separate physical flow establishes timing at its specified constraints.
