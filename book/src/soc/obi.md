# The OBI bus and the address map

> **In this chapter you will learn**
>
> - how the core talks to memories and peripherals through one protocol, OBI;
> - the two phases of an OBI transfer, and why a write also needs a response;
> - how an address map turns an address into the choice of one slave;
> - what the crossbar must remember between the request and the response.

## The problem

A program turns on an LED with one store:

```text
    li   t1, 0x20002000     # address of the GPIO output register
    li   t0, 1
    sw   t0, 0(t1)
```

For the core, this is the same `sw` as a store to data memory. The Memory stage puts
an address, the data and the byte enables on its bus port and waits for an answer
(chapter 9). Something between the core and the peripherals must look at the address
`0x2000_2000`, send the transfer to the GPIO peripheral and nowhere else, and bring the
answer back to the right master. That something is the **interconnect**. The rules both
sides follow are the **bus protocol**.

## Theory

**Masters and slaves.** A **master** starts a transfer: in HIPV, the fetch unit and the
load/store unit. A **slave** answers it: the memories and the peripherals. OBI calls them
manager and subordinate. The **interconnect** connects them. A **shared bus** lets one
master transfer at a time. A **crossbar** has a path from every master to every slave, so
two masters can work at the same time as long as they address different slaves.

**Two phases.** An OBI transfer has an **address phase** and a **response phase**, each
with its own handshake.

| Phase | Signals | Handshake |
|---|---|---|
| Address | `req`, `addr`, `we`, `be`, `wdata` from the master; `gnt` from the slave | `req & gnt` at a rising edge: the request is accepted |
| Response | `rvalid`, `rdata` from the slave; `rready` from the master | `rvalid` (and `rready`): the transfer is complete |

The master holds `req` and the request signals stable until it sees `gnt`. In the
address phase the slave decides whether it can take the request now. The response comes
some cycles later. For a read, `rdata` is valid only in the cycle with `rvalid`. For a
write, `rvalid` carries no data, but it must come: it tells the master that the write is
done.

![An OBI write](../figures/obi_write.svg)

*An OBI write. The slave grants after one wait cycle, and completes the write with
`rvalid` two cycles later. HIPV has no `rready`: the masters always take the response.*

![An OBI read](../figures/obi_read.svg)

*An OBI read. `rdata` is valid only together with `rvalid`.*

Because the two phases have separate handshakes, a master could send a second request
before the first response arrives. A transfer that is granted but not yet answered is
**outstanding**. OBI returns responses in the order of the requests, so a master never
has to sort them.

**The address map.** Each slave owns a **region**: a base address and a size. The
**address map** lists them. The **decoder** compares an address with every region and
selects one slave. If each region is a power of two in size and starts at a multiple of
its size (**naturally aligned**), the decoder only has to compare the top bits. A 4 KiB
region starting at `0x2000_2000` contains exactly the addresses whose bits 31:12 are
`0x20002`. The 12 low bits are the **offset** inside the region, and the slave uses them
to select one of its registers.

## The model

The address map of HIPV, from
[`config/hipv_soc_pkg.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/config/hipv_soc_pkg.sv):

| Slave | Base | Size | Compared bits |
|---|---|---|---|
| IMEM | `0x0000_0000` | 64 KiB | `Addr[31:16]` |
| DMEM | `0x1000_0000` | 64 KiB | `Addr[31:16]` |
| UART | `0x2000_0000` | 4 KiB | `Addr[31:12]` |
| TIMER | `0x2000_1000` | 4 KiB | `Addr[31:12]` |
| GPIO | `0x2000_2000` | 4 KiB | `Addr[31:12]` |

Peripherals sit in the `0x2000_xxxx` block, 4 KiB apart, so the next free region is
`0x2000_3000`. An address outside every region is a **decode error**.

The crossbar puts the decoder, an arbiter and a response router between the masters and
the slaves.

![The crossbar](../figures/xbar_topology.svg)

*The crossbar `obi_xbar`. The address phase goes from left to right: decoder, arbiter
per slave, request multiplexer. The response phase comes back through the response
routing at the bottom.*

Follow the store from the problem through it:

1. The LSU (`MASTER_D`) raises `req` with `addr = 0x2000_2000`.
2. Its decoder selects `GPIO`: `Addr[31:12] == 0x20002`.
3. The arbiter of the GPIO port sees one requesting master and grants it. The request
   goes to the GPIO slave, which grants at once.
4. The crossbar remembers that `MASTER_D` now waits for an answer from `GPIO`.
5. One cycle later the GPIO slave raises `rvalid`. The crossbar sends it to `MASTER_D`,
   and the LSU finishes the store.

## From model to SystemVerilog

**The address map is a package.** Every region is two constants, so the decoder, the
crossbar and the SoC top level all use the same numbers. From
[`config/hipv_soc_pkg.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/config/hipv_soc_pkg.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/config/hipv_soc_pkg.sv:23:29
txt ...
inc ../../../hipv/config/hipv_soc_pkg.sv:40:45
fence ```
-->
```systemverilog
  // crossbar slaves
  localparam int unsigned NUM_SLAVES = 5;
  localparam int unsigned SLAVE_IMEM  = 0;
  localparam int unsigned SLAVE_DMEM  = 1;
  localparam int unsigned SLAVE_UART  = 2;
  localparam int unsigned SLAVE_TIMER = 3;
  localparam int unsigned SLAVE_GPIO  = 4;
...
  localparam logic [31:0] UART_BASE  = 32'h2000_0000;
  localparam logic [31:0] UART_SIZE  = 32'h0000_1000;  // 4 KiB
  localparam logic [31:0] TIMER_BASE = 32'h2000_1000;
  localparam logic [31:0] TIMER_SIZE = 32'h0000_1000;  // 4 KiB
  localparam logic [31:0] GPIO_BASE  = 32'h2000_2000;
  localparam logic [31:0] GPIO_SIZE  = 32'h0000_1000;  // 4 KiB
```
<!-- code: end -->

The slave indices give each slave its bit in the select vector. `NUM_SLAVES` sets the
width of every per-slave signal in the crossbar.

**The decoder is one comparator per region.** Each line of the table becomes one line
of `always_comb`. From
[`rtl/interconnect/obi_decoder.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/interconnect/obi_decoder.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/interconnect/obi_decoder.sv:30:42
fence ```
-->
```systemverilog
  localparam int unsigned MEM_LSB    = 16;  // memories are 64 KiB: compare Addr[31:16]
  localparam int unsigned PERIPH_LSB = 12;  // peripherals are 4 KiB: compare Addr[31:12]

  always_comb begin
    SlaveSel = '0;
    SlaveSel[SLAVE_IMEM]  = (Addr[31:MEM_LSB]    == IMEM_BASE[31:MEM_LSB]);
    SlaveSel[SLAVE_DMEM]  = (Addr[31:MEM_LSB]    == DMEM_BASE[31:MEM_LSB]);
    SlaveSel[SLAVE_UART]  = (Addr[31:PERIPH_LSB] == UART_BASE[31:PERIPH_LSB]);
    SlaveSel[SLAVE_TIMER] = (Addr[31:PERIPH_LSB] == TIMER_BASE[31:PERIPH_LSB]);
    SlaveSel[SLAVE_GPIO]  = (Addr[31:PERIPH_LSB] == GPIO_BASE[31:PERIPH_LSB]);
  end

  assign DecErr = ~|SlaveSel;
```
<!-- code: end -->

The default `SlaveSel = '0` covers the addresses of no region: then `DecErr` is 1. The
result is **one-hot** as long as no two regions overlap, and the decoder test checks
exactly that.

**The response must be routed.** An OBI response carries no address and no tag. So in
the address phase, the crossbar stores for each master which slave owes it an answer,
`PendSlave`, and in the response phase it uses that register to select `rvalid` and
`rdata`. From
[`rtl/interconnect/obi_xbar.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/rtl/interconnect/obi_xbar.sv):

<!-- code: begin
fence ```systemverilog
inc ../../../hipv/rtl/interconnect/obi_xbar.sv:168:170
fence ```
-->
```systemverilog
      assign MRvalid[m] = (PendValid[m] & SRvalid[PendSlave[m]]) | ErrPend[m];
      assign MRdata[m*32 +: 32] = ErrPend[m] ? 32'b0
                                             : SRdata[PendSlave[m]*32 +: 32];
```
<!-- code: end -->

`ErrPend` is the answer of the built-in error responder, described below. A slave does
the same on a small scale: it stores the address of a read in the address phase, to
select the data in the response phase (chapter 12).

## In HIPV

**A subset of OBI.** The fetch port only reads, so it has no `we`, `be` or `wdata`.
Neither port has `rready` or `err`: the masters always accept a response, and no slave
reports an error. The signal names carry the stage that drives them: `ObiReqF` at the
fetch port, `ObiReqM` at the data port. Slaves use names without a suffix, `ObiReq`.

**One outstanding transfer per master.** The fetch FSM (chapter 6) and the LSU FSM
(chapter 9) wait for `rvalid` before they send a new request. This keeps the crossbar
simple: one `PendSlave` register per master is enough. With several outstanding
transfers to different slaves, the answers could arrive out of order, and the crossbar
would need a queue per master.

**One transfer per slave.** The crossbar does not send a second request to a slave that
still owes an answer (`SlaveBusy`). Two masters that address the same slave therefore
take turns. The arbiter uses a fixed priority: the data master (index 0) wins over fetch.

**Decode errors do not hang the bus.** An address outside every region is granted by
the crossbar itself and answered one cycle later with `rdata = 0`. A program that writes
to a wrong address keeps running. This is easier to debug than a hung simulation, but a
wrong address is also easy to miss: a read returns 0.

**Adding a slave** touches the package, one decoder line, the SoC top level and the
Python copy of the map used by the tests: `tb/common/socmap.py`. The crossbar itself
does not change. That is Exercise 8.

## Common mistakes

| Symptom | Cause |
|---|---|
| The core hangs on a store to a new peripheral | The slave answers reads but gives no `rvalid` for a write |
| A read returns the data of the previous access | The slave selects `rdata` with the live `addr`, not the address stored in the address phase |
| Two slaves answer the same address | The regions overlap |
| A region works only in its first part | The size in the package does not match the bits the decoder compares |
| A store to the peripheral reads back 0, and nothing happens | The address is unmapped: the error responder answered |
| The decoder test passes but the SoC test fails | `tb/common/socmap.py` was not updated with the package |

## Now you try

[Exercise 7 — A PWM peripheral](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/07-pwm)
starts with tracing one write and one read through `gpio.sv`. In
[Exercise 8 — SoC integration](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/08-soc-integration)
you give the PWM its region in the address map.
