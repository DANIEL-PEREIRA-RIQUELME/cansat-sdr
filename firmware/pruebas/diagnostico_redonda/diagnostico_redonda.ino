// diagnostico_redonda - one upload, every non-transmitting check of the round board (satellite).
//
// Runs in order and prints PASS/FAIL per block, then repeats the sensor readings every 2 s:
//   1. I2C scan (expects 0x68 MPU-6050 and 0x76 BMP280)
//   2. BMP280: chip id + T / P
//   3. MPU-6050: WHO_AM_I + acceleration (|a| should be ~1 g at rest)
//   4. microSD: SD.begin + write/read test.txt
//   5. RFM69: RegVersion (0x10) must be 0x24. The radio is only read, never put in TX.
// Written because P1.1/F6 (DTR) are tied to GND by design on both kit PCBs: fewer uploads = fewer manual resets.
// Upload hook: "!BOOT" on Serial enters the bootloader (SoftBoot.h), so subsequent uploads need no reset.
// Serial: 38400 baud. Verified pins from CansatBoard.h (NSS=10, RST=3, SD_CS=4, BUZZER_PIN=6; never drive D5 LOW).

#include <SPI.h>
#include <Wire.h>
#include <SD.h>
#include <Adafruit_BMP280.h>
#include <CansatBoard.h>
#include <SoftBoot.h>
#include <avr/wdt.h>

// Reset cause, captured before anything else runs (the ATmegaBOOT bootloader leaves MCUSR alone).
uint8_t resetCause __attribute__((section(".noinit")));
void captureResetCause() __attribute__((naked, used, section(".init3")));
void captureResetCause() {
  resetCause = MCUSR;
  MCUSR = 0;
  wdt_disable();
}

// Supply voltage in mV, measured against the internal 1.1 V bandgap (+-10 %, uncalibrated).
long readVccMv() {
  ADMUX = _BV(REFS0) | 0x0E;  // AVcc reference, measure the bandgap
  delay(3);
  ADCSRA |= _BV(ADEN) | _BV(ADSC);
  while (ADCSRA & _BV(ADSC)) {}
  uint16_t adc = ADC;
  return adc ? 1125300L / adc : 0;
}

void mark(const __FlashStringHelper* what) {
  Serial.print(F("> "));
  Serial.print(what);
  Serial.print(F("  vcc="));
  Serial.print(readVccMv());
  Serial.println(F(" mV"));
  Serial.flush();  // make sure the line is out before a possible crash/reset
}

#ifndef SD_CS
#define SD_CS 4
#endif
#ifndef BUZZER_PIN
#define BUZZER_PIN 6
#endif
const uint8_t MPU = 0x68;

Adafruit_BMP280 bmp;
bool bmpOk = false, mpuOk = false;

uint8_t rfmRead(uint8_t addr) {
  SPI.beginTransaction(SPISettings(1000000, MSBFIRST, SPI_MODE0));
  digitalWrite(RADIO_A_NSS, LOW);
  SPI.transfer(addr & 0x7F);
  uint8_t v = SPI.transfer(0);
  digitalWrite(RADIO_A_NSS, HIGH);
  SPI.endTransaction();
  return v;
}

uint8_t mpuRead(uint8_t reg) {
  Wire.beginTransmission(MPU);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return 0xFF;
  Wire.requestFrom(MPU, (uint8_t)1);
  return Wire.available() ? Wire.read() : 0xFF;
}

void mpuWrite(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(MPU);
  Wire.write(reg);
  Wire.write(val);
  Wire.endTransmission();
}

void result(const __FlashStringHelper* name, bool ok) {
  Serial.print(ok ? F("PASS ") : F("FAIL "));
  Serial.println(name);
}

uint8_t radioVersion() {
  // Pulse U1 RESET on D3 (active HIGH). NEVER drive D5 LOW: D5 is hardwired to Pro Mini RST
  // on both kit PCBs (see guia/guia_3D.pdf, Appendix A).
  if (RADIO_A_RST != 0xFF) {
    pinMode(RADIO_A_RST, OUTPUT);
    digitalWrite(RADIO_A_RST, HIGH);
    delayMicroseconds(200);
    digitalWrite(RADIO_A_RST, LOW);
    delay(10);
  }
  mark(F("  SPI read RegVersion"));
  uint8_t v = rfmRead(0x10);
  mark(F("  SPI read done"));
  return v;
}

void setup() {
  Serial.begin(38400);
  // Deselect every SPI device first.
  pinMode(RADIO_A_NSS, OUTPUT);
  digitalWrite(RADIO_A_NSS, HIGH);
  pinMode(SD_CS, OUTPUT);
  digitalWrite(SD_CS, HIGH);
  pinMode(BUZZER_PIN, INPUT);  // unused here: keep passive buzzer coil released
  SPI.begin();
  Wire.begin();
  Serial.println(F("\n=== diagnostico_redonda ==="));
  Serial.print(F("reset cause MCUSR=0x"));
  Serial.print(resetCause, HEX);
  if (resetCause & _BV(PORF)) Serial.print(F(" power-on"));
  if (resetCause & _BV(EXTRF)) Serial.print(F(" external(RESET pin)"));
  if (resetCause & _BV(BORF)) Serial.print(F(" BROWN-OUT"));
  if (resetCause & _BV(WDRF)) Serial.print(F(" WATCHDOG"));
  Serial.println();
  mark(F("boot, 1.5 s window for !BOOT"));
  softBootDelay(1500);  // uploads keep working even if setup() later hangs or resets

  mark(F("i2c scan"));
  // 1. I2C scan
  uint8_t n = 0;
  bool has68 = false, has76 = false;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.print(F("i2c found 0x"));
      if (a < 0x10) Serial.print('0');
      Serial.println(a, HEX);
      n++;
      if (a == 0x68 || a == 0x69) has68 = true;
      if (a == 0x76 || a == 0x77) has76 = true;
    }
  }
  Serial.print(F("i2c devices: "));
  Serial.println(n);
  result(F("I2C MPU-6050 (0x68)"), has68);
  result(F("I2C BMP280 (0x76)"), has76);

  mark(F("bmp280 begin"));
  // 2. BMP280
  bmpOk = bmp.begin(0x76) || bmp.begin(0x77);
  if (bmpOk) {
    Serial.print(F("bmp chip id 0x"));
    Serial.println(bmp.sensorID(), HEX);
  }
  result(F("BMP280 begin"), bmpOk);

  mark(F("mpu6050"));
  // 3. MPU-6050
  uint8_t who = mpuRead(0x75);
  Serial.print(F("mpu WHO_AM_I 0x"));
  Serial.println(who, HEX);
  mpuOk = (who == 0x68);
  if (mpuOk) {
    mpuWrite(0x6B, 0x00);
    mpuWrite(0x1A, 0x03);
  }
  result(F("MPU-6050 WHO_AM_I"), mpuOk);

  mark(F("radio (before SD)"));
  // 5 before 4: radio read with the SD module still untouched (isolates the MISO trap).
  uint8_t v1 = radioVersion();
  Serial.print(F("rfm69 RegVersion (before SD) 0x"));
  Serial.println(v1, HEX);
  result(F("RFM69 RegVersion before SD = 0x24"), v1 == 0x24);

  mark(F("sd begin"));
  // 4. microSD
  bool sdOk = SD.begin(SD_CS);
  result(F("SD.begin"), sdOk);
  if (sdOk) {
    File f = SD.open("test.txt", FILE_WRITE);
    bool wOk = f;
    if (f) {
      f.print(F("diagnostico_redonda ms="));
      f.println(millis());
      f.close();
    }
    result(F("SD write test.txt"), wOk);
    f = SD.open("test.txt");
    uint16_t len = f ? f.size() : 0;
    if (f) f.close();
    Serial.print(F("test.txt size "));
    Serial.println(len);
    result(F("SD read test.txt"), len > 0);
  }
  digitalWrite(SD_CS, HIGH);

  mark(F("radio (after SD)"));
  // 5b. radio again, now that the SD card has been used on the shared bus
  uint8_t v2 = radioVersion();
  Serial.print(F("rfm69 RegVersion (after SD) 0x"));
  Serial.println(v2, HEX);
  result(F("RFM69 RegVersion after SD = 0x24"), v2 == 0x24);

  mark(F("setup done"));
  Serial.println(F("=== live readings every 2 s ==="));
}

void loop() {
  if (bmpOk) {
    Serial.print(F("T="));
    Serial.print(bmp.readTemperature(), 2);
    Serial.print(F(" C  P="));
    Serial.print(bmp.readPressure() / 100.0, 2);
    Serial.print(F(" hPa  "));
  }
  if (mpuOk) {
    Wire.beginTransmission(MPU);
    Wire.write(0x3B);
    Wire.endTransmission(false);
    Wire.requestFrom(MPU, (uint8_t)6);
    float a[3], m = 0;
    for (uint8_t i = 0; i < 3; i++) {
      a[i] = (int16_t)((Wire.read() << 8) | Wire.read()) / 16384.0;
      m += a[i] * a[i];
    }
    Serial.print(F("a[g]="));
    for (uint8_t i = 0; i < 3; i++) {
      Serial.print(a[i], 2);
      Serial.print(' ');
    }
    Serial.print(F("|a|="));
    Serial.print(sqrt(m), 2);
  }
  Serial.println();
  softBootDelay(2000);
}
