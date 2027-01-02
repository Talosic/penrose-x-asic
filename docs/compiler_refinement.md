# Source-to-host-image refinement

The original graph certificate checker validates equality of abstract action
labels and ordered successors and calls the production compiler to reproduce
the image. The new checker independently validates the **serialized host image**
against the source protocol and certificate, without importing the optimizer,
compiler or assembler. It decodes the same 64-bit fields and nibble order used
by the frozen core and host wrapper.

## Correctness argument

Map every source state to its physical descriptor address using the certificate.
For a long drive state, expand the duration into the same timer-limited
segments, with output updates only on the first segment. Check that the raw
image has the source-derived action, update masks, pin, opcode and quantized
timing at each corresponding address. Check all explicit targets and the
implicit physical false-successor address for branches. Check that the entry
maps to PC zero, every source state is reachable, all physical descriptors are
accounted for, and no continuation overlaps a state entry.

Under the digital descriptor semantics, equal operation fields and duration
produce equal GPIO, output-enable, TX/RX updates and time evolution for the same
starting data state and synchronized input history. When a wait predicate is
false both sides remain blocked; when it becomes true both execute the same
action. Equal register states select corresponding branch outcomes. Each
segment then moves to a related successor, and HALT produces corresponding
completion. Induction over execution steps establishes trace preservation of
the accepted image relative to the quantized source graph, including cyclic
graphs. The physical PC need not have the same numeric value as the virtual
state. No unbounded termination or eventual external-event guarantee follows.

The checker also reconstructs loaded words from canonical address, data,
commit, payload and start records. It assumes a reset, idle initialized chip,
correct request/acknowledgement servicing, no concurrent host writes or resets
during execution, and the frozen descriptor transition semantics. This is an
executable finite certificate validation with an inductive mathematical
argument, **not** a standalone theorem-prover certification of the Python
checker, asynchronous hardware, host timing, analog signals, or complete
protocol compliance. The separate ISA/host formal proofs provide complementary
RTL evidence; their assumptions and scope remain separate. Continuous-phase
schedules are outside this check. Exact source-derived encodings are required,
so some semantically equivalent noncanonical encodings may be rejected.

## Reproduce

From the repository root:

    bash test/run_compiler_refinement.sh

This runs the production optimizer and assembler as untrusted producers,
then the independent checker. It saves logs and SHA-256 source/evidence
manifests under docs/verification/compiler_refinement/.

To validate the archived 40-state example directly:

    python3 software/assemble.py software/examples/optimizer_two_mode.json --tx 0xa5 > /tmp/penrose-host.json
    python3 software/verify_firmware_image.py software/protocol_specs/optimizer_two_mode.json software/protocol_specs/optimizer_two_mode_certificate.json /tmp/penrose-host.json --tx 0xa5

## Coverage

The regression attempts 256 generated timing variants of the 40-state
two-mode graph (22 descriptors each), an all-12-opcode fixture containing a
65,537-cycle hold and a rounding tie, and an opt-in cyclic graph. It checks
each source segment and both successors of each branch structurally.

For the archived 22-descriptor graph and its 421 canonical host records, it
flips every raw descriptor bit individually (22 x 64) and every host record
bit individually (421 x 7), and tests two mapping corruptions. Some host
record changes are rejected solely because the canonical loader format is
violated; some raw bit changes alter unused fields. The two bit-flip
campaigns overlap in effect and are not independent RTL defects or protocol
test cases. Report their counts separately. These are compiler/image-level
negative controls, not mutation testing of the RTL or a proof of all defects.

No production RTL changes are needed.
