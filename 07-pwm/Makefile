# Exercise 7: a PWM peripheral. See README.md.
#
#   make              your tests (test_pwm.py) on your pwm.sv
#   make SOLUTION=1   your tests on the reference pwm.sv
#   make CHECK=1      the full test (solutions/07-pwm/test_pwm_check.py) on your pwm.sv

TARGETS = pwm

CHECK ?= 0

pwm_SOURCES = $(HIPV)/rtl/generic/flopenr.sv pwm.sv
ifeq ($(CHECK),1)
  pwm_TESTS   = test_pwm_check
  pwm_TESTDIR = $(SOLUTIONS)/07-pwm
  VARIANT_SUFFIX = check
else
  pwm_TESTS   = test_pwm
endif

REF_pwm.sv      = $(SOLUTIONS)/07-pwm/pwm.sv
REF_test_pwm.py = $(SOLUTIONS)/07-pwm/test_pwm.py
# not a file you write: listed so that its README copy is checked like a solution
REF_test_pwm_check.py = $(SOLUTIONS)/07-pwm/test_pwm_check.py

# README steps, for scripts/check_all.sh (which runs this exercise with CHECK=1).
# Steps 1 and 3 are your own tests: checked by you with make SOLUTION=1.
CHECK_ARGS   = CHECK=1
STEPS        = 2 4
STEP_2_TESTS = pwm.test_disabled_after_reset pwm.test_basic_waveform pwm.test_enable_restarts \
               pwm.test_duty_zero_and_full
STEP_4_TESTS = pwm.test_period_zero pwm.test_period_shrinks

include ../common/exercise.mk

