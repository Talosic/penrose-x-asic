# PENROSE-X — Competition Evidence

Author: Pranav Maheshwaran

## Architecture

- 32 programmable 64-bit descriptors
- 12 descriptor operations
- Eight programmable bidirectional GPIO pins
- 16-bit timing counter
- Event-selective controller and timer clock gating
- IHP SG13CMOS5L, 130 nm, 50 MHz target

## Physical verification

- GDS generation: PASS
- Hosted precheck: PASS
- Gate-level simulation: PASS
- Layout viewer: PASS
- Verified hardware revision: d5ceec4
- Passing GitHub Actions run: 53205586887

## Functional verification

- 25 RTL and 25 functional gate-level suite executions passed
- 64 generated firmware programs against a software reference
- 46,732 combined pin-cycle comparisons
- 32 post-freeze synthetic serial configurations
- Compiler workbench with 37 examples
- Timer boundary and malformed-descriptor testing
- Graph optimization: 40 virtual states mapped to 22 descriptors

## Formal verification

- Core bounded safety verification passed
- Core transition-reference induction passed
- Host-wrapper base case and induction passed
- All 10 host-wrapper reachability covers reached

These properties are evaluated under the assumptions of
the documented formal harnesses.

## Matched CMOS5L power comparison

All three variants preserve the same storage capacity,
ISA, wrapper, clock frequency and external stimulus.

5,291 mapped external cycle comparisons passed.
All nine power reports had zero unannotated pins.

| Workload | Conventional | Busy-gated | PENROSE-X |
|---|---:|---:|---:|
| Active UART | 624.16 uW | 574.66 uW | 425.64 uW |
| Standby | 604.92 uW | 340.75 uW | 340.74 uW |
| External wait | 604.40 uW | 604.41 uW | 339.70 uW |

PENROSE-X achieved:

- 31.80% lower UART energy versus conventional clocking
- 25.93% lower UART energy versus busy-dependent gating
- 43.80% lower external-wait power versus busy-dependent gating
- 1.619x integrated energy improvement versus conventional
- 1.369x integrated energy improvement versus busy-gated

Integrated comparisons include the three selected
activity windows.

These are activity-annotated pre-layout estimates,
not measurements from fabricated silicon.

## Reproduce

- [Technical write-up](jane_street_submission.md)
- [Protocol frontier](protocol_frontier.md)
- [Adaptive compiler](adaptive_protocol_compiler.md)
- [Compiler workbench](compiler_workbench.md)
- [Host formal verification](host_proof.md)
- [Clock ablation](clock_ablation.md)
- [Mapped power experiment](mapped_power_ablation.md)
- [Physical verification](physical_verification.md)

No universal electrical protocol compatibility is claimed.
