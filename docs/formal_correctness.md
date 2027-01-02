# PENROSE-X formal correctness

Verification using Yosys SMTBMC and Z3:

- Bounded model checking: 40 formal steps, PASS.
- Temporal induction: PASS.
- Previously verified reachability covers: 6/6.
- ASIC RTL modifications: none.

The specified core safety properties were established
without a finite execution horizon, under the formal
model's assumptions.

The proof uses a functional clock-gate model and
does not establish analog behavior, universal protocol
compliance, or unrestricted program termination.

Reproduce using:
bash formal/run_induction.sh
