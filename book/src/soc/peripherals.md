# Memory-mapped peripherals

> **In this chapter you will learn**
>
> - the four parts of a peripheral: function, registers, bus interface and driver;
> - how a write and a read pass through a one-cycle OBI slave;
> - how to go from a written specification to a register map and a model;
> - how the timer's counter and comparator are attached to its registers.

## The problem

Software turns an LED on with one store to the GPIO peripheral (chapter 11). To dim
the LED, the program would have to switch it on and off thousands of times per second,
and do nothing else. A **peripheral** takes such work off the processor: software
writes a few numbers into its registers once, and the hardware then runs on its own.

For software, a peripheral is a few words of memory, its **registers**. A store to such
a word sets a mode or a value. A load returns a status or a count. This is
**memory-mapped I/O**: no special instructions, only `lw` and `sw` at the right
addresses.

## Theory

**Four parts.** A peripheral has four parts.

- The **function**: what the device does, such as counting, sending bytes or driving
  pins.
- The **register map**: the registers and their offsets. It is the contract between
  hardware and software.
- The **bus interface**: the OBI slave part. It accepts requests, writes the registers
  and answers with `rvalid`. Its two parts are a **write decoder**, with one enable per
  register, and a **read multiplexer**.
- The **driver**: C functions that load and store the registers (chapter 13).

![Anatomy of an OBI slave peripheral](../figures/obi-slave-anatomy.svg)

*The parts of a peripheral. The write decoder works in the address phase, the read
multiplexer in the response phase.*

**The contract with the bus.** Every slave must keep these rules:

- one response for every accepted request, also for a write;
- the address is captured at the handshake, because `ObiAddr` is valid only in the
  address phase;
- `gnt` does not depend on `req`;
- one answer at a time, in order.

**Kinds of registers.** A **read/write** register is a set of flip-flops that a store
loads and a load returns, like a configuration value. A **read-only** register has no
write enable: the read multiplexer shows a signal of the function, like a counter
value. A write to it is accepted and answered, but ignored.

**From specification to model.** A specification of a peripheral is usually a register
table plus a few sentences on behaviour. Before writing code, turn it into two models:
a **block diagram** of the function (which registers feed which logic, and what drives
the output) and a **timing diagram** for one typical setting. Then list the **corner
cases**: the values where the simple description stops being obvious, such as 0, the
largest value, or a value changed while the device runs.

## The model

The GPIO peripheral at `0x2000_2000` is the simplest case: two registers and no
function logic.

| Offset | Name | Access | Meaning |
|---|---|---|---|
| `0x00` | `GPO` | read/write | drives the output pins `GpioOut`, reads back |
| `0x04` | `GPI` | read only | the input pins `GpioIn`, registered once |

![The GPIO peripheral](../figures/gpio-slave.svg)

*The GPIO peripheral. Top: the OBI slave part, three flip-flops. Bottom: the write
decoder and `gporeg`, then `gpireg` and the read multiplexer.*

![A write of GPO and a read of GPI](../figures/gpio_access.svg)

*A write of `GPO` and a read of `GPI`. `GpioOut` changes at the edge that accepts the
write. The read data appears in the response phase, selected by `AddrQ`.*

## From model to SystemVerilog

All excerpts come from
[`rtl/periph/gpio.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/30ae7033371a360003879546bff86c206a7134cb/rtl/periph/gpio.sv).

**The slave interface: three flip-flops.** Every access takes one cycle, so the slave
can always grant. `ObiRvalid` is the accepted request delayed by one flip-flop. Two
more flip-flops keep the write flag and the register index for the response phase.

```systemverilog
{{#include ../../../hipv/rtl/periph/gpio.sv:51:60}}
```

The register index is `ObiAddr[6:2]`: bits 1:0 are the byte inside a word, and the
crossbar has already decoded bits 31:12.

**The write decoder: one AND per register.** A register is written when a request is
accepted, it is a write, and the index matches. The enable goes to an ordinary
`flopenr`.

```systemverilog
{{#include ../../../hipv/rtl/periph/gpio.sv:65:70}}
```

**The read multiplexer: a `case` on the stored index.** It outputs 0 except in a read
response.

```systemverilog
{{#include ../../../hipv/rtl/periph/gpio.sv:79:87}}
```

These three parts are the same in every HIPV peripheral. What differs is the function.
The timer at `0x2000_1000` adds a 64-bit counter and a comparator behind the same
interface. From
[`rtl/periph/timer.sv`](https://github.com/RatkoFri/HIPV-SoC/blob/30ae7033371a360003879546bff86c206a7134cb/rtl/periph/timer.sv):

```systemverilog
{{#include ../../../hipv/rtl/periph/timer.sv:90:94}}
```

The registers feed the function directly: bit 0 of `Conf` is the counter's enable,
bit 1 its clear, and the two compare registers form one 64-bit operand. `Count` goes
the other way, into the read multiplexer, as two read-only registers. The counter
itself is the generic `counter` of Exercise 0. It wraps only at 2^64.

## In HIPV

**No FSM in the slave.** All HIPV peripherals answer in one cycle. So `ObiGnt` is
always 1, and back-to-back accesses work without wait cycles. A slow peripheral would
need a small FSM that holds `gnt` low or delays `rvalid`. The memory port
`rtl/mem/obi_ram_port.sv` has one: it grants only in its idle state and answers from a
separate response state.

**Byte enables.** The GPIO and the timer mask the write data with the byte enables:
bytes that are not enabled are written as 0. A peripheral may also ignore `ObiBe` and
document that its registers must be written as whole words. The PWM of Exercise 7 does
this.

**Aliases.** Only `ObiAddr[6:2]` is decoded inside the region. An offset of `0x80` hits
the same register as `0x00`, and an unused index reads 0. The specification of a
peripheral should say "do not use other offsets", and the driver must follow it.

**The PWM: your peripheral.** Exercise 7 gives this specification, base address
`0x2000_3000`:

| Offset | Register | Meaning |
|---|---|---|
| `0x00` | `CTRL` | bit 0 `EN` |
| `0x04` | `PERIOD` | period in clock cycles |
| `0x08` | `DUTY` | high time in clock cycles |

The counter runs `0 … PERIOD-1`, and `PwmOut = EN & (Count < DUTY)`. The bus side is
the template above, with three read/write registers. The function is a counter like the
timer's, but with a limit that software can change while it runs. Before you write it,
draw the timing diagram for `PERIOD = 5` and `DUTY = 2`, and answer: what does your
counter do when `PERIOD` becomes smaller than the current count?

## Common mistakes

| Symptom | Cause |
|---|---|
| The core hangs after a store to the peripheral | `ObiRvalid` only follows reads, not writes |
| A read returns the register of the next access | The read multiplexer uses `ObiAddr` instead of `AddrQ` |
| `ObiRdata` is not 0 between responses, and a test of the bus protocol fails | The read multiplexer has no `ObiRvalid & ~WeQ` condition |
| A register is written twice by one store | The write enable does not include `Accept`, or the master holds `req` too long |
| A write of one byte clears the other bytes of a register | The register masks with `ObiBe`, and the driver used `sb` |
| A counter runs for minutes after a new, smaller limit is written | The counter wraps only when it equals the limit |

## Now you try

In [Exercise 7 — A PWM peripheral](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/07-pwm)
you design the function of the PWM from its specification and write its tests.
[Exercise 8](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/08-soc-integration)
connects it to the SoC.
