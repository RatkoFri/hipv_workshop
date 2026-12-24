# Test for the book example pipe3 (chapter 3).
#
# A source offers numbers 0, 1, 2, ... with a random valid, a sink takes them with
# a random ready. Every number must arrive once, in order, and an item that is
# offered but not taken must stay unchanged.

import random

import cocotb
from cocotb.triggers import FallingEdge, RisingEdge
from tbutil import check, read, settle, start_clock_and_reset

STEP = "pipe3"


@cocotb.test()
async def test_random_handshake(dut):
    """1000 cycles of random valid and ready: no item lost, doubled or changed."""
    random.seed(3)
    dut.ValidIn.value, dut.DataIn.value, dut.ReadyIn.value = 0, 0, 0
    await start_clock_and_reset(dut)
    sent = received = 0
    held = None                      # an output item that was offered but not taken
    for cycle in range(1000):
        valid_in = 1 if random.random() < 0.6 else 0
        dut.ValidIn.value, dut.DataIn.value = valid_in, sent & 0xFF
        dut.ReadyIn.value = 1 if random.random() < 0.5 else 0
        await settle()
        accept_in = valid_in and read(dut.ReadyOut)
        valid_out, ready_out = read(dut.ValidOut), read(dut.ReadyIn)
        if valid_out:
            data = read(dut.DataOut)
            if held is not None:
                check(STEP, f"DataOut in cycle {cycle}, while waiting for ReadyIn", data, held)
            if ready_out:
                check(STEP, f"item number {received} at the output", data, received & 0xFF)
                received += 1
                held = None
            else:
                held = data
        await RisingEdge(dut.clk)
        if accept_in:
            sent += 1
        await FallingEdge(dut.clk)
    check(STEP, "items still inside the pipeline after 1000 cycles (at most 3)",
          min(sent - received, 4) <= 3, True)
