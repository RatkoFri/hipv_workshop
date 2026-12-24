# Exercise 4: memory access and writeback. See README.md.

TARGETS = lsuctrl lsu wbu

PKG = $(HIPV)/config/hipv_pkg.sv
GEN = $(HIPV)/rtl/generic

lsuctrl_SOURCES = lsuctrl.sv
lsuctrl_TESTS   = test_lsuctrl

lsu_SOURCES     = $(PKG) $(GEN)/flopenr.sv lsuctrl.sv lsu.sv
lsu_TESTS       = test_lsu

wbu_SOURCES     = $(GEN)/flopenr.sv $(GEN)/mux3.sv wbu.sv
wbu_TESTS       = test_wbu

REF_lsuctrl.sv  = $(HIPV)/rtl/core/lsu/lsuctrl.sv
REF_lsu.sv      = $(HIPV)/rtl/core/lsu/lsu.sv
REF_wbu.sv      = $(HIPV)/rtl/core/wbu/wbu.sv

# README steps, for scripts/check_all.sh: top.test or top.* (every test of that top)
STEPS        = 1 2 3 4
STEP_1_TESTS = lsuctrl.*
STEP_2_TESTS = lsu.test_store_word lsu.test_store_byte_half
STEP_3_TESTS = lsu.test_loads lsu.test_memory_stall
STEP_4_TESTS = wbu.test_result_mux

include ../common/exercise.mk
