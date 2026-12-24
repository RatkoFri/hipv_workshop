# Simple OBI master driver for slave-unit testbenches.
#
# Drives one transaction on a DUT slave port with the project signal
# names (ObiReq/ObiGnt/ObiAddr/ObiWe/ObiBe/ObiWdata/ObiRvalid/ObiRdata).
# Complements obi.py, which models the *slave* side.

from cocotb.triggers import RisingEdge, FallingEdge, Timer


async def _request(dut, timeout):
    """Hold Req until exactly one rising edge sees Req & Gnt, then drop it.

    OBI accepts a request on every rising edge where Req & Gnt are both
    high, so Req must go low right after the first accepting edge, or the
    slave takes the same request again. Gnt is sampled in the low clock
    phase, after the request has settled; it is the value the slave
    presents at the next rising edge.
    """
    dut.ObiReq.value = 1
    for _ in range(timeout):
        if dut.clk.value:                   # high phase: wait for the low one
            await FallingEdge(dut.clk)
        await Timer(1, unit="ns")
        gnt = bool(dut.ObiGnt.value)
        await RisingEdge(dut.clk)
        if gnt:                             # accepted on this edge
            dut.ObiReq.value = 0
            return True
    dut.ObiReq.value = 0
    return False


async def _response(dut, timeout):
    """Wait for the Rvalid that belongs to the request just accepted."""
    for _ in range(timeout):
        await FallingEdge(dut.clk)
        await Timer(1, unit="ns")
        if dut.ObiRvalid.value:
            return True
    return False


async def obi_write(dut, addr, data, be=0xF, timeout=20):
    dut.ObiAddr.value = addr
    dut.ObiWe.value = 1
    dut.ObiBe.value = be
    dut.ObiWdata.value = data
    if not await _request(dut, timeout):
        raise AssertionError(f"no grant for write {hex(addr)}")
    dut.ObiWe.value = 0
    if not await _response(dut, timeout):
        raise AssertionError(f"no response for write {hex(addr)}")


async def obi_read(dut, addr, timeout=20):
    dut.ObiAddr.value = addr
    dut.ObiWe.value = 0
    dut.ObiBe.value = 0xF
    if not await _request(dut, timeout):
        raise AssertionError(f"no grant for read {hex(addr)}")
    if not await _response(dut, timeout):
        raise AssertionError(f"no response for read {hex(addr)}")
    return int(dut.ObiRdata.value)


async def obi_check_protocol(dut, addr, n=3):
    """OBI rules for an always-ready, one-cycle-response slave.

    - No request: no response, whatever Gnt does.
    - n back-to-back requests (Req held high, one per cycle): exactly
      one Rvalid per accepted request, each one cycle after its grant.
    Leaves the bus idle.
    """
    dut.ObiReq.value = 0
    dut.ObiWe.value = 0
    dut.ObiBe.value = 0xF
    dut.ObiAddr.value = addr
    for _ in range(3):
        await FallingEdge(dut.clk)
        assert not dut.ObiRvalid.value, "Rvalid without a request"

    accepted = 0
    responses = 0
    dut.ObiReq.value = 1
    for _ in range(n):
        await FallingEdge(dut.clk)
        await Timer(1, unit="ns")
        if dut.ObiGnt.value:
            accepted += 1
        if dut.ObiRvalid.value:
            responses += 1
    dut.ObiReq.value = 0
    for _ in range(3):
        await FallingEdge(dut.clk)
        await Timer(1, unit="ns")
        if dut.ObiRvalid.value:
            responses += 1
    assert accepted == n, f"{accepted} of {n} back-to-back requests granted"
    assert responses == accepted, \
        f"{responses} responses for {accepted} accepted requests"
