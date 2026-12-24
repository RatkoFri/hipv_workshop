# Book example for chapter 7: K16 immediates, decoder and a small memory. Run with: make

TARGETS = k16imm k16dec scratchpad

k16imm_SOURCES     = k16imm.sv
k16imm_TESTS       = test_k16imm
k16dec_SOURCES     = k16dec.sv
k16dec_TESTS       = test_k16dec
scratchpad_SOURCES = scratchpad.sv
scratchpad_TESTS   = test_scratchpad

REF_k16imm.sv      = $(CURDIR)/k16imm.sv
REF_k16dec.sv      = $(CURDIR)/k16dec.sv
REF_scratchpad.sv  = $(CURDIR)/scratchpad.sv

include ../../../common/exercise.mk
