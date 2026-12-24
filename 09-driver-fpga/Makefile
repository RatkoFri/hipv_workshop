# Exercise 9: a C driver for the PWM, and the SoC on the FPGA. See README.md.
#
#   make                  build the demo with your driver, run it on the SoC, test it
#   make SOLUTION=1       the same with the reference driver
#   make USE_REF=earlier  your driver, on the reference SoC of Exercises 7 and 8
#   make fw               build the demo for the board
#   make fpga             build the bitstream (Anvil in Docker, see README.md)
#   make program          flash the board with that bitstream

TARGETS = hipv_soc top

GEN   = $(HIPV)/rtl/generic
CORE  = $(HIPV)/rtl/core
MEM   = $(HIPV)/rtl/mem
XBAR  = $(HIPV)/rtl/interconnect
PERI  = $(HIPV)/rtl/periph
EX8   = ../08-soc-integration
SOL8  = $(SOLUTIONS)/08-soc-integration

# the SoC of Exercise 8, with the PWM of Exercise 7
hipv_soc_SOURCES = $(HIPV)/config/periph.vlt $(HIPV)/config/hipv_pkg.sv $(EX8)/hipv_soc_pkg.sv \
                   $(GEN)/flopenr.sv $(GEN)/mux2.sv $(GEN)/mux3.sv $(GEN)/adder.sv \
                   $(GEN)/counter.sv \
                   $(MEM)/sync_dual_port_RAM.sv $(MEM)/obi_ram_port.sv $(MEM)/obi_ram.sv \
                   $(CORE)/regfile/regfile.sv $(CORE)/ifu/ifuctrl.sv $(CORE)/ifu/ifu.sv \
                   $(CORE)/idu/extend.sv $(CORE)/idu/idudec.sv $(CORE)/idu/idu.sv \
                   $(CORE)/ieu/alu.sv $(CORE)/ieu/branchcmp.sv $(CORE)/ieu/ieu.sv \
                   $(CORE)/lsu/lsuctrl.sv $(CORE)/lsu/lsu.sv $(CORE)/wbu/wbu.sv \
                   $(CORE)/hazard/hazard.sv $(CORE)/hipv_core.sv \
                   $(EX8)/obi_decoder.sv $(XBAR)/obi_arbiter.sv $(XBAR)/obi_xbar.sv \
                   $(PERI)/uart_system.sv $(PERI)/uarttx.sv $(PERI)/uartrx.sv $(PERI)/uart.sv \
                   $(PERI)/timer.sv $(PERI)/gpio.sv ../07-pwm/pwm.sv \
                   $(EX8)/hipv_soc.sv
hipv_soc_TESTS   = test_pwm_driver
# the program is loaded at elaboration, as on the FPGA; C needs the full 64 KiB
hipv_soc_ARGS    = -GRAM_ADDR_WIDTH=14 -GINIT_FILE=\"$(SIM_HEX)\"

REF_pwm.h                       = $(SOLUTIONS)/09-driver-fpga/pwm.h
REF_pwm.c                       = $(SOLUTIONS)/09-driver-fpga/pwm.c
REF_../07-pwm/pwm.sv            = $(SOLUTIONS)/07-pwm/pwm.sv
REF_$(EX8)/hipv_soc_pkg.sv      = $(SOL8)/hipv_soc_pkg.sv
REF_$(EX8)/obi_decoder.sv       = $(SOL8)/obi_decoder.sv
REF_$(EX8)/hipv_soc.sv          = $(SOL8)/hipv_soc.sv

# the board wrapper around it, without the PLL (Verilator has no model of it)
top_SOURCES = $(hipv_soc_SOURCES) $(EX_DIR)/fpga/top.sv   # given, not yours
top_TESTS   = test_board_top
top_ARGS    = -DNO_CLKGEN $(hipv_soc_ARGS)

# README steps, for scripts/check_all.sh
STEPS        = 1 2
STEP_1_TESTS = hipv_soc.test_init
STEP_2_TESTS = hipv_soc.test_duty hipv_soc.test_ramp hipv_soc.test_disable top.*

include ../common/exercise.mk

# ---------------------------------------------------------------------------
# The C program. The simulation build uses a short period, short delays, one ramp
# and a fast UART, so that it finishes in seconds. The board build uses the
# defaults in main.c. Both are built under sim_build/, so make clean removes them.
# ---------------------------------------------------------------------------
SIM_DEFS = -DPERIOD=100u -DSTEP_DELAY=2000u -DLOOP_FOREVER=0
SIM_BAUD = 1000000
FW_SRC   = $(EX_DIR)/sim_build/fw-$(VARIANT)
SIM_HEX  = $(FW_SRC)/build/pwmdemo.hex
FW_FILES = $(EX_DIR)/main.c $(call resolve,pwm.c) $(call resolve,pwm.h)
# clock cycles per UART bit, as uart_init computes it at 50 MHz; the test needs it
export HIPV_UART_DIV := $(shell echo $$(( (50000000 / $(SIM_BAUD)) & ~15 )))

.PHONY: sim-fw fw fpga program program-host

# the driver builds the program before it runs the simulation
all: sim-fw
sim-fw:
	@mkdir -p $(FW_SRC)
	@cp $(FW_FILES) $(FW_SRC)/
	@$(MAKE) --no-print-directory -s -C $(FW_SRC) -f $(EX_DIR)/sw.mk HIPV_SW=$(HIPV)/sw \
	  BAUD=$(SIM_BAUD) SIM_DEFS="$(SIM_DEFS)" all

BOARD_SRC = $(EX_DIR)/sim_build/board
BOARD_HEX = $(BOARD_SRC)/build/pwmdemo.hex
fw:
	@mkdir -p $(BOARD_SRC)
	@cp $(FW_FILES) $(BOARD_SRC)/
	@$(MAKE) --no-print-directory -C $(BOARD_SRC) -f $(EX_DIR)/sw.mk HIPV_SW=$(HIPV)/sw all
	@echo "Firmware for the board: $(BOARD_HEX)"

# SOLUTION=1 or USE_REF=earlier: the PWM and the SoC of Exercises 7 and 8 from solutions/
FPGA_ARGS = $(if $(or $(filter 1,$(SOLUTION)),$(filter earlier all,$(USE_REF))),--use-ref)
fpga: fw
	python3 fpga_flow.py build --firmware $(BOARD_HEX) $(FPGA_ARGS)

program:
	python3 fpga_flow.py program

# Docker on macOS and Windows cannot reach USB: flash from the host instead
# (openFPGALoader installed on the host)
BITSTREAM = $(EX_DIR)/sim_build/fpga-tree/build/anvil-work/build/nexys4ddr/top.bit
program-host:
	openFPGALoader -b nexys_a7_100 $(BITSTREAM)
