# PENROSE-X

## How it works
A runtime-programmable temporal protocol engine, with 32 independent 64-bit descriptors, 12 operations, masked GPIO/OE updates, timing, conditional waits/branches and byte shifts. Configuration memory is latch-based; clock gates separate instruction-controller and countdown activity. All eight bidirectional pins are protocol GPIO. External pins are sampled via two-flop synchronizers. This is not a collection of fixed protocol peripherals.

## How to test
Use the nibble host interface to load descriptors, load a TX byte and start. Run the cocotb tests (UART TX/RX, SPI 0/3, I2C byte/ACK) from the repository's test directory. See the assembler and example programs under software/. Timing examples use abbreviated simulation bit periods, not standard production baud rates. Program after power-up/selection and reset.

## External hardware
Host capable of driving eight dedicated input pins and reading eight dedicated output pins. GPIO interfaces are on the eight bidirectional pins. I2C requires external pull-ups and suitable board voltage compatibility. No analog pads or physical protocol transceivers inside this design. Nominal 50 MHz clock target, contingent on final sign-off.

## Pinout and host interface
ui[7] request toggle, ui[6:4] command, ui[3:0] nibble; uo[7] acknowledgement toggle, uo[6] busy, uo[5] sticky done, uo[4] fault, uo[3:0] selected RX nibble. Set payload at least two clock cycles before toggling request and hold until ack. Commands: 0 select descriptor address low, 1 address bit 4, 2 data nibble (16 low-first), 3 commit, 4 TX nibble (2 low-first), 5 start, 6 read RX nibble selector, 7 clear host error/abort staged data while idle.
