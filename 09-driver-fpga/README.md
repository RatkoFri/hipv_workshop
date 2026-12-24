# Exercise 9 — Driver and FPGA

> These exercises accompany the **Design your own RISC-V SoC** workshop
> run within **CC Chip.si**, the Slovenian Competence Center on Chips and
> Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

The PWM is in the SoC. Now software uses it. You write the **driver**: a C header
with the register map and four small functions. A given demo program uses them to make
an LED "breathe". You test the driver in simulation, on the SoC of Exercise 8, and
then build the bitstream and run the same program on the FPGA board.

```text
   main.c (given)        pwm.c, pwm.h (you)          hipv_soc + pwm (Exercises 7, 8)
 ┌───────────────┐      ┌─────────────────┐  sw/lw  ┌──────────────────────────┐
 │ pwm_init()    │ ───▶ │ PWM_PERIOD = …  │ ──────▶ │ 0x2000_3000  CTRL        │ ──▶ LED9
 │ pwm_set_duty()│      │ PWM_DUTY   = …  │  OBI    │ 0x2000_3004  PERIOD      │  PwmOut
 └───────────────┘      └─────────────────┘         │ 0x2000_3008  DUTY        │
                                                    └──────────────────────────┘
```

About 50 minutes for Steps 1–3, and the board.

> Read [§13 *Software on bare metal*](../book/src/soc/software.md) and
> [§14 *From SystemVerilog to the FPGA*](../book/src/soc/fpga.md) before you start.

---

## What you'll practise

- Writing the **hardware/software contract** as C: one macro per register.
- Accessing registers through **`volatile`** pointers, and why the compiler needs it.
- Choosing the **order of register writes** so that the hardware never sees a bad state.
- Testing software **against the hardware** in simulation, before the board.

---

## Background

**Registers in C.** `hipv/sw/bsp/hipv.h` defines one macro for every register of the
SoC:

```c
#define REG32(addr) (*(volatile uint32_t *)(addr))
#define GPIO_OUT    REG32(GPIO_BASE + 0x00)
```

`GPIO_OUT = 5;` is then one `sw` to `0x2000_2000`, and `x = GPIO_OUT;` one `lw`.
`volatile` tells the compiler that every access matters: it must not drop a write
that is overwritten later, or keep a value in a register instead of loading it again.

**Two builds of one program.** `main.c` runs on the board and in simulation. The
simulation build (`make`) uses a period of 100 cycles, short delays, one ramp, and a
UART at 1 Mbaud, so that it finishes in seconds. The board build (`make fw`) uses the
defaults: a period of 1000 cycles (50 kHz at the SoC's 50 MHz), about one second per
ramp, a UART at 19200 baud, and it repeats forever.

**How the test sees the program.** The program prints every step over the UART:
`init 100`, `duty 25`, `level 0`, `level 12`, … `off`. After each line, the test reads
the PWM's registers inside the simulated SoC and counts how many cycles `PwmOut` is 1.

**Which SoC.** `make` uses your `pwm.sv` from Exercise 7 and your files from
Exercise 8. If one of them is not finished, take all of them from the reference:

```sh
make USE_REF=earlier
```

## Interface

The registers, base address `0x2000_3000`:

| Offset | Register | Meaning |
|---|---|---|
| `0x00` | `CTRL` | bit 0 `EN`: 1 runs the counter, 0 stops and clears it |
| `0x04` | `PERIOD` | period in clock cycles |
| `0x08` | `DUTY` | high time in clock cycles |

The driver, declared in `pwm.h`:

| Function | Does |
|---|---|
| `void pwm_init(uint32_t period)` | Stop the PWM, set the period and a duty of 0, start it |
| `void pwm_set_duty(uint32_t duty)` | Set the high time in clock cycles |
| `uint32_t pwm_get_duty(void)` | Read the high time back from the hardware |
| `void pwm_disable(void)` | Stop the PWM: the output goes low |

---

## Model it first

**1. Bus transfers.** Write down the transfers that `pwm_init(1000)` and then
`pwm_set_duty(250)` cause on the PWM's OBI port, in order:

| # | Write or read | Address | Data |
|---|---|---|---|
| 1 | | | |
| … | | | |

**2. The LED.** With the SoC at 50 MHz, `PERIOD = 1000` and `DUTY = 250`: what is the
PWM frequency, and for how long is the LED on in each period? Would you see it
flicker?

**3. A wrong order.** What could go wrong if `pwm_init` set `EN` first and wrote
`PERIOD` after it, while the PWM was already running with a much longer period?

<details>
<summary><strong>Show the models</strong></summary>

| # | Write or read | Address | Data |
|---|---|---|---|
| 1 | write | `0x2000_3000` (`CTRL`) | `0`: stop, the counter goes to 0 |
| 2 | write | `0x2000_3004` (`PERIOD`) | `1000` |
| 3 | write | `0x2000_3008` (`DUTY`) | `0` |
| 4 | write | `0x2000_3000` (`CTRL`) | `1`: start |
| 5 | write | `0x2000_3008` (`DUTY`) | `250` |

The frequency is 50 MHz / 1000 = 50 kHz: a period of 20 µs, with the LED on for 5 µs.
That is far too fast to see as flicker; the eye sees a quarter of the brightness.

With `EN` first, the counter would keep running from its old position while the new
period arrives. Your PWM of Exercise 7 survives this (a smaller `PERIOD` wraps the
counter at once), but the first period would be cut short. Stopping first costs one
write and makes the start well defined: the counter starts the new period at 0.

</details>

---

## Step-by-step

### Step 0 — Run the tests

```sh
cd 09-driver-fpga
make
```

`make` compiles `main.c` with your `pwm.c` and `pwm.h`, loads the program into the
simulated SoC's memory, and runs two tests: `test_pwm_driver.py` on `hipv_soc`, and
`test_board_top.py` on the board wrapper `fpga/top.sv`. All but one fail: the driver
does nothing yet.

### Step 1 — The register map and `pwm_init`

In `pwm.h`, write the five macros: `PWM_BASE`, `PWM_CTRL`, `PWM_PERIOD`, `PWM_DUTY` and
`PWM_CTRL_EN`. Then write `pwm_init` in `pwm.c`, in the order of your model.

> **Hint.** Follow the GPIO macros in `hipv/sw/bsp/hipv.h`. Use `REG32` for the
> registers and an unsigned constant (`0x20003000u`) for the base.

```sh
make COCOTB_TESTCASE=test_init
```

Expected: `hipv_soc  PASS  1/1`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 1 pwm.h -->
```c
#define PWM_BASE    0x20003000u
#define PWM_CTRL    REG32(PWM_BASE + 0x00)
#define PWM_PERIOD  REG32(PWM_BASE + 0x04)
#define PWM_DUTY    REG32(PWM_BASE + 0x08)

#define PWM_CTRL_EN (1u << 0)
```

<!-- check: step 1 pwm.c -->
```c
void pwm_init(uint32_t period)
{
    PWM_CTRL   = 0;              /* stop: the counter starts the new period at 0 */
    PWM_PERIOD = period;
    PWM_DUTY   = 0;
    PWM_CTRL   = PWM_CTRL_EN;
}
```

</details>

### Step 2 — The other three functions

Write `pwm_set_duty`, `pwm_get_duty` and `pwm_disable`. `pwm_get_duty` reads the
register: the test checks that the value comes back over the bus.

```sh
make
```

Expected: `hipv_soc  PASS  4/4` and `top  PASS  1/1`. With `make WAVES=1`, open
`dump_hipv_soc.vcd` and find `PwmOut`: the high time grows in eight steps and shrinks
again.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 2 pwm.c -->
```c
void pwm_set_duty(uint32_t duty)
{
    PWM_DUTY = duty;
}

uint32_t pwm_get_duty(void)
{
    return PWM_DUTY;
}

void pwm_disable(void)
{
    PWM_CTRL = 0;
}
```

</details>

### Step 3 — On the board

The board flow is given: `fpga/top.sv` is HIPV's board wrapper with one more output,
`led_pwm`, on LED9 (pin T15 in the two `.xdc` files). `fpga_flow.py` copies HIPV into
`sim_build/fpga-tree/`, puts your files of Exercises 7–9 in the copy and runs HIPV's
Anvil flow there. `hipv/` is not changed.

First the simulation of exactly what goes on the board, the wrapper with the SoC:

```sh
make COCOTB_TESTCASE=test_led_follows_pwm
```

Then the program for the board and the bitstream. The FPGA tools run in Docker: build
the image once with `make -C ../hipv docker-build`.

```sh
make fw          # the program with the board settings
make fpga        # the bitstream: takes several minutes
make program     # flash the board over USB
```

`make USE_REF=earlier fpga` takes the PWM and the SoC from the reference. If your
image has another name, pass it: `HIPV_DOCKER_IMAGE=name make fpga`. On macOS and
Windows, Docker cannot reach the USB port: install `openFPGALoader` on the host and
use `make program-host` instead of `make program`.

Expected: LED9 slowly brightens and dims, once per second. A serial terminal at
19200 baud on the board's USB port shows `init 1000`, `duty 250` and the levels.

> **Online?** Steps 1 and 2 and the wrapper simulation are the same for you. The board
> step is shown live.

---

## Checkpoints

- [ ] `make` passes 5 tests.
- [ ] LED9 breathes on the board (or you saw it in the live demonstration).
- [ ] You can explain why the register macros use `volatile`.
- [ ] You can explain why `pwm_init` stops the PWM before it writes `PERIOD`.

---

## Challenge

Brightness is not linear: a duty of 1/8 looks much brighter than 1/8 of full
brightness. Replace the linear levels in a copy of `main.c` with a table that grows
roughly with the square of the step (for example `0, 2, 8, 18, 32, 50, 72, 98, 128`
out of 128, scaled to `PERIOD`), and compare the two on the board. Then let the
switches choose the speed of the ramp: `gpio_read_in()` returns them.

---

## Solution

<details>
<summary><strong>Show the full <code>pwm.h</code></strong></summary>

<!-- check: solution pwm.h -->
```c
/*
 * pwm.h — driver for the PWM peripheral of Exercise 7.
 *
 * Register map, base address 0x2000_3000 (hipv_soc_pkg.sv of Exercise 8):
 *   0x00 CTRL    bit 0 EN: 1 runs the counter, 0 stops it and clears it
 *   0x04 PERIOD  period in clock cycles
 *   0x08 DUTY    high time in clock cycles
 */

#ifndef PWM_H
#define PWM_H

#include <stdint.h>
#include "hipv.h"

#define PWM_BASE    0x20003000u
#define PWM_CTRL    REG32(PWM_BASE + 0x00)
#define PWM_PERIOD  REG32(PWM_BASE + 0x04)
#define PWM_DUTY    REG32(PWM_BASE + 0x08)

#define PWM_CTRL_EN (1u << 0)

/* Stop the PWM, set the period (clock cycles) and a duty of 0, then start it. */
void     pwm_init(uint32_t period);
/* Set the high time in clock cycles. 0 is always low; period or more is always high. */
void     pwm_set_duty(uint32_t duty);
/* The high time last written. */
uint32_t pwm_get_duty(void);
/* Stop the PWM: the output goes low. */
void     pwm_disable(void);

#endif /* PWM_H */
```

</details>

<details>
<summary><strong>Show the full <code>pwm.c</code></strong></summary>

<!-- check: solution pwm.c -->
```c
/*
 * pwm.c — driver for the PWM peripheral of Exercise 7. See pwm.h.
 */

#include "pwm.h"

void pwm_init(uint32_t period)
{
    PWM_CTRL   = 0;              /* stop: the counter starts the new period at 0 */
    PWM_PERIOD = period;
    PWM_DUTY   = 0;
    PWM_CTRL   = PWM_CTRL_EN;
}

void pwm_set_duty(uint32_t duty)
{
    PWM_DUTY = duty;
}

uint32_t pwm_get_duty(void)
{
    return PWM_DUTY;
}

void pwm_disable(void)
{
    PWM_CTRL = 0;
}
```

</details>

---

## What's next

This was the last exercise. You designed a peripheral from its specification, put it
in the SoC and wrote its driver. [Appendix A](../book/src/appendix/source-map.md) of the book maps every chapter to its
source files, if you want to go further. Back to the [list of exercises](../README.md#exercises).
