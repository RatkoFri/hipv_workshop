# Shared make rules for all exercises.
#
# A leaf Makefile lists what to simulate and then includes this file:
#
#   TARGETS          = ifuctrl ifu               # one simulation per top-level module
#   ifuctrl_SOURCES  = ifuctrl.sv                # bare name: a file in this exercise
#   ifuctrl_TESTS    = test_ifuctrl              # cocotb test module(s)
#   ifu_SOURCES      = $(HIPV)/rtl/generic/mux2.sv ifuctrl.sv ifu.sv
#                                                # ../01-fetch/ifu.sv: own file of an earlier exercise
#   ifu_TESTS        = test_ifu
#   ifu_ARGS         = -GWIDTH=4                 # optional extra Verilator arguments
#   ifu_TESTDIR      = $(SOLUTIONS)/01-fetch     # optional: test modules live elsewhere
#   REF_ifuctrl.sv   = $(HIPV)/rtl/core/ifu/ifuctrl.sv   # reference for each own file
#   STEP_1_TESTS     = test_a test_b             # tests that belong to README step 1
#   VARIANT_SUFFIX   = check                     # optional: own build folders for an
#                                                # exercise-specific option
#   CHECK_ARGS       = CHECK=1                   # optional: arguments that
#                                                # scripts/check_all.sh adds to every make
#   PY_FILES         = socmap.py                 # optional: Python files the participant
#                                                # edits; tests load them with ownpy.load
#   include ../common/exercise.mk
#
# Use '=' (not ':=') in the leaf Makefile, so that $(HIPV) is expanded here.
#
# Commands, the same in every exercise:
#
#   make                              test my code
#   make COCOTB_TESTCASE=test_name    one test (several: test_a,test_b)
#   make WAVES=1                      also write dump_<top>.vcd per top-level module
#   make SOLUTION=1                   run the same tests on the reference
#   make USE_REF="ifuctrl lsuctrl"    take the listed modules from the reference
#   make USE_REF=all                  use only reference modules
#   make USE_REF=earlier              files from earlier exercises (../NN-name/file.sv)
#                                     from the reference, this exercise's own files as they are
#   make clean
#
# Every combination of SOLUTION, USE_REF and WAVES builds in its own folder under
# sim_build/, so an old build is never tested by mistake.

COMMON_DIR := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
REPO_DIR   := $(abspath $(COMMON_DIR)/..)
HIPV       := $(REPO_DIR)/hipv
SOLUTIONS  := $(REPO_DIR)/solutions
EX_DIR     := $(CURDIR)

SOLUTION   ?= 0
WAVES      ?= 0
USE_REF    ?=
BUILD_TAG  ?=

empty :=
space := $(empty) $(empty)
comma := ,

# ---------------------------------------------------------------------------
# Build variant: decides the SIM_BUILD folder
# ---------------------------------------------------------------------------
ifeq ($(SOLUTION),1)
  VARIANT := solution
else ifneq ($(strip $(USE_REF)),)
  VARIANT := ref-$(subst $(space),+,$(sort $(USE_REF)))
else
  VARIANT := own
endif
ifeq ($(WAVES),1)
  VARIANT := $(VARIANT)-waves
endif
ifneq ($(VARIANT_SUFFIX),)
  VARIANT := $(VARIANT)-$(VARIANT_SUFFIX)
endif
ifneq ($(BUILD_TAG),)
  VARIANT := $(VARIANT)-$(BUILD_TAG)
endif

# ---------------------------------------------------------------------------
# Source selection: an own file is replaced by its reference when SOLUTION=1,
# USE_REF=all or its module name is listed in USE_REF.
# ---------------------------------------------------------------------------
is_own   = $(if $(filter /%,$(1)),,yes)
mod_name = $(basename $(notdir $(1)))
in_other = $(findstring /,$(1))
want_ref = $(or $(filter 1,$(SOLUTION)),$(filter all,$(USE_REF)),\
             $(and $(filter earlier,$(USE_REF)),$(call in_other,$(1))),\
             $(filter $(call mod_name,$(1)),$(USE_REF)))
ref_of   = $(or $(REF_$(1)),$(error No reference for $(1): set REF_$(1) in the Makefile))
resolve  = $(if $(call is_own,$(1)),$(if $(call want_ref,$(1)),$(call ref_of,$(1)),$(EX_DIR)/$(1)),$(1))

ifndef _TARGET
# ===========================================================================
# Driver: run one simulation per top-level module and summarise
# ===========================================================================

TESTCASES     := $(sort $(subst $(comma),$(space),$(COCOTB_TESTCASE)))
defined_tests  = $(shell sed -n 's/^async def \(test_[A-Za-z0-9_]*\).*/\1/p' \
                   $(addprefix $(or $($(1)_TESTDIR),$(EX_DIR))/,$(addsuffix .py,$($(1)_TESTS))))
selected       = $(if $(TESTCASES),$(filter $(TESTCASES),$(call defined_tests,$(1))),all)
RUN_TARGETS   := $(foreach t,$(TARGETS),$(if $(call selected,$(t)),$(t)))
ALL_DEFINED   := $(foreach t,$(TARGETS),$(call defined_tests,$(t)))
UNKNOWN_TESTS := $(filter-out $(ALL_DEFINED),$(TESTCASES))
tc_arg         = $(if $(TESTCASES),$(subst $(space),$(comma),$(call selected,$(1))))
results_of     = $(EX_DIR)/sim_build/$(1)-$(VARIANT)/results.xml

.DEFAULT_GOAL := all
.PHONY: all clean print-steps print-results print-own print-check-args

all:
ifneq ($(UNKNOWN_TESTS),)
	@echo "No test named: $(UNKNOWN_TESTS)"
	@echo "Tests in this exercise: $(sort $(ALL_DEFINED))"
	@exit 1
endif
	@status=0; \
	$(foreach t,$(RUN_TARGETS),\
	  rm -f $(call results_of,$(t)); \
	  $(MAKE) --no-print-directory _TARGET=$(t) COCOTB_TESTCASE=$(call tc_arg,$(t)) sim \
	    || status=1; \
	  if [ "$(WAVES)" = "1" ] && [ -f dump.vcd ]; then mv dump.vcd dump_$(t).vcd; \
	    echo "Waveform: dump_$(t).vcd"; fi; ) \
	python3 $(COMMON_DIR)/summary.py $(foreach t,$(RUN_TARGETS),$(t)=$(call results_of,$(t))) \
	  || status=1; \
	exit $$status

# used by scripts/check_all.sh
print-steps:
	@$(foreach s,$(STEPS),echo "$(s): $(STEP_$(s)_TESTS)";)

print-own:
	@$(foreach v,$(sort $(filter REF_%,$(.VARIABLES))),echo "$(v:REF_%=%)=$($(v))";)

print-check-args:
	@echo "$(CHECK_ARGS)"

print-results:
	@$(foreach t,$(RUN_TARGETS),echo "$(t)=$(call results_of,$(t))";)

clean:
	rm -rf sim_build __pycache__ results.xml dump.vcd dump_*.vcd

else
# ===========================================================================
# One simulation: top-level module $(_TARGET)
# ===========================================================================

COCOTB_TOPLEVEL     := $(_TARGET)
COCOTB_TEST_MODULES := $(subst $(space),$(comma),$(strip $($(_TARGET)_TESTS)))
VERILOG_SOURCES     := $(foreach s,$($(_TARGET)_SOURCES),$(call resolve,$(s)))
SIM_BUILD           := $(EX_DIR)/sim_build/$(_TARGET)-$(VARIANT)
COCOTB_RESULTS_FILE := $(SIM_BUILD)/results.xml

COMPILE_ARGS += $($(_TARGET)_ARGS)

# Your own code: Verilator warnings are printed but do not stop the build, so an
# unfinished starter file still runs its tests. Latches, two drivers on one signal
# and blocking assignments in always_ff are mistakes, not style: they stay errors.
# The reference must compile without any warning.
ifneq ($(SOLUTION),1)
  COMPILE_ARGS += -Wno-fatal -Werror-LATCH -Werror-MULTIDRIVEN -Werror-BLKSEQ
endif

# Python files the participant edits, as chosen above (see common/ownpy.py).
export HIPV_OWN_PY := $(foreach f,$(PY_FILES),$(basename $(f))=$(call resolve,$(f)))

# Tell the tests which variant runs, for their messages.
export HIPV_EXERCISE_VARIANT := $(VARIANT)

# Shared Python helpers: hipv/tb/common (via Makefile.include) and common/.
export PYTHONPATH := $(COMMON_DIR):$(if $($(_TARGET)_TESTDIR),$($(_TARGET)_TESTDIR):)$(PYTHONPATH)

# The driver passes COCOTB_TESTCASE; cocotb 2.x warns that it is deprecated.
export PYTHONWARNINGS := ignore:COCOTB_TESTCASE is deprecated

TOPLEVEL_DIR := $(HIPV)
include $(HIPV)/tb/common/Makefile.include

endif
