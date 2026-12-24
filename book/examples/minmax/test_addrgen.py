# Test for the book example addrgen (chapter 8).

import itertools

import cocotb
from tbutil import check, read, settle

STEP = "addrgen"


@cocotb.test()
async def test_addr(dut):
    """The adder adds the selected operands, modulo 2^16."""
    pc, base, off, index = 0x0100, 0xF000, 0x0024, 0x1003
    dut.PC.value, dut.Base.value, dut.Off.value, dut.Index.value = pc, base, off, index
    for use_pc, use_off in itertools.product((0, 1), repeat=2):
        dut.UsePC.value, dut.UseOff.value = use_pc, use_off
        await settle()
        want = ((pc if use_pc else base) + (off if use_off else index)) & 0xFFFF
        check(STEP, f"Addr with UsePC={use_pc}, UseOff={use_off}", read(dut.Addr), want,
              True)


@cocotb.test()
async def test_fire(dut):
    """Fire only when Valid, Ready and Hit are all 1."""
    for valid, ready, hit in itertools.product((0, 1), repeat=3):
        dut.Valid.value, dut.Ready.value, dut.Hit.value = valid, ready, hit
        await settle()
        check(STEP, f"Fire with Valid={valid}, Ready={ready}, Hit={hit}", read(dut.Fire),
              valid & ready & hit)
