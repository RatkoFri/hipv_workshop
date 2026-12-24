# Tests for Exercise 1: the fetch controller ifuctrl on its own.
#
# The test plays the memory (ObiGntF, ObiRvalidF), Decode (ReadyD) and Execute
# (PCSrcE). It drives the inputs after a falling clock edge, checks the
# combinational outputs, and checks the state after the next rising edge.
# Each test belongs to one README step; the step is part of every message.

import cocotb
from tbutil import check, label, next_cycle, read, settle, start_clock_and_reset

REQUEST, WAIT_RESP, DONE = 0, 1, 2
NAMES = {REQUEST: "REQUEST", WAIT_RESP: "WAIT_RESP", DONE: "DONE"}
INPUTS = ("ObiGntF", "ObiRvalidF", "ReadyD", "PCSrcE")
OUTPUTS = ("ObiReqF", "PCEnF", "InstrEnF", "ValidF")


async def start(dut):
    for name in INPUTS:
        getattr(dut, name).value = 0
    # a slow clock leaves room to check several input combinations in one cycle
    await start_clock_and_reset(dut, period_ns=20)


async def drive(dut, **inputs):
    """Set all inputs (missing ones to 0) and let the outputs settle."""
    for name in INPUTS:
        getattr(dut, name).value = inputs.get(name, 0)
    await settle()


def inputs_text(inputs):
    on = [name for name in INPUTS if inputs.get(name, 0)]
    return " ".join(f"{name}=1" for name in on) if on else "all inputs 0"


def check_state(step, dut, expected, what):
    state = read(dut.State)
    assert state == expected, (
        f"{label(step)}: {what}: expected State={NAMES[expected]}, "
        f"got {NAMES.get(state, state)}"
    )


async def check_outputs(step, dut, state_name, inputs, expected):
    """Drive inputs, then compare every output named in expected."""
    await drive(dut, **inputs)
    for name, value in expected.items():
        check(step, f"{name} in {state_name} with {inputs_text(inputs)}",
              read(getattr(dut, name)), value)


async def go_to(dut, target):
    """From REQUEST, walk the FSM to target along the normal fetch path."""
    if target == REQUEST:
        return
    await drive(dut, ObiGntF=1)
    await next_cycle(dut)
    check_state("Step 1 first", dut, WAIT_RESP, "reaching WAIT_RESP from REQUEST with ObiGntF=1")
    if target == DONE:
        await drive(dut, ObiRvalidF=1)
        await next_cycle(dut)
        check_state("Step 1 first", dut, DONE, "reaching DONE from WAIT_RESP with ObiRvalidF=1")
    await drive(dut)


# ---------------------------------------------------------------------------
# Step 1: next-state logic, no redirect
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_reset_state(dut):
    """After reset the FSM is in REQUEST."""
    await start(dut)
    check_state("Step 1", dut, REQUEST, "State after reset")


@cocotb.test()
async def test_request_waits_for_grant(dut):
    """REQUEST holds until ObiGntF, then goes to WAIT_RESP."""
    await start(dut)
    for _ in range(3):
        await drive(dut, ReadyD=1)
        await next_cycle(dut)
        check_state("Step 1", dut, REQUEST, "an edge in REQUEST with ObiGntF=0")
    await drive(dut, ObiGntF=1)
    await next_cycle(dut)
    check_state("Step 1", dut, WAIT_RESP, "an edge in REQUEST with ObiGntF=1")


@cocotb.test()
async def test_wait_resp_waits_for_rvalid(dut):
    """WAIT_RESP holds until ObiRvalidF, then goes to DONE."""
    await start(dut)
    await go_to(dut, WAIT_RESP)
    for _ in range(3):
        await drive(dut, ReadyD=1)
        await next_cycle(dut)
        check_state("Step 1", dut, WAIT_RESP, "an edge in WAIT_RESP with ObiRvalidF=0")
    await drive(dut, ObiRvalidF=1)
    await next_cycle(dut)
    check_state("Step 1", dut, DONE, "an edge in WAIT_RESP with ObiRvalidF=1")


@cocotb.test()
async def test_done_waits_for_ready(dut):
    """DONE holds while Decode is busy (ReadyD=0), then goes to REQUEST."""
    await start(dut)
    await go_to(dut, DONE)
    for _ in range(3):
        await drive(dut)
        await next_cycle(dut)
        check_state("Step 1", dut, DONE, "an edge in DONE with ReadyD=0")
    await drive(dut, ReadyD=1)
    await next_cycle(dut)
    check_state("Step 1", dut, REQUEST, "an edge in DONE with ReadyD=1")


# ---------------------------------------------------------------------------
# Step 2: outputs, no redirect
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_outputs_in_request(dut):
    """REQUEST: only ObiReqF is high."""
    await start(dut)
    for gnt in (0, 1):
        for ready in (0, 1):
            await check_outputs("Step 2", dut, "REQUEST", {"ObiGntF": gnt, "ReadyD": ready},
                                {"ObiReqF": 1, "ValidF": 0, "PCEnF": 0, "InstrEnF": 0})


@cocotb.test()
async def test_outputs_in_wait_resp(dut):
    """WAIT_RESP: InstrEnF follows ObiRvalidF; nothing else is high."""
    await start(dut)
    await go_to(dut, WAIT_RESP)
    for rvalid in (0, 1):
        for ready in (0, 1):
            await check_outputs("Step 2", dut, "WAIT_RESP", {"ObiRvalidF": rvalid, "ReadyD": ready},
                                {"InstrEnF": rvalid, "ObiReqF": 0, "ValidF": 0, "PCEnF": 0})


@cocotb.test()
async def test_outputs_in_done(dut):
    """DONE: ValidF is high; PCEnF follows ReadyD."""
    await start(dut)
    await go_to(dut, DONE)
    for ready in (0, 1):
        await check_outputs("Step 2", dut, "DONE", {"ReadyD": ready},
                            {"ValidF": 1, "PCEnF": ready, "ObiReqF": 0, "InstrEnF": 0})


# ---------------------------------------------------------------------------
# Step 3: a redirect while no response is on its way
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_redirect_loads_pc(dut):
    """PCSrcE raises PCEnF at once, in every state."""
    await start(dut)
    for state in (REQUEST, WAIT_RESP, DONE):
        if state != REQUEST:
            await go_to(dut, state)
        await check_outputs("Step 3", dut, NAMES[state], {"PCSrcE": 1}, {"PCEnF": 1})
        await drive(dut)                    # drop PCSrcE before the clock edge
        if state == WAIT_RESP:              # finish this fetch, back to REQUEST
            await drive(dut, ObiRvalidF=1)
            await next_cycle(dut)
            await drive(dut, ReadyD=1)
            await next_cycle(dut)
            await drive(dut)
            check_state("Step 1 first", dut, REQUEST, "back to REQUEST after a normal fetch")


@cocotb.test()
async def test_redirect_in_done(dut):
    """DONE with PCSrcE: no ValidF, PCEnF high, next state REQUEST."""
    await start(dut)
    await go_to(dut, DONE)
    await check_outputs("Step 3", dut, "DONE", {"PCSrcE": 1, "ReadyD": 1}, {"ValidF": 0, "PCEnF": 1})
    await check_outputs("Step 3", dut, "DONE", {"PCSrcE": 1}, {"ValidF": 0, "PCEnF": 1})
    await next_cycle(dut)
    check_state("Step 3", dut, REQUEST, "an edge in DONE with PCSrcE=1 and ReadyD=0")


@cocotb.test()
async def test_redirect_in_request(dut):
    """REQUEST with PCSrcE and no grant: stay in REQUEST, then fetch normally."""
    await start(dut)
    await check_outputs("Step 3", dut, "REQUEST", {"PCSrcE": 1}, {"PCEnF": 1, "ObiReqF": 1, "ValidF": 0})
    await next_cycle(dut)
    check_state("Step 3", dut, REQUEST, "an edge in REQUEST with PCSrcE=1 and ObiGntF=0")
    await go_to(dut, DONE)
    await check_outputs("Step 3", dut, "DONE", {}, {"ValidF": 1})


# ---------------------------------------------------------------------------
# Challenge: a redirect while a response is on its way (DiscardF)
# ---------------------------------------------------------------------------

def check_discard(dut, expected, what):
    check("Challenge", f"DiscardF {what}", read(dut.DiscardF), expected)


async def fetch_normally(dut):
    """After a dropped response, the next fetch must work as usual."""
    await go_to(dut, WAIT_RESP)
    await check_outputs("Challenge", dut, "WAIT_RESP after the stale response",
                        {"ObiRvalidF": 1}, {"InstrEnF": 1})
    await next_cycle(dut)
    check_state("Challenge", dut, DONE, "the fetch after the stale response")


@cocotb.test()
async def test_redirect_at_grant(dut):
    """PCSrcE in the cycle of the grant: the response that follows is stale."""
    await start(dut)
    await check_outputs("Challenge", dut, "REQUEST", {"ObiGntF": 1, "PCSrcE": 1}, {"PCEnF": 1})
    await next_cycle(dut)
    check_state("Challenge", dut, WAIT_RESP, "an edge in REQUEST with ObiGntF=1 and PCSrcE=1")
    check_discard(dut, 1, "after a redirect in the cycle of the grant")
    await check_outputs("Challenge", dut, "WAIT_RESP with DiscardF=1", {"ObiRvalidF": 1},
                        {"InstrEnF": 0, "ValidF": 0})
    await next_cycle(dut)
    check_state("Challenge", dut, REQUEST, "an edge in WAIT_RESP with a stale response")
    check_discard(dut, 0, "after the stale response arrived")
    await fetch_normally(dut)


@cocotb.test()
async def test_redirect_in_wait_resp(dut):
    """PCSrcE in WAIT_RESP before the response: remember it until the response comes."""
    await start(dut)
    await go_to(dut, WAIT_RESP)
    await drive(dut, PCSrcE=1)
    await next_cycle(dut)
    check_state("Challenge", dut, WAIT_RESP, "an edge in WAIT_RESP with PCSrcE=1, no response")
    check_discard(dut, 1, "after a redirect in WAIT_RESP")
    for _ in range(2):
        await drive(dut)
        await next_cycle(dut)
        check_discard(dut, 1, "while the stale response is still on its way")
    await check_outputs("Challenge", dut, "WAIT_RESP with DiscardF=1", {"ObiRvalidF": 1},
                        {"InstrEnF": 0, "ValidF": 0})
    await next_cycle(dut)
    check_state("Challenge", dut, REQUEST, "an edge in WAIT_RESP with a stale response")
    check_discard(dut, 0, "after the stale response arrived")
    await fetch_normally(dut)


@cocotb.test()
async def test_redirect_with_response(dut):
    """PCSrcE in the cycle the response arrives: drop it at once, no flag needed."""
    await start(dut)
    await go_to(dut, WAIT_RESP)
    await check_outputs("Challenge", dut, "WAIT_RESP", {"ObiRvalidF": 1, "PCSrcE": 1},
                        {"InstrEnF": 0, "PCEnF": 1, "ValidF": 0})
    await next_cycle(dut)
    check_state("Challenge", dut, REQUEST, "an edge in WAIT_RESP with ObiRvalidF=1, PCSrcE=1")
    check_discard(dut, 0, "after a response that was dropped at once")
    await fetch_normally(dut)
