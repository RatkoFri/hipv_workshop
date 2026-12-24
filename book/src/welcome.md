# Design your own RISC-V SoC

This book is the theory behind the exercises of the workshop **Design your own
RISC-V SoC**, run within **CC Chip.si**, the Slovenian Competence Center on Chips and
Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

In four days you build the main parts of **HIPV**, a small system on chip: a
five-stage pipelined RISC-V processor (RV32I), an on-chip bus, memory and peripherals.
You then add a peripheral of your own, write its driver in C and run it on an FPGA.

## What you'll build

- The five stages of the processor: fetch, decode, execute, memory and writeback.
- The hazard unit, and the core that connects the stages.
- A PWM peripheral, from its specification to a tested module.
- Its place in the address map of the SoC, and a C driver that uses it on the board.

The focus is **hardware modelling**: turning a specification into a diagram, and the
diagram into synthesizable SystemVerilog. Every exercise starts with a model (a state
diagram, a truth table, a block diagram or a timing diagram) before any code.

## How the book is organised

- **Part I, Modelling hardware**, covers the patterns you use all week:
  combinational logic, registers and state machines, hierarchy and the valid/ready
  handshake, and how to read a test.
- **Part II, The processor**, has one chapter per pipeline stage.
- **Part III, The system on chip**, covers the bus, the peripherals, the software and
  the FPGA flow.

Each chapter ends with a link to its exercise. Read the chapter first, then open the
exercise. The chapters never show the solution of an exercise. Where an exercise asks
you to design a module, the chapter explains the method with a smaller example.

## Before you start

You should know what a register and a state machine are, and be able to read basic C.
You do not need to know SystemVerilog or RISC-V yet.

## About

The processor and the SoC are **HIPV-SoC**
([github.com/RatkoFri/HIPV-SoC](https://github.com/RatkoFri/HIPV-SoC)), developed for the
lectures of the Digital Design course. The theory comes from the course notes
*Designing a RISC-V SoC* by Ratko Pilipović.

The style of this book and of the exercises follows the book
[*Bare-metal RISC-V on the SiFive FE310*](https://bulicp.github.io/riscv-fe310-book/welcome.html)
by Patricio Bulić, and the exercises that accompany it,
[riscv-fe310-exercises](https://github.com/RatkoFri/riscv-fe310-exercises).

The FPGA flow uses [Anvil](https://github.com/LogiSmith/Anvil), packaged in a container by
[anvil-docker](https://github.com/jurevreca12/anvil-docker) by Jure Vreča.
