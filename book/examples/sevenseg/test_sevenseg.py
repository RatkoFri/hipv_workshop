# Test for the book example sevenseg (chapter 1).

import cocotb
from tbutil import check, read, settle

STEP = "sevenseg"
SEG = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07,
       0x7F, 0x6F, 0x77, 0x7C, 0x39, 0x5E, 0x79, 0x71]


@cocotb.test()
async def test_digits(dut):
    """Every digit, with and without Blank."""
    for blank in (0, 1):
        for digit in range(16):
            dut.Digit.value, dut.Blank.value = digit, blank
            await settle()
            check(STEP, f"Seg for digit {digit:X}, Blank={blank}", read(dut.Seg),
                  0 if blank else SEG[digit])
            check(STEP, f"Dot for digit {digit:X}, Blank={blank}", read(dut.Dot),
                  int(not blank and digit > 9))
