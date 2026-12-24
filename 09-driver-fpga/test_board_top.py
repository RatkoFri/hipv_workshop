# Test of the board wrapper fpga/top.sv (Exercise 9), before the board itself.
#
# The same demo program as test_pwm_driver.py, but seen from the FPGA pins: the
# reset button cpu_resetn, the UART pin uart_tx, and led_pwm. Built with NO_CLKGEN
# (Verilator has no model of the PLL), so the SoC runs directly from clk.

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles

from test_pwm_driver import PERIOD, Uart, expect_line, high_cycles


@cocotb.test()
async def test_led_follows_pwm(dut):
    """After the power-on reset the demo runs, and led_pwm shows a quarter duty."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.uart_rx.value = 1
    dut.sw.value = 0
    dut.cpu_resetn.value = 1                  # the button is never pressed
    await ClockCycles(dut.clk, 2)
    uart = Uart(dut, dut.uart_tx)
    await expect_line("Step 3", uart, f"init {PERIOD}")
    await expect_line("Step 3", uart, f"duty {PERIOD // 4}")
    got = await high_cycles(dut, 2 * PERIOD, dut.led_pwm)
    assert got == PERIOD // 2, \
        (f"Step 3: led_pwm should be 1 in {PERIOD // 2} of {2 * PERIOD} cycles, "
         f"it was 1 in {got} (is led_pwm connected to PwmOut in fpga/top.sv?)")
