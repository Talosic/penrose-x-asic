# Architecture and research evidence
The core has 32 independently programmable 64-bit instructions: duration minus one [15:0], GPIO value [23:16], GPIO mask [31:24], OE value [39:32], OE mask [47:40], pin [50:48], op [54:51], next address [59:55], reserved [63:60]. Supported ops 0 emit; 1 wait high; 2 wait low; 3 branch pin high; 4 TX LSB; 5 TX MSB; 6 RX LSB; 7 RX MSB; 8 open-drain TX MSB; 9 halt; 10 branch RX bit0; 11 open-drain TX LSB. Conditional false falls through to PC+1. Valid descriptors commit when timer is zero and wait ready; duration counts until next commit. Fault on invalid or uninitialized descriptor releases OE. GPIO/OE retain state on normal halt. Active-low synchronous reset invalidates all descriptors. 
Selective execution uses separate timer and instruction controller clocks. Latch configuration writes are qualified by low clock phase and explicit idle write permission. Asynchronous inputs have two-flop synchronization enabled in submission wrapper. Generated-clock timing and clock-gate checks must be confirmed in physical flow.

## User-reported SG13G2 research campaigns
| Result | Boundary |
|---|---|
| 15.12 billion architecture-cycles across two storage stress campaigns, no observed mismatch | 4 storage variants; repeated stimulus prefixes |
| 540 workload configurations, 2160 power estimates | storage only, external request generation excluded |
| 4773.24x peak vs always-clocked storage | includes standby, pre-layout |
| 46.76x peak vs optimized storage | includes standby, pre-layout |
| 2106.141x peak integrated v12 vs original conventional v10 | very sparse UART; matched transaction counts; pre-layout; restricted dictionary capacity |
| 3.818x best v10 integrated vs memory-gated comparator | persistent active UART; pre-layout |
| v13 raw vs corresponding optimized comparator: 1.284–1.436x on tested workloads | nine synthetic protocol/persistent workloads, pre-layout |
| v13 raw mapped area 89680.16 um^2 vs raw gated 130597.87 um^2 | SG13G2; cell area excluding routing |
| v13 compact mapped area 42343.33 um^2 | restricted dictionary capacity, not selected as submission core |
| v13 60/60 mapped test suites passed | 2872155 architecture-cycles; SYNC=0 research core |
| Submission wrapper smoke test passed in both SG13G2 and CMOS5L cell models | programming, UART TX, synchronized wait, RX, status and deselect |

Power estimates are not silicon measurements or target-process sign-off. Integrated tests exclude external host energy, supply conversion and board I/O. Workloads are protocol-derived synthetic traces, not captured traffic. Repeated prefixes and duplicate conditions are not independent experiments. Compression improves area/leakage but adds programming costs and limits distinct actions, so the full raw architecture is selected.
## Verification and AI assistance
AI assisted RTL/host interface development, script construction and research documentation. The user ran local toolchain and retained raw results; independent software golden traces, architectural tests, behavioral and zero-delay mapped verification were compared. The official integrated cocotb tests and GDS/precheck must be run and results recorded, including failures. No claim of formal equivalence or physical signoff before verified. Current example protocols are byte-level, not full standards-compliant controllers; UART RX ideal timing without oversampling; SPI modes 0 and 3; I2C byte transfer ACK and data/ACK stretch, no full address/arbitration/repeated-start/final-stop compliance. 

## Final Tiny Tapeout RTL verification

All four integrated cocotb test suites passed through
the 24-pin Tiny Tapeout interface.

- UART transmit: PASS
- UART receive: PASS
- SPI modes 0 and 3: PASS
- I2C byte transfer, ACK and clock stretching: PASS

Total simulation time: 343580 ns.

The initial I2C test observed eight clock pulses
instead of nine. The firmware timing descriptors
were adjusted to accommodate synchronized input
timing during ACK and STOP phases.

The corrected program passed without changes to
the core RTL or the host wrapper. This demonstrates
runtime protocol programmability.

These are RTL verification results, not physical
timing closure, silicon measurements or GDS signoff.
