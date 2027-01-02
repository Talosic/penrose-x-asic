# Curated seeded-fault verification audit

This is a deliberately selected set of 26 semantic RTL perturbations to the
frozen core and host wrapper. Each is applied only to an isolated archive of
the current committed repository, never production src/. The current combined
25-test RTL suite must pass in this clean checkout first. Each mutant runs a
predeclared test module; surviving mutants are rerun against all 25 tests.
Compilation errors, simulator interruption, skipped cases and timeout are
unresolved, not kills. A kill requires test failure and nonzero make exit
with a complete XML result. Report survivors without hiding them. This is not
random/exhaustive fault coverage, formal equivalence, or a count of known
production bugs. It is an original targeted mutation campaign for this design.
The published mutation score is pending execution.

Run from repository root in the existing cocotb environment:
    python3 test/run_mutation_audit.py --dry-run
    python3 test/run_mutation_audit.py

Evidence: docs/verification/mutation_audit/ (manifest, XML, logs, CSV, hashes).
No commit or push is performed.

## Completed results

| Campaign | Detected | Survived | Unresolved |
|---|---:|---:|---:|
| Initial | 25/26 | 1 | 0 |
| Strengthened | 26/26 | 0 | 0 |

The initial campaign identified insufficient test coverage
of asynchronous output isolation. A new directed test
closed this coverage gap without modifying production RTL.

The strengthened clean-checkout baseline passed all
26 RTL tests. Every selected mutant was detected through
an executable test failure.

The 100% score applies to this curated mutation corpus,
not every possible hardware defect.

Both campaigns and their original evidence are retained.
