# Exercise 8 — SoC integration

> These exercises accompany the **Design your own RISC-V SoC** workshop
> run within **CC Chip.si**, the Slovenian Competence Center on Chips and
> Semiconductor Technologies ([cc-chip.si](https://cc-chip.si/about/)).

Your PWM from Exercise 7 works on its own. Now it becomes part of the SoC. You give it
a region in the address map, teach the address decoder to find it, and connect it to
the crossbar. At the end, a program running on the HIPV core configures the PWM, and
the SoC pin `PwmOut` shows the waveform.

```text
 hipv_soc
 ┌───────────────────────────────────────────────────────────────┐
 │  hipv_core                                                    │
 │  ┌─────────────────────────────────────────────────────────┐  │
 │  │  obi_xbar          obi_decoder ◀── Step 2               │  │
 │  └──┬─────────┬─────────┬─────────┬─────────┬─────────┬────┘  │
 │   IMEM      DMEM      UART      TIMER     GPIO      PWM ◀── Step 3
 │                                                               │
 │  hipv_soc_pkg: the address map ◀── Step 1                     │
 └───────────────────────────────────────────────────────┬───────┘
                                                      PwmOut
```

About 40 minutes.

> Read [§11 *The OBI bus and the address map*](../book/src/soc/obi.md) before you start.

---

## What you'll practise

- Extending an **address map**: choosing a region that is aligned and does not overlap.
- Writing an **address decoder** line: which bits to compare, and why.
- Connecting a module to a **parameterised interconnect** through flattened ports.
- Keeping the hardware and the test model of the map **in step**.

---

## Background

Adding a slave to HIPV touches four files. You edit copies of them in this folder;
`hipv/` stays unchanged.

| File here | Copy of | Change |
|---|---|---|
| `hipv_soc_pkg.sv` | `hipv/config/hipv_soc_pkg.sv` | slave index, `NUM_SLAVES`, base and size |
| `socmap.py` | `hipv/tb/common/socmap.py` | the same map, for the tests |
| `obi_decoder.sv` | `hipv/rtl/interconnect/obi_decoder.sv` | one `SlaveSel` line |
| `hipv_soc.sv` | `hipv/rtl/top/hipv_soc.sv` | the `pwm` instance |

The crossbar `obi_xbar` does not change: all its per-slave logic is generated from
`NUM_SLAVES`.

HIPV's own guide for this is
[`hipv/docs/ADDING_A_SLAVE.md`](../hipv/docs/ADDING_A_SLAVE.md), and its running
example is the same PWM. Two notes on it:

- Its section 6 says "`hipv_soc.sv` (when it exists)". It exists: it is the file you
  edit in Step 3.
- HIPV's decoder test uses `0x2000_3000` as an unmapped address. That is now the PWM,
  so `test_obi_decoder.py` here uses `0x2000_4000` instead.

The SoC test runs a program, `gen_prog.py`. It is HIPV's SoC test program plus a few
instructions at the end: it writes `PERIOD = 20`, `DUTY = 5` and `CTRL = 1` to the PWM,
reads `DUTY` back and sends it over the UART.

## Interface

New in the address map:

| Constant | Value | Meaning |
|---|---|---|
| `NUM_SLAVES` | 6 | was 5 |
| `SLAVE_PWM` | 5 | index of the PWM slave port |
| `PWM_BASE` | `0x2000_3000` | first address of the region |
| `PWM_SIZE` | `0x0000_1000` | 4 KiB |

New port of `hipv_soc`: `PwmOut`, output, 1 bit, given in the starter.

Slave port `s` of the crossbar is a slice of flattened vectors: bit `s` of `SReq`,
`SGnt`, `SWe` and `SRvalid`, bits `[s*4 +: 4]` of `SBe`, and bits `[s*32 +: 32]` of
`SAddr`, `SWdata` and `SRdata`.

---

## Model it first

**1. The address map.** Add the PWM row and fill in the last column for every row: the
address bits the decoder compares, and the value they must have.

| Slave | Index | Base | Size | Compare |
|---|---|---|---|---|
| IMEM | 0 | `0x0000_0000` | 64 KiB | `Addr[31:16] == 0x0000` |
| DMEM | 1 | `0x1000_0000` | 64 KiB | |
| UART | 2 | `0x2000_0000` | 4 KiB | |
| TIMER | 3 | `0x2000_1000` | 4 KiB | |
| GPIO | 4 | `0x2000_2000` | 4 KiB | |
| PWM | | | | |

**2. Three addresses.** Which slave does each one select, and which register inside it?

| Address | Slave | Offset |
|---|---|---|
| `0x2000_3008` | | |
| `0x2000_2FFC` | | |
| `0x2000_4000` | | |

**3. Before the decoder knows the PWM.** The program stores to `0x2000_3004`, then
loads from `0x2000_3008`. What does the core see if the package has the PWM but the
decoder does not?

<details>
<summary><strong>Show the models</strong></summary>

| Slave | Index | Base | Size | Compare |
|---|---|---|---|---|
| IMEM | 0 | `0x0000_0000` | 64 KiB | `Addr[31:16] == 0x0000` |
| DMEM | 1 | `0x1000_0000` | 64 KiB | `Addr[31:16] == 0x1000` |
| UART | 2 | `0x2000_0000` | 4 KiB | `Addr[31:12] == 0x20000` |
| TIMER | 3 | `0x2000_1000` | 4 KiB | `Addr[31:12] == 0x20001` |
| GPIO | 4 | `0x2000_2000` | 4 KiB | `Addr[31:12] == 0x20002` |
| PWM | 5 | `0x2000_3000` | 4 KiB | `Addr[31:12] == 0x20003` |

| Address | Slave | Offset |
|---|---|---|
| `0x2000_3008` | PWM | `0x008`: `DUTY` |
| `0x2000_2FFC` | GPIO | `0xFFC`: index `ObiAddr[6:2] = 31`, unused, reads 0 |
| `0x2000_4000` | none: decode error | |

Without the decoder line, `0x2000_3004` matches no region. The crossbar's error
responder grants the store and answers one cycle later, so the store "succeeds" and
does nothing. The load returns 0. The program keeps running: you see the mistake only
in the data. The SoC test shows exactly this: the UART reports 0 instead of 5.

</details>

---

## Step-by-step

### Step 0 — Run the tests

```sh
cd 08-soc-integration
make
```

There are three simulations. `obi_decoder` and `obi_xbar` test the address decode and
the crossbar with your map, and `hipv_soc` runs the program on the whole SoC. The SoC
uses your `../07-pwm/pwm.sv`. If it does not pass `make CHECK=1` in Exercise 7 yet, take
the reference instead:

```sh
make USE_REF=pwm
```

Expected: `test_pwm_in_map` fails, and two `hipv_soc` tests fail.

### Step 1 — The address map

In `hipv_soc_pkg.sv`, make the PWM slave 5: change `NUM_SLAVES` and add `SLAVE_PWM`,
`PWM_BASE` and `PWM_SIZE`. Then add the same entries to `SLAVE` and `REGIONS` in
`socmap.py`.

```sh
make COCOTB_TESTCASE=test_pwm_in_map
```

Expected: `obi_decoder  PASS  1/1`. A plain `make` now fails `test_region_bases`: the
decoder does not know the region yet.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 1 hipv_soc_pkg.sv -->
```systemverilog
  localparam int unsigned NUM_SLAVES = 6;
  ...
  localparam int unsigned SLAVE_PWM   = 5;
  ...
  localparam logic [31:0] PWM_BASE   = 32'h2000_3000;
  localparam logic [31:0] PWM_SIZE   = 32'h0000_1000;  // 4 KiB
```

<!-- check: step 1 socmap.py -->
```python
    "PWM": 5,
    ...
    "PWM": (0x2000_3000, 0x0000_1000),
```

</details>

### Step 2 — The decoder

In `obi_decoder.sv`, add the `SlaveSel` line for the PWM, and add `PWM_SIZE` to the
size check below it.

> **Hint.** Copy the GPIO line. Which constant says how many bits a 4 KiB region
> compares?

```sh
make
```

Expected: `obi_decoder  PASS  5/5` and `obi_xbar  PASS  8/8`. The crossbar test now
reads and writes all six slaves from both masters.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 2 obi_decoder.sv -->
```systemverilog
    SlaveSel[SLAVE_PWM]   = (Addr[31:PERIPH_LSB] == PWM_BASE[31:PERIPH_LSB]);
  ...
  if (UART_SIZE  != 32'd1 << PERIPH_LSB || TIMER_SIZE != 32'd1 << PERIPH_LSB ||
      GPIO_SIZE  != 32'd1 << PERIPH_LSB || PWM_SIZE   != 32'd1 << PERIPH_LSB)
  begin : gen_check_periph
```

</details>

### Step 3 — The instance

In `hipv_soc.sv`, replace the constant on `PwmOut` with an instance of `pwm` on
crossbar slave port `SLAVE_PWM`. The `gpio` instance above it shows the pattern.

```sh
make
make WAVES=1 COCOTB_TESTCASE=test_pwm_output
```

Expected: all three simulations pass, 19 tests. In `dump_hipv_soc.vcd`, find the three
stores to the PWM on `SReq` and `SAddr`, then `PwmOut`: 5 cycles high, 15 low.

<details>
<summary><strong>Show the solution</strong></summary>

<!-- check: step 3 hipv_soc.sv -->
```systemverilog
  pwm pwm(.clk(clk), .reset(reset),
          .ObiReq(SReq[SLAVE_PWM]), .ObiGnt(SGnt[SLAVE_PWM]),
          .ObiAddr(SAddr[SLAVE_PWM*32 +: 32]), .ObiWe(SWe[SLAVE_PWM]),
          .ObiBe(SBe[SLAVE_PWM*4 +: 4]), .ObiWdata(SWdata[SLAVE_PWM*32 +: 32]),
          .ObiRvalid(SRvalid[SLAVE_PWM]), .ObiRdata(SRdata[SLAVE_PWM*32 +: 32]),
          .PwmOut(PwmOut));
```

</details>

---

## Checkpoints

- [ ] `make` passes all 19 tests.
- [ ] You changed four files and not the crossbar.
- [ ] You can explain why a 4 KiB region must start at a multiple of `0x1000`.
- [ ] You can explain why a store to an address the decoder does not know does not hang
      the core, and why that makes such a mistake easy to miss.

---

## Challenge

Add a second PWM, `PWM2`, at the next free region, with its own pin `Pwm2Out`. Which
test in `test_obi_decoder.py` breaks, and why? Fix the test the same way as for the
first PWM, then extend `gen_prog.py` so that the program also starts `PWM2`, with a
different duty cycle.

---

## Solution

<details>
<summary><strong>Show the full <code>hipv_soc_pkg.sv</code></strong></summary>

<!-- check: solution hipv_soc_pkg.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// hipv_soc_pkg
//
// Purpose: SoC-level constants for HIPV: crossbar master and slave
//          indices, the address map, and the arbitration policy
//          encoding. Imported by the interconnect and by the SoC top
//          level so both agree on the map.
// Author:  Ratko Pilipovic
// Date:    12 August 2026
///////////////////////////////////////////////////////////////////////

// not every unit uses every constant; that is fine for a shared package
/* verilator lint_off UNUSEDPARAM */
package hipv_soc_pkg;

  // crossbar masters
  // MASTER_D is index 0 so that fixed-priority arbitration (lowest index
  // wins) favours data accesses over instruction fetch.
  localparam int unsigned NUM_MASTERS = 2;
  localparam int unsigned MASTER_D    = 0;  // load/store unit
  localparam int unsigned MASTER_I    = 1;  // instruction fetch unit

  // crossbar slaves
  localparam int unsigned NUM_SLAVES = 6;
  localparam int unsigned SLAVE_IMEM  = 0;
  localparam int unsigned SLAVE_DMEM  = 1;
  localparam int unsigned SLAVE_UART  = 2;
  localparam int unsigned SLAVE_TIMER = 3;
  localparam int unsigned SLAVE_GPIO  = 4;
  localparam int unsigned SLAVE_PWM   = 5;

  // address map: BASE is the first address, SIZE the region size in
  // bytes. Regions must be power-of-two sized and naturally aligned so
  // the decoder can compare the upper address bits only: Addr[31:16] for
  // the 64 KiB memories and Addr[31:12] for the 4 KiB peripherals. If you
  // change a size, change the matching width in obi_decoder.sv.
  localparam logic [31:0] IMEM_BASE  = 32'h0000_0000;
  localparam logic [31:0] IMEM_SIZE  = 32'h0001_0000;  // 64 KiB
  localparam logic [31:0] DMEM_BASE  = 32'h1000_0000;
  localparam logic [31:0] DMEM_SIZE  = 32'h0001_0000;  // 64 KiB
  localparam logic [31:0] UART_BASE  = 32'h2000_0000;
  localparam logic [31:0] UART_SIZE  = 32'h0000_1000;  // 4 KiB
  localparam logic [31:0] TIMER_BASE = 32'h2000_1000;
  localparam logic [31:0] TIMER_SIZE = 32'h0000_1000;  // 4 KiB
  localparam logic [31:0] GPIO_BASE  = 32'h2000_2000;
  localparam logic [31:0] GPIO_SIZE  = 32'h0000_1000;  // 4 KiB
  localparam logic [31:0] PWM_BASE   = 32'h2000_3000;
  localparam logic [31:0] PWM_SIZE   = 32'h0000_1000;  // 4 KiB

endpackage
/* verilator lint_on UNUSEDPARAM */
```

</details>

<details>
<summary><strong>Show the full <code>socmap.py</code></strong></summary>

<!-- check: solution socmap.py -->
```python
# SoC address map for testbenches. Mirrors config/hipv_soc_pkg.sv.
#
# Keep in step with the package: the decoder test checks the extents of
# every region listed here.

MASTER_D = 0
MASTER_I = 1

SLAVE = {
    "IMEM": 0,
    "DMEM": 1,
    "UART": 2,
    "TIMER": 3,
    "GPIO": 4,
    "PWM": 5,
}

NUM_MASTERS = 2
NUM_SLAVES = len(SLAVE)

# name -> (base, size)
REGIONS = {
    "IMEM": (0x0000_0000, 0x0001_0000),
    "DMEM": (0x1000_0000, 0x0001_0000),
    "UART": (0x2000_0000, 0x0000_1000),
    "TIMER": (0x2000_1000, 0x0000_1000),
    "GPIO": (0x2000_2000, 0x0000_1000),
    "PWM": (0x2000_3000, 0x0000_1000),
}



def base(name):
    return REGIONS[name][0]
```

</details>

<details>
<summary><strong>Show the full <code>obi_decoder.sv</code></strong></summary>

<!-- check: solution obi_decoder.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// obi_decoder
//
// Purpose: Address decoder for the HIPV SoC crossbar. Maps a master
//          address to a one-hot slave select using the address map in
//          hipv_soc_pkg. DecErr is asserted when the address falls
//          outside every mapped region; the crossbar then answers the
//          access from its internal error responder instead of
//          hanging the bus.
//          Purely combinational, one instance per master port.
// Author:  Ratko Pilipovic
// Date:    12 August 2026
///////////////////////////////////////////////////////////////////////

// The package import sits in the header so the port width can follow
// NUM_SLAVES: adding a slave to hipv_soc_pkg resizes SlaveSel here and
// in the crossbar automatically.
// The low 12 address bits are the offset inside a region and are not decoded.
/* verilator lint_off UNUSEDSIGNAL */
module obi_decoder
  import hipv_soc_pkg::*;
  (input  logic [31:0]           Addr,
   output logic [NUM_SLAVES-1:0] SlaveSel,
   output logic                  DecErr);
/* verilator lint_on UNUSEDSIGNAL */

  // A region is selected by the top address bits. The bits below them are
  // the offset inside the region, so they are not compared. This is why
  // regions must be power-of-two sized and aligned to their size.
  localparam int unsigned MEM_LSB    = 16;  // memories are 64 KiB: compare Addr[31:16]
  localparam int unsigned PERIPH_LSB = 12;  // peripherals are 4 KiB: compare Addr[31:12]

  always_comb begin
    SlaveSel = '0;
    SlaveSel[SLAVE_IMEM]  = (Addr[31:MEM_LSB]    == IMEM_BASE[31:MEM_LSB]);
    SlaveSel[SLAVE_DMEM]  = (Addr[31:MEM_LSB]    == DMEM_BASE[31:MEM_LSB]);
    SlaveSel[SLAVE_UART]  = (Addr[31:PERIPH_LSB] == UART_BASE[31:PERIPH_LSB]);
    SlaveSel[SLAVE_TIMER] = (Addr[31:PERIPH_LSB] == TIMER_BASE[31:PERIPH_LSB]);
    SlaveSel[SLAVE_GPIO]  = (Addr[31:PERIPH_LSB] == GPIO_BASE[31:PERIPH_LSB]);
    SlaveSel[SLAVE_PWM]   = (Addr[31:PERIPH_LSB] == PWM_BASE[31:PERIPH_LSB]);
  end

  assign DecErr = ~|SlaveSel;

  // Elaboration-time check, no hardware: the region sizes in hipv_soc_pkg
  // must match the number of bits compared above.
  if (IMEM_SIZE != 32'd1 << MEM_LSB || DMEM_SIZE != 32'd1 << MEM_LSB) begin : gen_check_mem
    $error("memory region size does not match MEM_LSB");
  end
  if (UART_SIZE  != 32'd1 << PERIPH_LSB || TIMER_SIZE != 32'd1 << PERIPH_LSB ||
      GPIO_SIZE  != 32'd1 << PERIPH_LSB || PWM_SIZE   != 32'd1 << PERIPH_LSB)
  begin : gen_check_periph
    $error("peripheral region size does not match PERIPH_LSB");
  end

endmodule
```

</details>

<details>
<summary><strong>Show the full <code>hipv_soc.sv</code></strong></summary>

<!-- check: solution hipv_soc.sv -->
```systemverilog
///////////////////////////////////////////////////////////////////////
// hipv_soc
//
// Purpose: HIPV SoC top level. Connects the RV32I core's two OBI
//          masters (instruction fetch, data) through the OBI crossbar
//          to six slaves: the two windows of the unified dual-port
//          RAM, the UART, the timer, the GPIO and the PWM.
//
//          Memory is one physical RAM behind two crossbar slaves: the
//          IMEM window (port A) and the DMEM window (port B) alias the
//          same words, so a single INIT_FILE image holds code and data
//          and loads can read rodata. See docs/MEMORY.md.
//
//          The crossbar boundary uses flattened packed vectors (the
//          coding standard does not allow arrays of signals as ports),
//          so master m occupies bit m / [m*32 +: 32] and slave s
//          likewise. hipv_soc_pkg supplies the indices.
//
//          The instruction master is read-only: its We/Be/Wdata are
//          tied off here.
// Author:  Ratko Pilipovic
// Date:    19 August 2026
///////////////////////////////////////////////////////////////////////

module hipv_soc
  import hipv_soc_pkg::*;
  #(parameter RAM_ADDR_WIDTH = 14,       // words: 2^14 = 64 KiB
    parameter INIT_FILE      = "",       // $readmemh image, synthesis-time
    parameter GPIO_WIDTH     = 8)
  (input  logic                   clk, reset,
   // UART pins
   output logic                   Tx,
   input  logic                   Rx,
   // GPIO pins
   input  logic [GPIO_WIDTH-1:0]  GpioIn,
   output logic [GPIO_WIDTH-1:0]  GpioOut,
   // timer compare match (future machine-timer interrupt)
   output logic                   TimerOverflow,
   // PWM output
   output logic                   PwmOut);

  // core masters
  logic        ObiIReq, ObiIGnt, ObiIRvalid;
  logic [31:0] ObiIAddr, ObiIRdata;
  logic        ObiDReq, ObiDGnt, ObiDWe, ObiDRvalid;
  logic [3:0]  ObiDBe;
  logic [31:0] ObiDAddr, ObiDWdata, ObiDRdata;

  // crossbar master side (flattened)
  logic [NUM_MASTERS-1:0]    MReq, MGnt, MWe, MRvalid;
  logic [NUM_MASTERS*32-1:0] MAddr, MWdata, MRdata;
  logic [NUM_MASTERS*4-1:0]  MBe;

  // crossbar slave side (flattened)
  logic [NUM_SLAVES-1:0]     SReq, SGnt, SWe, SRvalid;
  logic [NUM_SLAVES*32-1:0]  SAddr, SWdata, SRdata;
  logic [NUM_SLAVES*4-1:0]   SBe;

  // ---------------------------------------------------------------
  // core
  // ---------------------------------------------------------------
  hipv_core core(.clk(clk), .reset(reset),
                 .ObiIReq(ObiIReq), .ObiIGnt(ObiIGnt), .ObiIAddr(ObiIAddr),
                 .ObiIRvalid(ObiIRvalid), .ObiIRdata(ObiIRdata),
                 .ObiDReq(ObiDReq), .ObiDGnt(ObiDGnt), .ObiDAddr(ObiDAddr),
                 .ObiDWe(ObiDWe), .ObiDBe(ObiDBe), .ObiDWdata(ObiDWdata),
                 .ObiDRvalid(ObiDRvalid), .ObiDRdata(ObiDRdata));

  // ---------------------------------------------------------------
  // master ports into the crossbar
  // ---------------------------------------------------------------
  assign MReq[MASTER_D]              = ObiDReq;
  assign MAddr[MASTER_D*32 +: 32]    = ObiDAddr;
  assign MWe[MASTER_D]               = ObiDWe;
  assign MBe[MASTER_D*4 +: 4]        = ObiDBe;
  assign MWdata[MASTER_D*32 +: 32]   = ObiDWdata;
  assign ObiDGnt                     = MGnt[MASTER_D];
  assign ObiDRvalid                  = MRvalid[MASTER_D];
  assign ObiDRdata                   = MRdata[MASTER_D*32 +: 32];

  assign MReq[MASTER_I]              = ObiIReq;
  assign MAddr[MASTER_I*32 +: 32]    = ObiIAddr;
  assign MWe[MASTER_I]               = 1'b0;      // fetch never writes
  assign MBe[MASTER_I*4 +: 4]        = 4'b1111;
  assign MWdata[MASTER_I*32 +: 32]   = 32'b0;
  assign ObiIGnt                     = MGnt[MASTER_I];
  assign ObiIRvalid                  = MRvalid[MASTER_I];
  assign ObiIRdata                   = MRdata[MASTER_I*32 +: 32];

  // ---------------------------------------------------------------
  // interconnect
  // ---------------------------------------------------------------
  obi_xbar #(.NUM_MASTERS(NUM_MASTERS), .NUM_SLAVES(NUM_SLAVES)) xbar(
    .clk(clk), .reset(reset),
    .MReq(MReq), .MGnt(MGnt), .MAddr(MAddr), .MWe(MWe), .MBe(MBe),
    .MWdata(MWdata), .MRvalid(MRvalid), .MRdata(MRdata),
    .SReq(SReq), .SGnt(SGnt), .SAddr(SAddr), .SWe(SWe), .SBe(SBe),
    .SWdata(SWdata), .SRvalid(SRvalid), .SRdata(SRdata));

  // ---------------------------------------------------------------
  // unified memory: IMEM window on port A, DMEM window on port B
  // ---------------------------------------------------------------
  obi_ram #(.ADDR_WIDTH(RAM_ADDR_WIDTH), .INIT_FILE(INIT_FILE)) mem(
    .clk(clk), .reset(reset),
    .ObiReqA(SReq[SLAVE_IMEM]), .ObiGntA(SGnt[SLAVE_IMEM]),
    .ObiAddrA(SAddr[SLAVE_IMEM*32 +: 32]), .ObiWeA(SWe[SLAVE_IMEM]),
    .ObiBeA(SBe[SLAVE_IMEM*4 +: 4]), .ObiWdataA(SWdata[SLAVE_IMEM*32 +: 32]),
    .ObiRvalidA(SRvalid[SLAVE_IMEM]), .ObiRdataA(SRdata[SLAVE_IMEM*32 +: 32]),
    .ObiReqB(SReq[SLAVE_DMEM]), .ObiGntB(SGnt[SLAVE_DMEM]),
    .ObiAddrB(SAddr[SLAVE_DMEM*32 +: 32]), .ObiWeB(SWe[SLAVE_DMEM]),
    .ObiBeB(SBe[SLAVE_DMEM*4 +: 4]), .ObiWdataB(SWdata[SLAVE_DMEM*32 +: 32]),
    .ObiRvalidB(SRvalid[SLAVE_DMEM]), .ObiRdataB(SRdata[SLAVE_DMEM*32 +: 32]));

  // ---------------------------------------------------------------
  // peripherals
  // ---------------------------------------------------------------
  uart uart(.clk(clk), .reset(reset),
            .ObiReq(SReq[SLAVE_UART]), .ObiGnt(SGnt[SLAVE_UART]),
            .ObiAddr(SAddr[SLAVE_UART*32 +: 32]), .ObiWe(SWe[SLAVE_UART]),
            .ObiBe(SBe[SLAVE_UART*4 +: 4]),
            .ObiWdata(SWdata[SLAVE_UART*32 +: 32]),
            .ObiRvalid(SRvalid[SLAVE_UART]),
            .ObiRdata(SRdata[SLAVE_UART*32 +: 32]),
            .Tx(Tx), .Rx(Rx));

  timer timer(.clk(clk), .reset(reset),
              .ObiReq(SReq[SLAVE_TIMER]), .ObiGnt(SGnt[SLAVE_TIMER]),
              .ObiAddr(SAddr[SLAVE_TIMER*32 +: 32]), .ObiWe(SWe[SLAVE_TIMER]),
              .ObiBe(SBe[SLAVE_TIMER*4 +: 4]),
              .ObiWdata(SWdata[SLAVE_TIMER*32 +: 32]),
              .ObiRvalid(SRvalid[SLAVE_TIMER]),
              .ObiRdata(SRdata[SLAVE_TIMER*32 +: 32]),
              .Overflow(TimerOverflow));

  gpio #(.NUM_IN(GPIO_WIDTH), .NUM_OUT(GPIO_WIDTH)) gpio(
    .clk(clk), .reset(reset),
    .ObiReq(SReq[SLAVE_GPIO]), .ObiGnt(SGnt[SLAVE_GPIO]),
    .ObiAddr(SAddr[SLAVE_GPIO*32 +: 32]), .ObiWe(SWe[SLAVE_GPIO]),
    .ObiBe(SBe[SLAVE_GPIO*4 +: 4]), .ObiWdata(SWdata[SLAVE_GPIO*32 +: 32]),
    .ObiRvalid(SRvalid[SLAVE_GPIO]), .ObiRdata(SRdata[SLAVE_GPIO*32 +: 32]),
    .GpioIn(GpioIn), .GpioOut(GpioOut));

  pwm pwm(.clk(clk), .reset(reset),
          .ObiReq(SReq[SLAVE_PWM]), .ObiGnt(SGnt[SLAVE_PWM]),
          .ObiAddr(SAddr[SLAVE_PWM*32 +: 32]), .ObiWe(SWe[SLAVE_PWM]),
          .ObiBe(SBe[SLAVE_PWM*4 +: 4]), .ObiWdata(SWdata[SLAVE_PWM*32 +: 32]),
          .ObiRvalid(SRvalid[SLAVE_PWM]), .ObiRdata(SRdata[SLAVE_PWM*32 +: 32]),
          .PwmOut(PwmOut));

endmodule
```

</details>

---

## What's next

In [**Exercise 9 — Driver and FPGA**](../09-driver-fpga/README.md) you write the C driver for the PWM and dim an LED
on the board.
