# Memory access and writeback

> **In this chapter you will learn**
>
> - why a load or store holds the Memory stage for several cycles, and how the rest of
>   the pipeline waits;
> - how to go from a written specification to a state machine, and how to choose
>   between a Mealy and a Moore output;
> - how bytes and halfwords travel on a 32-bit bus: byte lanes, byte enables and
>   extension;
> - what the last stage does, and why it never stalls.

## The problem

Most instructions pass through the **Memory** stage in one cycle: it has nothing to do
for an `add`. A load or a store is different. `lw x5, 8(x10)` must send the address
`x10 + 8` to the data memory, wait for the grant, wait for the data, and then hand the
data on. That takes at least three cycles, and the memory decides how many more.

While the load is in Memory, the next instruction cannot leave Execute. HIPV needs no
special stall logic for this. The Memory stage keeps its ready signal `ReadyM` low until
the access is complete, and the stages behind it wait through their own handshakes.

Then there are bytes. `sb x6, 3(x10)` writes one byte. The data memory is 32 bits wide
and is addressed in whole words, so the stage must say *which* byte of the word to
write, and put the byte in the right place.

Finally, the **Writeback** stage chooses what to write to `rd`: the ALU result, the
loaded data, or `PC + 4` for `jal` and `jalr`.

## Theory

### From a specification to a state machine

Chapter 6 found the states of an FSM with one rule: **one state for every "wait for X"**.
When the specification is written as text, read it twice. The first time, mark every
"wait until …" and every "until … holds": these are the states and the conditions on
the arrows. The second time, mark every output and the phrase that says when it is 1.

Then decide, for each output, whether it is a **Moore** output (a function of the state
only) or a **Mealy** output (a function of the state and the inputs). A Mealy output
reacts in the same cycle as its input; a Moore output reacts one cycle later, after the
state has changed. Two questions decide:

- **Must it react in the same cycle?** A request that should go out in the first cycle
  of an instruction must be Mealy, or the instruction loses one cycle.
- **Is the input only valid for one cycle?** Data that is valid only in the cycle a
  response arrives must be captured in that cycle: the enable is Mealy.

An output that must stay steady while the FSM waits is usually Moore.

### Byte lanes

A 32-bit data bus carries four bytes, called **byte lanes**: lane 0 is bits 7:0, lane 3
is bits 31:24. A byte at address *a* lives in lane `a mod 4` of the word at address
`a − (a mod 4)`. For a store, the master shifts the data into its lane and sets one
**byte enable** bit per lane that the memory must write. For a load, the master reads
the whole word, shifts the addressed lane down to bits 7:0, and **extends** it to 32 bits:
with copies of its top bit for a signed load (`lb`, `lh`), or with zeros for an unsigned
one (`lbu`, `lhu`).

![Byte lanes on a 16-bit bus](../figures/lanes16.svg)

*Byte lanes on a 16-bit bus with two lanes. A store moves the byte up to its lane and
enables only that lane. A load moves the addressed lane down and extends it.*

## The model

You write HIPV's memory controller and its 32-bit byte lanes in Exercise 4, so here we
use **`lanes16`**: the same job on a 16-bit bus with two lanes. Its model is two tables.
The offset is the low address bit.

| Access | Offset | `Be` | `WData` for `StoreData = 0x12AB` |
|---|---|---|---|
| byte | 0 | `01` | `0x12AB` (lane 0 = `0xAB`) |
| byte | 1 | `10` | `0xAB00` (lane 1 = `0xAB`) |
| half | 0 | `11` | `0x12AB` |

| Load from word `0x80F1` | Offset | Shifted | `LoadData` |
|---|---|---|---|
| signed byte | 0 | `0x80F1` | `0xFFF1` |
| unsigned byte | 1 | `0x0080` | `0x0080` |
| signed byte | 1 | `0x0080` | `0xFF80` |
| half | 0 | `0x80F1` | `0x80F1` |

*Byte lanes of `lanes16`. Only the enabled lanes of `WData` reach the memory.*

## From model to SystemVerilog

The excerpts come from
[`book/examples/lanes16`](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/book/examples/lanes16),
which has its own test.

**The store side** is two assignments. A shift by `{Addr0, 3'b000}` shifts by 0 or 8 bits:
the concatenation multiplies the offset by eight. The byte enables shift a single 1 to
the lane of the offset.

<!-- code: begin
fence ```systemverilog
inc ../../examples/lanes16/lanes16.sv:store
fence ```
-->
```systemverilog
  assign WData = StoreData << {Addr0, 3'b000};       // shift by 0 or 8 bits
  assign Be    = Half ? 2'b11 : (2'b01 << Addr0);    // one or both lanes
```
<!-- code: end -->

**The load side** shifts the other way, then extends. The `if` chain lists the three
cases from the table: a halfword passes unchanged, an unsigned byte gets zeros, a signed
byte gets eight copies of its bit 7.

<!-- code: begin
fence ```systemverilog
inc ../../examples/lanes16/lanes16.sv:load
fence ```
-->
```systemverilog
  assign Shifted = RawWord >> {Addr0, 3'b000};       // addressed byte to lane 0

  always_comb
    if (Half)          LoadData = Shifted;
    else if (Unsigned) LoadData = {8'b0, Shifted[7:0]};
    else               LoadData = {{8{Shifted[7]}}, Shifted[7:0]};
```
<!-- code: end -->

In HIPV, the handshake of the Memory stage is given in Exercise 4. It shows how a memory
instruction holds the stage: `MemOpM` marks a load or store, and the stage is valid and
ready only when it is not a memory instruction or the access is done (`DoneM`). From
[`rtl/core/lsu/lsu.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/core/lsu/lsu.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/core/lsu/lsu.sv:59:61
fence ```
-->
```systemverilog
  assign MemOpM = MemWriteM | (ResultSrcM == RESULT_MEM);
  assign ValidM = ValidMReg & (~MemOpM | DoneM);
  assign ReadyM = ~ValidMReg | ((~MemOpM | DoneM) & ReadyW);
```
<!-- code: end -->

And Writeback, from
[`rtl/core/wbu/wbu.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/core/wbu/wbu.sv),
has nobody to wait for:

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/core/wbu/wbu.sv:35:35
fence ```
-->
```systemverilog
  assign ReadyW = 1'b1;
```
<!-- code: end -->

## In HIPV

- **One transaction per instruction.** The LSU's controller `lsuctrl` runs one OBI
  transaction for each load or store, and never two at once. It is simpler than the fetch
  controller, because an instruction that has reached Memory always completes: there is
  nothing to discard.
- **Stores get a response too.** On OBI, a write is answered with `rvalid` like a read,
  without data. The LSU waits for it, so a store also takes at least three cycles.
- **Four lanes, five load types.** `funct3` gives the size in its low two bits and
  "unsigned" in bit 2. The byte enables depend on the size and the offset; the load
  extension on all of `funct3`.
- **No alignment check.** A halfword at an odd address or a word at a non-zero offset
  is not detected and gives a wrong result. RISC-V allows a core to trap on these; HIPV
  has no traps yet.
- **Load data is forwarded.** `ForwardDataM` is the loaded data for a load and the ALU
  result otherwise, so a dependent instruction in Execute gets the real result (chapter 10).
- **Writeback never stalls.** `ReadyW` is constant 1. Its register write enable
  `RegWriteW` is qualified with the stage's valid bit, so that a bubble never writes a
  register twice.

## Common mistakes

| Symptom | Cause |
|---|---|
| The memory sees a request although no load or store is in the stage | The request does not depend on `MemReqM` |
| A load or store takes one cycle longer than needed | The request is a Moore output: it waits for a state change |
| The memory sees each request twice | The request stays high after the grant |
| The loaded value is an old word | The read data is captured without the response, or never |
| `sb` to offset 2 changes byte 0 | The store data is not shifted to its lane |
| `lb` of `0x80` gives `0x00000080` | The byte is zero-extended instead of sign-extended |
| `jal` writes the ALU result to `rd` | The inputs of the writeback multiplexer are in the wrong order |

## Now you try

Open [Exercise 4 — Memory access and writeback](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/04-memory-writeback).
You write the LSU controller from its specification, the byte lanes and the load
extension, and the writeback multiplexer.
