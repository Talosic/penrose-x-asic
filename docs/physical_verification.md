# PENROSE-X Physical Verification

## Implementation

- Technology: IHP SG13CMOS5L, 130 nm
- Target clock: 50 MHz
- Tiny Tapeout allocation: 8x4 tiles
- Verified hardware revision: d5ceec4
- GitHub Actions run: 53021489254

## Physical metrics

| Metric | Result |
|---|---:|
| Die area | 1.22526 mm² |
| Core area | 1.20817 mm² |
| Synthesized cells | 5339 |
| Synthesized cell area | 104979.0672 µm² |
| Post-layout standard cells | 7096 |
| Post-layout standard-cell area | 133812 µm² |
| Utilization | 11.0756% |
| Estimated total power | 1.267952 mW |
| Internal power | 0.995992 mW |
| Switching power | 0.203747 mW |
| Leakage power | 0.068213 mW |

## Verification results

- GDS generation: PASS
- Gate-level simulation: PASS
- Tiny Tapeout precheck: PASS
- Setup and hold timing: PASS at three reported corners
- Routing DRC violations: 0
- Magic DRC errors: 0
- LVS errors: 0
- Power grid violations: 0
- Unmapped cells: 0

The GitHub Pages viewer deployment did not
succeed because of repository Pages configuration.
This was independent of physical implementation,
gate-level simulation and precheck.

## Limitations

Power and timing results are tool-based estimates.
No fabricated silicon measurements are claimed.

Historical PENROSE architecture benchmarks are
distinct from measurements of the final tapeout
implementation.
