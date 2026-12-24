# Exercise 1: instruction fetch. See README.md.

TARGETS = ifuctrl ifu

ifuctrl_SOURCES = ifuctrl.sv
ifuctrl_TESTS   = test_ifuctrl

ifu_SOURCES     = $(HIPV)/rtl/generic/flopenr.sv $(HIPV)/rtl/generic/mux2.sv \
                  $(HIPV)/rtl/generic/adder.sv ifuctrl.sv ifu.sv
ifu_TESTS       = test_ifu

REF_ifuctrl.sv  = $(HIPV)/rtl/core/ifu/ifuctrl.sv
REF_ifu.sv      = $(HIPV)/rtl/core/ifu/ifu.sv

# README steps, for scripts/check_all.sh: top.test or top.* (every test of that top)
STEPS        = 1 2 3 4 C
STEP_1_TESTS = ifuctrl.test_request_waits_for_grant ifuctrl.test_wait_resp_waits_for_rvalid \
               ifuctrl.test_done_waits_for_ready
STEP_2_TESTS = ifuctrl.test_outputs_in_request ifuctrl.test_outputs_in_wait_resp \
               ifuctrl.test_outputs_in_done
STEP_3_TESTS = ifuctrl.test_redirect_loads_pc ifuctrl.test_redirect_in_done \
               ifuctrl.test_redirect_in_request
STEP_4_TESTS = ifu.test_first_fetch ifu.test_sequential_fetch ifu.test_backpressure \
               ifu.test_redirect ifu.test_slow_memory
STEP_C_TESTS = ifuctrl.test_redirect_at_grant ifuctrl.test_redirect_in_wait_resp \
               ifuctrl.test_redirect_with_response ifu.test_redirect_midfetch

include ../common/exercise.mk
