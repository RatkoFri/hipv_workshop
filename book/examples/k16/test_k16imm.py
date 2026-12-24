# Test for the book example k16imm (chapter 7).

import cocotb
from tbutil import check, read, settle

STEP = "k16"


def sext(value, bits):
    value &= (1 << bits) - 1
    return (value - (1 << bits) if value >> (bits - 1) else value) & 0xFFFF


@cocotb.test()
async def test_imm(dut):
    """I and S immediates are sign-extended from their own sign bit."""
    for instr in (0x1105, 0x11F0, 0x3A21, 0x3523, 0x0080, 0xF07F):
        dut.Instr.value = instr
        dut.ImmSel.value = 0
        await settle()
        check(STEP, f"I immediate of 0x{instr:04X}", read(dut.ImmExt), sext(instr, 8), True)
        dut.ImmSel.value = 1
        await settle()
        check(STEP, f"S immediate of 0x{instr:04X}", read(dut.ImmExt),
              sext(instr >> 8, 4), True)
