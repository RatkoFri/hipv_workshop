# Tests for Exercise 6: the whole core, built from your modules of Exercises 1-5
# and your hipv_core.sv.
#
# Based on hipv/tb/core/test_hipv_core.py; the programs and checks are the same,
# the messages name the README step. A failure can also come from one of your
# earlier modules: run `make USE_REF=earlier` to test hipv_core.sv alone.
#
# Programs are built with the encoders in tb/common/rv32i.py and end
# in a spin loop (jal x0, 0); each test runs a fixed cycle budget and
# then checks the data-memory contents.

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge

from obi import obi_slave
from tbutil import check
from rv32i import (NOP, m32, program, li, addi, add, sub, lw, lh, lhu, lb, lbu,
                   sw, sh, sb, beq, bne, blt, jal, jalr, lui, auipc)

SPIN = jal(0, 0)  # jump-to-self


def mem(step, dmem, addr, expected, what):
    check(step, f"mem[0x{addr:X}] ({what})", dmem.get(addr, 0), m32(expected), as_hex=True)


async def run_program(dut, imem, dmem, cycles, gnt_delay=0, rvalid_delay=1,
                      dmem_delay=None):
    """Run a program; dmem_delay = (gnt, rvalid) gives the data memory its
    own timing, otherwise both memories use gnt_delay/rvalid_delay."""
    dgnt, drvalid = dmem_delay if dmem_delay else (gnt_delay, rvalid_delay)
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    cocotb.start_soon(obi_slave(
        dut.clk, imem, dut.ObiIReq, dut.ObiIGnt, dut.ObiIAddr,
        dut.ObiIRvalid, dut.ObiIRdata, default=NOP,
        gnt_delay=gnt_delay, rvalid_delay=rvalid_delay))
    cocotb.start_soon(obi_slave(
        dut.clk, dmem, dut.ObiDReq, dut.ObiDGnt, dut.ObiDAddr,
        dut.ObiDRvalid, dut.ObiDRdata, we=dut.ObiDWe, be=dut.ObiDBe,
        wdata=dut.ObiDWdata, gnt_delay=dgnt, rvalid_delay=drvalid))
    dut.reset.value = 1
    for _ in range(2):
        await RisingEdge(dut.clk)
    dut.reset.value = 0
    for _ in range(cycles):
        await RisingEdge(dut.clk)


@cocotb.test()
async def test_arith_forwarding(dut):
    """Back-to-back dependent arithmetic exercises the forwarding paths."""
    dmem = {}
    imem = program([
        addi(1, 0, 5),      # x1 = 5
        addi(2, 0, 7),      # x2 = 7
        add(3, 1, 2),       # x3 = 12   (E->E distance 2, W fwd)
        sub(4, 3, 1),       # x4 = 7    (immediate dependence)
        add(5, 4, 4),       # x5 = 14
        sw(3, 0, 0),        # mem[0] = 12
        sw(4, 4, 0),        # mem[4] = 7
        sw(5, 8, 0),        # mem[8] = 14
        SPIN,
    ])
    await run_program(dut, imem, dmem, 200)
    mem(1, dmem, 0, 12, "x3 = x1 + x2")
    mem(1, dmem, 4, 7, "x4 = x3 - x1")
    mem(1, dmem, 8, 14, "x5 = x4 + x4")


@cocotb.test()
async def test_load_use(dut):
    """A load immediately followed by a use of the loaded value."""
    dmem = {0x40: 100}
    imem = program([
        addi(1, 0, 0x40),   # x1 = 0x40
        lw(2, 0, 1),        # x2 = mem[0x40] = 100
        addi(3, 2, 1),      # x3 = 101   (load-use dependence)
        sw(3, 4, 1),        # mem[0x44] = 101
        SPIN,
    ])
    await run_program(dut, imem, dmem, 200)
    mem(3, dmem, 0x44, 101, "x3 = x2 + 1 right after lw x2: load data forwarded from M")


@cocotb.test()
async def test_branch_loop(dut):
    """Sum 1..5 with a bne loop: mem[0] = 15."""
    dmem = {}
    imem = program([
        addi(1, 0, 0),      # x1 = sum
        addi(2, 0, 1),      # x2 = i
        addi(3, 0, 6),      # x3 = limit
        add(1, 1, 2),       # loop: sum += i
        addi(2, 2, 1),      # i++
        bne(2, 3, -8),      # while i != 6
        sw(1, 0, 0),        # mem[0] = 15
        SPIN,
    ])
    await run_program(dut, imem, dmem, 400)
    mem(2, dmem, 0, 15, "sum 1..5 with a bne loop: the taken bne must redirect Fetch")


@cocotb.test()
async def test_branch_not_taken(dut):
    """A not-taken branch must not disturb the instruction stream."""
    dmem = {}
    imem = program([
        addi(1, 0, 1),      # x1 = 1
        addi(2, 0, 2),      # x2 = 2
        beq(1, 2, 12),      # not taken
        blt(2, 1, 12),      # not taken
        sw(2, 0, 0),        # mem[0] = 2
        SPIN,
    ])
    await run_program(dut, imem, dmem, 200)
    mem(1, dmem, 0, 2, "x2 after two branches that are not taken")


@cocotb.test()
async def test_call_return(dut):
    """jal/jalr call and return: mem[0] = 42."""
    dmem = {}
    imem = program([
        jal(1, 0x10),       # 0x00: call func at 0x10
        sw(9, 0, 0),        # 0x04: after return: mem[0] = x9
        SPIN,               # 0x08:
        NOP,                # 0x0c:
        addi(9, 0, 42),     # 0x10: func: x9 = 42
        jalr(0, 1, 0),      # 0x14: return to x1 (= 0x04)
    ])
    await run_program(dut, imem, dmem, 300)
    mem(2, dmem, 0, 42, "x9 after a jal call and a jalr return")


@cocotb.test()
async def test_lui_auipc(dut):
    """lui/auipc build addresses and constants."""
    dmem = {}
    imem = program([
        lui(1, 0x12345),    # x1 = 0x12345000
        addi(1, 1, 0x678),  # x1 = 0x12345678
        auipc(2, 0),        # x2 = PC of this instruction (0x8)
        sw(1, 0, 0),        # mem[0] = 0x12345678
        sw(2, 4, 0),        # mem[4] = 0x8
        SPIN,
    ])
    await run_program(dut, imem, dmem, 200)
    mem(1, dmem, 0, 0x12345678, "x1 = lui 0x12345 + 0x678")
    mem(1, dmem, 4, 0x8, "x2 = auipc 0 at PC 0x8")


@cocotb.test()
async def test_byte_half_access(dut):
    """sb/sh/lb/lbu/lh/lhu with sign extension through memory."""
    dmem = {0x20: 0x00000000}
    imem = program([
        addi(1, 0, 0x20),   # base
        addi(2, 0, -1),     # x2 = 0xFFFFFFFF
        sb(2, 1, 1),        # mem byte at 0x21 = 0xFF
        sh(2, 4, 1),        # mem half at 0x24 = 0xFFFF
        lb(3, 1, 1),        # x3 = sign-extended 0xFF = -1
        lbu(4, 1, 1),       # x4 = 0xFF
        lh(5, 4, 1),        # x5 = -1
        lhu(6, 4, 1),       # x6 = 0xFFFF
        sw(3, 8, 1),        # mem[0x28] = 0xFFFFFFFF
        sw(4, 12, 1),       # mem[0x2c] = 0xFF
        sw(5, 16, 1),       # mem[0x30] = 0xFFFFFFFF
        sw(6, 20, 1),       # mem[0x34] = 0xFFFF
        SPIN,
    ])
    await run_program(dut, imem, dmem, 500)
    mem(1, dmem, 0x20, 0x0000FF00, "sb 0xFF to 0x21")
    mem(1, dmem, 0x24, 0x0000FFFF, "sh 0xFFFF to 0x24")
    mem(1, dmem, 0x28, -1, "lb of 0xFF: sign extension")
    mem(1, dmem, 0x2C, 0xFF, "lbu of 0xFF: zero extension")
    mem(1, dmem, 0x30, -1, "lh of 0xFFFF: sign extension")
    mem(1, dmem, 0x34, 0xFFFF, "lhu of 0xFFFF: zero extension")


@cocotb.test()
async def test_slow_memories(dut):
    """The same branch loop with slow instruction and data memories."""
    dmem = {}
    imem = program([
        addi(1, 0, 0),
        addi(2, 0, 1),
        addi(3, 0, 4),
        add(1, 1, 2),       # loop: sum += i
        addi(2, 2, 1),
        bne(2, 3, -8),      # sum 1..3 = 6
        sw(1, 0, 0),
        SPIN,
    ])
    await run_program(dut, imem, dmem, 900, gnt_delay=1, rvalid_delay=2)
    mem(2, dmem, 0, 6, "sum 1..3 with a bne loop and slow memories")


@cocotb.test()
@cocotb.parametrize(dmem_delay=[(0, 1), (1, 2), (3, 4), (5, 6)])
async def test_forward_while_stalled(dut, dmem_delay):
    """A forwarded operand survives its producer retiring while E stalls.

    The slow load makes the next three instructions bunch up. Then the
    producer (addi) reaches W while the store holds M, so the add waits
    in E; the producer retires before the add leaves E. Without the
    operand refresh in the IEU, the add would use the stale x1 it read
    in Decode.
    """
    value = 0x100 + 16 * dmem_delay[0] + dmem_delay[1]
    dmem = {0x100: 5}
    imem = program(li(1, 0x5A5) + li(10, 0x100) + [
        lw(5, 0, 10),               # slow load: the next instructions bunch up
        addi(1, 0, value),          # producer
        sw(5, 4, 10),               # slow store: holds M while addi retires
        add(3, 1, 0),               # consumer, needs the forwarded x1
        sw(3, 8, 10),
        SPIN,
    ])
    await run_program(dut, imem, dmem, 500, dmem_delay=dmem_delay)
    mem(3, dmem, 0x108, value, f"add after a stalled store, data memory delay {dmem_delay}")


@cocotb.test()
async def test_redirect_flushes_decode(dut):
    """A jump that waits behind a slow load must flush the instruction in Decode.

    New in this exercise. While the jal waits in E for the load, the next
    instruction (wrong path) is fetched and waits in Decode. The redirect must
    remove it; otherwise it executes and x6 becomes 1.
    Reset does not clear the register file, so the program sets x6 first.
    """
    dmem = {0x100: 5}
    imem = program([
        addi(6, 0, 2),          # 0x00  x6 = 2
        addi(10, 0, 0x100),     # 0x04
        lw(5, 0, 10),           # 0x08  slow load: the jal waits in E
        jal(0, 8),              # 0x0C  jump to 0x14
        addi(6, 0, 1),          # 0x10  wrong path, waits in Decode
        sw(6, 4, 10),           # 0x14  mem[0x104] = x6
        sw(5, 8, 10),           # 0x18  mem[0x108] = x5
        SPIN,
    ])
    await run_program(dut, imem, dmem, 300, dmem_delay=(3, 4))
    mem(2, dmem, 0x104, 2, "x6: the addi x6, x0, 1 after a taken jal must not execute")
    mem(2, dmem, 0x108, 5, "x5 loaded before the jal")
