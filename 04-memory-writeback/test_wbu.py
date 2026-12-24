# Tests for Exercise 4, Step 4: the Writeback stage wbu.
#
# Based on hipv/tb/unit/wbu/test_wbu.py; the checks are the same, the messages
# name the README step.

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge
from tbutil import check, read

RESULT_ALU, RESULT_MEM, RESULT_PC4 = 0, 1, 2


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    for name in ("ValidM", "ALUResultM", "ReadDataM", "PCPlus4M", "RdM",
                 "RegWriteM", "ResultSrcM"):
        getattr(dut, name).value = 0
    dut.reset.value = 1
    for _ in range(2):
        await RisingEdge(dut.clk)
    dut.reset.value = 0
    await FallingEdge(dut.clk)


async def push(dut, **sig):
    for name, val in sig.items():
        getattr(dut, name).value = val
    dut.ValidM.value = 1
    await RisingEdge(dut.clk)
    dut.ValidM.value = 0
    await FallingEdge(dut.clk)


@cocotb.test()
async def test_result_mux(dut):
    """ResultW selects ALU result, load data or PC+4."""
    await start(dut)
    check("Given", "ReadyW (writeback never stalls)", read(dut.ReadyW), 1)
    await push(dut, ALUResultM=0x111, ReadDataM=0x222, PCPlus4M=0x333,
               RdM=1, RegWriteM=1, ResultSrcM=RESULT_ALU)
    check("Given", "ValidW after an ALU result", read(dut.ValidW), 1)
    check("Given", "RegWriteW after an ALU result", read(dut.RegWriteW), 1)
    check(4, "ResultW for ResultSrcM=RESULT_ALU (ALU 0x111, load 0x222, PC+4 0x333)",
          read(dut.ResultW), 0x111, as_hex=True)
    check("Given", "RdW", read(dut.RdW), 1)
    await push(dut, ALUResultM=0x111, ReadDataM=0x222, PCPlus4M=0x333,
               RdM=2, RegWriteM=1, ResultSrcM=RESULT_MEM)
    check(4, "ResultW for ResultSrcM=RESULT_MEM (ALU 0x111, load 0x222, PC+4 0x333)",
          read(dut.ResultW), 0x222, as_hex=True)
    check("Given", "RdW", read(dut.RdW), 2)
    await push(dut, ALUResultM=0x111, ReadDataM=0x222, PCPlus4M=0x333,
               RdM=3, RegWriteM=1, ResultSrcM=RESULT_PC4)
    check(4, "ResultW for ResultSrcM=RESULT_PC4 (ALU 0x111, load 0x222, PC+4 0x333)",
          read(dut.ResultW), 0x333, as_hex=True)
    check("Given", "RdW", read(dut.RdW), 3)


@cocotb.test()
async def test_regwrite_qualification(dut):
    """RegWriteW is low for bubbles and non-writing instructions."""
    await start(dut)
    await push(dut, ALUResultM=0x5, RdM=4, RegWriteM=0, ResultSrcM=RESULT_ALU)
    check("Given", "ValidW after an instruction with RegWriteM=0", read(dut.ValidW), 1)
    check("Given", "RegWriteW after an instruction with RegWriteM=0", read(dut.RegWriteW), 0)
    await FallingEdge(dut.clk)                 # bubble follows
    check("Given", "ValidW for a bubble", read(dut.ValidW), 0)
    check("Given", "RegWriteW for a bubble", read(dut.RegWriteW), 0)
