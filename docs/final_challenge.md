# PENROSE-X generated-program challenge

This optional campaign tests the frozen design, using only its public Tiny Tapeout
host and GPIO interface. It does not change the RTL, PDK, or physical flow.

## Tests

- Seed 20270101: 64 generated, forward-only terminating firmware programs, with
  four payload/input combinations per program (256 cases). Sixteen programs
  occupy all 32 descriptor slots. The engine is reprogrammed without reset
  between programs. A Python bit-array reference interpreter predicts GPIO,
  output enable, execution duration and final RX; the test checks each
  non-HALT descriptor's pin state every clock cycle.
- Exact timer durations of 1, 2, 255, 256, 65535 and 65536 cycles.
- Four malformed descriptor words (two invalid opcodes, two reserved-bit cases),
  with fault detection and output-enable release checked after initial drive.

The generated corpus covers emit, both TX/RX bit orders, both open-drain shift
orders, pin-selected branches and RX-selected branches. Existing suites cover
wait instructions. Inputs are stable in the generated tests; arbitrary
asynchronous timing, analog I/O, metastability and full protocol compliance are
outside the scope. This is differential simulation, not formal proof.

Run from repository root, with the local Python environment activated and the
previously verified mapped netlist installed in test/gate_level_netlist.v:

    bash test/run_final_challenge.sh

The script checks hardware against d5ceec4 and verifies the local simulation
netlist matches the archived submission netlist, then runs the same challenge
on RTL and mapped gates. PDK_ROOT can be overridden. Results and SHA-256
checksums are written under docs/verification/final_challenge/. No automatic
commit or push.

## Status

The corpus and Python reference were executed offline when preparing this
package. RTL and functional gate-level simulations passed. Report actual
test counts and logs only after both local simulations pass. The gate-level
run is functional, not a timing-annotated or silicon measurement.

## Completed simulation results

- RTL: 3/3 suites passed.
- Gate-level: 3/3 suites passed.
- Generated firmware programs: 64.
- Input cases per implementation: 256.
- Executed descriptors per implementation: 3,938.
- Pin-cycle comparisons per implementation: 23,366.
- Total pin-cycle comparisons: 46,732.
- Timer boundary tests: 6/6 per implementation.
- Malformed descriptor tests: 4/4 per implementation.
- Hardware modifications: none.

These results establish agreement with the software
reference model for the tested cases, rather than
exhaustive formal correctness.
