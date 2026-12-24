# Exercise 0: a counter, built two ways. See README.md.

TARGETS = counter counterbeh countermod

counter_SOURCES    = $(HIPV)/rtl/generic/flopenr.sv $(HIPV)/rtl/generic/adder.sv counter.sv
counter_TESTS      = test_counter
counter_ARGS       = -GWIDTH=4

counterbeh_SOURCES = counterbeh.sv
counterbeh_TESTS   = test_counter
counterbeh_ARGS    = -GWIDTH=4

countermod_SOURCES = countermod.sv
countermod_TESTS   = test_countermod
countermod_ARGS    = -GWIDTH=4 -GMAX=10

REF_counter.sv     = $(HIPV)/rtl/generic/counter.sv
REF_counterbeh.sv  = $(SOLUTIONS)/00-getting-started/counterbeh.sv
REF_countermod.sv  = $(SOLUTIONS)/00-getting-started/countermod.sv

# README steps, for scripts/check_all.sh: top.test or top.* (every test of that top)
STEPS              = 1 2 C
STEP_1_TESTS       = counter.*
STEP_2_TESTS       = counterbeh.*
STEP_C_TESTS       = countermod.*

include ../common/exercise.mk
