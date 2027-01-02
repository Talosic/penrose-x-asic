import cocotb
from cocotb.triggers import Timer
from test import Host
from test_final_challenge import load


@cocotb.test()
async def asynchronous_output_isolation(dut):
    h = Host(dut)

    program = [
        dict(op="emit", ticks=100,
             gpio=0xA5, gpio_mask=255,
             oe=255, oe_mask=255, next=1),
        dict(op="halt", ticks=1,
             oe=0, oe_mask=255, next=0),
    ]

    for signal in (dut.ena, dut.rst_n):
        await h.reset()
        await load(h, program)
        await h.start()

        for _ in range(20):
            if h.oe() == 255:
                break
            await h.tick()
        else:
            raise AssertionError("Active output not established")

        assert h.gpio() == 0xA5
        assert h.oe() == 255

        signal.value = 0

        # Do not advance the reference clock.
        await Timer(1, unit="ns")

        assert h.oe() == 0, (
            "Output drivers were not immediately isolated"
        )

        await h.tick(4)

    dut._log.info(
        "PASS: immediate output isolation under disable and reset"
    )
