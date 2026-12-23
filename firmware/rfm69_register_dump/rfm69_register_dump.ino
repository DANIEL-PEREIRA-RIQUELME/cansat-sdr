// rfm69_register_dump - first sketch to run.
//
// Checks the SPI wiring of one or two radio modules and identifies the chip:
//   reg 0x10 = 0x24 -> SX1231/SX1231H  (RFM69W/CW/HW/HCW)
//   reg 0x42 = 0x12 or 0x11 -> SX127x (RFM95/96/98, LoRa)
//   0x00 / 0xFF everywhere -> no answer: check NSS, MISO, MOSI, SCK, 3.3 V, GND.
// It does NOT transmit anything.
//
// Serial: 38400 baud. Board: Arduino Pro or Pro Mini, ATmega328P (3.3V, 8 MHz).

#include <SPI.h>
#include <CansatBoard.h>

struct RadioPins {
  const char* name;
  uint8_t nss;
  uint8_t rst;
};

const RadioPins RADIOS[] = {
    {"A", RADIO_A_NSS, RADIO_A_RST},
    {"B", RADIO_B_NSS, RADIO_B_RST},
};

uint8_t readReg(uint8_t nss, uint8_t addr) {
  SPI.beginTransaction(SPISettings(1000000, MSBFIRST, SPI_MODE0));
  digitalWrite(nss, LOW);
  SPI.transfer(addr & 0x7F);
  uint8_t v = SPI.transfer(0);
  digitalWrite(nss, HIGH);
  SPI.endTransaction();
  return v;
}

void resetRadio(uint8_t rst) {
  if (rst == 0xFF) return;
  pinMode(rst, OUTPUT);
  digitalWrite(rst, HIGH);  // RESET is active high on SX1231 / SX127x
  delayMicroseconds(200);
  digitalWrite(rst, LOW);
  delay(10);
}

void printHex(uint8_t v) {
  if (v < 0x10) Serial.print('0');
  Serial.print(v, HEX);
}

void describe(const RadioPins& r) {
  Serial.print(F("\n=== Radio "));
  Serial.print(r.name);
  Serial.print(F(" (NSS=D"));
  Serial.print(r.nss);
  Serial.print(F(", RST="));
  if (r.rst == 0xFF) Serial.print(F("none"));
  else { Serial.print('D'); Serial.print(r.rst); }
  Serial.println(F(") ==="));

  resetRadio(r.rst);
  uint8_t v10 = readReg(r.nss, 0x10);
  uint8_t v42 = readReg(r.nss, 0x42);
  Serial.print(F("reg 0x10 = 0x"));
  printHex(v10);
  Serial.print(F("   reg 0x42 = 0x"));
  printHex(v42);
  Serial.println();

  if (v10 == 0x24) {
    Serial.println(F("-> SX1231/SX1231H detected (RFM69 family)."));
    uint32_t frf = ((uint32_t)readReg(r.nss, 0x07) << 16) | ((uint32_t)readReg(r.nss, 0x08) << 8) | readReg(r.nss, 0x09);
    uint32_t fHz = (uint32_t)(((uint64_t)frf * 32000000ULL) >> 19);
    uint16_t br = ((uint16_t)readReg(r.nss, 0x03) << 8) | readReg(r.nss, 0x04);
    uint16_t fd = ((uint16_t)(readReg(r.nss, 0x05) & 0x3F) << 8) | readReg(r.nss, 0x06);
    Serial.print(F("   Frf (reset value) = "));
    Serial.print(fHz);
    Serial.println(F(" Hz  (chip default 915 MHz; says nothing about the module band)"));
    Serial.print(F("   Bitrate = "));
    Serial.print(br ? 32000000UL / br : 0);
    Serial.print(F(" bit/s, Fdev = "));
    Serial.print((uint32_t)(((uint32_t)fd * 32000000ULL) >> 19));
    Serial.println(F(" Hz"));
    Serial.print(F("   PaLevel = 0x"));
    printHex(readReg(r.nss, 0x11));
    Serial.println();
    Serial.println(F("   Register dump 0x01..0x4F:"));
    for (uint8_t a = 0x01; a <= 0x4F; a++) {
      printHex(readReg(r.nss, a));
      Serial.print((a % 16 == 0) ? '\n' : ' ');
    }
    Serial.println();
  } else if (v42 == 0x12 || v42 == 0x11) {
    Serial.println(F("-> SX127x detected (RFM95/96/97/98, LoRa)."));
  } else if ((v10 == 0x00 || v10 == 0xFF) && (v42 == 0x00 || v42 == 0xFF)) {
    Serial.println(F("-> NO ANSWER. Check wiring (NSS, SCK, MOSI, MISO), 3.3 V supply and GND."));
  } else {
    Serial.println(F("-> Unknown chip or noisy SPI. Shorten the wires and check the supply."));
  }
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  delay(200);
  Serial.println(F("\nrfm69_register_dump - CANSAT characterization project"));
  pinMode(SD_CS, OUTPUT);
  digitalWrite(SD_CS, HIGH);  // deselect microSD reader if plugged on shared SPI bus
  for (const RadioPins& r : RADIOS) {
    pinMode(r.nss, OUTPUT);
    digitalWrite(r.nss, HIGH);  // deselect every radio before talking to any of them
  }
  SPI.begin();
  for (const RadioPins& r : RADIOS) describe(r);
  Serial.println(F("\nDone. Press RESET to run again."));
}

void loop() {}
