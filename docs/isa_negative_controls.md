# Formal ISA negative controls

The 26-defect simulation mutation campaign is complemented by a formal negative
control campaign on its existing 20 single-edit **core** mutants (not the six
host-wrapper mutants). The same previously established ISA properties and
direct-core formal harness are used, with a fresh bounded baseline followed by
each mutant. All mutations exist only in disposable temporary directories;
production RTL, layout, and configuration are untouched.

Run from the repository root:

    python3 formal/run_isa_negative_controls.py --dry-run
    python3 formal/run_isa_negative_controls.py

Default: 40 global model steps, approximately 20 root-clock rising edges.
The baseline must pass. Each Yosys synthesis and Z3-backed SMT invocation has a
180-second limit. An actual failed assertion with a nonempty counterexample
VCD is required to count a detection. A clean bounded pass means only "no
counterexample within bound", not equivalence. Timeout, compile error, solver
error, and inconclusive output are unresolved and never count as detections.

Evidence: docs/verification/isa_negative_controls/ contains exact mutant
definitions and source hashes, synthesis logs, solver logs, traces, a CSV
summary, and SHA-256 checksums. A run will not overwrite existing evidence;
use --output with a new directory after reviewing the earlier campaign.

Results must be recorded from a real execution. This assesses the ability of
the selected ISA property suite to expose selected faults, not exhaustive
hardware defect detection or an independently machine-checked proof of every
protocol. Some defects may need greater reachability depth, or a stronger
specification that avoids depending on mutated implementation predicates.
The negative controls complement the existing temporal induction and covers.
