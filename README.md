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

The theory behind every exercise is in the book in [`book/`](book/src/SUMMARY.md):
fourteen short chapters, one per topic, each ending with its exercise.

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

- You know what a register and a state machine are, and you can read basic C. You do
  not need to know SystemVerilog or RISC-V yet.
- Verilator 5.036 or newer, Python 3.10 or newer with cocotb 2.0 or newer, `make`, and
  a waveform viewer (GTKWave or Surfer). For Exercise 9 also a RISC-V GCC and Docker.
  Everything is also available in one Docker image.

Install the tools **before the workshop**: follow [Setup](book/src/setup.md).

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
make USE_REF=earlier              # modules of earlier exercises from the reference
make clean
```

An unfinished earlier exercise never blocks the next one: `USE_REF` takes its modules
from the reference.

To read the book locally, install [mdBook](https://rust-lang.github.io/mdBook/) 0.5.0
and [mdbook-mermaid](https://github.com/badboy/mdbook-mermaid) 0.17.1, then run
`mdbook serve book` and open the address it prints.

## Credits

- `hipv/` is a copy of [HIPV-SoC](https://github.com/RatkoFri/HIPV-SoC) by Ratko
  Pilipović, at the commit in `hipv/VERSION`. The theory in the book comes from his
  course notes *Designing a RISC-V SoC*.
- The structure and tone of the exercises follow
  [riscv-fe310-exercises](https://github.com/RatkoFri/riscv-fe310-exercises) by Patricio
  Bulić, and those of the book follow
  [*Bare-metal RISC-V on the SiFive FE310*](https://bulicp.github.io/riscv-fe310-book/welcome.html)
  by Patricio Bulić.
- The FPGA flow uses [Anvil](https://github.com/LogiSmith/Anvil) and the F4PGA tools,
  in a container based on [anvil-docker](https://github.com/jurevreca12/anvil-docker) by
  Jure Vreča.

## License

This repository uses a split license, as HIPV-SoC does. It was developed for the
workshop run within [CC Chip.si](https://cc-chip.si/about/), the Slovenian Competence
Center on Chips and Semiconductor Technologies.

| Content | License |
|---|---|
| Source code: SystemVerilog, C, Python tests, Makefiles, scripts, in the exercises, `solutions/`, `common/`, `scripts/` and `book/examples/` | [MIT](LICENSE) |
| Documentation: the book's text and figures in `book/src/`, and the Markdown files of the exercises and of this folder | [CC BY 4.0](LICENSE-docs) |
| `hipv/` | its own [LICENSE](hipv/LICENSE) and [LICENSE-docs](hipv/LICENSE-docs) |
