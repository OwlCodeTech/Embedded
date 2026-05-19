.syntax unified
.cpu cortex-m3
.thumb

.global g_pfnVectors
.global Reset_Handler

.word _sidata
.word _sdata
.word _edata
.word _sbss
.word _ebss

.section .text.Reset_Handler,"ax",%progbits
.type Reset_Handler, %function
Reset_Handler:
    ldr r0, =_sdata
    ldr r1, =_edata
    ldr r2, =_sidata
CopyData:
    cmp r0, r1
    bcc CopyDataWord
    b ZeroBss
CopyDataWord:
    ldr r3, [r2]
    str r3, [r0]
    adds r2, r2, #4
    adds r0, r0, #4
    b CopyData

ZeroBss:
    ldr r0, =_sbss
    ldr r1, =_ebss
    movs r2, #0
ZeroBssLoop:
    cmp r0, r1
    bcc ZeroBssWord
    b CallMain
ZeroBssWord:
    str r2, [r0]
    adds r0, r0, #4
    b ZeroBssLoop

CallMain:
    bl main
LoopForever:
    b LoopForever
.size Reset_Handler, .-Reset_Handler

.section .text.Default_Handler,"ax",%progbits
Default_Handler:
    b Default_Handler

.section .isr_vector,"a",%progbits
.type g_pfnVectors, %object
g_pfnVectors:
    .word _estack
    .word Reset_Handler
    .word Default_Handler
    .word Default_Handler
    .word Default_Handler
    .word Default_Handler
    .word Default_Handler
    .word 0
    .word 0
    .word 0
    .word 0
    .word Default_Handler
    .word Default_Handler
    .word 0
    .word Default_Handler
    .word Default_Handler
.size g_pfnVectors, .-g_pfnVectors
