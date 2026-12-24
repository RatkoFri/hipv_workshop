#!/usr/bin/env python3
"""Build the SoC test program image for Exercise 8 (given, nothing to change).

It is HIPV's program from hipv/tb/soc/gen_prog.py, with one more part before the end:
it configures the PWM (PERIOD, DUTY, then CTRL), reads DUTY back over the bus and sends
it over the UART. The SoC test checks that byte and the PwmOut pin.
"""

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HIPV_SOC_TB = os.path.join(HERE, "..", "hipv", "tb", "soc")
sys.path.insert(0, os.path.join(HERE, "..", "hipv", "tb", "common"))

# HIPV's generator has the same module name as this file: load it under another name
_spec = importlib.util.spec_from_file_location("hipv_gen_prog",
                                               os.path.join(HIPV_SOC_TB, "gen_prog.py"))
hipv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hipv)

from rv32i import NOP, addi, lui, lw, sw, write_mem  # noqa: E402

BAUD_LIMIT = hipv.BAUD_LIMIT
GPIO_VALUE = hipv.GPIO_VALUE
TIMER_COMPARE = hipv.TIMER_COMPARE

# PWM: base address and register offsets, as in Exercise 7
PWM = 0x2000_3000
P_CTRL, P_PERIOD, P_DUTY = 0x00, 0x04, 0x08
PWM_PERIOD = 20
PWM_DUTY = 5

# x22 PWM base, x23 scratch (x20/x21 belong to the send routine)
PWM_PART = [
    lui(22, PWM >> 12),
    addi(23, 0, PWM_PERIOD),
    sw(23, P_PERIOD, 22),
    addi(23, 0, PWM_DUTY),
    sw(23, P_DUTY, 22),
    addi(23, 0, 1),
    sw(23, P_CTRL, 22),            # EN = 1
    lw(5, P_DUTY, 22),             # read DUTY back over the bus
    hipv.jal_to(1, "send"),        # report it
]

_spin = hipv.PROGRAM.index(("label", "spin"))
PROGRAM = hipv.PROGRAM[:_spin] + PWM_PART + hipv.PROGRAM[_spin:]

# bytes the program transmits, in order
EXPECTED_UART = hipv.EXPECTED_UART + [PWM_DUTY]


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "prog.hex"
    words = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
    prog = hipv.assemble(PROGRAM)
    write_mem(prog, path, words=words, pad=NOP)
    print(f"{path}: {len(prog)} instructions", file=sys.stderr)


if __name__ == "__main__":
    main()
