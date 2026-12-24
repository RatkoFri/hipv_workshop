# Tests for Exercise 5: your hazard unit in the reference core.
#
# Every other module of hipv_core comes from hipv/rtl. The programs are built with
# the encoders in hipv/tb/common/rv32i.py; each ends in a spin loop (jal x0, 0),
# runs for a fixed number of cycles, and then the data memory is checked.
# The first five are from hipv/tb/core/test_hipv_core.py; test_x0_write and
# test_waveform_program are new. test_waveform_program is the program of Part 2.

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge
from obi import obi_slave
from rv32i import NOP, add, addi, bne, li, lw, m32, program, sub, sw
from tbutil import check

SPIN = 0x0000006F  # jal x0, 0: jump to self


async def run_program(dut, imem, dmem, cycles, dmem_delay=(0, 1)):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    cocotb.start_soon(obi_slave(
        dut.clk, imem, dut.ObiIReq, dut.ObiIGnt, dut.ObiIAddr,
        dut.ObiIRvalid, dut.ObiIRdata, default=NOP))
    cocotb.start_soon(obi_slave(
        dut.clk, dmem, dut.ObiDReq, dut.ObiDGnt, dut.ObiDAddr,
        dut.ObiDRvalid, dut.ObiDRdata, we=dut.ObiDWe, be=dut.ObiDBe,
        wdata=dut.ObiDWdata, gnt_delay=dmem_delay[0], rvalid_delay=dmem_delay[1]))
    dut.reset.value = 1
    for _ in range(2):
        await RisingEdge(dut.clk)
    dut.reset.value = 0
    for _ in range(cycles):
        await RisingEdge(dut.clk)


def mem(step, dmem, addr, expected, what):
    check(step, f"mem[0x{addr:X}] ({what})", dmem.get(addr, 0), m32(expected), as_hex=True)


@cocotb.test()
async def test_arith_forwarding(dut):
    """Back-to-back dependent arithmetic uses both forwarding paths."""
    dmem = {}
    imem = program([
        addi(1, 0, 5),      # x1 = 5
        addi(2, 0, 7),      # x2 = 7
        add(3, 1, 2),       # x3 = 12   x1 from W, x2 from M
        sub(4, 3, 1),       # x4 = 7    x3 from M
        add(5, 4, 4),       # x5 = 14   x4 from M on both operands
        sw(3, 0, 0),
        sw(4, 4, 0),
        sw(5, 8, 0),
        SPIN,
    ])
    await run_program(dut, imem, dmem, 200)
    mem(2, dmem, 0, 12, "x3 = x1 + x2, x1 forwarded from W, x2 from M")
    mem(1, dmem, 4, 7, "x4 = x3 - x1, x3 forwarded from M")
    mem(1, dmem, 8, 14, "x5 = x4 + x4, x4 forwarded from M on both operands")


@cocotb.test()
async def test_load_use(dut):
    """A load immediately followed by a use of the loaded value."""
    dmem = {0x40: 100}
    imem = program([
        addi(1, 0, 0x40),
        lw(2, 0, 1),        # x2 = 100
        addi(3, 2, 1),      # x3 = 101, x2 forwarded from M once the load is done
        sw(3, 4, 1),
        SPIN,
    ])
    await run_program(dut, imem, dmem, 200)
    mem(1, dmem, 0x44, 101, "x3 = x2 + 1 right after lw x2")


@cocotb.test()
async def test_branch_loop(dut):
    """Sum 1..5 with a bne loop: the branch compares forwarded operands."""
    dmem = {}
    imem = program([
        addi(1, 0, 0),
        addi(2, 0, 1),
        addi(3, 0, 6),
        add(1, 1, 2),       # loop: sum += i
        addi(2, 2, 1),      # i++
        bne(2, 3, -8),      # while i != 6, i from M
        sw(1, 0, 0),
        SPIN,
    ])
    await run_program(dut, imem, dmem, 400)
    mem(2, dmem, 0, 15, "sum 1..5 with a bne loop")


@cocotb.test()
@cocotb.parametrize(dmem_delay=[(0, 1), (3, 4)])
async def test_forward_while_stalled(dut, dmem_delay):
    """A forwarded operand survives its producer retiring while E stalls."""
    value = 0x100 + 16 * dmem_delay[0] + dmem_delay[1]
    dmem = {0x100: 5}
    imem = program(li(1, 0x5A5) + li(10, 0x100) + [
        lw(5, 0, 10),       # slow load: the next instructions bunch up
        addi(1, 0, value),  # producer
        sw(5, 4, 10),       # slow store: holds M while addi retires
        add(3, 1, 0),       # consumer, needs the forwarded x1
        sw(3, 8, 10),
        SPIN,
    ])
    await run_program(dut, imem, dmem, 500, dmem_delay=dmem_delay)
    mem(2, dmem, 0x108, value, f"add after a stalled store, data memory delay {dmem_delay}")


@cocotb.test()
async def test_x0_write(dut):
    """An instruction may write x0; a later read of x0 still gives 0."""
    dmem = {}
    imem = program([
        addi(1, 0, 9),      # x1 = 9
        addi(0, 1, 5),      # writes x0: no effect
        add(2, 0, 1),       # x2 = x0 + x1 = 9, x0 must not come from M
        addi(0, 1, 6),      # writes x0: no effect
        NOP,
        add(3, 1, 0),       # x3 = x1 + x0 = 9, x0 must not come from W
        sw(2, 0, 0),
        sw(3, 4, 0),
        SPIN,
    ])
    await run_program(dut, imem, dmem, 200)
    mem(3, dmem, 0, 9, "x2 = x0 + x1 right after addi x0, x1, 5")
    mem(3, dmem, 4, 9, "x3 = x1 + x0 two instructions after addi x0, x1, 6")


# The program of Part 2. With a slow data memory the instructions behind the load
# bunch up, and both forwarding paths are used.
WAVEFORM_PROGRAM = li(1, 0x5A5) + li(10, 0x100) + [
    lw(5, 0, 10),           # 0x10  x5 = mem[0x100] = 5, slow
    addi(1, 0, 0x134),      # 0x14  x1 = 0x134
    sw(5, 4, 10),           # 0x18  mem[0x104] = x5, slow
    add(3, 1, 0),           # 0x1C  x3 = x1
    sw(3, 8, 10),           # 0x20  mem[0x108] = x3
    SPIN,                   # 0x24
]


@cocotb.test()
async def test_waveform_program(dut):
    """The program of Part 2, with a slow data memory (grant 3, response 4 cycles)."""
    dmem = {0x100: 5}
    await run_program(dut, program(WAVEFORM_PROGRAM), dmem, 60, dmem_delay=(3, 4))
    mem(2, dmem, 0x104, 5, "sw x5 of the Part 2 program, right after lw x5")
    mem(2, dmem, 0x108, 0x134, "sw x3 of the Part 2 program")
