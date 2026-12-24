# Tests for Exercise 3, Step 3: the branch comparator.

import cocotb
from rv32i import m32
from tbutil import check, read, settle

F3 = {"beq": 0b000, "bne": 0b001, "blt": 0b100, "bge": 0b101, "bltu": 0b110, "bgeu": 0b111}
NEG5, POS3 = m32(-5), 3


async def check_cases(dut, cases):
    for name, a, b, taken in cases:
        dut.A.value, dut.B.value, dut.Funct3E.value = a, b, F3[name]
        await settle()
        check(3, f"TakenE for {name} with A=0x{a:08X}, B=0x{b:08X}", read(dut.TakenE), taken)


@cocotb.test()
async def test_equal(dut):
    """beq and bne."""
    await check_cases(dut, [("beq", 7, 7, 1), ("beq", 7, 8, 0), ("beq", NEG5, NEG5, 1),
                            ("bne", 7, 8, 1), ("bne", 7, 7, 0)])


@cocotb.test()
async def test_signed(dut):
    """blt and bge compare as signed numbers: -5 < 3."""
    await check_cases(dut, [("blt", NEG5, POS3, 1), ("blt", POS3, NEG5, 0), ("blt", 3, 3, 0),
                            ("bge", POS3, NEG5, 1), ("bge", NEG5, POS3, 0), ("bge", 3, 3, 1)])


@cocotb.test()
async def test_unsigned(dut):
    """bltu and bgeu compare as unsigned numbers: 0xFFFFFFFB > 3."""
    await check_cases(dut, [("bltu", POS3, NEG5, 1), ("bltu", NEG5, POS3, 0),
                            ("bltu", 3, 3, 0), ("bgeu", NEG5, POS3, 1),
                            ("bgeu", POS3, NEG5, 0), ("bgeu", 3, 3, 1)])


@cocotb.test()
async def test_reserved_never_taken(dut):
    """funct3 = 010 and 011 are not branches: never taken."""
    for f3 in (0b010, 0b011):
        for a, b in ((7, 7), (NEG5, POS3), (POS3, NEG5)):
            dut.A.value, dut.B.value, dut.Funct3E.value = a, b, f3
            await settle()
            check(3, f"TakenE for reserved funct3={f3:03b}, A=0x{a:08X}, B=0x{b:08X}",
                  read(dut.TakenE), 0)
