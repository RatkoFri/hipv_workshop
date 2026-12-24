# RV32I and the five-stage pipeline

> **In this chapter you will learn**
>
> - what a processor computes, written as a short algorithm without a clock;
> - which instructions RV32I has, and which of them HIPV implements;
> - how the algorithm is cut into five stages, and what each stage does;
> - why the stages of HIPV talk through handshakes instead of moving in lockstep.

## The problem

A processor runs a loop. It reads the instruction at the address in the **program
counter** (PC), works out what the instruction asks for, does it, and moves the PC to
the next instruction. Take the three instructions

```text
0x00  addi x1, x0, 5      # x1 = 5
0x04  sw   x1, 0(x0)      # mem[0] = x1
0x08  jal  x0, 0          # jump to itself: stop here
```

The first writes 5 into register `x1`, the second stores it to memory address 0, and the
third jumps to itself forever. Every processor in this workshop must give exactly this
result. The question of Part II is how to build hardware that does it, and does it fast.

## Theory

### The processor as an algorithm

At the algorithmic level, without clock or registers, the whole processor is this loop:

```text
PC = 0
forever:
  instr = mem[PC]                               # fetch
  op, rd, rs1, rs2, imm = decode(instr)         # decode
  a = x[rs1];  b = x[rs2]
  case op:                                      # execute, memory, write back
    ALU:    x[rd] = alu(op, a, b or imm);  PC = PC + 4
    LOAD:   x[rd] = mem[a + imm];          PC = PC + 4
    STORE:  mem[a + imm] = b;              PC = PC + 4
    BRANCH: PC = taken(op, a, b) ? PC + imm : PC + 4
    JAL:    x[rd] = PC + 4;                PC = PC + imm
    JALR:   x[rd] = PC + 4;                PC = (a + imm) & ~1
```

*The processor as an algorithm. `x` is the register file, `mem` the memory. `x0` always
reads 0.*

**RV32I** is the base integer instruction set of RISC-V: 32 registers of 32 bits, and
about forty instructions in the six groups above, plus `lui` and `auipc` for building
constants and addresses. Appendix B lists them all. HIPV implements RV32I without
`ecall`, `ebreak`, `fence` and the control and status registers. It has no multiply,
divide, floating point or interrupts.

### Pipelining

A single-cycle processor executes the whole loop body in one clock cycle. Its clock
period must fit the slowest path: memory read, decode, register read, ALU, memory again,
register write. **Pipelining** cuts this path into **stages**, with registers between
them, and works on a different instruction in each stage at the same time. In the ideal
case each stage takes one cycle, a new instruction enters every cycle, and the clock can
be about five times faster.

![The HIPV core](../figures/hipv-pipeline.svg)

*The HIPV core: five stages, each a module with its own pipeline registers, two OBI
ports to memory, and the hazard unit. Feedback paths go from Execute back to Fetch and
Decode, and from Writeback back to the register file.*

| Stage | Unit | Job |
|---|---|---|
| F | IFU | fetch the instruction at `PC`, compute `PC + 4` |
| D | IDU | decode, extend the immediate, read the register file |
| E | IEU | ALU operation, branch decision, jump target |
| M | LSU | load and store over OBI |
| W | WBU | write the result into the register file |

### Three things that break the ideal

1. **Memory takes as long as it takes.** Fetch and Memory wait for the bus, so a stage
   may have nothing to send (a **bubble**) or may be unable to take a new instruction
   (a **stall**).
2. **Instructions depend on each other.** An instruction may need a result that an
   earlier one has not written back yet: a **data hazard**.
3. **Jumps are decided late.** A branch is resolved in Execute, after Fetch has already
   moved on: a **control hazard**.

The textbook five-stage pipeline moves all stages in lockstep and handles these cases
with a central hazard unit that stalls and flushes stages. HIPV uses a different idea.

## The model

HIPV's model is a chain of five stages connected by **valid/ready handshakes**
(chapter 3). Each stage decides locally: it takes an instruction when it has room, and
passes it on when the next stage is ready. A stall then travels backward on its own. A
pipeline diagram shows one program in this model. Each row is an instruction, each
column a cycle, and each entry the stage the instruction is in:

| Instruction | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| `addi x1, x0, 5` | F | F | F | D | E | M | W | | | |
| `sw x1, 0(x0)` | | | | F | F | F | D | E | M | M … |

*An idealised pipeline diagram of HIPV with a one-cycle memory. Fetch takes three
cycles per instruction (chapter 6), so the instructions enter Decode three cycles apart.
The store stays in Memory until its bus transfer completes.*

## From model to SystemVerilog

Each stage becomes one module, and the top level `hipv_core` only connects them. It has
nothing but a clock, a reset and the two OBI master ports. From
[`rtl/core/hipv_core.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/core/hipv_core.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/core/hipv_core.sv:13:28
fence ```
-->
```systemverilog
module hipv_core (input  logic        clk, reset,
                  // OBI instruction port
                  output logic        ObiIReq,
                  input  logic        ObiIGnt,
                  output logic [31:0] ObiIAddr,
                  input  logic        ObiIRvalid,
                  input  logic [31:0] ObiIRdata,
                  // OBI data port
                  output logic        ObiDReq,
                  input  logic        ObiDGnt,
                  output logic [31:0] ObiDAddr,
                  output logic        ObiDWe,
                  output logic [3:0]  ObiDBe,
                  output logic [31:0] ObiDWdata,
                  input  logic        ObiDRvalid,
                  input  logic [31:0] ObiDRdata);
```
<!-- code: end -->

Signal names carry the stage that drives them as a suffix: `PCF` is the PC in Fetch,
`RdW` the destination register in Writeback, `ReadyM` the ready signal of Memory. The
same name with a different suffix is the same quantity one stage later. Appendix C has
the full naming convention.

## In HIPV

- **Correct first, fast later.** HIPV fetches one instruction at a time, so it executes
  at most one instruction every three cycles. Loads and stores add the memory latency.
  Each limit can be removed by a self-contained improvement, such as a prefetch buffer,
  branch prediction or a store buffer. None of them changes the stages' interfaces.
- **Elastic stages.** No central controller stalls the pipeline; the handshakes do. The
  hazard unit only forwards (chapter 10).
- **Two memory ports.** Instructions and data have their own OBI master ports, so Fetch
  and Memory never compete for one port inside the core. In the SoC, the crossbar
  connects both ports to the memories and peripherals (chapter 11).
- **Reset.** All registers reset synchronously; the PC starts at `0x0000_0000`.

## Common mistakes

| Symptom | Cause |
|---|---|
| A program that works on a single-cycle model fails on the pipeline | A hazard: two dependent instructions overlap |
| Instructions in a waveform seem to move "too slowly" | Fetch takes three cycles per instruction by design |
| The same instruction appears in two stages at once | The valid bit is not cleared when the instruction moves on |
| A signal name has no stage suffix, and nobody knows where it comes from | The naming convention was not followed |

## Now you try

Part II builds the core stage by stage, starting with
[Exercise 1 — Instruction fetch](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/01-fetch).
