# Test for the book example lanes16 (chapter 9).

import cocotb
from tbutil import check, read, settle

STEP = "lanes16"


@cocotb.test()
async def test_store(dut):
    """A byte goes to the lane of its address; a halfword uses both lanes."""
    dut.StoreData.value = 0x12AB
    for addr0, half, be, wdata in ((0, 0, 0b01, 0x12AB), (1, 0, 0b10, 0xAB00),
                                   (0, 1, 0b11, 0x12AB)):
        dut.Addr0.value, dut.Half.value = addr0, half
        await settle()
        what = f"{'sh' if half else 'sb'} of 0x12AB at offset {addr0}"
        check(STEP, f"Be for {what}", read(dut.Be), be)
        check(STEP, f"WData for {what} (only the enabled lanes matter)",
              read(dut.WData) & (0xFF * (be & 1) | 0xFF00 * (be >> 1)),
              wdata & (0xFF * (be & 1) | 0xFF00 * (be >> 1)), True)


@cocotb.test()
async def test_load(dut):
    """Bytes are moved down and extended; halfwords pass unchanged."""
    dut.RawWord.value = 0x80F1
    cases = [  # addr0, half, unsigned, expected
        (0, 0, 0, 0xFFF1), (0, 0, 1, 0x00F1), (1, 0, 0, 0xFF80), (1, 0, 1, 0x0080),
        (0, 1, 0, 0x80F1)]
    for addr0, half, uns, want in cases:
        dut.Addr0.value, dut.Half.value, dut.Unsigned.value = addr0, half, uns
        await settle()
        check(STEP, f"LoadData from 0x80F1, offset {addr0}, Half={half}, Unsigned={uns}",
              read(dut.LoadData), want, True)
