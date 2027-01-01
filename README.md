# PENROSE-X: programmable selective-execution protocol emulator

Research ASIC entry for the Jane Street / Tiny Tapeout competition. The submitted candidate retains full 32-descriptor capacity rather than limiting the supported program to a small dictionary.

- [Design and pinout](docs/info.md)
- [Architecture, verification and research evidence](docs/penrose_research.md)
- [Assembler and examples](software/)
- [Tests](test/)

To exercise the host encoding: `python3 software/assemble.py software/examples/uart_tx.json --tx 0xa5`. Each output pair is a command and nibble; use the request/acknowledgement handshake documented in the design page. To run RTL tests in a configured cocotb environment: `cd test && make`. Use the official Tiny Tapeout GDS, precheck and gate-level test workflows.

Current status: integration candidate, final CMOS5L physical sign-off pending. Research power numbers are pre-layout SG13G2 estimates, not silicon measurements.

## Development and provenance

See [Development and Provenance](docs/provenance.md).
