# Host-chained SPI burst

The host compiles CS assertion, byte transfer (25 descriptors), and CS release
programs. The shift program is loaded once for each burst; later byte exchanges
update only the transaction payload. HALT deliberately holds SCK idle and CS
asserted between starts. This achieves selected multi-byte full-duplex framing
with host-driven byte pauses, not an autonomous FIFO or uninterrupted SCK.
The target must accept the inter-byte pauses. This is a modeled digital-peer
test, not physical SPI-device interoperability or electrical compliance.

The external sampled-edge peer drives MISO and checks MOSI against independently
specified bytes in all four modes and both bit orders. It counts every clock
edge and verifies that CS is asserted and deasserted exactly once per frame.
Within a byte, the expected half-period is 8 or 9 reference cycles at 50 MHz.
No production RTL modification.

Generate a host plan:
    python3 software/spi_burst.py --mode 0 0x03 0x12 0x34 0x00
The plan states where the host must wait for completion and read RX; the
existing nibble handshake is required for every command.

Run: bash test/run_chained_spi.sh
RTL and functional gate-level simulation passed. Each implementation verified eight 16-byte frames, 128 full-duplex byte exchanges, and 2,048 clock edges.
