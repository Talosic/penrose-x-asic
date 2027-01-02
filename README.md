# PENROSE-X

## Final competition validation

- 50 successful combined RTL and functional gate-level suite executions.
- 46,732 pin-cycle comparisons against a software reference.
- 32 post-freeze synthetic serial configurations.
- 37 examples in the local compiler workbench.
- Core and host-wrapper formal induction checks passed.
- Graph optimization reduced a 40-state example to 22 descriptors.
- 31.80% lower estimated UART energy versus conventional clocking.
- 25.93% lower estimated UART energy versus busy-dependent clock gating.
- 43.80% lower estimated external-wait power versus busy-dependent gating.

All power comparisons are matched, activity-annotated CMOS5L pre-layout
estimates, not fabricated-silicon measurements.

The verified hardware revision remains unchanged.

[Complete competition evidence](docs/competition_evidence.md)

### A programmable, event-selective protocol emulator ASIC

**One execution engine. Six protocol families demonstrated. No hardware changes between programs.**

PENROSE-X executes firmware-defined sequences of timed GPIO actions, serial shifts, conditional branches and input-dependent waits. Rather than dedicating a separate circuit to every protocol, the same 32-word descriptor engine runs them all. Latch-based program storage and individually gated controller and countdown clocks reduce unnecessary switching.

![Physical layout of the PENROSE-X ASIC, generated for the verified hardware revision](docs/verification/physical/gds_render.png)

*Actual Tiny Tapeout layout render for hardware revision `d5ceec4` (IHP SG13CMOS5L); not a photograph of fabricated silicon.*

| Programmability | Verification | Implementation |
|---|---|---|
| 32 × 64-bit descriptors, 12 operations | 11/11 RTL and 11/11 gate-level suites passed locally | 130 nm CMOS5L, 50 MHz target |
| Six protocol families, plus externally selected logic | All new programs on unchanged RTL and mapped netlist | 8 × 4 tiles, positive reported setup and hold margins |

## Try it in under a minute

With Python, Icarus Verilog and the repository dependencies installed:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r test/requirements.txt
bash test/run_all_protocols.sh
```

The launcher checks descriptor encoding, then runs the full RTL regression through the actual Tiny Tapeout host interface. The regression took approximately 10 seconds of simulator wall time on the development machine; installation and other machines may take longer. The existing gate-level setup can run the same tests using the official netlist and PDK functional models.

To assemble an example independently:

```sh
python3 software/assemble.py software/examples/uart_tx_115200.json --tx 0xa5
```

The output is a sequence of host commands and nibbles, not a new netlist. Program the device via the [request/acknowledgement interface](docs/info.md). The host loads descriptors, starts execution and reads data/status; it does not produce each protocol transition.

## Architecture

```mermaid
flowchart LR
    H["Host / assembler"] --> W["Command staging & handshake"]
    W --> M["32 x 64-bit descriptor memory"]
    W --> C["Event-selective controller"]
    M --> C
    C --> T["16-bit countdown timer"]
    T -->|"expiry"| C
    C --> R["GPIO / OE registers and TX / RX shifts"]
    R --> P["8 protocol GPIO"]
    P --> S["Two-flop input synchronizers"]
    S --> C
    C -->|"busy, done, fault"| W
    R -->|"RX"| W
    K["Reference clock"] --> GC["Controller clock gate"]
    K --> GT["Timer clock gate"]
    GC --> C
    GT --> T
    C -.->|"enable"| GC
    C -.->|"enable"| GT
```

The host wrapper and input synchronizers remain clocked. Gating selectively suppresses controller and timer updates; this is not a clockless circuit. See the [descriptor ISA and execution semantics](docs/jane_street_submission.md#descriptor-instruction-set).

## Demonstrated behavior

| Protocol / capability | Example firmware | Verified scope |
|---|---|---|
| UART | [TX](software/examples/uart_tx.json), [RX](software/examples/uart_rx.json), [115200 TX](software/examples/uart_tx_115200.json) | Byte transmission/reception; full bit-period checks at nominal 115200 baud |
| SPI | [Mode 0](software/examples/spi0.json), [Mode 1](software/examples/spi1.json), [Mode 2](software/examples/spi2.json), [Mode 3](software/examples/spi3.json) | All four modes; full-duplex byte exchanges |
| I²C | [Byte transfer](software/examples/i2c_byte.json) | Open-drain data, ACK, clock stretching |
| PS/2 | [Receive byte](software/examples/ps2_rx_byte.json) | External clock-driven data capture; no parity/error validation |
| JTAG | [TAP reset](software/examples/jtag_reset.json), [DR scan](software/examples/jtag_dr8.json) | Reset from all 16 modeled TAP states; eight-bit selected data-register scans |
| 1-Wire | [Presence detection](software/examples/onewire_presence.json) | 500 µs reset, ideal open-drain response, present/absent peer |
| Custom logic | [Event-selected branch](software/examples/event_branch.json) | Externally controlled conditional outputs and varied waiting periods |

New programs were loaded after the hardware was finalized. SPI modes 1 and 2 were alternated without resetting between modes. The three later protocol demonstrations are deliberately scoped operations, not claims of complete JTAG, PS/2 or 1-Wire compliance. Real electrical interoperability and fabricated-silicon power are not yet measured.

## Verification and physical evidence

The combined final local regression passed all 11 test suites at both RTL and functional gate level using Icarus Verilog 13.0 and cocotb 2.1.0. Each regression simulated approximately 6.485 ms at the 50 MHz reference clock.

- [Final RTL results](docs/verification/stretch/rtl_results.xml) and [final gate-level results](docs/verification/stretch/gatelevel_results.xml)
- [Firmware flexibility campaign](docs/firmware_extension.md) and [stretch protocol campaign](docs/stretch_protocols.md)
- [Physical verification metrics](docs/physical_verification.md), [precheck report](docs/verification/physical/precheck_results.md) and [physical build identity](docs/verification/physical/commit_id.json)
- [Technical write-up and instruction set](docs/jane_street_submission.md)
- [Original physically successful GDS, precheck and gate-level jobs](https://github.com/Talosic/penrose-x-asic/actions/runs/53021489254). That run had an unrelated Pages deployment failure. Later workflows are tracked in [GitHub Actions](https://github.com/Talosic/penrose-x-asic/actions/workflows/gds.yaml).

## Energy-conscious design

Earlier SG13G2 research campaigns covered 15.12 billion aggregate architecture-cycles (including repeated stimulus prefixes) and 2,160 storage power analyses. The highest historical storage power ratios were 4,773.24× versus a conventional always-clocked comparator and 46.76× versus an optimized clocked comparator, including sparse and standby workloads. A more direct integrated raw-latch versus matched gated research comparison reported 1.284–1.436× energy gains. These are pre-layout tool estimates for prior architectures, not measured energy gains of the submitted CMOS5L chip.

The final implementation has a reported standard-cell area of 0.133812 mm² within its allocated 1.22526 mm² die and a tool-estimated total power of 1.267952 mW at the physical-flow assumptions. See [research evidence and limitations](docs/penrose_research.md) and the [technical write-up](docs/jane_street_submission.md).

## Development and license

Created and led by Pranav Maheshwaran. Intermediate experiments, scripts, logs and data were retained locally. See [provenance](docs/provenance.md) for development history and AI-assisted work, and [LICENSE](LICENSE) for licensing.

## Generated-program verification

PENROSE-X was additionally validated against a software
reference model using 64 generated firmware programs,
256 execution cases per implementation, and 46,732
combined pin-cycle comparisons across RTL and mapped
gate-level simulation.

All 28 cumulative test-suite executions passed.

- [Verification methodology and results](docs/final_challenge.md)
- [Archived evidence](docs/verification/final_challenge/)

No hardware RTL changes were required.
