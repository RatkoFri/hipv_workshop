# Exercise 8: the PWM in the SoC. See README.md.
#
# The SoC uses YOUR pwm.sv from Exercise 7. If it is not finished, take the reference:
#   make USE_REF=pwm                  (or USE_REF=earlier)
# The core always comes from hipv/rtl.

TARGETS = obi_decoder obi_xbar hipv_soc

GEN   = $(HIPV)/rtl/generic
CORE  = $(HIPV)/rtl/core
MEM   = $(HIPV)/rtl/mem
XBAR  = $(HIPV)/rtl/interconnect
PERI  = $(HIPV)/rtl/periph
SOL   = $(SOLUTIONS)/08-soc-integration

obi_decoder_SOURCES = hipv_soc_pkg.sv obi_decoder.sv
obi_decoder_TESTS   = test_obi_decoder

obi_xbar_SOURCES = hipv_soc_pkg.sv obi_decoder.sv $(XBAR)/obi_arbiter.sv $(XBAR)/obi_xbar.sv
obi_xbar_TESTS   = test_obi_xbar

hipv_soc_SOURCES = $(HIPV)/config/periph.vlt $(HIPV)/config/hipv_pkg.sv hipv_soc_pkg.sv \
                   $(GEN)/flopenr.sv $(GEN)/mux2.sv $(GEN)/mux3.sv $(GEN)/adder.sv \
                   $(GEN)/counter.sv \
                   $(MEM)/sync_dual_port_RAM.sv $(MEM)/obi_ram_port.sv $(MEM)/obi_ram.sv \
                   $(CORE)/regfile/regfile.sv $(CORE)/ifu/ifuctrl.sv $(CORE)/ifu/ifu.sv \
                   $(CORE)/idu/extend.sv $(CORE)/idu/idudec.sv $(CORE)/idu/idu.sv \
                   $(CORE)/ieu/alu.sv $(CORE)/ieu/branchcmp.sv $(CORE)/ieu/ieu.sv \
                   $(CORE)/lsu/lsuctrl.sv $(CORE)/lsu/lsu.sv $(CORE)/wbu/wbu.sv \
                   $(CORE)/hazard/hazard.sv $(CORE)/hipv_core.sv \
                   obi_decoder.sv $(XBAR)/obi_arbiter.sv $(XBAR)/obi_xbar.sv \
                   $(PERI)/uart_system.sv $(PERI)/uarttx.sv $(PERI)/uartrx.sv $(PERI)/uart.sv \
                   $(PERI)/timer.sv $(PERI)/gpio.sv ../07-pwm/pwm.sv \
                   hipv_soc.sv
hipv_soc_TESTS   = test_hipv_soc
# the program image is loaded at elaboration, as on the FPGA; 1 KiB of RAM is enough
PROG_HEX         = $(EX_DIR)/sim_build/prog.hex
hipv_soc_ARGS    = -GRAM_ADDR_WIDTH=10 -GINIT_FILE=\"$(PROG_HEX)\"

REF_hipv_soc_pkg.sv  = $(SOL)/hipv_soc_pkg.sv
REF_obi_decoder.sv   = $(SOL)/obi_decoder.sv
REF_hipv_soc.sv      = $(SOL)/hipv_soc.sv
REF_socmap.py        = $(SOL)/socmap.py
REF_../07-pwm/pwm.sv = $(SOLUTIONS)/07-pwm/pwm.sv

# socmap.py is yours too; the tests load it with common/ownpy.py
PY_FILES = socmap.py

# README steps, for scripts/check_all.sh: top.test or top.* (every test of that top)
STEPS        = 1 2 3
STEP_1_TESTS = obi_decoder.test_pwm_in_map
STEP_2_TESTS = obi_decoder.* obi_xbar.*
STEP_3_TESTS = hipv_soc.*

include ../common/exercise.mk

# the driver builds the program image before it runs the simulations
all: $(PROG_HEX)
$(PROG_HEX): gen_prog.py
	@mkdir -p $(dir $@)
	@python3 gen_prog.py $@ 1024
