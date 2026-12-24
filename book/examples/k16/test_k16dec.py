# Test for the book example k16dec (chapter 7).

import cocotb
from tbutil import check, read, settle

STEP = "k16"


@cocotb.test()
async def test_dec(dut):
    """Each opcode gives its row of the decode table; others are nops."""
    rows = {0: (1, None, 0, 0, 0), 1: (1, 0, 1, 0, 0), 2: (1, 0, 1, 0, 1),
            3: (0, 1, 1, 1, None)}
    names = ("RegWrite", "ImmSel", "SrcB", "MemWrite", "ResultSel")
    for op in range(16):
        dut.Op.value = op
        await settle()
        row = rows.get(op, (0, None, None, 0, None))
        for name, want in zip(names, row):
            if want is not None:
                check(STEP, f"{name} for opcode {op:04b}", read(getattr(dut, name)), want)
