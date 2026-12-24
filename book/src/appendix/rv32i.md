# Appendix B: RV32I reference

The base integer instruction set RV32I, as HIPV implements it. This page is included
from HIPV's
[`docs/RV32I_reference.md`](https://github.com/RatkoFri/HIPV-SoC/blob/7147724b7a18f3a26dc5e1b4d59c1636aedd83a9/docs/RV32I_reference.md),
sections 1–6.

HIPV decodes every instruction below except `fence`, `ecall` and `ebreak`. These three,
and the CSR instructions, decode to an all-zero control word and pass through the
pipeline as a `nop`: HIPV has no traps.

The control signals that the decode unit makes from these encodings are Exercise 2:
you write them yourself.

{{#include ../../../hipv/docs/RV32I_reference.md:6:150}}
