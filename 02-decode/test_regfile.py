# Tests for Exercise 2, Steps 3 and 4: the register file.
#
# HIPV's own tb/unit/regfile/test_regfile.py is a placeholder that always passes;
# these tests replace it. Writes happen at a rising edge, reads are combinational.

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge
from tbutil import check, read, settle


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.WE3.value = 0
    dut.A1.value = 0
    dut.A2.value = 0
    dut.A3.value = 0
    dut.WD3.value = 0
    await FallingEdge(dut.clk)


async def write(dut, reg, value):
    """Write one register: drive the port, let one rising edge pass."""
    dut.WE3.value, dut.A3.value, dut.WD3.value = 1, reg, value
    await FallingEdge(dut.clk)
    dut.WE3.value = 0


async def read_ports(dut, a1, a2):
    dut.A1.value, dut.A2.value = a1, a2
    await settle()
    return read(dut.RD1), read(dut.RD2)


@cocotb.test()
async def test_write_then_read(dut):
    """Values written through the write port come back on both read ports."""
    await start(dut)
    values = {1: 0x11111111, 5: 0xDEADBEEF, 17: 0x00000123, 31: 0x80000000}
    for reg, value in values.items():
        await write(dut, reg, value)
    for reg, value in values.items():
        rd1, rd2 = await read_ports(dut, reg, 31 if reg != 31 else 1)
        check(3, f"RD1 with A1=x{reg} after writing 0x{value:08X} to x{reg}", rd1, value,
              as_hex=True)
    for reg, value in values.items():
        _, rd2 = await read_ports(dut, 0, reg)
        check(3, f"RD2 with A2=x{reg} after writing 0x{value:08X} to x{reg}", rd2, value,
              as_hex=True)
    rd1, rd2 = await read_ports(dut, 5, 17)
    check(3, "RD1 with A1=x5 while A2=x17 (two ports read different registers)", rd1,
          0xDEADBEEF, as_hex=True)
    check(3, "RD2 with A2=x17 while A1=x5", rd2, 0x123, as_hex=True)


@cocotb.test()
async def test_no_write_without_we(dut):
    """With WE3=0 the clock edge writes nothing."""
    await start(dut)
    await write(dut, 9, 0xAAAA5555)
    dut.WE3.value, dut.A3.value, dut.WD3.value = 0, 9, 0x12345678
    await FallingEdge(dut.clk)
    rd1, _ = await read_ports(dut, 9, 0)
    check(3, "RD1 with A1=x9 after an edge with WE3=0, A3=x9, WD3=0x12345678", rd1,
          0xAAAA5555, as_hex=True)


@cocotb.test()
async def test_x0_is_zero(dut):
    """x0 reads as 0 on both ports, also after a write to x0."""
    await start(dut)
    await write(dut, 3, 0x33333333)
    await write(dut, 0, 0xFFFFFFFF)
    rd1, rd2 = await read_ports(dut, 0, 0)
    check(3, "RD1 with A1=x0 after writing 0xFFFFFFFF to x0", rd1, 0, as_hex=True)
    check(3, "RD2 with A2=x0 after writing 0xFFFFFFFF to x0", rd2, 0, as_hex=True)
    rd1, _ = await read_ports(dut, 3, 0)
    check(3, "RD1 with A1=x3 (the write to x0 must not touch other registers)", rd1,
          0x33333333, as_hex=True)


@cocotb.test()
async def test_write_first_bypass(dut):
    """A read of the register being written in this cycle returns the new value."""
    await start(dut)
    await write(dut, 7, 0x00000007)
    dut.WE3.value, dut.A3.value, dut.WD3.value = 1, 7, 0xCAFE0001
    rd1, rd2 = await read_ports(dut, 7, 7)
    check(4, "RD1 with A1=x7 while x7 is being written with 0xCAFE0001 (before the edge)",
          rd1, 0xCAFE0001, as_hex=True)
    check(4, "RD2 with A2=x7 while x7 is being written with 0xCAFE0001 (before the edge)",
          rd2, 0xCAFE0001, as_hex=True)
    await FallingEdge(dut.clk)
    dut.WE3.value = 0
    rd1, rd2 = await read_ports(dut, 7, 7)
    check(4, "RD1 with A1=x7 after the write", rd1, 0xCAFE0001, as_hex=True)
    dut.WE3.value, dut.A3.value, dut.WD3.value = 1, 0, 0xFFFFFFFF
    rd1, rd2 = await read_ports(dut, 0, 0)
    check(4, "RD1 with A1=x0 while x0 is being written (x0 has no bypass)", rd1, 0,
          as_hex=True)
    dut.WE3.value = 0
