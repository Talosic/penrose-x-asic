# Firmware-only flexibility campaign

This supplemental campaign targets the unchanged 32-descriptor PENROSE-X core.
It adds programs and tests only, not RTL or physical configuration. The
original successful tapeout verification applies to the earlier tested workload
set; these new workloads require their own execution evidence.

| Example | Descriptors | What the supplemental test checks |
|---|---:|---|
| spi1.json | 18 | SPI CPOL=0, CPHA=1, eight full-duplex bits |
| spi2.json | 26 | SPI CPOL=1, CPHA=0, eight full-duplex bits |
| ps2_rx_byte.json | 32 | External clock-driven LSB-first byte capture with start/parity/stop slots |
| event_branch.json | 6 | Wait on external input, branch on another pin, distinct output |

SPI tests alternate program loads without resetting between modes, with 64
seeded and directed byte exchanges. PS/2-style receive checks 16 supplied frames
with odd parity and a stop bit, but the ASIC program captures only the data
byte; it does **not** validate parity, framing errors or open-drain bus
electrical behavior. PS/2 test clock periods are abbreviated simulation
intervals. The custom event program checks both outcomes and wait intervals
of 10, 100 and 1000 cycles. Reset/fault recovery is checked separately.
These are not full protocol compliance tests or physical peripheral tests.

## Reproduce

From the repository root, with the existing Icarus + cocotb environment:

```sh
python3 test/check_extension_programs.py
(cd test && make COCOTB_TEST_MODULES=test_extension)
```

The first command checks encoding and descriptor structure, not RTL behavior.
The second exercises the exact wrapper in RTL simulation at a 20 ns reference
period. The existing four tests remain available via `cd test && make`.
For the existing gate-level test setup, with the verified netlist and PDK
models available, use `make GATES=yes COCOTB_TEST_MODULES=test_extension`
from test/. Record results separately; no new gate-level pass is implied.

## Pin mapping

SPI: MOSI=0, SCK=1, CS_n=2, MISO=3.
PS/2-style receiver: data=0, clock=1, all GPIO directions inputs.
Event branch: request input=7, choice input=6, outcome outputs=0/1.
After reset/configuration, the same core runs every example.

Example assembler use:
```sh
python3 software/assemble.py software/examples/spi1.json --tx 0xa5
```

Proof of unchanged design:
```sh
git diff --exit-code d5ceec4 -- src info.yaml
```

Do not claim a pass on these new tests until the corresponding simulator
actually reports success.

## Verified results — January 1, 2027

Combined original and extension test suites:

- RTL: 8/8 passed
- Gate-level: 8/8 passed
- Failures: 0
- Reference clock: 50 MHz
- Simulation duration: 1029880.01 ns per run
- Hardware revision: d5ceec4
- Hardware modifications: none

New demonstrations include all four SPI modes,
PS/2-style byte capture, external-event-driven
branching, and reset/fault recovery.

Results demonstrate functional behavior in simulation,
not full protocol compliance or silicon measurements.

Archived XML reports: docs/verification/extension/
