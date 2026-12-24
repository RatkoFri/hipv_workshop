# Exercise 2: instruction decode. See README.md.

TARGETS = extend idudec regfile idu

PKG = $(HIPV)/config/hipv_pkg.sv

extend_SOURCES  = $(PKG) extend.sv
extend_TESTS    = test_extend

idudec_SOURCES  = $(PKG) idudec.sv
idudec_TESTS    = test_idudec

regfile_SOURCES = regfile.sv
regfile_TESTS   = test_regfile

idu_SOURCES     = $(PKG) $(HIPV)/rtl/generic/flopenr.sv regfile.sv extend.sv idudec.sv \
                  $(HIPV)/rtl/core/idu/idu.sv
idu_TESTS       = test_idu

REF_extend.sv   = $(HIPV)/rtl/core/idu/extend.sv
REF_idudec.sv   = $(HIPV)/rtl/core/idu/idudec.sv
REF_regfile.sv  = $(HIPV)/rtl/core/regfile/regfile.sv

# README steps, for scripts/check_all.sh: top.test or top.* (every test of that top)
STEPS        = 1 2 3 4 C
STEP_1_TESTS = extend.test_s_format extend.test_b_format extend.test_j_format \
               extend.test_u_format
STEP_2_TESTS = idudec.test_ialu_row idudec.test_store_row idudec.test_branch_row \
               idudec.test_jal_jalr_rows idudec.test_lui_auipc_rows \
               idu.test_handshake_and_fields idu.test_itype_shifts idu.test_load_store \
               idu.test_branch_jump_upper
STEP_3_TESTS = regfile.test_write_then_read regfile.test_no_write_without_we \
               regfile.test_x0_is_zero idu.test_regfile_read_write
STEP_4_TESTS = regfile.test_write_first_bypass idu.test_regfile_bypass
STEP_C_TESTS = idudec.test_sub_only_in_rtype idu.test_rtype_decode

include ../common/exercise.mk
