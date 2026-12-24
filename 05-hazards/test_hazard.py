# Tests for Exercise 5, Steps 1 to 3: the forwarding logic on its own.
#
# The hazard unit is combinational: the test sets the register numbers and write
# enables of the instructions in E, M and W and reads ForwardAE and ForwardBE.

import cocotb
from hipvpkg import FWD_MEM, FWD_RF, FWD_WB
from tbutil import check, read, settle

NAME = {FWD_RF: "FWD_RF", FWD_WB: "FWD_WB", FWD_MEM: "FWD_MEM"}


async def expect(dut, step, rs1e, rs2e, rdm, wm, rdw, ww, exp_a, exp_b):
    dut.Rs1E.value, dut.Rs2E.value = rs1e, rs2e
    dut.RdM.value, dut.RegWriteM.value = rdm, wm
    dut.RdW.value, dut.RegWriteW.value = rdw, ww
    await settle()
    where = (f"(Rs1E=x{rs1e}, Rs2E=x{rs2e}; M writes {f'x{rdm}' if wm else 'nothing'}, "
             f"W writes {f'x{rdw}' if ww else 'nothing'})")
    for sig, exp in (("ForwardAE", exp_a), ("ForwardBE", exp_b)):
        got = read(getattr(dut, sig))
        if got != exp:
            raise AssertionError(f"{'Step %s' % step}: {sig} {where}: expected {NAME[exp]}, "
                                 f"got {NAME.get(got, got)}")


@cocotb.test()
async def test_no_dependency(dut):
    """No register matches: both operands come from the register file (given)."""
    await expect(dut, 1, 1, 2, 3, 1, 4, 1, FWD_RF, FWD_RF)


@cocotb.test()
async def test_forward_from_m(dut):
    """The instruction in M writes rs1 or rs2: forward from M."""
    await expect(dut, 1, 3, 2, 3, 1, 4, 0, FWD_MEM, FWD_RF)
    await expect(dut, 1, 1, 3, 3, 1, 4, 0, FWD_RF, FWD_MEM)
    await expect(dut, 1, 7, 7, 7, 1, 4, 0, FWD_MEM, FWD_MEM)
    await expect(dut, 1, 3, 3, 3, 0, 4, 0, FWD_RF, FWD_RF)    # M does not write


@cocotb.test()
async def test_forward_from_w(dut):
    """The instruction in W writes rs1 or rs2: forward from W."""
    await expect(dut, 2, 4, 2, 3, 1, 4, 1, FWD_WB, FWD_RF)
    await expect(dut, 2, 1, 4, 3, 1, 4, 1, FWD_RF, FWD_WB)
    await expect(dut, 2, 4, 3, 3, 1, 4, 1, FWD_WB, FWD_MEM)
    await expect(dut, 2, 4, 4, 3, 1, 4, 0, FWD_RF, FWD_RF)    # W does not write


@cocotb.test()
async def test_m_has_priority(dut):
    """M and W both write the register: M holds the newer value."""
    await expect(dut, 2, 5, 5, 5, 1, 5, 1, FWD_MEM, FWD_MEM)
    await expect(dut, 2, 5, 5, 5, 0, 5, 1, FWD_WB, FWD_WB)    # only W writes


@cocotb.test()
async def test_x0_never_forwarded(dut):
    """An instruction may name x0 as rd; x0 still reads 0."""
    await expect(dut, 3, 0, 0, 0, 1, 4, 1, FWD_RF, FWD_RF)
    await expect(dut, 3, 0, 0, 3, 1, 0, 1, FWD_RF, FWD_RF)
    await expect(dut, 3, 0, 4, 0, 1, 4, 1, FWD_RF, FWD_WB)
