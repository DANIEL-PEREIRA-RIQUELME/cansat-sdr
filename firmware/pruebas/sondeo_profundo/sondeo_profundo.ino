// sondeo_profundo - non-destructive live probe of round board via Pro Mini (SoftBoot).
// NEVER drives D5 LOW (D5 is wired to Pro Mini RESET).
// NEVER puts RFM69 in TX (read-only SPI).
// Tests:
//   1. Idle levels on D2..D9 (except D5 output), A0..A7 (no-pullup & pull-up)
//   2. RFM69 RegVersion (0x10) before/after D3 reset pulse (U1 a8 trace goes to D3!)
//   3. Open-drain Soft-I2C scan on (SDA=A4, SCL=A5) AND swapped (SDA=A5, SCL=A4)
//   4. SD.begin(4)
#include <SPI.h>
#include <SD.h>
#include <SoftBoot.h>
#include <avr/wdt.h>

const uint8_t NSS = 10, SD_CS = 4, RADIO_RST_CAND = 3;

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

long pinMv(uint8_t apin) {
  long v = vccMv();
  analogRead(apin);
  delay(1);
  return (long)analogRead(apin) * v / 1023;
}

uint8_t rfmRead(uint8_t addr) {
  SPI.beginTransaction(SPISettings(500000, MSBFIRST, SPI_MODE0));
  digitalWrite(NSS, LOW);
  delayMicroseconds(5);
  SPI.transfer(addr & 0x7F);
  uint8_t v = SPI.transfer(0);
  delayMicroseconds(5);
  digitalWrite(NSS, HIGH);
  SPI.endTransaction();
  return v;
}

// Safe open-drain software I2C (only switches between INPUT_PULLUP and OUTPUT LOW)
void i2cRelease(uint8_t pin) { pinMode(pin, INPUT_PULLUP); }
void i2cLow(uint8_t pin)     { digitalWrite(pin, LOW); pinMode(pin, OUTPUT); }

bool softI2cProbe(uint8_t sda, uint8_t scl, uint8_t addr) {
  i2cRelease(sda); i2cRelease(scl); delayMicroseconds(20);
  if (!digitalRead(sda) || !digitalRead(scl)) return false;
  // START
  i2cLow(sda); delayMicroseconds(10);
  i2cLow(scl); delayMicroseconds(10);
  uint8_t b = (addr << 1); // write
  for (uint8_t m = 0x80; m; m >>= 1) {
    if (b & m) i2cRelease(sda); else i2cLow(sda);
    delayMicroseconds(10);
    i2cRelease(scl); delayMicroseconds(10);
    i2cLow(scl); delayMicroseconds(10);
  }
  // ACK bit
  i2cRelease(sda); delayMicroseconds(10);
  i2cRelease(scl); delayMicroseconds(10);
  bool ack = (digitalRead(sda) == LOW);
  i2cLow(scl); delayMicroseconds(10);
  // STOP
  i2cLow(sda); delayMicroseconds(10);
  i2cRelease(scl); delayMicroseconds(10);
  i2cRelease(sda); delayMicroseconds(10);
  return ack;
}

void scanSoftI2c(const __FlashStringHelper* label, uint8_t sda, uint8_t scl) {
  i2cRelease(sda); i2cRelease(scl); delay(2);
  Serial.print(label);
  Serial.print(F(" idle(SDA=")); Serial.print(digitalRead(sda));
  Serial.print(F(",SCL=")); Serial.print(digitalRead(scl)); Serial.print(F("): "));
  uint8_t n = 0;
  for (uint8_t a = 0x08; a <= 0x77; a++) {
    if (softI2cProbe(sda, scl, a)) {
      Serial.print(F("0x"));
      if (a < 16) Serial.print('0');
      Serial.print(a, HEX);
      Serial.print(' ');
      n++;
    }
  }
  if (!n) Serial.print(F("NONE"));
  Serial.println();
  pinMode(sda, INPUT);
  pinMode(scl, INPUT);
}

void setup() {
  Serial.begin(38400);
  Serial.println(F("\n=== sondeo_profundo ==="));
  Serial.print(F("MCUSR=0x")); Serial.print(resetCause, HEX);
  Serial.print(F("  vcc_mV=")); Serial.println(vccMv());
  Serial.flush();
  softBootDelay(1500);

  // 1. Read all digital pins D2..D9 (no pull-up, then pull-up)
  Serial.println(F("-- Digital pins (noPU / PU) --"));
  for (uint8_t p = 2; p <= 9; p++) {
    pinMode(p, INPUT); delay(2);
    int v0 = digitalRead(p);
    pinMode(p, INPUT_PULLUP); delay(2);
    int v1 = digitalRead(p);
    pinMode(p, INPUT);
    Serial.print(F("D")); Serial.print(p);
    Serial.print(F(": ")); Serial.print(v0);
    Serial.print(F(" / ")); Serial.println(v1);
  }

  // 2. Read analog pins A0..A7 (mV no-PU, and A0..A5 mV with PU)
  Serial.println(F("-- Analog pins mV (noPU / PU) --"));
  const uint8_t apins[8] = {A0, A1, A2, A3, A4, A5, A6, A7};
  for (uint8_t i = 0; i < 8; i++) {
    if (i < 6) pinMode(apins[i], INPUT);
    delay(2);
    long m0 = pinMv(apins[i]);
    long m1 = -1;
    if (i < 6) {
      pinMode(apins[i], INPUT_PULLUP);
      delay(2);
      m1 = pinMv(apins[i]);
      pinMode(apins[i], INPUT);
    }
    Serial.print(F("A")); Serial.print(i);
    Serial.print(F(": ")); Serial.print(m0);
    if (m1 >= 0) { Serial.print(F(" / ")); Serial.print(m1); }
    Serial.println(F(" mV"));
  }

  // 3. SPI & RFM69 with D3 as RESET candidate
  pinMode(NSS, OUTPUT); digitalWrite(NSS, HIGH);
  pinMode(SD_CS, OUTPUT); digitalWrite(SD_CS, HIGH);
  SPI.begin();
  delay(10);

  Serial.println(F("-- RFM69 SPI tests --"));
  Serial.print(F("RegVersion (D3 untouched) = 0x")); Serial.println(rfmRead(0x10), HEX);

  digitalWrite(RADIO_RST_CAND, LOW);
  pinMode(RADIO_RST_CAND, OUTPUT);
  delay(15);
  Serial.print(F("RegVersion (D3 LOW)       = 0x")); Serial.println(rfmRead(0x10), HEX);

  // Official RFM69HW reset pulse: HIGH >= 100 us, then LOW (or Hi-Z) >= 5 ms
  digitalWrite(RADIO_RST_CAND, HIGH);
  delay(2);
  digitalWrite(RADIO_RST_CAND, LOW);
  delay(15);
  Serial.print(F("RegVersion (after D3 rst) = 0x")); Serial.println(rfmRead(0x10), HEX);
  Serial.print(F("RegOpMode  (0x01)         = 0x")); Serial.println(rfmRead(0x01), HEX);
  Serial.print(F("RegLna     (0x18)         = 0x")); Serial.println(rfmRead(0x18), HEX);

  // Also test D3 released (Hi-Z) after pulse
  pinMode(RADIO_RST_CAND, INPUT);
  delay(15);
  Serial.print(F("RegVersion (D3 Hi-Z)      = 0x")); Serial.println(rfmRead(0x10), HEX);

  // Test MISO with pull-up while NSS LOW vs HIGH
  pinMode(12, INPUT_PULLUP);
  Serial.print(F("RegVersion (MISO PU)      = 0x")); Serial.println(rfmRead(0x10), HEX);
  pinMode(12, INPUT);

  // 4. Soft-I2C scan BOTH orientations (normal and swapped)
  Serial.println(F("-- Soft-I2C scan --"));
  scanSoftI2c(F("Normal  (SDA=A4, SCL=A5)"), A4, A5);
  scanSoftI2c(F("Swapped (SDA=A5, SCL=A4)"), A5, A4);

  // 5. SD card test
  Serial.println(F("-- microSD --"));
  bool sdOk = SD.begin(SD_CS);
  Serial.print(F("SD.begin(4) = ")); Serial.println(sdOk ? F("OK") : F("FAIL"));
  digitalWrite(SD_CS, HIGH);
  Serial.print(F("RegVersion (after SD)     = 0x")); Serial.println(rfmRead(0x10), HEX);

  Serial.println(F("=== end, idle ==="));
}

void loop() {
  softBootPoll();
}
