"""Additional firmware-only tests, driven through the unchanged Tiny Tapeout pins."""
import importlib.util
import json
from pathlib import Path
import random

import cocotb
from test import Host

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("penrose_host_assembler", ROOT / "software/assemble.py")
assembler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(assembler)


async def load_program(h, name, tx=0):
    program = json.loads((ROOT / "software/examples" / (name + ".json")).read_text())
    records = assembler.commands(program, tx)
    # All records before the final two TX nibbles and start are configuration.
    assert records[-3:] == [[4, tx & 15], [4, tx >> 4], [5, 0]]
    for cmd, nibble in records[:-3]:
        await h.cmd(cmd, nibble)
    assert not h.status() & 0x10


async def spi_transfer(h, mode, tx, rx):
    idle = (mode >> 1) & 1
    cpha = mode & 1
    h.d.uio_in.value = ((rx >> 7) & 1) << 3
    await h.start(tx)
    # Wait for CS assertion with all three master pins driven.
    for _ in range(20):
        if h.oe() & 7 == 7 and not h.gpio() & 4:
            break
        await h.tick()
    else:
        raise AssertionError("SPI CS not asserted")
    assert (h.gpio() >> 1) & 1 == idle
    previous = idle
    edges = samples = 0
    for _ in range(400):
        await h.tick()
        gpio = h.gpio()
        assert h.oe() & 7 == 7
        sck = (gpio >> 1) & 1
        if gpio & 4:
            assert edges == 16 and samples == 8
            assert sck == idle
            break
        if sck == previous:
            continue
        edges += 1
        leading = sck != idle
        sampling = leading != bool(cpha)
        if sampling:
            assert samples < 8
            assert (gpio & 1) == ((tx >> (7 - samples)) & 1)
            samples += 1
            if not cpha and samples < 8:
                # Update after the sampled edge for the next bit.
                h.d.uio_in.value = ((rx >> (7 - samples)) & 1) << 3
        elif cpha:
            assert samples < 8
            h.d.uio_in.value = ((rx >> (7 - samples)) & 1) << 3
        previous = sck
    else:
        raise AssertionError("SPI transfer timeout")
    await h.done()
    assert await h.rx() == rx


@cocotb.test()
async def additional_spi_modes(dut):
    h = Host(dut)
    await h.reset()
    rng = random.Random(20270101)
    # Alternate firmware without changing RTL or resetting between modes.
    for mode in (1, 2, 1, 2):
        await load_program(h, f"spi{mode}")
        for tx, rx in [(0, 255), (255, 0), (0xa5, 0x69)] + [
            (rng.randrange(256), rng.randrange(256)) for _ in range(13)
        ]:
            await spi_transfer(h, mode, tx, rx)
    dut._log.info("64 SPI mode 1/2 byte exchanges; 4 program loads")


@cocotb.test()
async def ps2_receive_byte(dut):
    h = Host(dut)
    await h.reset(3)
    await load_program(h, "ps2_rx_byte")
    rng = random.Random(20270102)
    for value in (0, 255, 0xa5, 0x69, *[rng.randrange(256) for _ in range(12)]):
        dut.uio_in.value = 3
        await h.start()
        await h.tick(8)
        bits = [0] + [(value >> i) & 1 for i in range(8)]
        bits += [1 ^ (sum(bits[1:]) & 1), 1]  # odd parity and stop from peer
        for bit in bits:
            # Abbreviated test clock: set data during high, then falling edge.
            dut.uio_in.value = 2 | bit
            await h.tick(8)
            dut.uio_in.value = bit
            await h.tick(12)
            dut.uio_in.value = 2 | bit
            await h.tick(12)
            assert h.oe() == 0
        await h.done()
        assert await h.rx() == value
    dut._log.info("16 PS/2-style receive frames; byte capture only, not parity validation")


@cocotb.test()
async def event_selected_control(dut):
    h = Host(dut)
    await h.reset()
    await load_program(h, "event_branch")
    for delay in (10, 100, 1000):
        for choice in (0, 1):
            dut.uio_in.value = choice << 6
            await h.start()
            for _ in range(delay):
                await h.tick()
                assert h.gpio() & 3 == 0
                assert h.status() & 0x40
                assert not h.status() & 0x20
            dut.uio_in.value = (choice << 6) | 128
            await h.done()
            assert h.gpio() & 3 == 1 + choice
    dut._log.info("6 externally selected branch outcomes across three wait intervals")


@cocotb.test()
async def reset_during_wait_and_unloaded_fault(dut):
    h = Host(dut)
    await h.reset()
    await load_program(h, "event_branch")
    await h.start()
    await h.tick(25)
    assert h.status() & 0x40
    # Reset with a waiting controller, then execute without a loaded descriptor.
    await h.reset()
    assert h.oe() == 0
    await h.cmd(5, 0)
    await h.tick(12)
    assert h.status() & 0x10
    assert not h.status() & 0x40
    assert h.oe() == 0
    # Reset, reload, and prove normal operation is restored.
    await h.reset()
    await load_program(h, "event_branch")
    await h.start()
    await h.tick(10)
    dut.uio_in.value = 128
    await h.done()
    assert h.gpio() & 3 == 1
    dut._log.info("Reset during stalled execution, unloaded-descriptor fault, recovery")
