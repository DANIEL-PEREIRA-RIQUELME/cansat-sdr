// SoftBoot - jump to the bootloader when "!BOOT" arrives on Serial.
//
// Why: on both kit boards (round and square), P1.1 and F6 (DTR) are tied to GND by design,
// so the DTR -> 100 nF -> RESET auto-reset never happens and uploads need a manual reset. With this hook the running sketch
// enters the bootloader by itself (firmware/herramientas/cargar.py sends the command).
//
// Usage: call softBootPoll() often (it reads Serial), or softBootDelay(ms) instead of delay(ms).
// Only for sketches that do not need Serial input of their own (the hook consumes the bytes).
// Target: Pro Mini 3.3 V / 8 MHz with ATmegaBOOT (2 KB, starts at byte address 0x7800).
#pragma once
#include <Arduino.h>
#include <avr/interrupt.h>

#ifndef SOFTBOOT_ADDR
#define SOFTBOOT_ADDR 0x7800
#endif

static inline void softBootJump() {
  Serial.flush();
  cli();
  // Leave the peripherals as after a reset so the bootloader starts clean.
  UCSR0B = 0; UCSR0A = 0;
  TWCR = 0; SPCR = 0; ADCSRA = 0;
  TIMSK0 = 0; TIMSK1 = 0; TIMSK2 = 0;
  TCCR0A = 0; TCCR0B = 0; TCCR1A = 0; TCCR1B = 0; TCCR2A = 0; TCCR2B = 0;
  asm volatile("jmp %0" ::"i"(SOFTBOOT_ADDR));
}

static inline void softBootPoll() {
  static const char key[] = "!BOOT";
  static uint8_t pos = 0;
  while (Serial.available()) {
    char c = Serial.read();
    pos = (c == key[pos]) ? pos + 1 : (c == key[0] ? 1 : 0);
    if (key[pos] == 0) softBootJump();
  }
}

static inline void softBootDelay(unsigned long ms) {
  unsigned long t0 = millis();
  while (millis() - t0 < ms) softBootPoll();
}
