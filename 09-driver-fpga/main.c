/*
 * pwm demo — a "breathing" LED: the duty cycle ramps up and down in LEVELS steps.
 * Every new duty cycle is reported over the UART, so the run can be checked in
 * simulation. Given: you write the driver in pwm.h and pwm.c.
 */

#include "bsp.h"
#include "pwm.h"

/* The defaults are for the board: a 50 kHz PWM at 50 MHz, about one second per
 * ramp up and down, repeated forever. The simulation build overrides all three
 * (see the Makefile), so that it finishes quickly. */
#ifndef PERIOD
#define PERIOD 1000u
#endif

#ifndef STEP_DELAY
#define STEP_DELAY (CPU_HZ / 16u)
#endif

#ifndef LOOP_FOREVER
#define LOOP_FOREVER 1
#endif

#define LEVELS 8u

static void report(const char *what, uint32_t value)
{
    uart_puts(what);
    print_udec(value);
    uart_putc('\n');
}

int main(void)
{
    uart_init(BAUD);
    timer_start();

    pwm_init(PERIOD);
    report("init ", PERIOD);
    delay_cycles(STEP_DELAY);       /* the LED stays dark: DUTY = 0 */

    pwm_set_duty(PERIOD / 4u);
    report("duty ", pwm_get_duty());
    delay_cycles(STEP_DELAY);

    do {
        /* up: 0, 1/8, ... 8/8 of the period, then down again */
        for (uint32_t i = 0; i <= 2u * LEVELS; i++) {
            uint32_t step = (i <= LEVELS) ? i : 2u * LEVELS - i;
            pwm_set_duty(step * (PERIOD / LEVELS));
            report("level ", pwm_get_duty());
            delay_cycles(STEP_DELAY);
        }
    } while (LOOP_FOREVER);

    pwm_disable();
    uart_puts("off\n");
    return 0;
}
