# Builds the PWM demo with HIPV's software rules (hipv/sw/rules.mk).
# Called by the Makefile in this folder, in a folder that holds main.c, pwm.c and
# pwm.h; you do not run it yourself.

PROG = pwmdemo
SRCS = main.c pwm.c

include $(HIPV_SW)/rules.mk

CFLAGS += $(SIM_DEFS)
