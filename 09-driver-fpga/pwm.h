/*
 * pwm.h — driver for the PWM peripheral of Exercise 7.
 *
 * Register map, base address 0x2000_3000 (hipv_soc_pkg.sv of Exercise 8):
 *   0x00 CTRL    bit 0 EN: 1 runs the counter, 0 stops it and clears it
 *   0x04 PERIOD  period in clock cycles
 *   0x08 DUTY    high time in clock cycles
 */

#ifndef PWM_H
#define PWM_H

#include <stdint.h>
#include "hipv.h"

/* Step 1: the register map. One macro for the base address, one per register
 * (REG32 from hipv.h, as for the GPIO), and one for the EN bit of CTRL:
 * PWM_BASE, PWM_CTRL, PWM_PERIOD, PWM_DUTY, PWM_CTRL_EN.
 * TODO: write the five macros */

/* Stop the PWM, set the period (clock cycles) and a duty of 0, then start it. */
void     pwm_init(uint32_t period);
/* Set the high time in clock cycles. 0 is always low; period or more is always high. */
void     pwm_set_duty(uint32_t duty);
/* The high time last written. */
uint32_t pwm_get_duty(void);
/* Stop the PWM: the output goes low. */
void     pwm_disable(void);

#endif /* PWM_H */
