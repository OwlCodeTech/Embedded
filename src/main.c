#if defined(HW_CORTEX_M)
typedef unsigned int uint32_t;

#define RCC_APB2ENR   (*(volatile uint32_t *)0x40021018u)
#define GPIOC_CRH     (*(volatile uint32_t *)0x40011004u)
#define GPIOC_ODR     (*(volatile uint32_t *)0x4001100Cu)

#define RCC_APB2ENR_IOPCEN (1u << 4)
#define GPIOC_PIN13        (1u << 13)

static void delay(volatile uint32_t count) {
    while (count--) {
        __asm volatile ("nop");
    }
}

int main(void) {
    RCC_APB2ENR |= RCC_APB2ENR_IOPCEN;

    /* PC13: output mode 2 MHz, general purpose push-pull. */
    GPIOC_CRH &= ~(0xFu << 20);
    GPIOC_CRH |=  (0x2u << 20);

    GPIOC_ODR |= GPIOC_PIN13;

    while (1) {
        GPIOC_ODR ^= GPIOC_PIN13;
        delay(300000u);
    }
}
#else
#include <stdio.h>

int main(void) {
    puts("Hello from the native hardware template build.");
    return 0;
}
#endif