# Certificate-checked timed protocol graph sharing

A protocol description may contain many states with identical future behavior,
particularly when distinct command paths share a timed transfer. The host tool
merges such states rather than increase physical storage. The ASIC remains
unchanged: 32 physical descriptors, 50 MHz nominal clock and existing pins.

The optimizer partitions named graph states by exact action/timing labels and
refines by ordered successor classes until stable. A branch's true and false
successors are distinguished. The resulting quotient must obey the hardware's
physical false-fallthrough constraint. The tool rejects incompatible layouts,
over-capacity programs, unreachable source states, and phase-continuous mode
(which remains supported by the original compiler).

The relation certificate is independently checked for totality, entry mapping,
identical labels, ordered successors, and reproduction of the compiled image.
The local relation condition implies preservation of abstract graph traces by
induction over transitions, including cycles: corresponding states perform the
same action with the same timing and reach corresponding successor states for
identical input histories. This is a graph-level argument, conditional on the
action/firmware semantics; it is not an unbounded proof of the RTL, electrical
protocol compliance, or arbitrary-program termination.

## Reproduce

Requires the existing adaptive compiler and assembler. In the repository root:

    python3 test/check_graph_optimizer.py
    python3 software/protocol_optimize.py software/protocol_specs/optimizer_two_mode.json --out /tmp/two_mode.json --certificate /tmp/two_mode_certificate.json --reduced /tmp/two_mode_reduced.json
    bash test/run_graph_optimizer.sh

The example contains two externally selected modes sharing an eight-bit serial
transfer. The explicitly duplicated 40-state source graph is rejected by the
original compiler; the optimizer produces 22 physical descriptors (45% fewer
than the virtual state count), with no added execution cycles. This is an
illustrative source graph, not a measured speed or power improvement over an
already hand-factored program. The generated image uses 421 host records
including payload and start, versus 763 hypothetical records for 40 descriptors
(which cannot be loaded in this chip). The optimizer does not increase the
number of uniquely distinguishable physical states.

Offline checks: 256 deterministic timing variants, four corrupt-certificate
rejections, invalid-input/resource rejection, cyclic quotient example and
reproducible example. RTL and functional gate-level test: pending local run,
designed to exhaust both modes across every 8-bit value (512 cases per
implementation), checking observed serial data, mode, 8 clock pulses and
sampled high/low durations. No silicon measurement is claimed.

## Completed simulation results

- RTL: PASS
- Functional gate-level: PASS
- Execution cases: 512 per implementation
- Combined execution cases: 1,024
- Combined clock-edge observations: 16,384
- Hardware modifications: none

Both simulations verified serial data, mode selection,
sampled pulse timing and output release.

All archived evidence checksums passed.
