# Book example for chapter 8: signed/unsigned min and max, and an address
# generator from generic blocks. Run with: make

TARGETS = minmax8 addrgen

minmax8_SOURCES = minmax8.sv
minmax8_TESTS   = test_minmax8
addrgen_SOURCES = $(HIPV)/rtl/generic/mux2.sv $(HIPV)/rtl/generic/adder.sv addrgen.sv
addrgen_TESTS   = test_addrgen

REF_minmax8.sv  = $(CURDIR)/minmax8.sv
REF_addrgen.sv  = $(CURDIR)/addrgen.sv

include ../../../common/exercise.mk
