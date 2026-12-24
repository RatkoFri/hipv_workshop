# Test for the book example minmax8 (chapter 8).

import cocotb
from tbutil import check, read, settle

STEP = "minmax8"
NAMES = ("signed min", "signed max", "unsigned min", "unsigned max")


def s8(v):
    return v - 256 if v & 0x80 else v


@cocotb.test()
async def test_minmax(dut):
    """Signed and unsigned min and max differ when the sign bits differ."""
    for a, b in ((3, 5), (0xFB, 3), (3, 0xFB), (0x80, 0x7F), (0x90, 0x90)):
        expect = (min(a, b, key=s8), max(a, b, key=s8), min(a, b), max(a, b))
        for op in range(4):
            dut.A.value, dut.B.value, dut.Op.value = a, b, op
            await settle()
            check(STEP, f"{NAMES[op]} of 0x{a:02X} and 0x{b:02X}", read(dut.Y), expect[op],
                  True)
