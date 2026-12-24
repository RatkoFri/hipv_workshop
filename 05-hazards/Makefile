# Exercise 5: hazards and forwarding. See README.md.

TARGETS = hazard hipv_core

PKG  = $(HIPV)/config/hipv_pkg.sv
GEN  = $(HIPV)/rtl/generic
CORE = $(HIPV)/rtl/core

hazard_SOURCES    = $(PKG) hazard.sv
hazard_TESTS      = test_hazard

# the reference core with your hazard unit
hipv_core_SOURCES = $(PKG) $(GEN)/flopenr.sv $(GEN)/mux2.sv $(GEN)/mux3.sv $(GEN)/adder.sv \
                    $(CORE)/regfile/regfile.sv $(CORE)/ifu/ifuctrl.sv $(CORE)/ifu/ifu.sv \
                    $(CORE)/idu/extend.sv $(CORE)/idu/idudec.sv $(CORE)/idu/idu.sv \
                    $(CORE)/ieu/alu.sv $(CORE)/ieu/branchcmp.sv $(CORE)/ieu/ieu.sv \
                    $(CORE)/lsu/lsuctrl.sv $(CORE)/lsu/lsu.sv $(CORE)/wbu/wbu.sv \
                    hazard.sv $(CORE)/hipv_core.sv
hipv_core_TESTS   = test_programs

REF_hazard.sv     = $(CORE)/hazard/hazard.sv

# README steps, for scripts/check_all.sh: top.test or top.* (every test of that top)
STEPS        = 1 2 3
STEP_1_TESTS = hazard.test_no_dependency hazard.test_forward_from_m \
               hipv_core.test_load_use
STEP_2_TESTS = hazard.test_forward_from_w hazard.test_m_has_priority \
               hipv_core.test_arith_forwarding hipv_core.test_branch_loop \
               hipv_core.test_forward_while_stalled hipv_core.test_waveform_program
STEP_3_TESTS = hazard.test_x0_never_forwarded hipv_core.test_x0_write

include ../common/exercise.mk
