# Book example for chapter 3: an elastic pipeline stage, and three in a row. Run with: make

TARGETS = pipe3

pipe3_SOURCES = $(HIPV)/rtl/generic/flopenr.sv pipestage.sv pipe3.sv
pipe3_TESTS   = test_pipe3

REF_pipestage.sv = $(CURDIR)/pipestage.sv
REF_pipe3.sv     = $(CURDIR)/pipe3.sv

include ../../../common/exercise.mk
