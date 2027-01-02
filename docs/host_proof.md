# Full-wrapper formal verification

The harness includes the actual Tiny Tapeout wrapper and frozen core, with the
functional ICG model, a free-running clock, initial reset and inputs stable
around rising edges. It compares wrapper register transitions with a separate
command reference and checks synchronized acknowledgment, nibble staging,
count, write/start eligibility, busy restrictions, sticky completion/error, and
pin/status multiplexing. An arbitrary constant word index checks qualified
writes at the latch-bank interface, loaded-bit updates, reset and consecutive
busy observations. It does not prove arbitrary asynchronous CDC behavior,
analog metastability, full external handshaking liveness, or that every
possible adversarial sequence is an application-level valid command stream.

Run:

    bash formal/run_host_proof.sh

Targets: 32-step base check, induction attempt up to depth 16, 10 reachability
covers through 64 global steps (including complete descriptor loading).
Results: 32-step base case passed, temporal induction passed, and all ten reachability covers were reached. An induction failure is not itself a reachable counterexample.
No production RTL is modified.
