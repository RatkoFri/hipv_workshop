# Instruction fetch

> **In this chapter you will learn**
>
> - what the fetch stage must do, and why fetching one instruction takes several cycles;
> - how a read on the OBI bus works: an address phase and a response phase;
> - how to split a unit into a datapath and a controller, and find the controller's
>   states with one simple rule;
> - how a state diagram becomes SystemVerilog: a state register, next-state logic and
>   output logic.

## The problem

The **program counter** (PC) holds the address of the instruction to execute next. The
**instruction fetch unit** (IFU) is the first stage of the pipeline. It sends the PC to
the instruction memory, waits for the instruction, hands it to the Decode stage, and
moves the PC on to the next instruction.

Take the first instruction after reset. The PC is `0x0000_0000`, and the memory holds
`0x00500093` there, which is `addi x1, x0, 5`. The IFU sends address `0` to the memory.
A few cycles later the memory answers with `0x00500093`. The IFU offers this word to
Decode on `InstrF`, together with `PCF = 0x0000_0000` and `PCPlus4F = 0x0000_0004`, which
later stages need for jumps and for `auipc`. When Decode takes it, the PC becomes `4`, and
it all starts again.

If every step took one cycle, the IFU would be a register and an adder. Three things make
it harder:

1. **The memory decides when it answers.** A read can take one cycle or ten.
2. **Decode may be busy.** The instruction must then wait in the IFU, unchanged.
3. **A jump changes the plan.** A jump or a taken branch is resolved in the Execute
   stage, two stages later. It sends a one-cycle pulse `PCSrcE` with the new address
   `PCTargetE`, and the next instruction must come from there.

## Theory

### A read on the OBI bus

HIPV's stages talk to memory over **OBI** (Open Bus Interface). The unit that starts a
transfer is the **master**, here the IFU; the unit that answers is the **slave**, here the
memory. A read has two phases:

- **Address phase.** The master raises `ObiReqF` and puts the address on `ObiAddrF`. It
  holds both until the slave raises `ObiGntF` (grant). The transfer is accepted at the
  rising edge where both are 1.
- **Response phase.** At least one cycle after the grant, the slave raises `ObiRvalidF`
  for one cycle. In that cycle `ObiRdataF` holds the data.

![Two OBI reads on the instruction port](../figures/ifu_obi.svg)

*Two reads on the instruction port. Each read is granted in one cycle (2 and 6) and
answered in the next (3 and 7). The slave decides both delays.*

One consequence matters later: once a request is granted, the transfer is **committed**.
The response will come, and OBI has no way to cancel it. Chapter 11 describes the whole
protocol.

### Handing the instruction on: valid and ready

Between two pipeline stages HIPV uses a **valid/ready handshake**. The stage that sends
raises **valid** and holds its data steady. The stage that receives raises **ready** when
it can take the data. The data moves at the rising edge where both are 1. Until then the
sender keeps waiting. Here the signals are `ValidF` (from the IFU) and `ReadyD` (from
Decode).

![The valid/ready handshake between IFU and Decode](../figures/ifu_handshake.svg)

*`I0` is valid from cycle 4, but Decode is busy (`ReadyD = 0`) until cycle 6. The
transfer happens in cycle 6, where both signals are high. `InstrF` and `PCF` stay steady
while the IFU waits.*

There is no separate stall signal: a busy stage keeps `ready` low, and the stage before
it waits. Chapter 3 explains the handshake in full.

### Datapath and controller

A unit like the IFU has two parts. The **datapath** holds and moves the data: registers,
adders and multiplexers. The **controller** decides, in every cycle, which registers load
and what the unit tells its neighbours. The fetch datapath needs a PC register, an adder
for `PC + 4`, a multiplexer that picks the next PC, and a register for the fetched
instruction. Its controller is a **finite state machine** (FSM).

![The general structure of an FSM](../figures/fsm-structure.svg)

*Every FSM has three parts: next-state logic, the state register and output logic.
Outputs of a **Moore** machine depend only on the state; outputs of a **Mealy** machine
also depend on the inputs, so they can react in the same cycle.*

How do you find the states? Use this rule: **one state for every "wait for X"**. Each wait
ends with a handshake signal, and that signal becomes the condition on the arrow that
leaves the state. Then ask two questions for each state: what must the FSM drive *while*
it waits (often a Moore output), and what must happen *in the cycle* the wait ends (often
a Mealy output, such as a one-cycle register enable).

## The model

You design the fetch controller yourself in Exercise 1, so here we apply the method to a
smaller unit on the same bus: `obiwriter`. It writes one 32-bit word to an OBI slave for
every `Start` pulse, and reports `Busy` while it works.

It waits for three things, so it has three states:

| State | Waits for | Ends with |
|---|---|---|
| `IDLE` | a command | `Start` |
| `ADDR` | the grant (address phase) | `ObiGnt` |
| `RESP` | the response (response phase) | `ObiRvalid` |

```mermaid
stateDiagram-v2
    [*] --> IDLE : reset
    IDLE --> ADDR : Start
    ADDR --> RESP : ObiGnt
    RESP --> IDLE : ObiRvalid
```

*State diagram of `obiwriter`. Without a true condition, the FSM stays in its state.*

The outputs follow from the two questions. In `ADDR` the master must request the bus.
In `IDLE`, in the cycle `Start` arrives, the address and data registers must capture the
command; one cycle later `Addr` and `Data` may already have changed.

| State | `ObiReq` | `Busy` | `LoadEn` |
|---|---|---|---|
| `IDLE` | 0 | 0 | `Start` |
| `ADDR` | 1 | 1 | 0 |
| `RESP` | 0 | 1 | 0 |

*Outputs of `obiwriter`. `LoadEn` is a Mealy output: it depends on the input `Start`.*

## From model to SystemVerilog

Each part of the model becomes one block of code. The excerpts come from
[`book/examples/obiwriter/obiwriter.sv`](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/book/examples/obiwriter),
which has its own test.

**The states** become an enumerated type and a **state register**. The register is the
only memory in the FSM. On reset it loads the start state, synchronously, like every
register in HIPV.

<!-- code: begin
fence ```systemverilog
inc ../../examples/obiwriter/obiwriter.sv:state
fence ```
-->
```systemverilog
  typedef enum logic [1:0] {IDLE, ADDR, RESP} statetype;

  statetype State, NextState;
  logic     LoadEn;

  // state register
  always_ff @(posedge clk)
    if (reset) State <= IDLE;
    else       State <= NextState;
```
<!-- code: end -->

**The arrows** become the **next-state logic**, one `always_comb` block. It starts with a
default, "stay where you are", so every path through the block assigns `NextState`. Without
the default, a path that assigns nothing would need memory, and the tool would build a
latch. Then there is one `case` item per state and one `if` per arrow.

<!-- code: begin
fence ```systemverilog
inc ../../examples/obiwriter/obiwriter.sv:next
fence ```
-->
```systemverilog
  // next-state logic
  always_comb begin
    NextState = State;  // default: hold
    case (State)
      IDLE:    if (Start)     NextState = ADDR;
      ADDR:    if (ObiGnt)    NextState = RESP;
      RESP:    if (ObiRvalid) NextState = IDLE;
      default: NextState = IDLE;
    endcase
  end
```
<!-- code: end -->

**The output table** becomes one assignment per output. A Moore output compares only the
state; a Mealy output also uses an input.

<!-- code: begin
fence ```systemverilog
inc ../../examples/obiwriter/obiwriter.sv:outputs
fence ```
-->
```systemverilog
  // outputs
  assign ObiReq = (State == ADDR);            // Moore: state only
  assign Busy   = (State != IDLE);            // Moore
  assign LoadEn = (State == IDLE) & Start;    // Mealy: state and input
```
<!-- code: end -->

**The datapath** is built structurally from the generic blocks in `hipv/rtl/generic`,
here two `flopenr` registers with an enable. The controller steers them through `LoadEn`.

<!-- code: begin
fence ```systemverilog
inc ../../examples/obiwriter/obiwriter.sv:datapath
fence ```
-->
```systemverilog
  // datapath: address and data registers, loaded when a write starts
  flopenr #(32) addrreg(.clk(clk), .reset(reset), .en(LoadEn), .D(Addr), .Q(ObiAddr));
  flopenr #(32) datareg(.clk(clk), .reset(reset), .en(LoadEn), .D(Data), .Q(ObiWdata));

  assign ObiWe = 1'b1;    // this master only writes
  assign ObiBe = 4'hF;    // always a whole word
```
<!-- code: end -->

In Exercise 1 the first part is already written for you. This is the start of the fetch
controller, from
[`rtl/core/ifu/ifuctrl.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/core/ifu/ifuctrl.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/core/ifu/ifuctrl.sv:22:30
fence ```
-->
```systemverilog

module ifuctrl (input  logic clk, reset,
                input  logic ObiGntF, ObiRvalidF, // From OBI memory
                input  logic ReadyD, PCSrcE,  // From Decode and Execute
                output logic ObiReqF, PCEnF, InstrEnF, ValidF);

  typedef enum logic [1:0] {REQUEST, WAIT_RESP, DONE} statetype;

  statetype State, NextState;
```
<!-- code: end -->

## In HIPV

The fetch controller follows the same method, with two differences.

- **It also waits for Decode.** After the response, the instruction stays in the IFU
  until Decode takes it. That is a third wait, so the controller has a third state.
- **It must handle a redirect.** `PCSrcE` can arrive in any state. The instruction being
  fetched then belongs to the wrong path and must never reach Decode. The hard case is a
  request that was already granted: its response arrives later, when `PCSrcE` is long
  gone. Think about what the FSM must remember. This is the Challenge of Exercise 1.

Some things are simpler than in a fast processor, on purpose:

- **One transaction at a time.** The IFU requests, waits for the response and hands the
  instruction on before it asks again. Even with a perfect memory it fetches at most one
  instruction every three cycles. A prefetch buffer would give one per cycle, but first
  the core must be correct.
- **Fixed reset address.** The PC starts at `0x0000_0000`.
- **Address stability.** A redirect in the address phase, before the grant, changes
  `ObiAddrF` while `ObiReqF` is high. Strict OBI forbids this; HIPV's memory tolerates it.

## Common mistakes

| Symptom | Cause |
|---|---|
| Verilator stops with a `LATCH` error | A path through `always_comb` assigns nothing to `NextState`. Put the default at the top. |
| The memory sees each request twice | The request stays high after the grant. |
| `ValidF` is high, but `InstrF` holds an old word | The instruction register loads in a cycle without a response. |
| An instruction is skipped while Decode is busy | The PC moves on before Decode has taken the instruction. |
| After a jump, Decode gets one instruction from the old path | `ValidF` is not blocked in the cycle of the redirect. |
| `State` is `X` in the waveform | The state register is not reset. |

## Now you try

Open [Exercise 1 — Instruction fetch](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/01-fetch).
You draw the state diagram of the fetch controller, write its next-state logic and
outputs, and build the PC datapath.
