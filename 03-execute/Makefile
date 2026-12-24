# Exercise 3: execute. See README.md.

TARGETS = alu branchcmp ieu

PKG = $(HIPV)/config/hipv_pkg.sv
GEN = $(HIPV)/rtl/generic

alu_SOURCES       = $(PKG) alu.sv
alu_TESTS         = test_alu

branchcmp_SOURCES = branchcmp.sv
branchcmp_TESTS   = test_branchcmp

ieu_SOURCES       = $(PKG) $(GEN)/flopenr.sv $(GEN)/mux2.sv $(GEN)/mux3.sv $(GEN)/adder.sv \
                    alu.sv branchcmp.sv ieu.sv
ieu_TESTS         = test_ieu

REF_alu.sv        = $(HIPV)/rtl/core/ieu/alu.sv
REF_branchcmp.sv  = $(HIPV)/rtl/core/ieu/branchcmp.sv
REF_ieu.sv        = $(HIPV)/rtl/core/ieu/ieu.sv

# README steps, for scripts/check_all.sh: top.test or top.* (every test of that top)
STEPS        = 1 2 3 4 5
STEP_1_TESTS = alu.test_logic alu.test_shifts_logical
STEP_2_TESTS = alu.test_set_less_than alu.test_shift_arithmetic
STEP_3_TESTS = branchcmp.*
STEP_4_TESTS = ieu.test_alu_ops ieu.test_lui_auipc ieu.test_forwarding ieu.test_backpressure
STEP_5_TESTS = ieu.test_branches ieu.test_jal_jalr ieu.test_redirect_waits_for_memory

include ../common/exercise.mk
