# Tests for Exercise 2, Step 1: the immediate extension unit extend.
#
# Each test encodes real instructions with the encoders in hipv/tb/common/rv32i.py
# and checks ImmExtD against the immediate that was encoded. extend only sees
# bits 31:7 of the instruction.

import cocotb
from hipvpkg import IMM_B, IMM_I, IMM_J, IMM_S, IMM_U
from rv32i import b_type, i_type, j_type, m32, s_type, u_type
from tbutil import check, read, settle


async def extend(dut, instr, imm_src):
    dut.InstrD.value = instr >> 7
    dut.ImmSrcD.value = imm_src
    await settle()
    return read(dut.ImmExtD)


async def check_format(dut, step, name, imm_src, cases):
    for instr, imm, text in cases:
        got = await extend(dut, instr, imm_src)
        check(step, f"ImmExtD for {text} ({name}, instruction 0x{instr:08X})", got, m32(imm),
              as_hex=True)


@cocotb.test()
async def test_i_format(dut):
    """I format (given): addi, lw, jalr immediates, positive and negative."""
    await check_format(dut, "Given", "IMM_I", IMM_I, [
        (i_type(5, 0, 0, 1), 5, "addi x1, x0, 5"),
        (i_type(-7, 3, 0, 5), -7, "addi x5, x3, -7"),
        (i_type(2047, 1, 2, 2, op=0b0000011), 2047, "lw x2, 2047(x1)"),
        (i_type(-2048, 1, 0, 0, op=0b1100111), -2048, "jalr x0, -2048(x1)"),
    ])


@cocotb.test()
async def test_s_format(dut):
    """S format: sw/sh/sb offsets."""
    await check_format(dut, 1, "IMM_S", IMM_S, [
        (s_type(8, 1, 2, 0b010), 8, "sw x1, 8(x2)"),
        (s_type(-4, 1, 2, 0b010), -4, "sw x1, -4(x2)"),
        (s_type(0x7E1, 31, 31, 0b001), 0x7E1, "sh x31, 0x7E1(x31)"),
        (s_type(-2048, 0, 0, 0b000), -2048, "sb x0, -2048(x0)"),
    ])


@cocotb.test()
async def test_b_format(dut):
    """B format: branch offsets, always even."""
    await check_format(dut, 1, "IMM_B", IMM_B, [
        (b_type(16, 2, 1, 0b000), 16, "beq x1, x2, +16"),
        (b_type(-16, 2, 1, 0b000), -16, "beq x1, x2, -16"),
        (b_type(0x800, 0, 0, 0b001), 0x800, "bne x0, x0, +0x800 (imm[11] set)"),
        (b_type(0x7FE, 3, 4, 0b100), 0x7FE, "blt x4, x3, +0x7FE"),
        (b_type(-4096, 3, 4, 0b101), -4096, "bge x4, x3, -4096"),
    ])


@cocotb.test()
async def test_j_format(dut):
    """J format: jal offsets, always even."""
    await check_format(dut, 1, "IMM_J", IMM_J, [
        (j_type(0x10, 1), 0x10, "jal x1, +16"),
        (j_type(-8, 0), -8, "jal x0, -8"),
        (j_type(0x800, 1), 0x800, "jal x1, +0x800 (imm[11] set)"),
        (j_type(0xFF000, 1), 0xFF000, "jal x1, +0xFF000"),
        (j_type(-0x100000, 1), -0x100000, "jal x1, -0x100000"),
    ])


@cocotb.test()
async def test_u_format(dut):
    """U format: lui/auipc, the low 12 bits are 0."""
    await check_format(dut, 1, "IMM_U", IMM_U, [
        (u_type(0xABCDE, 1), 0xABCDE000, "lui x1, 0xABCDE"),
        (u_type(0x12345, 2, op=0b0010111), 0x12345000, "auipc x2, 0x12345"),
        (u_type(0x00001, 31), 0x00001000, "lui x31, 1"),
    ])
