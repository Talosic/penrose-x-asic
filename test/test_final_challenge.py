"""Deterministic generated firmware and independent, pin-level reference checks.

Run in the Tiny Tapeout cocotb wrapper, not against internal RTL signals.
Standalone mode checks the reference/corpus only, not the hardware.
"""
import random
from collections import Counter

SEED = 20270101
PROGRAMS = 64
RUNS = 4
OPS = ("emit", "tx_lsb", "tx_msb", "rx_lsb", "rx_msb",
       "od_lsb", "od_msb", "branch_high", "branch_rx")

def corpus():
    rng = random.Random(SEED)
    for i in range(PROGRAMS):
        # Full 32-word capacity on every fourth program.
        n = 32 if i % 4 == 0 else rng.randint(10, 24)
        program = [dict(op="emit", ticks=5, gpio=128,
                        gpio_mask=255, oe=128, oe_mask=255, next=1)]
        for pc in range(1, n-1):
            op = OPS[(pc+i) % len(OPS)] if pc < 10 else rng.choice(OPS)
            # Preserve pin 7 as the acquisition marker. Other pins and masks
            # are freely generated. All control-flow targets are forward.
            target = rng.randint(pc+1, n-1) if op.startswith("branch") else pc+1
            program.append(dict(op=op, ticks=rng.randint(1, 12),
                gpio=rng.randrange(128), gpio_mask=rng.randrange(128),
                oe=rng.randrange(128), oe_mask=rng.randrange(128),
                pin=rng.randrange(7), next=target))
        program.append(dict(op="halt", ticks=1, gpio=0, gpio_mask=255,
                            oe=0, oe_mask=255, next=0))
        stimuli = [(0, 0), (255, 255)] + [
            (rng.randrange(256), rng.randrange(256)) for _ in range(RUNS-2)]
        yield program, stimuli

def oracle(program, payload, pins):
    """Interpret descriptors using bit arrays, not Verilog encodings or clocks."""
    g, e, r = [0]*8, [0]*8, [0]*8
    t = [(payload >> k) & 1 for k in range(8)]
    pc = 0
    frames = []
    def number(bits):
        return sum(v * (2**k) for k, v in enumerate(bits))
    for _ in range(len(program)):
        d = program[pc]
        op = d["op"]
        k = d.get("pin", 0)
        p = (pins >> k) & 1
        for bit in range(8):
            if (d.get("gpio_mask", 0) >> bit) & 1:
                g[bit] = (d.get("gpio", 0) >> bit) & 1
            if (d.get("oe_mask", 0) >> bit) & 1:
                e[bit] = (d.get("oe", 0) >> bit) & 1
        target = d["next"]
        if op == "tx_lsb":
            g[k] = t.pop(0)
            t.append(0)
        elif op == "tx_msb":
            g[k] = t.pop()
            t.insert(0, 0)
        elif op == "od_lsb":
            g[k] = 0
            e[k] = 1-t.pop(0)
            t.append(0)
        elif op == "od_msb":
            g[k] = 0
            e[k] = 1-t.pop()
            t.insert(0, 0)
        elif op == "rx_lsb":
            r.pop(0)
            r.append(p)
        elif op == "rx_msb":
            r.pop()
            r.insert(0, p)
        elif op == "branch_high" and not p:
            target = pc+1
        elif op == "branch_rx" and not r[0]:
            target = pc+1
        frames.append((pc, op, d["ticks"], number(g), number(e)))
        if op == "halt":
            return frames, number(r)
        assert target > pc
        pc = target
    raise AssertionError("generated program did not halt")

def offline():
    counts = Counter()
    for program, stimuli in corpus():
        assert 1 <= len(program) <= 32
        for payload, pins in stimuli:
            frames, rx = oracle(program, payload, pins)
            counts.update(f[1] for f in frames)
            assert frames[-1][1] == "halt"
            assert frames[-1][3:] == (0, 0)
            assert 0 <= rx < 256
    assert all(counts[op] > 0 for op in OPS)
    print(f"Corpus/reference only: {PROGRAMS} programs, {PROGRAMS*RUNS} cases")
    print("Expected executed operations:", dict(sorted(counts.items())))
    print("This is NOT an RTL or gate-level result.")

if __name__ == "__main__":
    offline()
else:
    import cocotb
    from test import Host
    from test_extension import assembler

    async def load(h, program):
        for cmd, nib in assembler.commands(program, 0)[:-3]:
            await h.cmd(cmd, nib)
        assert not h.status() & 0x10

    async def marker(h):
        for _ in range(20):
            if h.gpio() & 128 and h.oe() & 128:
                return
            await h.tick()
        raise AssertionError("program did not establish acquisition marker")

    async def run_case(h, program, payload, pins, label):
        frames, expected_rx = oracle(program, payload, pins)
        h.d.uio_in.value = pins
        await h.tick(3)  # settle the two-flop input synchronizer
        await h.start(payload)
        await marker(h)
        cycles = 0
        for pc, op, ticks, gpio, oe in frames:
            if op == "halt":
                assert (h.gpio(), h.oe()) == (gpio, oe), (label, pc, "halt")
                break
            for offset in range(ticks):
                assert h.status() & 0x40, (label, pc, offset, "early stop")
                assert not h.status() & 0x10, (label, pc, offset, "fault")
                assert (h.gpio(), h.oe()) == (gpio, oe), (
                    label, pc, op, offset, (h.gpio(), h.oe()), (gpio, oe))
                await h.tick()
                cycles += 1
        await h.done()
        actual_rx = await h.rx()
        assert actual_rx == expected_rx, (label, actual_rx, expected_rx)
        return cycles, len(frames)

    @cocotb.test()
    async def generated_programs_against_reference(dut):
        h = Host(dut)
        await h.reset()
        cycles = steps = cases = 0
        for i, (program, stimuli) in enumerate(corpus()):
            await load(h, program)  # deliberately no reset between programs
            for j, (payload, pins) in enumerate(stimuli):
                c, s = await run_case(h, program, payload, pins, (i, j))
                cycles += c
                steps += s
                cases += 1
        dut._log.info("Generated corpus seed=%d; %d loads, %d cases, %d executed descriptors, %d pin-cycle comparisons",
                      SEED, PROGRAMS, cases, steps, cycles)

    @cocotb.test()
    async def timer_boundaries(dut):
        h = Host(dut)
        await h.reset()
        for ticks in (1, 2, 255, 256, 65535, 65536):
            # Use a separate acquisition descriptor so a one-cycle tested
            # interval cannot be missed by the host acknowledgement.
            program = [
                dict(op="emit", ticks=5, gpio=128, gpio_mask=255,
                     oe=128, oe_mask=255, next=1),
                dict(op="emit", ticks=ticks, gpio=129, gpio_mask=255,
                     oe=129, oe_mask=255, next=2),
                dict(op="halt", ticks=1, gpio=0, gpio_mask=255,
                     oe=0, oe_mask=255, next=0),
            ]
            await load(h, program)
            await run_case(h, program, 0, 0, ("timer", ticks))
        dut._log.info("Six exact timer durations checked, including 65536 cycles")

    async def raw_word(h, addr, word):
        await h.cmd(0, addr & 15)
        await h.cmd(1, addr >> 4)
        for j in range(16):
            await h.cmd(2, (word >> (4*j)) & 15)
        await h.cmd(3, 0)

    @cocotb.test()
    async def malformed_descriptor_releases_outputs(dut):
        h = Host(dut)
        # Descriptor 0 drives outputs before encountering a malformed word.
        # Configuration is loaded only through the public host interface.
        for bad in (12 << 51, 15 << 51, 1 << 60, 1 << 63):
            await h.reset()
            first = (4 | (255 << 16) | (255 << 24) |
                     (255 << 32) | (255 << 40) | (1 << 55))
            await raw_word(h, 0, first)
            await raw_word(h, 1, bad)
            await h.start()
            for _ in range(12):
                if h.oe() == 255:
                    break
                await h.tick()
            else:
                raise AssertionError("initial output drive not observed")
            await h.tick(20)
            assert h.status() & 0x10
            assert not h.status() & 0x40
            assert h.oe() == 0, "malformed descriptor did not release outputs"
        dut._log.info("Four malformed descriptor encodings rejected; outputs released")
