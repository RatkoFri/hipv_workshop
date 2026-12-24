# Introduction

> **In this chapter you will learn**
>
> - what the HIPV system on chip consists of, and which parts you build;
> - how a chapter and its exercise work together;
> - the five commands you use in every exercise.

## The system on chip

A **system on chip** (SoC) puts a processor, memory and peripherals on one chip,
connected by an on-chip bus. **HIPV** is a small SoC for teaching, written in
SystemVerilog. It has:

- **`hipv_core`**, a RISC-V processor for the base integer instruction set **RV32I**,
  with a five-stage pipeline. It has two bus ports: one fetches instructions, the other
  loads and stores data.
- **`obi_xbar`**, a crossbar that connects the two ports to every memory and
  peripheral, using the **OBI** bus protocol.
- **One 64 KiB RAM**, seen through two windows: one for instructions, one for data.
- **Three peripherals**: a UART for text output, a 64-bit timer, and GPIO pins for
  LEDs and switches.

![The HIPV SoC](figures/hipv-soc.svg)

*The HIPV SoC. The fetch unit (IFU) and the load/store unit (LSU) of the core are the
two masters of the crossbar. The two memory windows lead to the same RAM.*

A program is compiled into a memory image, which is part of the hardware: the
simulator loads it at time 0, and on the FPGA it is built into the bitstream. After
reset, the processor starts at address `0`.

## What you build

| Days | You build | Chapters |
|---|---|---|
| 1 | A counter, the fetch unit, the decode unit | 1–4, 5–7 |
| 2 | The execute unit, memory access and writeback, forwarding | 8–10 |
| 3 | The whole core from your stages; a PWM peripheral | 3, 11, 12 |
| 4 | The PWM in the SoC; its C driver; the FPGA | 11–14 |

Each exercise replaces part of HIPV with your own module and tests it in place.
Modules you have not finished can always be taken from the reference, so one
unfinished exercise never blocks the next.

## How to use this book

Each chapter has the same parts:

1. **Goals**, the box at the top.
2. **The problem**: what this hardware must do, with one small example.
3. **Theory**: the general principle.
4. **The model**: a block diagram, state diagram, truth table or timing diagram.
5. **From model to SystemVerilog**: how each part of the model becomes code, with short
   excerpts from the real HIPV files.
6. **In HIPV**: what is special or simplified, and why.
7. **Common mistakes**: symptom and cause.
8. **Now you try**: the link to the exercise.

Part 5 is the core of the workshop: the path from a model to code. Read the chapter
first, then open the exercise. The exercise asks you to draw the model again, for your
own module, before you write any code.

The chapters never show the solution of an exercise. Where an exercise asks you to
design a module, the chapter explains the method with a smaller example: a seven-segment
decoder, window blinds, an interrupt selector. The examples are complete, tested
modules in `book/examples/`.

Code excerpts are taken from the HIPV files when the book is built, so they always
match the code. Each excerpt links to its file.

## The commands

Every exercise folder has a `Makefile` with the same commands:

| Command | Does |
|---|---|
| `make` | Run the tests on your code |
| `make COCOTB_TESTCASE=test_name` | Run one test (several: `test_a,test_b`) |
| `make WAVES=1` | Also write a waveform, `dump_<module>.vcd` |
| `make SOLUTION=1` | Run the same tests on the reference |
| `make USE_REF=earlier` | Take the modules of earlier exercises from the reference |
| `make clean` | Remove everything the commands built |

A failing test names the README step, the signal, the inputs, and the expected and
actual values:

```text
  alu            FAIL  0/1 tests pass
      x test_shift_arithmetic: Step 2: SRA of 0x80000000 and 0x00000004: expected 0xF8000000, got 0x00000000
```

## Before you start

Install the tools before the workshop: see [Setup](setup.md). Then run
[Exercise 0](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/00-getting-started),
which checks that everything works and builds a first counter.

## Credits and license

This book and its exercises were written for the workshop *Design your own RISC-V SoC*,
run within [CC Chip.si](https://cc-chip.si/about/), the Slovenian Competence Center on
Chips and Semiconductor Technologies. The processor and the SoC are
[HIPV-SoC](https://github.com/RatkoFri/HIPV-SoC) by Ratko Pilipović. The structure and
tone follow [*Bare-metal RISC-V on the SiFive FE310*](https://bulicp.github.io/riscv-fe310-book/welcome.html)
by Patricio Bulić.

The text and figures are licensed under
[CC BY 4.0](https://github.com/RatkoFri/riscv-hipv-exercises/blob/main/LICENSE-docs),
the code under the
[MIT License](https://github.com/RatkoFri/riscv-hipv-exercises/blob/main/LICENSE).
