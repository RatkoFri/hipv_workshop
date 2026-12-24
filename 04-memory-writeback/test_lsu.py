# Tests for Exercise 4: the whole Memory stage lsu.
#
# Based on hipv/tb/unit/lsu/test_lsu.py; the checks are the same, the messages
# name the README step. Run test_lsuctrl first: every memory access needs the FSM.
#
# The testbench plays the Execute stage (ValidE + payload), the
# Writeback stage (ReadyW) and the OBI data-memory slave (obi.py).

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, Timer

from obi import obi_slave
from tbutil import check, read

RESULT_ALU, RESULT_MEM, RESULT_PC4 = 0, 1, 2

E_INPUTS = ("ALUResultE", "WriteDataE", "PCPlus4E", "RdE", "Funct3E",
            "RegWriteE", "MemWriteE", "ResultSrcE")


NAMES = {0b000: "lb", 0b001: "lh", 0b010: "lw", 0b100: "lbu", 0b101: "lhu"}


def m32(v):
    return v & 0xFFFFFFFF


async def start(dut, mem, gnt_delay=0, rvalid_delay=1):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    cocotb.start_soon(obi_slave(
        dut.clk, mem, dut.ObiReqM, dut.ObiGntM, dut.ObiAddrM,
        dut.ObiRvalidM, dut.ObiRdataM, we=dut.ObiWeM, be=dut.ObiBeM,
        wdata=dut.ObiWdataM, gnt_delay=gnt_delay, rvalid_delay=rvalid_delay))
    for name in E_INPUTS:
        getattr(dut, name).value = 0
    dut.ValidE.value = 0
    dut.ReadyW.value = 1
    dut.reset.value = 1
    for _ in range(2):
        await RisingEdge(dut.clk)
    dut.reset.value = 0
    await FallingEdge(dut.clk)


async def push_op(dut, **sig):
    """Present one operation on the E inputs and wait until accepted."""
    for name in E_INPUTS:
        getattr(dut, name).value = m32(sig.get(name, 0))
    dut.ValidE.value = 1
    await Timer(1, unit="ns")          # settle combinational ReadyM
    for _ in range(30):
        if dut.ReadyM.value:           # sampled before the loading edge
            await RisingEdge(dut.clk)
            dut.ValidE.value = 0
            await FallingEdge(dut.clk)
            return
        await FallingEdge(dut.clk)
    raise AssertionError("Step 1: timeout waiting for ReadyM (is lsuctrl back in IDLE?)")


async def wait_valid(dut, max_cycles=30):
    for _ in range(max_cycles):
        if dut.ValidM.value:
            return
        await FallingEdge(dut.clk)
    raise AssertionError("Step 1: timeout waiting for ValidM (does lsuctrl reach DONE?)")


@cocotb.test()
async def test_passthrough(dut):
    """A non-memory instruction passes through in one cycle."""
    await start(dut, {})
    await push_op(dut, ALUResultE=0x1234, RdE=7, RegWriteE=1,
                  ResultSrcE=RESULT_ALU)
    check("Given", "ValidM one cycle after an add entered M", read(dut.ValidM), 1)
    check("Given", "ALUResultM of the add", read(dut.ALUResultM), 0x1234, as_hex=True)
    check("Given", "RdM of the add", read(dut.RdM), 7)
    check("Given", "RegWriteM of the add", read(dut.RegWriteM), 1)
    check("Given", "ForwardDataM of the add", read(dut.ForwardDataM), 0x1234, as_hex=True)
    await FallingEdge(dut.clk)
    check("Given", "ValidM one cycle later (the stage must drain)", read(dut.ValidM), 0)


@cocotb.test()
async def test_store_word(dut):
    """sw writes the full word through the OBI port."""
    mem = {}
    await start(dut, mem)
    await push_op(dut, ALUResultE=0x100, WriteDataE=0xCAFEBABE,
                  Funct3E=0b010, MemWriteE=1)
    await wait_valid(dut)
    check(2, "memory word 0x100 after sw 0xCAFEBABE to 0x100", mem.get(0x100, 0),
          0xCAFEBABE, as_hex=True)


@cocotb.test()
async def test_store_byte_half(dut):
    """sb/sh write only the addressed bytes."""
    mem = {0x40: 0x11223344}
    await start(dut, mem)
    await push_op(dut, ALUResultE=0x42, WriteDataE=0xAB,
                  Funct3E=0b000, MemWriteE=1)          # sb at offset 2
    await wait_valid(dut)
    check(2, "memory word 0x40 (was 0x11223344) after sb 0xAB to 0x42", mem[0x40],
          0x11AB3344, as_hex=True)
    await push_op(dut, ALUResultE=0x42, WriteDataE=0xBEEF,
                  Funct3E=0b001, MemWriteE=1)          # sh at offset 2
    await wait_valid(dut)
    check(2, "memory word 0x40 (was 0x11AB3344) after sh 0xBEEF to 0x42", mem[0x40],
          0xBEEF3344, as_hex=True)


@cocotb.test()
async def test_loads(dut):
    """lw/lh/lhu/lb/lbu with alignment and sign extension."""
    mem = {0x80: 0x8091A2B3}
    await start(dut, mem)
    cases = [  # funct3, byte offset, expected
        (0b010, 0, 0x8091A2B3),              # lw
        (0b000, 3, m32(-0x80)),              # lb  byte 3 = 0x80, signed
        (0b100, 3, 0x80),                    # lbu
        (0b000, 0, m32(-0x4D)),              # lb  byte 0 = 0xB3, signed
        (0b001, 2, m32(-0x7F6F)),            # lh  upper half 0x8091, signed
        (0b101, 2, 0x8091),                  # lhu
        (0b001, 0, m32(-0x5D4D)),            # lh  lower half 0xA2B3, signed
    ]
    for f3, off, expected in cases:
        await push_op(dut, ALUResultE=0x80 + off, Funct3E=f3, RegWriteE=1,
                      ResultSrcE=RESULT_MEM, RdE=5)
        await wait_valid(dut)
        what = f"{NAMES[f3]} from 0x{0x80 + off:X} (word 0x8091A2B3)"
        check(3, f"ReadDataM for {what}", read(dut.ReadDataM), expected, as_hex=True)
        check(3, f"ForwardDataM for {what}", read(dut.ForwardDataM), expected, as_hex=True)
        await FallingEdge(dut.clk)


@cocotb.test()
async def test_memory_stall(dut):
    """ReadyM stays low while the OBI transaction is in flight."""
    mem = {0x10: 0x55}
    await start(dut, mem, gnt_delay=2, rvalid_delay=3)
    await push_op(dut, ALUResultE=0x10, Funct3E=0b010, RegWriteE=1,
                  ResultSrcE=RESULT_MEM, RdE=1)
    stalled = 0
    for _ in range(30):
        if dut.ValidM.value:
            break
        check(1, f"ReadyM during a slow lw, cycle {stalled + 1}", read(dut.ReadyM), 0)
        stalled += 1
        await FallingEdge(dut.clk)
    check(1, "number of stall cycles of a lw with grant delay 2, response delay 3 "
          "(at least 5)", min(stalled, 5), 5)
    check(3, "ReadDataM of the slow lw (word 0x55)", read(dut.ReadDataM), 0x55, as_hex=True)


@cocotb.test()
async def test_backpressure(dut):
    """With ReadyW low the stage holds its completed result."""
    await start(dut, {})
    dut.ReadyW.value = 0
    await push_op(dut, ALUResultE=0x77, RdE=2, RegWriteE=1,
                  ResultSrcE=RESULT_ALU)
    for _ in range(3):
        check("Given", "ValidM while ReadyW=0", read(dut.ValidM), 1)
        check("Given", "ALUResultM while ReadyW=0", read(dut.ALUResultM), 0x77)
        check("Given", "ReadyM while full and ReadyW=0", read(dut.ReadyM), 0)
        await FallingEdge(dut.clk)
    dut.ReadyW.value = 1
    await FallingEdge(dut.clk)
    check("Given", "ValidM after ReadyW=1 (the stage must drain)", read(dut.ValidM), 0)
