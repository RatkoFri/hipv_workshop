# Software on bare metal

> **In this chapter you will learn**
>
> - what runs between reset and `main` when there is no operating system;
> - how the linker script places code and data in HIPV's two memory windows;
> - how a C macro becomes a load or store to a peripheral register, and why it
>   needs `volatile`;
> - how a driver waits for hardware by polling.

## The problem

A program for the SoC should look like ordinary C:

```c
int main(void)
{
    uart_init(BAUD);
    uart_puts("HIPV\n");
    return 0;
}
```

But nothing is there to run it. There is no operating system to load the program, no
C library with `printf`, and the processor starts at address `0` with every register
undefined, except the PC. Someone must set the stack pointer before `main` can call a
function, zero the uninitialized variables, and put the code at address `0`. And
`uart_puts` must turn each character into stores to the UART's registers. Code that
runs without an operating system is called **bare metal**.

## Theory

**The image.** The compiler and the linker turn the C files into one **image**: the
exact contents of memory at reset. On HIPV the image is not loaded at run time. It is
written into the memory's initial contents when the hardware is built, and is part of
the bitstream (chapter 14).

**Sections.** The compiler sorts what it produces into **sections**: `.text` for
instructions, `.rodata` for constants, `.data` for variables with an initial value,
`.bss` for variables that start at zero. The **linker script** says where in the
address space each section goes.

**Startup code.** A few instructions in assembly run first, from the **reset
vector**. They set the stack pointer `sp` and the global pointer `gp`, fill `.bss`
with zeros, and call `main`. This is `crt0` (C run-time 0).

**Memory-mapped I/O.** RV32I has no I/O instructions. A peripheral register has an
address, and software reads it with `lw` and writes it with `sw` (chapter 12). In C,
the address becomes a pointer:

```c
#define REG32(addr) (*(volatile uint32_t *)(addr))
```

**`volatile`.** The compiler may remove a load whose value it already knows, or a
store that a later store overwrites. For memory that is correct; for a register it is
not: a status bit changes without the program writing it, and every write to a
control register has an effect. `volatile` forbids these optimizations: every access
in the source becomes exactly one access on the bus, in program order.

**Polling.** Without interrupts, a driver waits for the hardware by reading a status
register in a loop until a bit changes. That is **polling**.

## The model

The memory of HIPV is one 64 KiB RAM seen through two windows (chapter 11). Fetch uses
the IMEM window at `0x0000_0000`, loads and stores use the DMEM window at
`0x1000_0000`. The linker script splits the physical RAM in two parts, so that code
and data never share a word.

![Memory layout of a HIPV program](../figures/sw-memory.svg)

*Code and constants sit in the first 16 KiB, read through the IMEM window. Data, `.bss`
and the stack sit above `0x4000`, used through the DMEM window. The initial values of
`.data` are in the image at `0x0000_4000`: the same physical words the program later
reads as `0x1000_4000`.*

The reset sequence:

| Step | Where | What |
|---|---|---|
| 1 | hardware | reset: PC = `0x0000_0000` |
| 2 | `crt0.S` | `gp`, `sp` = `0x1001_0000` (top of the data window) |
| 3 | `crt0.S` | zero `.bss` |
| 4 | `crt0.S` | call `main` |
| 5 | `crt0.S` | if `main` returns: spin forever |

## From model to C

**The startup code** is the reset sequence, line by line. From
[`sw/bsp/crt0.S`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/sw/bsp/crt0.S):

<!-- code: begin
fence ```text
inc ../../../hipv/sw/bsp/crt0.S:22:41
fence ```
-->
```text
    /* set up the stack and global pointer */
    .option push
    .option norelax
    la      gp, __global_pointer$
    .option pop
    la      sp, __stack_top

    /* zero .bss */
    la      t0, __bss_start
    la      t1, __bss_end
1:  bgeu    t0, t1, 2f
    sw      zero, 0(t0)
    addi    t0, t0, 4
    j       1b
2:

    /* argc = 0, argv = NULL */
    li      a0, 0
    li      a1, 0
    call    main
```
<!-- code: end -->

The symbols `__stack_top`, `__bss_start` and `__bss_end` come from the linker script.

**The linker script** gives every section a run address and, for `.data`, a load
address. From
[`sw/link.ld`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/sw/link.ld):

<!-- code: begin
fence ```text
inc ../../../hipv/sw/link.ld:69:76
fence ```
-->
```text
    .data : ALIGN(4)
    {
        __data_start = .;
        *(.data .data.*)
        *(.sdata .sdata.*)
        . = ALIGN(4);
        __data_end = .;
    } > DMEM AT > DLOAD
```
<!-- code: end -->

`> DMEM AT > DLOAD` means: the program uses `.data` in the data window, and the image
holds its initial values at the matching code-window address. Because the windows
alias, those are the same words, and `crt0` needs no copy loop.

**Registers** are one macro each. From
[`sw/bsp/hipv.h`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/sw/bsp/hipv.h):

<!-- code: begin
fence ```c
inc ../../../hipv/sw/bsp/hipv.h:13
txt ...
inc ../../../hipv/sw/bsp/hipv.h:22
txt ...
inc ../../../hipv/sw/bsp/hipv.h:63:64
fence ```
-->
```c
#define REG32(addr) (*(volatile uint32_t *)(addr))
...
#define GPIO_BASE   0x20002000u
...
#define GPIO_OUT  REG32(GPIO_BASE + 0x00)  /* drives the pins, reads back */
#define GPIO_IN   REG32(GPIO_BASE + 0x04)  /* registered input pins */
```
<!-- code: end -->

`GPIO_OUT = 0xA5;` compiles to three instructions (RV32I GCC, `-Os`):

```text
lui   a5, 0x20002        # a5 = 0x2000_2000
li    a4, 165            # 0xA5
sw    a4, 0(a5)
```

**`volatile` in a polling loop.** A loop that waits for switch 0,
`while ((GPIO_IN & 1u) == 0) ;`, compiles to this with `volatile`:

```text
.L3: lw    a5, 0(a4)     # read GPIO_IN again, every time
     andi  a5, a5, 1
     beqz  a5, .L3
```

Without `volatile`, the compiler reads the register once. If the bit is 0, it jumps
to `j .L8`, a loop that never reads it again. The program hangs, even when the switch
is turned on.

**A polling driver.** The UART can take a new character only when its transmitter is
empty. From
[`sw/bsp/bsp.c`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/sw/bsp/bsp.c):

<!-- code: begin
fence ```c
inc ../../../hipv/sw/bsp/bsp.c:21:26
fence ```
-->
```c
void uart_putc(char c)
{
    while (!(UART_STATUS & UART_STATUS_TX_EMPTY))
        ;                       /* wait for the transmit buffer */
    UART_TX = (uint8_t)c;
}
```
<!-- code: end -->

## In HIPV

**No traps, no interrupts.** HIPV has no control and status registers yet, so
`crt0` sets up no trap vector, and every driver polls. The timer's compare output is a
pin of the SoC, not an interrupt.

**No C library.** The BSP gives `uart_puts`, `print_udec`, `print_hex` and a few timer
and GPIO functions instead of `printf`. RV32I has no multiply or divide instructions,
so the compiler calls helper functions from `libgcc`, which is linked.

**The clock frequency is compiled in.** `CPU_HZ` (50 MHz on the board) sets the UART
divider and every delay. A program built for another frequency still runs, but at the
wrong baud rate.

**The same image in simulation and on the board.** `make` in a software example builds
`build/<prog>.hex`, one 32-bit word per line. `make run` loads it into the simulated
SoC and prints what the program sends over the UART. The FPGA build puts the same file
into the bitstream.

**Code is limited to 16 KiB.** The linker stops with an error if `.text` grows into
the data part, instead of overwriting data.

## Common mistakes

| Symptom | Cause |
|---|---|
| A wait loop never ends, but the hardware is fine | The register macro has no `volatile` |
| Only the last of two writes to a control register has an effect | No `volatile`: the compiler removed the first store |
| A global variable starts with a random value | `.bss` not cleared: a program that bypasses `crt0` |
| The UART prints garbage on the board, but works in simulation | `CPU_HZ` does not match the real clock |
| A write to a peripheral does nothing, a read returns 0 | Wrong base address: the access went to an unmapped region |
| The link fails with "code overflows the IMEM window" | The program is larger than 16 KiB |

## Now you try

In [Exercise 9 — Driver and FPGA](https://github.com/RatkoFri/riscv-hipv-exercises/tree/main/09-driver-fpga)
you write the register map and the driver of your PWM, test them on the simulated SoC,
and run them on the board.
