# From SystemVerilog to the FPGA

> **In this chapter you will learn**
>
> - what an FPGA is made of, and what synthesis, placement and routing do;
> - how a memory description becomes block RAM, with the program inside it;
> - what a board wrapper adds around the SoC: clock, reset and pins;
> - how HIPV's flow runs the open-source tools, and where a new module must be listed.

## The problem

The SoC has passed every simulation. The same SystemVerilog must now become a
configuration of a chip on a board, the Digilent Nexys A7. Some questions never came
up in simulation:

- Which **pin** of the chip is the LED, and which is the clock?
- Where does the **clock** come from, and at what frequency?
- Who **resets** the SoC when the board powers up?
- How does the **program** get into the memory?

## Theory

**The FPGA fabric.** A field-programmable gate array is a grid of small, configurable
blocks connected by programmable wires. The main blocks:

- **Look-up tables** (LUTs): a LUT with 6 inputs stores the truth table of any function
  of 6 inputs. All combinational logic becomes LUTs.
- **Flip-flops**, next to the LUTs: every `always_ff` register becomes some of them.
- **Block RAM** (BRAM): larger memories, 36 Kbit each on the Artix-7.
- **I/O blocks**: one per pin, with a configurable voltage standard.
- **Clock resources**: dedicated clock wires, and PLLs that make new frequencies.

The configuration of all blocks and wires is held in SRAM cells inside the chip. The
file that fills them is the **bitstream**.

![One logic cell: a LUT, a flip-flop and a multiplexer](../figures/clb-slice.svg)

*One logic cell, simplified to a 2-input LUT. Configuration memory selects whether the
output comes directly from the LUT or through the flip-flop.*

**The flow.** Four tools turn the source into a bitstream:

1. **Synthesis** translates SystemVerilog into a netlist of LUTs, flip-flops, BRAMs and
   I/O blocks.
2. **Placement** chooses a location on the chip for each of them.
3. **Routing** connects them through the programmable wires.
4. **Bitstream generation** writes the configuration.

**Constraints** give the tools what the source does not have: which signal goes to
which pin, at what voltage, and the period of each clock. Routing then checks that
every path between two flip-flops is shorter than the clock period: **timing
closure**.

![The SoC development flow](../figures/soc-flow.svg)

*The development flow of an FPGA SoC. The hardware path produces the bitstream, the
software path the memory image. In HIPV, the memory image goes into the bitstream,
so "integrate" is one step: programming the FPGA.*

## The model

What goes around the SoC on the board:

| Concern | In simulation | On the board |
|---|---|---|
| Clock | the testbench, any period | 100 MHz oscillator on pin E3, PLL to 50 MHz |
| Reset | the testbench, synchronous | red button `CPU_RESETN` (active low), synchronised, plus power-on reset |
| Program | `INIT_FILE` read by the simulator | `INIT_FILE` built into the BRAM contents |
| Pins | ports of `hipv_soc` | XDC: one line per pin |

The **board wrapper** `top` contains the SoC and the board plumbing: the PLL, the
reset logic and the pin names. Keeping it separate means that the SoC itself does not
depend on the board.

## From model to SystemVerilog

**Memory that becomes BRAM.** Synthesis recognizes a memory from the way it is
written: an array, written and read in a clocked block, with a registered output. From
[`rtl/mem/sync_dual_port_RAM.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/mem/sync_dual_port_RAM.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/mem/sync_dual_port_RAM.sv:35:40
txt ...
inc ../../../hipv/rtl/mem/sync_dual_port_RAM.sv:52:54
fence ```
-->
```systemverilog
    always_ff @(posedge clock) begin
        if (we_a) begin
            mem[addr_a] <= datain_a;
        end
        data_a <= mem[addr_a];
    end
...
    initial begin
        if (INIT_FILE != "") $readmemh(INIT_FILE, mem);
    end
```
<!-- code: end -->

Port B has the same block. The `initial` block with `$readmemh` is not hardware: the
simulator executes it at time 0, and synthesis turns it into the initial contents of
the BRAM. The 64 KiB memory uses 16 of the 135 RAMB36 blocks of the xc7a100t. A read
that is not registered, `assign dataout_a = mem[addr_a]`, could not use BRAM, and
would cost thousands of LUTs instead.

**A synchronous reset from a button.** The button is not synchronised to the clock.
Two flip-flops in series bring its release into the clock domain, and a small counter
holds reset for 15 cycles after configuration, so the SoC starts even if the button is
never pressed. From
[`fpga/anvil/top.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/fpga/anvil/top.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/fpga/anvil/top.sv:78:88
fence ```
-->
```systemverilog
  always_ff @(posedge SocClk) begin
    ResetSyncQ <= ~cpu_resetn | ~Locked;   // button pressed or clock not stable
    ResetSync  <= ResetSyncQ;
  end

  always_ff @(posedge SocClk)
    if (~Locked)               PorCount <= 4'd0;
    else if (PorCount != 4'hF) PorCount <= PorCount + 4'd1;

  assign PorReset = (PorCount != 4'hF);
  assign SocReset = ResetSync | PorReset;
```
<!-- code: end -->

**Pins and the clock period** are in the XDC file. From
[`fpga/anvil/Nexys-A7-100T-Master.xdc`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/fpga/anvil/Nexys-A7-100T-Master.xdc):

<!-- code: begin
fence ```text
inc ../../../hipv/fpga/anvil/Nexys-A7-100T-Master.xdc:12:14
txt ...
inc ../../../hipv/fpga/anvil/Nexys-A7-100T-Master.xdc:48
txt ...
inc ../../../hipv/fpga/anvil/Nexys-A7-100T-Master.xdc:56
fence ```
-->
```text
set_property PACKAGE_PIN E3  [get_ports {clk}]
set_property IOSTANDARD LVCMOS33 [get_ports {clk}]
create_clock -period 10.00 -name sys_clk [get_ports {clk}]
...
set_property PACKAGE_PIN H17 [get_ports {led[0]}]
...
set_property IOSTANDARD LVCMOS33 [get_ports {led[0]}]
```
<!-- code: end -->

A new output of `top` needs both lines, the package pin and the I/O standard.
Without them it does not reach the LED you meant.

## In HIPV

**Open-source tools.** HIPV uses [Anvil](https://logismith.github.io/Anvil/), which
drives the F4PGA tools (Yosys for synthesis, VPR for placement and routing) and
`openFPGALoader` for programming. No vendor tools are needed. The tools run in a
Docker image, built from `hipv/docker/`.

**One conversion of the whole design.** Yosys does not read packages or some
SystemVerilog constructs that HIPV uses. HIPV's script `scripts/anvil_flow.py`
converts the whole design to Verilog with `sv2v` in one run, and gives Anvil the
result. The script has an **explicit list of source files**: a new module, such as the
PWM, must be added to that list, or synthesis fails with an unknown module.

**50 MHz.** The PLL in `fpga/anvil/clkgen.sv` turns the 100 MHz oscillator into the
50 MHz SoC clock. Software is compiled with `CPU_HZ = 50000000` to match. A build
with the PLL left out (`--no-clkgen`) runs the SoC at 100 MHz, which needs a software
build with `CPU_HZ = 100000000`.

**Build time.** A complete build of the SoC with the PWM took about 3 minutes in the
Docker image, most of it placement and routing.

**Simulate the wrapper first.** HIPV's `tb/fpga/` simulates `top` itself, with the
PLL left out (Verilator has no model of it): the power-on reset, the button, the LEDs
and the UART pin. Bring-up problems are usually in this plumbing, not in the SoC.

## Common mistakes

| Symptom | Cause |
|---|---|
| Synthesis stops with an unknown module `pwm` | The new file is not in the source list of the flow |
| The simulation of `top` passes, but the LED stays dark | The new output of `top` has no line in the XDC, or the wrong pin |
| Nothing happens after programming | The SoC is held in reset: wrong polarity of the button |
| The UART shows garbage, readable at double the baud rate | `CPU_HZ` is half the real clock: software built for 50 MHz, SoC at 100 MHz |
| The design uses thousands of LUTs, no BRAM | The memory read is not registered, so it cannot be BRAM |
| The program on the board is an old one | The bitstream was not rebuilt after the software changed: the image is inside it |

## Now you try

Step 3 of [Exercise 9 — Driver and FPGA](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/09-driver-fpga)
builds the bitstream with your PWM and runs the driver on the board.
