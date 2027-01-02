# Matched CMOS5L mapped power ablation

Uses the exact same three functional variants from the clock-edge ablation.
All variants are separately mapped with the same nominal CMOS5L 1.20 V, 25 C
Liberty file and a common latch mapping; no placement or route is performed.
The mapped netlists execute an identical host transaction trace and must agree at
every sampled external cycle. VCD slices separate active UART transactions,
standby, and an externally stalled wait. OpenROAD/OpenSTA reports power from
the annotated activity, Liberty and clock constraints, without extracted
interconnect parasitics. Check annotation completeness and clock propagation
before interpreting the numbers; a report with missing activity is not a
validated result. Report joules per completed UART transaction as average
window power times window duration divided by 16; standby and stall are power
windows, not transaction-energy windows. These are pre-layout estimates of
the mapped core plus wrapper, not silicon measurements, nor power from the
routed ASIC. No original hardware file is modified.

Run from repository root after the clock-ablation package:
`bash test/run_mapped_power_ablation.sh`.

The script validates externally sampled mapped traces before generating power
reports. PASS: All three variants mapped successfully, 5,291 external cycle comparisons passed, and all nine power reports had zero unannotated pins. See competition_evidence.md for the measured simulation activity and estimated energy results.
