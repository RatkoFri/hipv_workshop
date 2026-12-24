# Test of the PWM driver (Exercise 9): the demo program main.c, built with your
# pwm.h and pwm.c, runs on the SoC of Exercise 8.
#
# The program reports every step over the UART ("init 100", "duty 25", "level N",
# "off"). The test reads those lines, and after each one checks the PWM's registers
# and its output pin. The simulation build uses PERIOD = 100 (see the Makefile).
#
# cocotb runs all tests in one simulation, and the program runs once from reset, so
# every test restarts the SoC with its reset input.

import os

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge, Timer

UART_DIV = int(os.environ.get("HIPV_UART_DIV", "48"))
PERIOD = 100            # -DPERIOD in the Makefile's SIM_DEFS
LEVELS = 8              # in main.c
TIMEOUT = 400_000       # clock cycles for the whole program


async def start(dut):
    """Clock running, SoC reset; the program starts from address 0."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.Rx.value = 1
    dut.GpioIn.value = 0
    dut.reset.value = 1
    await ClockCycles(dut.clk, 4)
    dut.reset.value = 0


class Uart:
    """Decodes a UART transmit pin (default: the SoC's Tx) into lines of text."""

    def __init__(self, dut, pin=None):
        self.dut = dut
        self.pin = dut.Tx if pin is None else pin
        self.text = ""
        cocotb.start_soon(self._rx())

    async def _rx(self):
        dut, pin = self.dut, self.pin
        while True:
            while pin.value == 1:
                await RisingEdge(dut.clk)
            await ClockCycles(dut.clk, UART_DIV // 2)       # middle of the start bit
            byte = 0
            for i in range(8):
                await ClockCycles(dut.clk, UART_DIV)
                byte |= int(pin.value) << i
            await ClockCycles(dut.clk, UART_DIV)            # stop bit
            self.text += chr(byte)

    async def line(self, timeout=TIMEOUT):
        """The next complete line, without the newline; None after the timeout."""
        for _ in range(timeout // 100):
            if "\n" in self.text:
                line, self.text = self.text.split("\n", 1)
                return line
            await ClockCycles(self.dut.clk, 100)
        return None


def regs(dut):
    pwm = dut.pwm
    return int(pwm.Ctrl.value), int(pwm.Period.value), int(pwm.Duty.value)


async def high_cycles(dut, n, pin=None):
    """How many of the next n cycles the pin (default: PwmOut) is 1."""
    pin = dut.PwmOut if pin is None else pin
    count = 0
    for _ in range(n):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        count += int(pin.value)
    return count


async def expect_line(step, uart, expected):
    got = await uart.line()
    if got is None:
        raise AssertionError(f"{step}: the program did not print {expected!r}: it printed "
                             f"nothing more (is it stuck in a driver function?)")
    if got != expected:
        raise AssertionError(f"{step}: the program printed {got!r}, expected {expected!r}")


@cocotb.test()
async def test_init(dut):
    """pwm_init writes PERIOD, DUTY = 0 and EN = 1."""
    await start(dut)
    uart = Uart(dut)
    await expect_line("Step 1", uart, f"init {PERIOD}")
    ctrl, period, duty = regs(dut)
    assert (ctrl & 1, period, duty) == (1, PERIOD, 0), \
        (f"Step 1: after pwm_init({PERIOD}): expected CTRL.EN=1, PERIOD={PERIOD}, DUTY=0, "
         f"got CTRL={ctrl:#x}, PERIOD={period}, DUTY={duty} (check the addresses in pwm.h)")
    got = await high_cycles(dut, 2 * PERIOD)
    assert got == 0, f"Step 1: with DUTY=0 PwmOut must stay 0, it was 1 in {got} cycles"


@cocotb.test()
async def test_duty(dut):
    """pwm_set_duty and pwm_get_duty: a quarter of the period high."""
    await start(dut)
    uart = Uart(dut)
    await expect_line("Step 2", uart, f"init {PERIOD}")
    await expect_line("Step 2", uart, f"duty {PERIOD // 4}")
    _, _, duty = regs(dut)
    assert duty == PERIOD // 4, \
        f"Step 2: after pwm_set_duty({PERIOD // 4}): DUTY register is {duty}"
    got = await high_cycles(dut, 2 * PERIOD)
    assert got == PERIOD // 2, \
        (f"Step 2: DUTY={PERIOD // 4}, PERIOD={PERIOD}: PwmOut should be 1 in "
         f"{PERIOD // 2} of {2 * PERIOD} cycles, it was 1 in {got}")


@cocotb.test()
async def test_ramp(dut):
    """Every level of the ramp reaches the output."""
    await start(dut)
    uart = Uart(dut)
    await expect_line("Step 2", uart, f"init {PERIOD}")
    await expect_line("Step 2", uart, f"duty {PERIOD // 4}")
    for i in range(2 * LEVELS + 1):
        level = min(i, 2 * LEVELS - i) * (PERIOD // LEVELS)
        await expect_line("Step 2", uart, f"level {level}")
        got = await high_cycles(dut, 2 * PERIOD)
        assert got == 2 * level, \
            (f"Step 2: level {level}: PwmOut should be 1 in {2 * level} of {2 * PERIOD} "
             f"cycles, it was 1 in {got}")


@cocotb.test()
async def test_disable(dut):
    """pwm_disable clears EN: the output stays low."""
    await start(dut)
    uart = Uart(dut)
    for _ in range(2 * LEVELS + 3):           # init, duty and the ramp
        if await uart.line() is None:
            raise AssertionError("Step 2: the program stopped before the end of the ramp")
    await expect_line("Step 2", uart, "off")
    ctrl, _, _ = regs(dut)
    assert ctrl & 1 == 0, f"Step 2: after pwm_disable: CTRL is {ctrl:#x}, expected EN=0"
    got = await high_cycles(dut, 2 * PERIOD)
    assert got == 0, f"Step 2: after pwm_disable PwmOut was 1 in {got} cycles"
