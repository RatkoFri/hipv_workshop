# Design your own RISC-V SoC — Exercises

> These exercises accompany the **Design your own RISC-V SoC** workshop
> run within **CC Chip.si**, the Slovenian Competence Center on Chips and
> Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

A set of hands-on exercises in hardware modelling with SystemVerilog. You build the
main parts of **HIPV**, a small system on chip with a five-stage pipelined RISC-V
processor (RV32I). Every exercise starts from a specification: you draw a model of the
hardware first, then write synthesizable SystemVerilog, and test it with cocotb and
Verilator. On the last day you add a peripheral of your own to the SoC, write its
driver in C and run it on an FPGA.

> **Work in progress.** All exercises and book chapters 1–14 are ready. The
> introduction, the appendices and the setup page are being written.

## Exercises

| #  | Folder                  | Day | What you do |
| -- | ----------------------- | --- | ----------- |
| 0  | [`00-getting-started/`](00-getting-started/README.md) | 1 | Set up the tools, build a counter structurally and behaviourally. |
| 1  | [`01-fetch/`](01-fetch/README.md) | 1 | Design the fetch state machine and the PC datapath. |
| 2  | [`02-decode/`](02-decode/README.md) | 1 | Immediate extension, the decode table and the register file. |
| 3  | [`03-execute/`](03-execute/README.md) | 2 | The ALU, branch comparison and operand selection. |
| 4  | [`04-memory-writeback/`](04-memory-writeback/README.md) | 2 | The load/store controller, byte lanes and the result multiplexer. |
| 5  | [`05-hazards/`](05-hazards/README.md) | 2 | The forwarding unit, and reading waveforms of hazards. |
| 6  | [`06-core/`](06-core/README.md) | 3 | Connect the stages into the core and run programs on your own modules. |
| 7  | [`07-pwm/`](07-pwm/README.md) | 3–4 | A PWM peripheral, from its specification to tests you write yourself. |
| 8  | [`08-soc-integration/`](08-soc-integration/README.md) | 4 | Add the PWM to the address map and the SoC. |
| 9  | [`09-driver-fpga/`](09-driver-fpga/README.md) | 4 | A C driver for the PWM, and the design on the FPGA board. |

## Prerequisites

- Verilator 5.036 or newer, Python 3.10 or newer, `make`, and a waveform viewer
  (GTKWave or Surfer).
- cocotb 2.0 or newer, installed in a Python environment (see Exercise 0, Step 0).
- You know what a register and a state machine are, and you can read basic C.

## How to use this repository

```text
riscv-hipv-exercises/
├── 00-getting-started/   one folder per exercise: README.md, starter files, tests
├── 01-fetch/
├── ...
├── book/                 the theory, an mdBook (book/src)
├── hipv/                 the reference HIPV-SoC: read it, don't edit it
├── solutions/            references for modules that have none in hipv/
└── common/               shared make rules and test helpers
```

1. Read the book chapter named at the top of the exercise README.
2. Open the exercise folder and read its `README.md`.
3. Draw the model, then work through the steps. In every exercise folder:

```sh
make                              # test my code
make COCOTB_TESTCASE=test_name    # one test (several: test_a,test_b)
make WAVES=1                      # also write a waveform, dump_<module>.vcd
make SOLUTION=1                   # run the same tests on the reference
make clean
```

## Reference

`hipv/` is a copy of [HIPV-SoC](https://github.com/RatkoFri/HIPV-SoC) at the commit in
`hipv/VERSION`. The style of the exercises and of the book follows
[riscv-fe310-exercises](https://github.com/RatkoFri/riscv-fe310-exercises) and the book
[*Bare-metal RISC-V on the SiFive FE310*](https://bulicp.github.io/riscv-fe310-book/welcome.html)
by Patricio Bulić. The FPGA flow uses [Anvil](https://github.com/LogiSmith/Anvil) and
[anvil-docker](https://github.com/jurevreca12/anvil-docker) by Jure Vreča.
