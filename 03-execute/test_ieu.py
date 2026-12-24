# Tests for Exercise 3: the whole Execute stage ieu.
#
# Based on hipv/tb/unit/ieu/test_ieu.py; the checks are the same, the messages
# name the README step, and test_redirect_waits_for_memory is new. The testbench
# plays the Decode stage (ValidD + operands/controls), the Memory stage (ReadyM)
# and the hazard unit / later stages (ForwardAE/ForwardBE, ForwardDataM, ResultW).
# Run test_alu and test_branchcmp first: they point to one module.

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from hipvpkg import ALU, FWD_MEM, FWD_RF, FWD_WB, RESULT_PC4, SRCA_PC, SRCA_ZERO
from rv32i import m32
from tbutil import check, read

D_INPUTS = ("RD1D", "RD2D", "ImmExtD", "PCD", "PCPlus4D", "Rs1D", "Rs2D",
            "RdD", "Funct3D", "RegWriteD", "MemWriteD", "BranchD", "JumpD",
            "JalrD", "ResultSrcD", "ALUSrcAD", "ALUSrcBD", "ALUControlD")


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    for name in D_INPUTS:
        getattr(dut, name).value = 0
    dut.ValidD.value = 0
    dut.ReadyM.value = 1
    dut.ForwardAE.value = FWD_RF
    dut.ForwardBE.value = FWD_RF
    dut.ForwardDataM.value = 0
    dut.ResultW.value = 0
    dut.reset.value = 1
    for _ in range(2):
        await RisingEdge(dut.clk)
    dut.reset.value = 0
    await FallingEdge(dut.clk)


async def push_op(dut, **sig):
    """Present one operation on the D inputs and wait until accepted."""
    for name in D_INPUTS:
        getattr(dut, name).value = m32(sig.get(name, 0))
    dut.ValidD.value = 1
    for _ in range(20):
        await FallingEdge(dut.clk)
        if dut.ReadyE.value:
            await RisingEdge(dut.clk)
            dut.ValidD.value = 0
            await FallingEdge(dut.clk)
            return
    raise AssertionError("Given: timeout waiting for ReadyE")


@cocotb.test()
async def test_alu_ops(dut):
    """All ten ALU operations produce correct results through the operand muxes."""
    await start(dut)
    a, b = 0xF0F0A5A5, 0x00000013  # b also acts as shamt 19 & 0x1F
    cases = [
        ("ADD", m32(a + b)), ("SUB", m32(a - b)),
        ("AND", a & b), ("OR", a | b), ("XOR", a ^ b),
        ("SLL", m32(a << (b & 0x1F))), ("SRL", a >> (b & 0x1F)),
        ("SRA", m32((a - (1 << 32)) >> (b & 0x1F))),  # a is negative
        ("SLT", 1), ("SLTU", 0),                      # signed a < b, unsigned not
    ]
    for name, expected in cases:
        await push_op(dut, RD1D=a, RD2D=b, ALUControlD=ALU[name], RegWriteD=1)
        check("Given", f"ValidE after pushing {name}", read(dut.ValidE), 1)
        check(4, f"ALUResultE for {name} with rs1=0x{a:08X}, rs2=0x{b:08X} (operands "
              f"through srcamux/srcbmux)", read(dut.ALUResultE), expected, as_hex=True)


@cocotb.test()
async def test_branches(dut):
    """All six branch conditions, taken and not taken, and the target."""
    await start(dut)
    neg5, pos3 = m32(-5), 3
    names = {0b000: "beq", 0b001: "bne", 0b100: "blt", 0b101: "bge", 0b110: "bltu",
             0b111: "bgeu"}
    cases = [  # funct3, A, B, taken
        (0b000, 7, 7, 1), (0b000, 7, 8, 0),
        (0b001, 7, 8, 1), (0b001, 7, 7, 0),
        (0b100, neg5, pos3, 1), (0b100, pos3, neg5, 0),
        (0b101, pos3, neg5, 1), (0b101, neg5, pos3, 0),
        (0b110, pos3, neg5, 1), (0b110, neg5, pos3, 0),
        (0b111, neg5, pos3, 1), (0b111, pos3, neg5, 0),
    ]
    for f3, a, b, taken in cases:
        await push_op(dut, BranchD=1, Funct3D=f3, RD1D=a, RD2D=b,
                      PCD=0x1000, ImmExtD=0x40)
        what = f"{names[f3]} with rs1=0x{a:08X}, rs2=0x{b:08X}"
        check(5, f"PCSrcE for {what}", read(dut.PCSrcE), taken)
        if taken:
            check(5, f"PCTargetE for {what} at PC 0x1000, imm 0x40", read(dut.PCTargetE),
                  0x1040, as_hex=True)
    await FallingEdge(dut.clk)
    check(5, "PCSrcE one cycle after the last branch left E (bubble in E)",
          read(dut.PCSrcE), 0)


@cocotb.test()
async def test_jal_jalr(dut):
    """jal target is PC+imm; jalr target is (rs1+imm) with bit 0 cleared."""
    await start(dut)
    await push_op(dut, JumpD=1, PCD=0x200, PCPlus4D=0x204, ImmExtD=0x100,
                  RegWriteD=1, ResultSrcD=RESULT_PC4)
    check(5, "PCSrcE for jal", read(dut.PCSrcE), 1)
    check(5, "PCTargetE for jal at PC 0x200, imm 0x100", read(dut.PCTargetE), 0x300,
          as_hex=True)
    check("Given", "PCPlus4E for jal at PC 0x200", read(dut.PCPlus4E), 0x204, as_hex=True)
    check("Given", "ResultSrcE for jal", read(dut.ResultSrcE), RESULT_PC4)
    await push_op(dut, JalrD=1, RD1D=0x1000, ImmExtD=0xF, ALUSrcBD=1,
                  ALUControlD=ALU["ADD"], RegWriteD=1, ResultSrcD=RESULT_PC4)
    check(5, "PCSrcE for jalr", read(dut.PCSrcE), 1)
    check(5, "PCTargetE for jalr with rs1=0x1000, imm 0xF (bit 0 must be cleared)",
          read(dut.PCTargetE), 0x100E, as_hex=True)


@cocotb.test()
async def test_lui_auipc(dut):
    """lui adds zero + imm, auipc adds PC + imm."""
    await start(dut)
    await push_op(dut, ALUSrcAD=SRCA_ZERO, ALUSrcBD=1, ImmExtD=0xABCDE000, RD1D=0x5555,
                  RegWriteD=1)
    check(4, "ALUResultE for lui 0xABCDE (SrcA = zero, rs1 holds 0x5555)",
          read(dut.ALUResultE), 0xABCDE000, as_hex=True)
    await push_op(dut, ALUSrcAD=SRCA_PC, ALUSrcBD=1, PCD=0x400,
                  ImmExtD=0x1000, RegWriteD=1)
    check(4, "ALUResultE for auipc 0x1 at PC 0x400 (SrcA = PC)", read(dut.ALUResultE),
          0x1400, as_hex=True)


@cocotb.test()
async def test_forwarding(dut):
    """ForwardAE/ForwardBE select ResultW and ForwardDataM operands."""
    await start(dut)
    dut.ForwardDataM.value = 0xAAAA0000
    dut.ResultW.value = 0x0000BBBB
    dut.ForwardAE.value = FWD_WB
    await push_op(dut, RD1D=1, RD2D=2, ALUControlD=ALU["ADD"], RegWriteD=1)
    check(4, "ALUResultE for add with operand A forwarded from W (0xBBBB) and rs2=2",
          read(dut.ALUResultE), 0x0000BBBB + 2, as_hex=True)
    dut.ForwardAE.value = FWD_MEM
    await push_op(dut, RD1D=1, RD2D=2, ALUControlD=ALU["ADD"], RegWriteD=1)
    check(4, "ALUResultE for add with operand A forwarded from M (0xAAAA0000) and rs2=2",
          read(dut.ALUResultE), 0xAAAA0000 + 2, as_hex=True)
    dut.ForwardAE.value = FWD_RF
    dut.ForwardBE.value = FWD_MEM
    await push_op(dut, RD1D=5, RD2D=2, MemWriteD=1, ALUSrcBD=1, ImmExtD=8,
                  ALUControlD=ALU["ADD"])
    check("Given", "WriteDataE for a store with rs2 forwarded from M", read(dut.WriteDataE),
          0xAAAA0000, as_hex=True)
    check(4, "ALUResultE for a store address rs1 + imm = 5 + 8 (SrcB = immediate)",
          read(dut.ALUResultE), 5 + 8, as_hex=True)
    dut.ForwardBE.value = FWD_RF


@cocotb.test()
async def test_backpressure(dut):
    """With ReadyM low the stage holds its result and stalls Decode."""
    await start(dut)
    await push_op(dut, RD1D=10, RD2D=20, ALUControlD=ALU["ADD"], RegWriteD=1, RdD=3)
    dut.ReadyM.value = 0
    await FallingEdge(dut.clk)
    check("Given", "ReadyE while E is full and ReadyM=0", read(dut.ReadyE), 0)
    for name, val in [("RD1D", 1), ("RD2D", 2), ("RdD", 4)]:
        getattr(dut, name).value = val
    dut.ValidD.value = 1
    for _ in range(3):
        await FallingEdge(dut.clk)
        check("Given", "ValidE while stalled", read(dut.ValidE), 1)
        check(4, "ALUResultE while stalled (10 + 20, must not change)",
              read(dut.ALUResultE), 30)
        check("Given", "RdE while stalled", read(dut.RdE), 3)
    dut.ReadyM.value = 1
    await FallingEdge(dut.clk)
    await RisingEdge(dut.clk)
    dut.ValidD.value = 0
    await FallingEdge(dut.clk)
    check(4, "ALUResultE of the second operation after the stall (1 + 2)",
          read(dut.ALUResultE), 3)
    check("Given", "RdE of the second operation after the stall", read(dut.RdE), 4)


@cocotb.test()
async def test_bubble(dut):
    """Without a valid input the stage drains to a bubble (given)."""
    await start(dut)
    await push_op(dut, RD1D=1, RD2D=1, ALUControlD=ALU["ADD"], RegWriteD=1)
    check("Given", "ValidE after an operation was accepted", read(dut.ValidE), 1)
    await FallingEdge(dut.clk)
    check("Given", "ValidE one cycle later, with no new input", read(dut.ValidE), 0)


@cocotb.test()
async def test_redirect_waits_for_memory(dut):
    """A taken branch redirects only in the cycle it leaves E, once."""
    await start(dut)
    dut.ReadyM.value = 0                      # Memory is busy
    for name, val in [("BranchD", 1), ("Funct3D", 0b000), ("RD1D", 7), ("RD2D", 7),
                      ("PCD", 0x80), ("ImmExtD", 0x20)]:
        getattr(dut, name).value = val
    dut.ValidD.value = 1                      # E is empty, so it accepts at the next edge
    await RisingEdge(dut.clk)
    dut.ValidD.value = 0
    await FallingEdge(dut.clk)
    check("Given", "ValidE after the beq entered E", read(dut.ValidE), 1)
    for n in range(1, 4):
        await Timer(1, unit="ns")
        check(5, f"PCSrcE for a taken beq in E, cycle {n} with ReadyM=0 (it cannot leave E)",
              read(dut.PCSrcE), 0)
        await FallingEdge(dut.clk)
    dut.ReadyM.value = 1
    await Timer(1, unit="ns")
    check(5, "PCSrcE for the taken beq in the cycle ReadyM goes to 1", read(dut.PCSrcE), 1)
    await FallingEdge(dut.clk)
    check(5, "PCSrcE one cycle later (the beq has left E)", read(dut.PCSrcE), 0)
