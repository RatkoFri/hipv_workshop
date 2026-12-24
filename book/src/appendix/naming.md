# Appendix C: Naming convention

All HIPV code, and the code you write in the exercises, follows one set of rules. They
are HIPV's
[`NamingConvention.md`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/NamingConvention.md),
summarized here with examples from the code.

## Names

| What | Style | Examples |
|---|---|---|
| Clock and reset | flatcase | `clk`, `reset` |
| Signals | UpperCamelCase | `ReadRawM`, `ObiReq`, `SlaveSel` |
| Constants, parameters | MACRO_CASE | `WIDTH`, `NUM_SLAVES`, `GPIO_BASE` |
| Modules, files | lower case, one module per file, file name = module name | `ifuctrl` in `ifuctrl.sv` |
| Instances | short, lower case | `pcreg`, `resultmux`, `validreg` |

## Pipeline stage suffixes

A signal that belongs to a pipeline stage ends with the stage's letter:

| Suffix | Stage | Examples |
|---|---|---|
| `F` | Fetch | `PCF`, `ObiReqF`, `ValidF` |
| `D` | Decode | `InstrD`, `ImmExtD`, `ReadyD` |
| `E` | Execute | `ALUResultE`, `PCSrcE`, `ForwardAE` |
| `M` | Memory | `ObiAddrM`, `ReadDataM`, `ReadyM` |
| `W` | Writeback | `ResultW`, `RdW`, `RegWriteW` |

The same value has a new name in each stage it passes: `RdD`, `RdE`, `RdM`, `RdW`. A
prefix tells similar signals from different sources apart: `ALUResultM` is the ALU's
result in the Memory stage, `ReadDataM` the loaded value.

## Declarations and ports

- Every signal is declared, as `logic`.
- Buses are little-endian: `[31:0]`.
- No arrays of signals as ports: the crossbar uses packed vectors, slice `s` is
  `[s*32 +: 32]`.
- Ports are connected by name, `.ObiReq(SReq[SLAVE_GPIO])`. No `.*`.

## Layout

- 2 spaces per level, no tabs, at most 95 characters per line.
- A space around operators and after `if`, `case`, `for`.
- `begin` and `end` only for blocks of more than one statement.
- A banner comment at the top of each file: module, purpose, author, date.

## Design rules

- Synchronous design: everything is clocked on `posedge clk`, and reset is synchronous.
  Memories (the register file, the RAM) have no reset.
- No `#` delays in RTL.
- Behavioural style for small leaf cells and control (`always_comb`, `always_ff`),
  structural style for datapaths (instances of `flopenr`, `mux2`, `adder`).
- `parameter` for values set from outside, `localparam` for internal constants.
- Named `generate` blocks: `begin : gen_check_mem`.

## The patterns this book teaches

| Pattern | Rule |
|---|---|
| State | `always_ff @(posedge clk)` with `<=` |
| Logic | `always_comb` with `=`, and a default assignment first |
| State machines | a state register and separate next-state logic: `State`, `NextState` |
| No latches | every `always_comb` output gets a value on every path |
| Reset | synchronous: `if (reset)` inside `always_ff @(posedge clk)` |
