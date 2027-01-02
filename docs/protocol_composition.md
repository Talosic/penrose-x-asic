# Scheduled concurrent protocol transmission

A single PENROSE-X descriptor engine schedules a UART-style 8N1 transmission
and an SPI mode-0 transmit waveform on different GPIO pins at the same time.
The UART byte is runtime host payload; the SPI byte is a value encoded during
firmware compilation. The merged schedule takes the union of distinct edge
times; a UART shift descriptor can simultaneously update GPIO fields for the
SPI waveform. The 80-cycle data windows overlap at 50 MHz nominal:
UART 8 cycles/bit (6.25 Mbit/s), SPI 10 cycles/bit (5 MHz clock).
An idle preamble and final edge/CS release precede HALT.

This demonstrates scheduled concurrency of two heterogeneous transmit
waveforms, not two independent instruction engines, full-duplex SPI, independent
runtime SPI data, arbitrary asynchronous concurrency, or physical I/O timing.
The hardware is unchanged. The experiment exercises 8 compiled SPI values
and every possible runtime UART value; the independent reference compares
each enabled root-cycle sample and all SPI sampling edges. The existing
independent image checker also verifies each compiled schedule's serialization.

Run:
    bash test/run_composite_tx.sh

The runner verifies the archived netlist and unchanged source revision,
performs RTL and functional gate-level tests, checks result equality, and
records logs, XML, summary CSV and checksums. Numerical outcome claims are
conditional on successful execution. The frequencies are logical simulation
rates at nominal clock, not silicon measurements.
