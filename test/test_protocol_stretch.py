"""New protocols on unchanged hardware; independent external-peer assertions."""
import json
from pathlib import Path

import cocotb
from test import Host
from test_extension import load_program

# IEEE 1149.1 TAP transition graph, indexed by TMS=0/1.
TAP = {
    "reset": ("idle", "reset"),
    "idle": ("idle", "select_dr"),
    "select_dr": ("capture_dr", "select_ir"),
    "capture_dr": ("shift_dr", "exit1_dr"),
    "shift_dr": ("shift_dr", "exit1_dr"),
    "exit1_dr": ("pause_dr", "update_dr"),
    "pause_dr": ("pause_dr", "exit2_dr"),
    "exit2_dr": ("shift_dr", "update_dr"),
    "update_dr": ("idle", "select_dr"),
    "select_ir": ("capture_ir", "reset"),
    "capture_ir": ("shift_ir", "exit1_ir"),
    "shift_ir": ("shift_ir", "exit1_ir"),
    "exit1_ir": ("pause_ir", "update_ir"),
    "pause_ir": ("pause_ir", "exit2_ir"),
    "exit2_ir": ("shift_ir", "update_ir"),
    "update_ir": ("idle", "select_dr"),
}


async def tap_transaction(h, state, tx=0, reply=None):
    # Prior completed program leaves TCK low. Skip only while outputs initialize.
    await h.start(tx)
    for _ in range(20):
        if h.oe() == 7:
            break
        await h.tick()
    else:
        raise AssertionError("JTAG output enables not set")
    assert (h.gpio() & 2) == 0
    previous = 0
    captured = []
    rises = []
    seen = []
    for _ in range(1000):
        await h.tick()
        g = h.gpio()
        clk = (g >> 1) & 1
        if clk and not previous:
            tms = (g >> 2) & 1
            old = state
            state = TAP[state][tms]
            rises.append(tms)
            seen.append(state)
            if old == "shift_dr" and reply is not None:
                captured.append(g & 1)
        elif previous and not clk:
            # External peer drives TDO on falling edges, before next rising edge.
            if state == "shift_dr" and reply is not None:
                h.d.uio_in.value = ((reply >> len(captured)) & 1) << 3
            else:
                h.d.uio_in.value = 0
        previous = clk
        if h.status() & 0x20:
            break
    else:
        raise AssertionError("JTAG transaction timeout")
    await h.done()
    assert state == "idle" and not h.gpio() & 2
    if reply is None:
        assert rises == [1]*5 + [0], rises
    else:
        assert rises == [1,0,0]+[0]*7+[1,1,0], rises
        assert "capture_dr" in seen and "update_dr" in seen
        assert captured == [(tx>>i)&1 for i in range(8)], captured
        assert await h.rx() == reply
    return state


@cocotb.test()
async def jtag_tap_reset_and_scan(dut):
    h = Host(dut)
    await h.reset()
    await load_program(h, "jtag_reset")
    for state in TAP:  # independent peer starts in every possible state
        await tap_transaction(h,state)
    await load_program(h, "jtag_dr8")
    for tx, reply in [(0,255),(255,0),(0xa5,0x69),(0x39,0xc1)]:
        await tap_transaction(h,"idle",tx,reply)
    dut._log.info("16 TAP starting-state reset checks; 4 eight-bit DR scans")


@cocotb.test()
async def onewire_reset_presence(dut):
    h=Host(dut)
    await h.reset(1)
    await load_program(h,"onewire_presence")
    # Counts at 50 MHz: delay 15/60 us, pulse 60/240 us.
    # The peer model is an ideal wired-AND bus, not an analog model.
    for delay,width in [(750,3000),(3000,3000),(750,12000),(3000,12000),(None,0)]:
        dut.uio_in.value=1
        await h.start()
        for _ in range(20):
            if h.oe()&1:break
            await h.tick()
        else:
            raise AssertionError("reset pulse not asserted")
        count=0
        while h.oe()&1:
            assert h.oe()==1 and not h.gpio()&1
            dut.uio_in.value=0
            await h.tick()
            count+=1
            assert count<=25000
        assert count==25000, count
        elapsed=0
        while not h.status()&0x20:
            assert h.oe()==0, "master drove bus after reset release"
            peer_low=delay is not None and delay<=elapsed<delay+width
            dut.uio_in.value=int(not peer_low)
            await h.tick()
            elapsed+=1
            assert elapsed<=24005
        assert 24000<=elapsed<=24005, elapsed
        await h.done()
        assert await h.rx()==(0x80 if delay is None else 0)
    dut._log.info("5 1-Wire reset/presence scenarios; 500 us reset; 480 us receive window")


@cocotb.test()
async def uart_tx_nominal_115200(dut):
    h=Host(dut)
    await h.reset()
    await load_program(h,"uart_tx_115200")
    # At 50 MHz: 434 cycles/bit = 8.68 us, about 115207.37 baud.
    for byte in (0x00,0xff,0xa5,0x53):
        await h.start(byte)
        # The program first establishes TX idle for one bit period.
        for _ in range(450):
            if h.oe()&1 and not h.gpio()&1:
                break
            await h.tick()
        else:
            raise AssertionError("UART start bit not observed")
        bits=[0]+[(byte>>i)&1 for i in range(8)]+[1]
        for bit in bits:
            for _ in range(434):
                assert h.oe()&1 and (h.gpio()&1)==bit
                await h.tick()
        await h.done()
    dut._log.info("4 UART 8N1 frames at nominal 115200 baud; full bit periods checked")
