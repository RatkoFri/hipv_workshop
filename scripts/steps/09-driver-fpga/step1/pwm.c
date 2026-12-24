/*
 * pwm.c — driver for the PWM peripheral of Exercise 7. See pwm.h.
 *
 * Each function is a few register accesses. The (void) lines only keep the
 * compiler quiet about unused parameters: delete them when you write the body.
 */

#include "pwm.h"

/* Step 1: the order of the writes matters. Stop the PWM first, so that the
 * counter starts the new period at 0. */
void pwm_init(uint32_t period)
{
    PWM_CTRL   = 0;              /* stop: the counter starts the new period at 0 */
    PWM_PERIOD = period;
    PWM_DUTY   = 0;
    PWM_CTRL   = PWM_CTRL_EN;
}

/* Step 2 */
void pwm_set_duty(uint32_t duty)
{
    (void)duty;
    /* TODO */
}

/* Step 2: read the register back, do not keep a copy in a variable */
uint32_t pwm_get_duty(void)
{
    return 0; /* TODO */
}

/* Step 2 */
void pwm_disable(void)
{
    /* TODO */
}
