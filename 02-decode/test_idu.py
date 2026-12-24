# Tests for Exercise 2: the whole Decode stage idu (given) with your extend,
# idudec and regfile.
#
# Based on hipv/tb/unit/idu/test_idu.py; the checks are the same, the messages
# name the README step. The testbench plays the Fetch stage (ValidF/InstrF/PCF/
# PCPlus4F), the Execute stage (ReadyE, PCSrcE) and the Writeback stage
# (RegWriteW/RdW/ResultW around the register file write port).
# Run test_extend, test_idudec and test_regfile first: they point to one module.

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from hipvpkg import ALU, ALU_NAME, RESULT_MEM, RESULT_PC4, SRCA_PC, SRCA_RF, SRCA_ZERO
from rv32i import b_type, i_type, j_type, m32, r_type, s_type, u_type
from tbutil import check, read


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    for sig in (dut.ValidF, dut.InstrF, dut.PCF, dut.PCPlus4F, dut.PCSrcE,
                dut.RegWriteW, dut.RdW, dut.ResultW):
        sig.value = 0
    dut.ReadyE.value = 1
    dut.reset.value = 1
    for _ in range(2):
        await RisingEdge(dut.clk)
    dut.reset.value = 0
    await FallingEdge(dut.clk)


async def push_instr(dut, instr, pc=0):
    """Present an instruction on the F inputs and wait until accepted."""
    dut.ValidF.value = 1
    dut.InstrF.value = instr
    dut.PCF.value = pc
    dut.PCPlus4F.value = (pc + 4) & 0xFFFFFFFF
    for _ in range(20):
        await FallingEdge(dut.clk)
        if dut.ReadyD.value:
            await RisingEdge(dut.clk)
            dut.ValidF.value = 0
            await FallingEdge(dut.clk)
            return
    raise AssertionError("Given: timeout waiting for ReadyD")


async def rf_write(dut, rd, value):
    """One-cycle register file write through the W-stage port."""
    dut.RegWriteW.value = 1
    dut.RdW.value = rd
    dut.ResultW.value = value
    await RisingEdge(dut.clk)
    dut.RegWriteW.value = 0
    await FallingEdge(dut.clk)


def alu(dut, step, what, name):
    got = read(dut.ALUControlD)
    assert got == ALU[name], (f"Step {step}: ALUControlD for {what}: expected ALU_{name}, "
                              f"got ALU_{ALU_NAME.get(got, got)}")


@cocotb.test()
async def test_handshake_and_fields(dut):
    """addi x5, x3, -7: fields, controls and immediate."""
    await start(dut)
    check("Given", "ValidD after reset", read(dut.ValidD), 0)
    await push_instr(dut, i_type(-7, 3, 0b000, 5), pc=0x40)
    what = "addi x5, x3, -7"
    check("Given", f"ValidD after {what} was accepted", read(dut.ValidD), 1)
    check("Given", f"Rs1D for {what}", read(dut.Rs1D), 3)
    check("Given", f"RdD for {what}", read(dut.RdD), 5)
    check(1, f"ImmExtD for {what}", read(dut.ImmExtD), m32(-7), as_hex=True)
    check(2, f"RegWriteD for {what}", read(dut.RegWriteD), 1)
    check(2, f"MemWriteD for {what}", read(dut.MemWriteD), 0)
    check(2, f"ALUSrcBD for {what}", read(dut.ALUSrcBD), 1)
    check(2, f"ALUSrcAD for {what}", read(dut.ALUSrcAD), SRCA_RF)
    alu(dut, 2, what, "ADD")
    check("Given", f"PCD for {what} at 0x40", read(dut.PCD), 0x40, as_hex=True)
    check("Given", f"PCPlus4D for {what} at 0x40", read(dut.PCPlus4D), 0x44, as_hex=True)


@cocotb.test()
async def test_rtype_decode(dut):
    """All R-type ALU operations map to the right ALUControlD."""
    await start(dut)
    cases = [(0x00, 0b000, "ADD"), (0x20, 0b000, "SUB"),
             (0x00, 0b001, "SLL"), (0x00, 0b010, "SLT"),
             (0x00, 0b011, "SLTU"), (0x00, 0b100, "XOR"),
             (0x00, 0b101, "SRL"), (0x20, 0b101, "SRA"),
             (0x00, 0b110, "OR"), (0x00, 0b111, "AND")]
    for f7, f3, name in cases:
        await push_instr(dut, r_type(f7, 2, 1, f3, 3))
        step = "Challenge" if name == "SUB" else 2
        got = read(dut.ALUControlD)
        assert got == ALU[name], (f"{'Challenge' if step == 'Challenge' else 'Step 2'}: "
                                  f"ALUControlD for {name.lower()} x3, x1, x2: expected "
                                  f"ALU_{name}, got ALU_{ALU_NAME.get(got, got)}")
        check(2, f"ALUSrcBD for {name.lower()} x3, x1, x2", read(dut.ALUSrcBD), 0)
        check(2, f"RegWriteD for {name.lower()} x3, x1, x2", read(dut.RegWriteD), 1)


@cocotb.test()
async def test_itype_shifts(dut):
    """slli/srli/srai use funct7 bit 5 like R-type shifts."""
    await start(dut)
    for f7, f3, name in [(0x00, 0b001, "SLL"), (0x00, 0b101, "SRL"),
                         (0x20, 0b101, "SRA")]:
        instr = i_type((f7 << 5) | 4, 1, f3, 2)  # shamt = 4
        await push_instr(dut, instr)
        what = f"{name.lower()}i x2, x1, 4"
        alu(dut, 2, what, name)
        check(2, f"ALUSrcBD for {what}", read(dut.ALUSrcBD), 1)


@cocotb.test()
async def test_load_store(dut):
    """lw x1, 8(x2) and sw x1, -4(x2)."""
    await start(dut)
    await push_instr(dut, i_type(8, 2, 0b010, 1, op=0b0000011))
    what = "lw x1, 8(x2)"
    check(2, f"RegWriteD for {what}", read(dut.RegWriteD), 1)
    check(2, f"MemWriteD for {what}", read(dut.MemWriteD), 0)
    check(2, f"ResultSrcD for {what} (RESULT_MEM)", read(dut.ResultSrcD), RESULT_MEM)
    check(2, f"ALUSrcBD for {what}", read(dut.ALUSrcBD), 1)
    check(1, f"ImmExtD for {what}", read(dut.ImmExtD), 8, as_hex=True)
    await push_instr(dut, s_type(-4, 1, 2, 0b010))
    what = "sw x1, -4(x2)"
    check(2, f"RegWriteD for {what}", read(dut.RegWriteD), 0)
    check(2, f"MemWriteD for {what}", read(dut.MemWriteD), 1)
    check(1, f"ImmExtD for {what}", read(dut.ImmExtD), m32(-4), as_hex=True)
    check("Given", f"Rs2D for {what}", read(dut.Rs2D), 1)
    check("Given", f"Rs1D for {what}", read(dut.Rs1D), 2)


@cocotb.test()
async def test_branch_jump_upper(dut):
    """beq, jal, jalr, lui, auipc controls and immediates."""
    await start(dut)
    await push_instr(dut, b_type(-16, 2, 1, 0b000))
    what = "beq x1, x2, -16"
    check(2, f"BranchD for {what}", read(dut.BranchD), 1)
    check(2, f"RegWriteD for {what}", read(dut.RegWriteD), 0)
    check(1, f"ImmExtD for {what}", read(dut.ImmExtD), m32(-16), as_hex=True)
    await push_instr(dut, j_type(0x800, 1))
    what = "jal x1, +0x800"
    check(2, f"JumpD for {what}", read(dut.JumpD), 1)
    check(2, f"RegWriteD for {what}", read(dut.RegWriteD), 1)
    check(2, f"ResultSrcD for {what} (RESULT_PC4)", read(dut.ResultSrcD), RESULT_PC4)
    check(1, f"ImmExtD for {what}", read(dut.ImmExtD), 0x800, as_hex=True)
    await push_instr(dut, i_type(0x20, 3, 0b000, 1, op=0b1100111))
    what = "jalr x1, 0x20(x3)"
    check(2, f"JalrD for {what}", read(dut.JalrD), 1)
    check(2, f"ResultSrcD for {what} (RESULT_PC4)", read(dut.ResultSrcD), RESULT_PC4)
    alu(dut, 2, what, "ADD")
    check(2, f"ALUSrcBD for {what}", read(dut.ALUSrcBD), 1)
    await push_instr(dut, u_type(0xABCDE, 1, op=0b0110111))
    what = "lui x1, 0xABCDE"
    check(2, f"ALUSrcAD for {what} (SRCA_ZERO)", read(dut.ALUSrcAD), SRCA_ZERO)
    check(1, f"ImmExtD for {what}", read(dut.ImmExtD), 0xABCDE000, as_hex=True)
    await push_instr(dut, u_type(0x12345, 1, op=0b0010111))
    what = "auipc x1, 0x12345"
    check(2, f"ALUSrcAD for {what} (SRCA_PC)", read(dut.ALUSrcAD), SRCA_PC)
    check(1, f"ImmExtD for {what}", read(dut.ImmExtD), 0x12345000, as_hex=True)


@cocotb.test()
async def test_regfile_read_write(dut):
    """Values written from W are read by a following instruction; x0 is 0."""
    await start(dut)
    await rf_write(dut, 7, 0xDEADBEEF)
    await rf_write(dut, 9, 0x123)
    await push_instr(dut, r_type(0, 9, 7, 0b000, 1))
    check(3, "RD1D for add x1, x7, x9 after writing x7=0xDEADBEEF", read(dut.RD1D),
          0xDEADBEEF, as_hex=True)
    check(3, "RD2D for add x1, x7, x9 after writing x9=0x123", read(dut.RD2D), 0x123,
          as_hex=True)
    await rf_write(dut, 0, 0x5555)
    await push_instr(dut, r_type(0, 0, 0, 0b000, 1))
    check(3, "RD1D for add x1, x0, x0 after writing x0", read(dut.RD1D), 0, as_hex=True)
    check(3, "RD2D for add x1, x0, x0 after writing x0", read(dut.RD2D), 0, as_hex=True)


@cocotb.test()
async def test_regfile_bypass(dut):
    """A same-cycle W write is visible on the read ports (write-first)."""
    await start(dut)
    await push_instr(dut, r_type(0, 5, 5, 0b000, 1))
    dut.RegWriteW.value = 1
    dut.RdW.value = 5
    dut.ResultW.value = 0xCAFE0001
    await Timer(1, unit="ns")
    check(4, "RD1D for add x1, x5, x5 while W writes x5=0xCAFE0001", read(dut.RD1D),
          0xCAFE0001, as_hex=True)
    check(4, "RD2D for add x1, x5, x5 while W writes x5=0xCAFE0001", read(dut.RD2D),
          0xCAFE0001, as_hex=True)
    await RisingEdge(dut.clk)
    dut.RegWriteW.value = 0
    await FallingEdge(dut.clk)
    check(3, "RD1D for add x1, x5, x5 after the write of x5", read(dut.RD1D), 0xCAFE0001,
          as_hex=True)


@cocotb.test()
async def test_flush(dut):
    """PCSrcE kills the instruction held in Decode (given)."""
    await start(dut)
    await push_instr(dut, i_type(1, 1, 0b000, 1))
    check("Given", "ValidD with an instruction in Decode", read(dut.ValidD), 1)
    dut.PCSrcE.value = 1
    await Timer(1, unit="ns")
    check("Given", "ValidD in the cycle of a redirect (PCSrcE=1)", read(dut.ValidD), 0)
    await RisingEdge(dut.clk)
    dut.PCSrcE.value = 0
    await FallingEdge(dut.clk)
    check("Given", "ValidD after the redirect", read(dut.ValidD), 0)


@cocotb.test()
async def test_backpressure(dut):
    """With ReadyE low the stage holds its instruction and stalls Fetch (given)."""
    await start(dut)
    instr_a = i_type(3, 1, 0b000, 1)   # addi x1, x1, 3
    instr_b = r_type(0, 2, 2, 0b111, 4)  # and x4, x2, x2
    await push_instr(dut, instr_a)
    dut.ReadyE.value = 0
    await FallingEdge(dut.clk)
    check("Given", "ReadyD while Decode is full and ReadyE=0", read(dut.ReadyD), 0)
    dut.ValidF.value = 1
    dut.InstrF.value = instr_b
    for _ in range(3):
        await FallingEdge(dut.clk)
        check("Given", "ValidD while stalled", read(dut.ValidD), 1)
        check("Given", "RdD while stalled (instruction A must stay)", read(dut.RdD), 1)
    dut.ReadyE.value = 1
    await FallingEdge(dut.clk)
    await RisingEdge(dut.clk)
    dut.ValidF.value = 0
    await FallingEdge(dut.clk)
    check("Given", "RdD after the stall (instruction B)", read(dut.RdD), 4)
