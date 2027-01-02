# PENROSE-X capability-aware protocol compiler

## Purpose

The chip is not a fixed list of peripherals. A named finite-state machine with
timed digital actions is compiled into the submitted 12-operation descriptor
ISA. The target is the frozen, physically verified nominal 50 MHz core,
with eight programmable bidirectional GPIO pins, 32 64-bit descriptor words,
an 8-bit shift register in each direction, and one 16-bit duration counter.
No RTL or physical configuration has been modified.

## Compile a protocol

Edit a JSON specification in software/protocol_specs/. The state names and
pin names are logical; the compiler resolves them into hardware locations.

    python3 software/protocol_compile.py software/protocol_specs/compiler_dmx_prefix.json --out /tmp/dmx.json --report /tmp/dmx_report.json --host /tmp/dmx_records.json --tx 0xa5

The generated descriptor program and host request records are directly
compatible with the existing assembler and host handshake.
A report enumerates per-state quantization error, address allocation, reachable
states, whether cycles exist, and whether termination follows if external
waits eventually resolve.

The input has a clock_hz field (50,000,000), pin name -> GPIO index mapping,
and states. Each state has a unique name and action. Use ticks or duration_ns,
and max_error_ns to explicitly permit nonzero quantization. For straight-line
schedules, phase_continuous=true rounds cumulative boundaries with exact
rational arithmetic instead of independently rounding every interval.

| Action | Semantics |
|---|---|
| drive | Set named outputs high/low or release (z), or hold state |
| shift_out | MSB- or LSB-first TX shift to named driven GPIO |
| shift_in | MSB- or LSB-first RX sample, pin released |
| open_drain_shift | Shift TX bit into pull-low/release operation |
| wait | Wait for a sampled input level before applying the descriptor |
| branch | Select next named state using sampled GPIO |
| branch_rx | Select next state using RX bit zero |
| halt | Release all GPIO and terminate |

Branch false destinations must be immediately next in the state list:
the compiler deliberately does not insert a hidden additional clock.
A long pure drive/hold can be split at the timer limit. Non-drive actions may
not be split because they can have side effects. Cycles must be explicitly
enabled and are not reported as provably terminating. Wait duration depends
on the environment. All reachable targets must point into uploaded memory.

## New examples

- I2S-style one 8-bit left-channel word: WS transition, one clock delay,
  serial MSB-first data. Not continuous stereo streaming.
- DMX-style packet prefix: 100 us break, 12 us mark-after-break,
  zero start code, one 250 kbaud 8N2 slot, final mark. No complete network,
  receiver, RS-485 PHY or compliance claim.
- Manchester-encoded octet: nominal 10 Mb/s (5 reference cycles per bit),
  3/2-cycle half-bit intervals (60/40 ns). Not an Ethernet frame or
  compliant 10BASE-T physical interface; the edge quantization is explicit.
- Custom event graph: waiting for an external ready signal, choosing
  one output based on a second input, and releasing all outputs at HALT.

References for framing:
- NXP UM11732 I2S specification:
  https://www.nxp.com.cn/docs/en/user-manual/UM11732.pdf
- ANSI E1.11-2024 DMX512:
  https://tsp.esta.org/tsp/documents/docs/ANSI%20E1.11%20-%202024.pdf

## Evidence

Offline compiler regression passed all four known examples, nine rejected
invalid or unrepresentable requests, and two additional cases (exact long
hold splitting and explicit cyclic-control-flow classification). This is
a static compiler/CFG check, not hardware formal equivalence or standards
certification. Pin timing checks are in test/test_adaptive_compiler.py.

    bash test/run_adaptive_compiler.sh

Run in the original local simulation environment. It verifies unchanged
hardware and compares the installed gate netlist to the archived original
submission netlist, then runs four tests in RTL and mapped functional
gate-level simulation, archiving logs/XML/checksums. No auto push.

## Next-generation architecture candidate (not implemented)

Do not claim that the compiler makes a finite chip universally compatible.
The compiler intentionally rejects unsupported resource requirements.
A research hardware revision could add:
- Wider or banked program memory, explicit counted loops and RX/TX FIFOs;
  measure the RAM/cell area, clock activity and host bandwidth tradeoffs.
- Wider data registers plus generic boolean and arithmetic operations
  (e.g. CRC via parameterized recurrence rather than a fixed protocol block).
- Independent timing/edge engines and fractional phase accumulation;
  fractional timing controls cumulative error but does not beat clock resolution.
- A versioned host/PHY interface for external digital transceivers. Electrical
  signaling and pin count remain hard physical limits.

Keep the original chip as fallback. Require a separately synthesized, routed,
verified candidate and matched-workload energy measurements before selecting a
new hardware revision. The new compiler is an incremental step toward
adaptability; neither the hardware upgrade nor full Ethernet/USB/DMX/I2S
conformance is demonstrated by this package.
