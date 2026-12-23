// sd_test - writes a line to a file on the microSD card (HW-125 module) and reads it back.
//
// Card: FAT32 (or FAT16), up to 32 GB. Pins: hardware SPI (D11 MOSI, D12 MISO, D13 SCK) + SD_CS.
// SD_CS = D4, the CS of SD_ADAPTER1 on the round board.
// On a 3.3 V system read the two traps of kit/microsd_hw125/README.md first (5 V on VCC, MISO).
//
// If a radio shares the bus, keep its NSS HIGH (deselected): RADIO_NSS below.

#include <SPI.h>
#include <SD.h>

#ifndef SD_CS
#define SD_CS 4        // SD_ADAPTER1 (round board)
#endif
#ifndef RADIO_NSS
#define RADIO_NSS 10   // radio chip select, kept HIGH so it does not answer on MISO
#endif

void setup() {
  Serial.begin(38400);
  Serial.println(F("\nsd_test"));
  pinMode(RADIO_NSS, OUTPUT);
  digitalWrite(RADIO_NSS, HIGH);

  if (!SD.begin(SD_CS)) {
    Serial.println(F("SD.begin failed: card inserted? FAT32? SD_CS right? 5 V on VCC?"));
    while (true) {}
  }
  Serial.println(F("card ok"));

  File f = SD.open("test.txt", FILE_WRITE);  // appends if it exists
  if (!f) {
    Serial.println(F("cannot open test.txt for writing"));
    while (true) {}
  }
  f.print(F("hello from the CanSat, ms="));
  f.println(millis());
  f.close();  // close() (or flush()) is what really writes the data

  f = SD.open("test.txt");
  Serial.println(F("--- test.txt ---"));
  while (f.available()) Serial.write(f.read());
  f.close();
  Serial.println(F("--- end ---"));
}

void loop() {}
