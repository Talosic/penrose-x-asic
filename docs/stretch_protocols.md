# Additional firmware: JTAG, 1-Wire and realistic UART timing

These programs target the existing PENROSE-X 32-entry raw descriptor ISA.
They are independent of the original hardware and do not change RTL,
the port interface, synthesis or physical constraints.

| Program | Descriptors | Scope |
|---|---:|---|
| jtag_reset.json | 14 | Five TMS-high cycles and transition to idle |
| jtag_dr8.json | 28 | Capture, shift and update an eight-bit modeled data register |
| onewire_presence.json | 4 | Reset and presence detect on an ideal open-drain bus |
| uart_tx_115200.json | 12 | Nominal 115200-baud 8N1 TX at 50 MHz |

The JTAG test uses an independent sixteen-state TAP transition table and
checks reset from every state, then four eight-bit data-register scans.
The peer models an eight-bit register already selected by a target
instruction. No instruction-register selection or physical JTAG target
is claimed.

The 1-Wire initialization and presence-detect example uses 500 us reset,
70 us sampling offset after release, and a 480 us total master receive
window, based on the DS18B20 initialization timing envelope.
Five cases exercise early and late responder timing, short and long
presence pulses and absence of a peer. This is not a complete 1-Wire
transaction stack; there is no ROM command, CRC, or analog bus model.
Sampled high is reported as RX=0x80; sampled low as RX=0.

UART uses 434 reference cycles per bit, or about 115207.37 baud at 50 MHz.
Four frames exercise full bit periods and start/stop levels.
It is a nominal-rate simulation, not a real electrical interoperability test.

## Verify

With the earlier firmware extension installed and the existing simulator
environment active, from the repository root:

```sh
python3 test/check_stretch_programs.py
(cd test && make COCOTB_TEST_MODULES=test_protocol_stretch)
bash test/run_all_protocols.sh
```

Use `bash test/run_all_protocols.sh GATES=yes PDK=ihp-sg13cmos5l PDK_ROOT=/path/to/PDK`
only with the official netlist and suitable PDK functional models already
available in the existing gate test setup.

The structural checker only checks configuration encoding. Report runtime
results only after the simulator completes and archives its XML.
This extension includes test code; it does not establish a new passing
physical implementation.

## External pins

JTAG: TDI=0, TCK=1, TMS=2, TDO=3.
1-Wire: bus=0; requires a board-appropriate external pull-up.
UART: TX=0.

## Timing references

- DS18B20 datasheet, initialization timing: https://www.analog.com/media/en/technical-documentation/data-sheets/ds18b20.pdf
- TI JTAG TAP overview, TMS and TDI sampling: https://www.ti.com/lit/ds/spms084h/spms084h.pdf

## Architecture at a glance

```mermaid
flowchart LR
    H["Host / assembler"] -->|"request + command nibble"| W["Tiny Tapeout host wrapper"]
    W -->|"load descriptors"| M["32 x 64-bit latch memory"]
    W -->|"start + TX byte"| C["Instruction controller"]
    M -->|"current descriptor"| C
    P["8 bidirectional GPIO"] --> S["Two-flop input synchronization"]
    S -->|"input events"| C
    C -->|"masked output + direction"| P
    C -->|"duration"| T["16-bit countdown timer"]
    T -->|"timer expires"| C
    C -->|"busy, done, fault, RX"| W
    W -->|"ack + status"| H
    K["Reference clock"] --> G1["Controller integrated clock gate"]
    K --> G2["Timer integrated clock gate"]
    G1 --> C
    G2 --> T
    C -.->|"controller enable"| G1
    C -.->|"timer enable"| G2
```

The synchronizers and host wrapper retain their reference clock; this is
not a fully clockless architecture. The diagram depicts logical functions,
not exact physical net connectivity.

## Verified combined results — January 1, 2027

Both local combined suites passed: 11/11 RTL and 11/11 functional gate-level tests, with zero failures or skipped cases. Each simulated 6,485,160.01 ns at 50 MHz. The hardware revision remains d5ceec4. See [RTL results](verification/stretch/rtl_results.xml), [gate-level results](verification/stretch/gatelevel_results.xml), and [SHA-256 manifest](verification/stretch/SHA256SUMS.txt).
