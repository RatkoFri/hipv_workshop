# Exercise 1 — Instruction fetch

> These exercises accompany the **Design your own RISC-V SoC** workshop
> run within **CC Chip.si**, the Slovenian Competence Center on Chips and
> Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

In this exercise you build the **instruction fetch unit** (IFU), the first stage of the
HIPV pipeline. It reads instructions from memory over the OBI bus and hands them to the
Decode stage. You design its controller, a state machine called `ifuctrl`, and then
build the datapath around it in `ifu`: the PC register, the `PC + 4` adder, the
next-PC multiplexer and the instruction register.

```text
 hipv_soc
 ┌───────────────────────────────────────────────────────┐
 │  hipv_core:  IFU → IDU → IEU → LSU → WBU              │
 │               ▲ this exercise                         │
 │               │ instructions (OBI read)               │
 │  ┌────────────┴───────────────────────────────────┐   │
 │  │                   obi_xbar                     │   │
 │  └──┬──────────┬──────────┬──────────┬──────────┬─┘   │
 │   IMEM       DMEM       UART       TIMER      GPIO    │
 └───────────────────────────────────────────────────────┘
```

About 45 minutes for Steps 1–4. The Challenge is optional.

> Read [§6 *Instruction fetch*](../book/src/processor/fetch.md) before you start.

---

## What you'll practise

- Finding the states of a controller from a specification: one state per "wait for X".
- Writing an FSM as a state register, next-state logic with a default, and output logic.
- Telling **Moore** outputs (state only) from **Mealy** outputs (state and inputs).
- Building a datapath **structurally** from generic blocks.
- *(Challenge)* Adding one bit of state to remember an event that has already passed.

---

## Background

A fetch has three waits. The IFU **requests** the instruction at `PCF` and waits for the
memory's grant (`ObiGntF`). It then **waits for the response** (`ObiRvalidF`), when
`ObiRdataF` holds the instruction. Finally it **offers** the instruction to Decode
(`ValidF`) and waits until Decode takes it (`ReadyD`). Only then does the PC move on, to
`PCF + 4`, and the next fetch starts.

A jump or a taken branch is resolved in Execute. Execute then raises `PCSrcE` for one
cycle, with the new address on `PCTargetE`. The PC must load `PCTargetE`, and the
instruction in the IFU belongs to the wrong path: Decode must never see it.

The state type is given:

```systemverilog
typedef enum logic [1:0] {REQUEST, WAIT_RESP, DONE} statetype;
```

## Interface

`ifuctrl`, the controller you write in Steps 1–3:

| Port | Direction | Width | Meaning |
|---|---|---|---|
| `clk`, `reset` | in | 1 | Clock; synchronous reset, active high |
| `ObiGntF` | in | 1 | Memory grants the request |
| `ObiRvalidF` | in | 1 | Memory response valid: the instruction is on `ObiRdataF` |
| `ReadyD` | in | 1 | Decode takes the instruction at the next rising edge |
| `PCSrcE` | in | 1 | Redirect from Execute (one-cycle pulse) |
| `ObiReqF` | out | 1 | Request an instruction from memory |
| `PCEnF` | out | 1 | Enable of the PC register |
| `InstrEnF` | out | 1 | Enable of the instruction register |
| `ValidF` | out | 1 | The instruction on `InstrF` is valid for Decode |

`ifu`, the whole stage, which you complete in Step 4:

| Port | Direction | Width | Meaning |
|---|---|---|---|
| `clk`, `reset` | in | 1 | Clock; synchronous reset, active high; the PC resets to 0 |
| `ReadyD` | in | 1 | Decode takes the instruction |
| `ValidF` | out | 1 | `InstrF`, `PCF`, `PCPlus4F` are valid |
| `PCSrcE` | in | 1 | Redirect: load the PC from `PCTargetE` |
| `PCTargetE` | in | 32 | Branch or jump target from Execute |
| `InstrF` | out | 32 | Fetched instruction |
| `PCF` | out | 32 | PC of `InstrF` |
| `PCPlus4F` | out | 32 | `PCF + 4` |
| `ObiReqF` | out | 1 | OBI request |
| `ObiGntF` | in | 1 | OBI grant |
| `ObiAddrF` | out | 32 | OBI address: the current PC |
| `ObiRvalidF` | in | 1 | OBI response valid |
| `ObiRdataF` | in | 32 | OBI response data: the instruction |

---

## Model it first

Draw the state diagram of `ifuctrl` without the Challenge. The states are given. For
every state, draw the arrows that leave it and label each with its condition. An FSM
without a true condition stays where it is; you don't need to draw those arrows.

```mermaid
stateDiagram-v2
    [*] --> REQUEST : reset
    REQUEST
    WAIT_RESP
    DONE
```

Then fill in the outputs, for `PCSrcE = 0`. Write `0`, `1` or the name of an input.

| State | `ObiReqF` | `InstrEnF` | `ValidF` | `PCEnF` |
|---|---|---|---|---|
| `REQUEST` | | | | |
| `WAIT_RESP` | | | | |
| `DONE` | | | | |

Finally: what changes in your diagram and your table when `PCSrcE = 1` arrives while the
FSM is in `DONE`?

<details>
<summary><strong>Show the model</strong></summary>

```mermaid
stateDiagram-v2
    [*] --> REQUEST : reset
    REQUEST --> WAIT_RESP : ObiGntF
    WAIT_RESP --> DONE : ObiRvalidF
    DONE --> REQUEST : ReadyD | PCSrcE
```

| State | `ObiReqF` | `InstrEnF` | `ValidF` | `PCEnF` |
|---|---|---|---|---|
| `REQUEST` | 1 | 0 | 0 | 0 |
| `WAIT_RESP` | 0 | `ObiRvalidF` | 0 | 0 |
| `DONE` | 0 | 0 | 1 | `ReadyD` |

`ObiReqF` and `ValidF` are Moore outputs. `InstrEnF` and `PCEnF` are Mealy outputs: the
register must load in the same cycle the response arrives or Decode takes the instruction.

With `PCSrcE = 1` in `DONE`: the FSM goes to `REQUEST` even if `ReadyD = 0`, `ValidF` is 0
in that cycle, and `PCEnF` is 1 so the PC loads the target. `PCEnF` is 1 on a redirect in
every state.

</details>

---

## Step-by-step

### Step 0 — Run the tests

From the root of the repository, with your Python environment active (see
[Exercise 0](../00-getting-started/README.md#step-0--set-up-and-run-your-first-test)):

```sh
cd 01-fetch
make
```

There are two test files. `test_ifuctrl.py` tests the controller on its own, and every
test belongs to one step. `test_ifu.py` tests the whole stage with a memory model. At the
start almost everything fails. Open `ifuctrl.sv`: the ports, the state type and the state
register are given; the comments mark what you write in which step.

### Step 1 — Next-state logic

In `ifuctrl.sv`, write the `case` statement in the `always_comb` block, from your state
diagram. Leave out the redirect for now.

> **Hint.** The default `NextState = State` is already there, so a state only needs an
> `if` for the arrow that leaves it. Add a `default:` item that goes to `REQUEST`.

```sh
make COCOTB_TESTCASE=test_request_waits_for_grant,test_wait_resp_waits_for_rvalid,test_done_waits_for_ready
```

Expected: `ifuctrl  PASS  3/3`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 1 ifuctrl.sv -->
```systemverilog
    case (State)
      REQUEST:   if (ObiGntF)    NextState = WAIT_RESP;
      WAIT_RESP: if (ObiRvalidF) NextState = DONE;
      DONE:      if (ReadyD)     NextState = REQUEST;
      default:   NextState = REQUEST;
    endcase
```

</details>

### Step 2 — Outputs

Replace the four constants with your output table. Still no redirect.

> **Hint.** Each output is one `assign`. Compare the state with `(State == DONE)`, and
> combine with an input using `&`.

```sh
make COCOTB_TESTCASE=test_outputs_in_request,test_outputs_in_wait_resp,test_outputs_in_done
```

Expected: `ifuctrl  PASS  3/3`.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 2 ifuctrl.sv -->
```systemverilog
  assign ObiReqF  = (State == REQUEST);
  assign PCEnF    = (State == DONE) & ReadyD;
  assign InstrEnF = (State == WAIT_RESP) & ObiRvalidF;
  assign ValidF   = (State == DONE);
```

</details>

### Step 3 — Redirect

Add `PCSrcE` where no response is on its way. The PC must load the target at once, in
any state. In `DONE`, the instruction is dropped: Decode must not see it, even in the
cycle of the redirect, and the FSM starts a new fetch.

```sh
make COCOTB_TESTCASE=test_redirect_loads_pc,test_redirect_in_done,test_redirect_in_request
```

Expected: `ifuctrl  PASS  3/3`. A plain `make` now shows `ifuctrl  FAIL  10/13`: the three
failing tests belong to the Challenge.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 3 ifuctrl.sv -->
```systemverilog
      DONE:      if (PCSrcE | ReadyD) NextState = REQUEST;
...
  assign PCEnF    = PCSrcE | ((State == DONE) & ReadyD);
...
  assign ValidF   = (State == DONE) & ~PCSrcE;
```

</details>

### Step 4 — The datapath

Open `ifu.sv`. The controller is already instantiated. Sketch the datapath first: the PC
register, the adder for `PCF + 4`, the multiplexer that picks the next PC, and the
instruction register. Then instantiate the four blocks and drive `ObiAddrF`.

> **Hint.** The generic blocks are in [`hipv/rtl/generic`](../hipv/rtl/generic/README.md).
> `mux2` selects `D1` when `S = 1`. Check every enable: which controller output loads
> which register?

```sh
make
```

Expected: `ifu  FAIL  5/6`. Only `test_redirect_midfetch` fails; it belongs to the
Challenge.

<details>
<summary><strong>Show the solution</strong></summary>

![The IFU datapath](figures/ifu.svg)

<!-- check: step 4 ifu.sv -->
```systemverilog
  // next PC selection: sequential or redirect from Execute
  mux2 #(32)    pcmux(.D0(PCPlus4F), .D1(PCTargetE), .S(PCSrcE), .Y(PCNextF));

  // PC register
  flopenr #(32) pcreg(.clk(clk), .reset(reset), .en(PCEnF), .D(PCNextF), .Q(PCF));

  // sequential PC
  adder #(32)   pcadd4(.A(PCF), .B(32'd4), .Y(PCPlus4F));

  // fetched instruction register
  flopenr #(32) instrreg(.clk(clk), .reset(reset), .en(InstrEnF), .D(ObiRdataF), .Q(InstrF));

  // the OBI address is the current PC
  assign ObiAddrF = PCF;
```

</details>

---

## Checkpoints

- [ ] `make` shows `ifuctrl  10/13` and `ifu  5/6`, or all tests with the Challenge.
- [ ] Your state diagram matches your `case` statement, arrow for arrow.
- [ ] You can explain why `PCEnF` must be a Mealy output.
- [ ] You can explain why this IFU fetches at most one instruction every three cycles.
- [ ] Verilator prints no `LATCH` error, and no warning for your files.

---

## Challenge

A redirect can also arrive while a response is still **on its way**: the memory has
granted the request for the old PC, but has not answered yet.

**Why this is a problem.** Once the memory has granted a request, the transfer is
committed: a response *will* arrive, and OBI has no way to cancel it. OBI responses
carry no ID either, so the only way to tell which request a response belongs to is the
order. The response for the old PC holds an instruction from the wrong path. The IFU
must:

1. not hand it to Decode, and
2. not request the new PC before the stale response has arrived. Otherwise the stale
   response would be taken as the answer to the new request.

`PCSrcE` lasts one cycle, but on a slow memory the stale response can arrive many
cycles later. The FSM therefore needs one bit of memory that says "the response I am
waiting for belongs to the wrong path". In HIPV that bit is `DiscardF`. It is already
declared and registered in the starter file, next to `State`.

**Model it first.** A redirect arrives in `WAIT_RESP`, on a memory that answers two
cycles after the grant (`A` = old PC, `T` = target). Fill in `DiscardF`, `InstrEnF` and
`State` for cycles 3 and 4.

| Cycle | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| `State` | `REQUEST` | `WAIT_RESP` | `WAIT_RESP` | ? | `WAIT_RESP` | `WAIT_RESP` | `DONE` |
| `ObiGntF` | 1 | 0 | 0 | ? | 0 | 0 | 0 |
| `PCSrcE` | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| `ObiRvalidF` | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| `DiscardF` | 0 | 0 | ? | ? | 0 | 0 | 0 |
| `InstrEnF` | 0 | 0 | ? | 0 | 0 | 1 | 0 |
| `PCF` | `A` | `A` | `T` | `T` | `T` | `T` | `T` |

Then write the rules: in which states, and on which inputs, is `DiscardF` set and
cleared? Two more cases need thought: a redirect in the very cycle of the grant, and a
redirect in the very cycle the response arrives.

<details>
<summary><strong>Show the model</strong></summary>

| Cycle | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| `State` | `REQUEST` | `WAIT_RESP` | `WAIT_RESP` | `REQUEST` | `WAIT_RESP` | `WAIT_RESP` | `DONE` |
| `ObiGntF` | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| `PCSrcE` | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| `ObiRvalidF` | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| `DiscardF` | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| `InstrEnF` | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| `PCF` | `A` | `A` | `T` | `T` | `T` | `T` | `T` |

| State | Condition | `DiscardF` next | Why |
|---|---|---|---|
| `REQUEST` | `ObiGntF & PCSrcE` | 1 | The grant commits the old request on this same edge |
| `REQUEST` | otherwise | 0 | Nothing is committed yet |
| `WAIT_RESP` | `ObiRvalidF` | 0 | The awaited response arrives and is consumed |
| `WAIT_RESP` | `~ObiRvalidF & PCSrcE` | 1 | The old response has not arrived yet |
| `DONE` | – | holds (0) | No transfer is outstanding |

A redirect in the cycle the response arrives needs no flag: the response is dropped at
once (`InstrEnF` is gated by `~PCSrcE`), and the FSM goes back to `REQUEST`.

</details>

Now change `ifuctrl.sv`: compute `NextDiscardF` next to `NextState`, go from `WAIT_RESP`
back to `REQUEST` when the response is stale, and never capture a stale response.

```sh
make COCOTB_TESTCASE=test_redirect_at_grant,test_redirect_in_wait_resp,test_redirect_with_response,test_redirect_midfetch
```

Expected: `ifuctrl  PASS  3/3` and `ifu  PASS  1/1`. A plain `make` passes every test.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step C ifuctrl.sv -->
```systemverilog
      REQUEST:   begin NextState    = ObiGntF ? WAIT_RESP : REQUEST;
                       NextDiscardF = ObiGntF & PCSrcE; end
      WAIT_RESP: if (ObiRvalidF) begin NextState    = (DiscardF | PCSrcE) ? REQUEST : DONE;
                                       NextDiscardF = 1'b0; end
                 else NextDiscardF = DiscardF | PCSrcE;
...
  assign InstrEnF = (State == WAIT_RESP) & ObiRvalidF & ~DiscardF & ~PCSrcE;
```

The decision in `WAIT_RESP` reads the **current** `DiscardF`, while the clear is
scheduled for the next cycle through `NextDiscardF`. The flag is therefore still valid in
the cycle the stale response is examined.

</details>

---

## Solution

Try all the steps yourself first. These are the reference files from
[`hipv/rtl/core/ifu/`](../hipv/rtl/core/ifu/); `make SOLUTION=1` runs the tests on them.

<details>
<summary><strong>Show the full solution: <code>ifuctrl.sv</code></strong></summary>

<!-- check: solution ifuctrl.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// ifuctrl
//
// Purpose: Control FSM for the Instruction Fetch Unit.
//          One OBI transaction is outstanding at a time:
//            REQUEST   - drive ObiReqF, wait for ObiGntF
//            WAIT_RESP - wait for ObiRvalidF, capture the instruction
//            DONE      - present the instruction (ValidF) until the
//                        Decode stage takes it (ReadyD)
//          A redirect (PCSrcE) loads the PC with the branch target,
//          kills ValidF and marks any outstanding response as stale
//          (DiscardF) so it is dropped when it arrives.
//          State and DiscardF are both held in the same current/next
//          pair, so the decision in WAIT_RESP is taken on the current
//          DiscardF while its clear is scheduled for the next cycle.
//          Simplification: a redirect during REQUEST before ObiGntF
//          changes ObiAddrF while ObiReqF is high; a fully compliant
//          OBI master would keep the address phase stable.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module ifuctrl (input  logic clk, reset,
                input  logic ObiGntF, ObiRvalidF, // From OBI memory
                input  logic ReadyD, PCSrcE,  // From Decode and Execute
                output logic ObiReqF, PCEnF, InstrEnF, ValidF);

  typedef enum logic [1:0] {REQUEST, WAIT_RESP, DONE} statetype;

  statetype State, NextState;
  logic     DiscardF, NextDiscardF;

  // state register
  always_ff @(posedge clk)
    if (reset) begin
      State    <= REQUEST;
      DiscardF <= 1'b0;
    end else begin
      State    <= NextState;
      DiscardF <= NextDiscardF;
    end

  // next state logic
  always_comb begin
    NextState    = State;  // defaults: hold
    NextDiscardF = DiscardF;
    case (State)
      // the grant commits the transaction on this edge, so a redirect
      // in the same cycle already has a wrong-path response coming
      REQUEST:   begin NextState    = ObiGntF ? WAIT_RESP : REQUEST;
                       NextDiscardF = ObiGntF & PCSrcE; end
      // the awaited response clears the flag; with no response yet, a
      // redirect makes the outstanding one stale
      WAIT_RESP: if (ObiRvalidF) begin NextState    = (DiscardF | PCSrcE) ? REQUEST : DONE;
                                       NextDiscardF = 1'b0; end
                 else NextDiscardF = DiscardF | PCSrcE;
      DONE:      if (PCSrcE | ReadyD) NextState = REQUEST;
      default:   NextState = REQUEST;
    endcase
  end

  // outputs
  assign ObiReqF  = (State == REQUEST);
  assign PCEnF    = PCSrcE | ((State == DONE) & ReadyD);
  assign InstrEnF = (State == WAIT_RESP) & ObiRvalidF & ~DiscardF & ~PCSrcE;
  assign ValidF   = (State == DONE) & ~PCSrcE;

endmodule
```

</details>

<details>
<summary><strong>Show the full solution: <code>ifu.sv</code></strong></summary>

<!-- check: solution ifu.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// ifu
//
// Purpose: Instruction Fetch Unit for the HIPV core (F stage).
//          Fetches instructions from memory over an OBI master port
//          (read-only subset: Req/Gnt address phase, Rvalid/Rdata
//          response phase, as on the CV32E40P instruction interface).
//          Holds the PC, computes PC+4 and selects the next PC
//          between the sequential address and the branch/jump target
//          resolved in the Execute stage.
//          The stage output (InstrF, PCF, PCPlus4F) is qualified by a
//          valid/ready handshake: ValidF marks a valid fetched
//          instruction, ReadyD is the Decode stage accepting it.
// Author:  Ratko Pilipovic
// Date:    10 August 2026
///////////////////////////////////////////////////////////////////////

module ifu (input  logic        clk, reset,
            // pipeline handshake and redirect
            input  logic        ReadyD,
            output logic        ValidF,
            input  logic        PCSrcE,
            input  logic [31:0] PCTargetE,
            // stage outputs to Decode
            output logic [31:0] InstrF,
            output logic [31:0] PCF, PCPlus4F,
            // OBI master port to instruction memory
            output logic        ObiReqF,
            input  logic        ObiGntF,
            output logic [31:0] ObiAddrF,
            input  logic        ObiRvalidF,
            input  logic [31:0] ObiRdataF);

  logic [31:0] PCNextF;
  logic        PCEnF, InstrEnF;

  // fetch control FSM
  ifuctrl ctrl(.clk(clk), .reset(reset), .ObiGntF(ObiGntF), .ObiRvalidF(ObiRvalidF),
               .ReadyD(ReadyD), .PCSrcE(PCSrcE), .ObiReqF(ObiReqF), .PCEnF(PCEnF),
               .InstrEnF(InstrEnF), .ValidF(ValidF));

  // next PC selection: sequential or redirect from Execute
  mux2 #(32)    pcmux(.D0(PCPlus4F), .D1(PCTargetE), .S(PCSrcE), .Y(PCNextF));

  // PC register
  flopenr #(32) pcreg(.clk(clk), .reset(reset), .en(PCEnF), .D(PCNextF), .Q(PCF));

  // sequential PC
  adder #(32)   pcadd4(.A(PCF), .B(32'd4), .Y(PCPlus4F));

  // fetched instruction register
  flopenr #(32) instrreg(.clk(clk), .reset(reset), .en(InstrEnF), .D(ObiRdataF), .Q(InstrF));

  // the OBI address is the current PC
  assign ObiAddrF = PCF;

endmodule
```

</details>

---

## What's next

In [**Exercise 2 — Instruction decode**](../02-decode/README.md) you take the instruction from the IFU and turn
its bits into control signals and operands.
