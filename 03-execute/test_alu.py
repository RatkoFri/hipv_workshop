# Tests for Exercise 3, Steps 1 and 2: the ALU on its own.
#
# The ALU is combinational: the test sets A, B and ALUControl and reads Y.
# Each operation is checked against a Python model, with operands chosen so that
# signed and unsigned interpretations give different results.

import cocotb
from hipvpkg import ALU
from rv32i import m32
from tbutil import check, read, settle


def signed(v):
    return v - (1 << 32) if v & 0x80000000 else v


MODEL = {
    "ADD": lambda a, b: m32(a + b),
    "SUB": lambda a, b: m32(a - b),
    "AND": lambda a, b: a & b,
    "OR": lambda a, b: a | b,
    "XOR": lambda a, b: a ^ b,
    "SLL": lambda a, b: m32(a << (b & 0x1F)),
    "SRL": lambda a, b: a >> (b & 0x1F),
    "SRA": lambda a, b: m32(signed(a) >> (b & 0x1F)),
    "SLT": lambda a, b: int(signed(a) < signed(b)),
    "SLTU": lambda a, b: int(a < b),
}


async def check_op(dut, step, name, pairs):
    for a, b in pairs:
        dut.A.value, dut.B.value, dut.ALUControl.value = a, b, ALU[name]
        await settle()
        check(step, f"{name} of 0x{a:08X} and 0x{b:08X}", read(dut.Y), MODEL[name](a, b),
              as_hex=True)


PAIRS = [(0x0000000C, 0x0000000A), (0xF0F0A5A5, 0x0F0F5A5A), (0x80000000, 0x00000001),
         (0xFFFFFFFF, 0x00000002)]


@cocotb.test()
async def test_add_sub(dut):
    """ADD and SUB (given)."""
    await check_op(dut, "Given", "ADD", PAIRS)
    await check_op(dut, "Given", "SUB", PAIRS)


@cocotb.test()
async def test_logic(dut):
    """AND, OR, XOR."""
    for name in ("AND", "OR", "XOR"):
        await check_op(dut, 1, name, PAIRS)


@cocotb.test()
async def test_shifts_logical(dut):
    """SLL and SRL shift by B[4:0]; the upper bits of B are ignored."""
    shifts = [(0x80000001, 1), (0x12345678, 4), (0xF0000000, 31), (0x0000FFFF, 0),
              (0x00000001, 0x23)]   # 0x23: shift by 3, bit 5 of B is ignored
    await check_op(dut, 1, "SLL", shifts)
    await check_op(dut, 1, "SRL", shifts)


@cocotb.test()
async def test_set_less_than(dut):
    """SLT compares signed, SLTU unsigned."""
    pairs = [(0x00000003, 0x00000005), (0x00000005, 0x00000003), (0xFFFFFFFB, 0x00000003),
             (0x00000003, 0xFFFFFFFB), (0x80000000, 0x7FFFFFFF), (0x00000007, 0x00000007)]
    await check_op(dut, 2, "SLT", pairs)
    await check_op(dut, 2, "SLTU", pairs)


@cocotb.test()
async def test_shift_arithmetic(dut):
    """SRA copies the sign bit into the top bits."""
    await check_op(dut, 2, "SRA", [(0x80000000, 4), (0xF0F0A5A5, 19), (0x7FFFFFFF, 4),
                                   (0x80000000, 31), (0xFFFFFFF0, 0x24)])
