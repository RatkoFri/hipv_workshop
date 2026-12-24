# cocotb testbench for obi_decoder (SoC address decode), Exercise 8.
#
# From hipv/tb/unit/obi_decoder/test_obi_decoder.py, with two changes:
#   - test_pwm_in_map (new) checks Step 1: the package and socmap.py agree on the PWM;
#   - test_unmapped uses 0x2000_4000 as the hole after GPIO, since 0x2000_3000 is now
#     the PWM.

import cocotb
from cocotb.triggers import Timer

import ownpy

ownpy.load("socmap")   # your socmap.py, or the reference with SOLUTION=1
from socmap import SLAVE, REGIONS  # noqa: E402


async def decode(dut, addr):
    dut.Addr.value = addr
    await Timer(1, unit="ns")
    return int(dut.SlaveSel.value), int(dut.DecErr.value)


@cocotb.test()
async def test_pwm_in_map(dut):
    """The package has six slaves, and socmap.py lists the PWM as slave 5."""
    width = len(dut.SlaveSel)
    assert width == 6, (f"Step 1: SlaveSel has {width} bits: expected 6 "
                        "(is NUM_SLAVES in hipv_soc_pkg.sv 6?)")
    assert SLAVE.get("PWM") == 5, \
        f"Step 1: socmap.py: SLAVE['PWM'] is {SLAVE.get('PWM')}, expected 5"
    region = REGIONS.get("PWM")
    assert region == (0x2000_3000, 0x1000), \
        f"Step 1: socmap.py: REGIONS['PWM'] is {region}, expected (0x20003000, 0x1000)"


@cocotb.test()
async def test_region_bases(dut):
    """The base address of each region selects exactly that slave."""
    for name, (base, size) in REGIONS.items():
        sel, err = await decode(dut, base)
        assert err == 0, f"Step 2: {name} base {base:#010x} decoded as an error"
        assert sel == 1 << SLAVE[name], \
            f"Step 2: {name} base {base:#010x}: SlaveSel={sel:06b}, expected bit {SLAVE[name]}"


@cocotb.test()
async def test_region_extents(dut):
    """First and last address of every region hit, one past does not."""
    for name, (base, size) in REGIONS.items():
        for addr in (base, base + 4, base + size - 4):
            sel, err = await decode(dut, addr)
            assert err == 0 and sel == 1 << SLAVE[name], \
                f"Step 2: {name}: {addr:#010x} not in the region (SlaveSel={sel:06b})"
        # one past the end must not select this slave
        sel, _ = await decode(dut, base + size)
        assert not (sel & (1 << SLAVE[name])), \
            f"Step 2: {name}: {base + size:#010x} is past the end but still selects it"


@cocotb.test()
async def test_onehot(dut):
    """The select is always one-hot or all-zero: regions never overlap."""
    for name, (base, size) in REGIONS.items():
        for addr in (base, base + size // 2, base + size - 4):
            sel, _ = await decode(dut, addr)
            assert bin(sel).count("1") == 1, \
                f"Step 2: {name}: {addr:#010x}: SlaveSel={sel:06b} is not one-hot"


@cocotb.test()
async def test_unmapped(dut):
    """Addresses outside every region raise DecErr with no select."""
    holes = [0x0001_0000,   # just past IMEM
             0x0FFF_FFFC,   # below DMEM
             0x1001_0000,   # just past DMEM
             0x2000_4000,   # just past PWM
             0xFFFF_FFFC]   # top of memory
    for addr in holes:
        sel, err = await decode(dut, addr)
        assert err == 1 and sel == 0, \
            f"Step 2: {addr:#010x}: SlaveSel={sel:06b} DecErr={err}, expected an error"
