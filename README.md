# PENROSE-X: programmable selective-execution protocol emulator

Research ASIC entry for the Jane Street / Tiny Tapeout competition. The submitted candidate retains full 32-descriptor capacity rather than limiting the supported program to a small dictionary.

- [Competition technical write-up](docs/jane_street_submission.md)
- [Physical verification](docs/physical_verification.md)
- [Design and pinout](docs/info.md)
- [Architecture, verification and research evidence](docs/penrose_research.md)
- [Assembler and examples](software/)
- [Tests](test/)

To exercise the host encoding: `python3 software/assemble.py software/examples/uart_tx.json --tx 0xa5`. Each output pair is a command and nibble; use the request/acknowledgement handshake documented in the design page. To run RTL tests in a configured cocotb environment: `cd test && make`. Use the official Tiny Tapeout GDS, precheck and gate-level test workflows.

Current status: hardware revision `d5ceec4` passed Tiny Tapeout GDS generation, precheck and gate-level simulation in [run 53021489254](https://github.com/Talosic/penrose-x-asic/actions/runs/53021489254). The separate GitHub Pages viewer deployment failed. Historical research power numbers are pre-layout SG13G2 estimates; the final CMOS5L power report is also a tool estimate, not a silicon measurement.

## Development and provenance

See [Development and Provenance](docs/provenance.md).
