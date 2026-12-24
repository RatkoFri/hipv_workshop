/*
 * pwm.c — driver for the PWM peripheral of Exercise 7. See pwm.h.
 */

#include "pwm.h"

void pwm_init(uint32_t period)
{
    PWM_CTRL   = 0;              /* stop: the counter starts the new period at 0 */
    PWM_PERIOD = period;
    PWM_DUTY   = 0;
    PWM_CTRL   = PWM_CTRL_EN;
}

void pwm_set_duty(uint32_t duty)
{
    PWM_DUTY = duty;
}

uint32_t pwm_get_duty(void)
{
    return PWM_DUTY;
}

void pwm_disable(void)
{
    PWM_CTRL = 0;
}
