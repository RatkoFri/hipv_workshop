# Exercise 6: the core. See README.md.
#
# The core is built from YOUR modules of Exercises 1-5. If one of them is not
# finished, take it from the reference:
#   make USE_REF="ifuctrl lsuctrl"    the listed modules from hipv/rtl
#   make USE_REF=earlier              all modules of Exercises 1-5 from hipv/rtl
#   make USE_REF=all                  every module from hipv/rtl, also hipv_core

TARGETS = hipv_core

PKG  = $(HIPV)/config/hipv_pkg.sv
GEN  = $(HIPV)/rtl/generic
CORE = $(HIPV)/rtl/core

hipv_core_SOURCES = $(PKG) $(GEN)/flopenr.sv $(GEN)/mux2.sv $(GEN)/mux3.sv $(GEN)/adder.sv \
                    ../01-fetch/ifuctrl.sv ../01-fetch/ifu.sv \
                    ../02-decode/extend.sv ../02-decode/idudec.sv ../02-decode/regfile.sv \
                    $(CORE)/idu/idu.sv \
                    ../03-execute/alu.sv ../03-execute/branchcmp.sv ../03-execute/ieu.sv \
                    ../04-memory-writeback/lsuctrl.sv ../04-memory-writeback/lsu.sv \
                    ../04-memory-writeback/wbu.sv \
                    ../05-hazards/hazard.sv \
                    hipv_core.sv
hipv_core_TESTS   = test_hipv_core

REF_../01-fetch/ifuctrl.sv            = $(CORE)/ifu/ifuctrl.sv
REF_../01-fetch/ifu.sv                = $(CORE)/ifu/ifu.sv
REF_../02-decode/extend.sv            = $(CORE)/idu/extend.sv
REF_../02-decode/idudec.sv            = $(CORE)/idu/idudec.sv
REF_../02-decode/regfile.sv           = $(CORE)/regfile/regfile.sv
REF_../03-execute/alu.sv              = $(CORE)/ieu/alu.sv
REF_../03-execute/branchcmp.sv        = $(CORE)/ieu/branchcmp.sv
REF_../03-execute/ieu.sv              = $(CORE)/ieu/ieu.sv
REF_../04-memory-writeback/lsuctrl.sv = $(CORE)/lsu/lsuctrl.sv
REF_../04-memory-writeback/lsu.sv     = $(CORE)/lsu/lsu.sv
REF_../04-memory-writeback/wbu.sv     = $(CORE)/wbu/wbu.sv
REF_../05-hazards/hazard.sv           = $(CORE)/hazard/hazard.sv
REF_hipv_core.sv                      = $(CORE)/hipv_core.sv

# README steps, for scripts/check_all.sh: top.test or top.* (every test of that top)
STEPS        = 1 2 3
STEP_1_TESTS = hipv_core.test_arith_forwarding hipv_core.test_branch_not_taken \
               hipv_core.test_lui_auipc hipv_core.test_byte_half_access
STEP_2_TESTS = hipv_core.test_branch_loop hipv_core.test_call_return \
               hipv_core.test_slow_memories hipv_core.test_redirect_flushes_decode
STEP_3_TESTS = hipv_core.test_load_use hipv_core.test_forward_while_stalled

include ../common/exercise.mk
