// sondeo_pines_redonda - finds out what D5 and the I2C pins are really wired to on the round board.
//
// Found with diagnostico_redonda (2026-11-25): the Pro Mini resets by its RESET pin (MCUSR = EXTRF)
// right when D5 (assumed radio RESET) is made an output. This sketch only READS pins, except for:
//   - D5 driven HIGH without passing through LOW (safe whatever it is wired to).
// Confirmed 2026-11-25 with a 1 ms LOW pulse on D5: the Pro Mini resets (MCUSR=0x2) -> D5 is on the RESET net.
// That pulse was removed: never drive D5 LOW on this board.
// The radio is only read, never put in TX. Serial 38400. "!BOOT" enters the bootloader (SoftBoot).

#include <SPI.h>
#include <SD.h>
#include <SoftBoot.h>
#include <avr/wdt.h>

const uint8_t PIN_D5 = 5, NSS = 10, SD_CS = 4;

uint8_t resetCause __attribute__((section(".noinit")));
void captureResetCause() __attribute__((naked, used, section(".init3")));
void captureResetCause() {
  resetCause = MCUSR;
  MCUSR = 0;
  wdt_disable();
}

long vccMv() {
  ADMUX = _BV(REFS0) | 0x0E;
  delay(3);
  ADCSRA |= _BV(ADEN) | _BV(ADSC);
  while (ADCSRA & _BV(ADSC)) {}
  return 1125300L / ADC;
}

long pinMv(uint8_t apin) {  // voltage on an analog pin, against AVcc
  long v = vccMv();
  return (long)analogRead(apin) * v / 1023;
}

uint8_t rfmRead(uint8_t addr) {
  SPI.beginTransaction(SPISettings(1000000, MSBFIRST, SPI_MODE0));
  digitalWrite(NSS, LOW);
  SPI.transfer(addr & 0x7F);
  uint8_t v = SPI.transfer(0);
  digitalWrite(NSS, HIGH);
  SPI.endTransaction();
  return v;
}

void line(const __FlashStringHelper* k, long v) {
  Serial.print(k);
  Serial.println(v);
  Serial.flush();
}

void setup() {
  Serial.begin(38400);
  Serial.println(F("\n=== sondeo_pines_redonda ==="));
  Serial.print(F("reset cause MCUSR=0x"));
  Serial.println(resetCause, HEX);
  line(F("vcc_mV="), vccMv());
  softBootDelay(1500);

  // D5: read only
  pinMode(PIN_D5, INPUT);
  delay(5);
  line(F("D5 input (no pull-up) = "), digitalRead(PIN_D5));
  pinMode(PIN_D5, INPUT_PULLUP);
  delay(5);
  line(F("D5 input (pull-up)    = "), digitalRead(PIN_D5));

  // I2C lines with the Wire library NOT started: who pulls them up?
  pinMode(A4, INPUT);
  pinMode(A5, INPUT);
  delay(5);
  line(F("A4/SDA mV (no pull-up) = "), pinMv(A4));
  line(F("A5/SCL mV (no pull-up) = "), pinMv(A5));
  line(F("A6 mV (inner pad, analog only) = "), pinMv(A6));
  line(F("A7 mV (inner pad, analog only) = "), pinMv(A7));

  // Radio WITHOUT reset pulse (it already did its own power-on reset)
  pinMode(NSS, OUTPUT);
  digitalWrite(NSS, HIGH);
  pinMode(SD_CS, OUTPUT);
  digitalWrite(SD_CS, HIGH);
  SPI.begin();
  delay(10);
  Serial.print(F("rfm69 RegVersion (D5 untouched) = 0x"));
  Serial.println(rfmRead(0x10), HEX);

  // D5 is hardwired to RST on both PCBs: NEVER drive D5 as OUTPUT (kept INPUT).

  // MISO with the internal pull-up: a radio that drives MISO gives 0x24; a silent bus reads 0xFF
  pinMode(12, INPUT_PULLUP);
  Serial.print(F("rfm69 RegVersion (MISO pull-up) = 0x"));
  Serial.println(rfmRead(0x10), HEX);
  pinMode(12, INPUT);

  // microSD on the same bus (radio NSS stays HIGH)
  bool sdOk = SD.begin(SD_CS);
  Serial.print(F("SD.begin = "));
  Serial.println(sdOk ? F("OK") : F("FAIL"));
  if (sdOk) {
    File f = SD.open("sondeo.txt", FILE_WRITE);
    if (f) { f.println(F("sondeo_pines_redonda")); f.close(); }
    f = SD.open("sondeo.txt");
    Serial.print(F("SD sondeo.txt size = "));
    Serial.println(f ? f.size() : 0);
    if (f) f.close();
  }
  digitalWrite(SD_CS, HIGH);
  Serial.print(F("rfm69 RegVersion (after SD)     = 0x"));
  Serial.println(rfmRead(0x10), HEX);
  Serial.println(F("=== end, idle ==="));
}

void loop() {
  softBootPoll();
}
