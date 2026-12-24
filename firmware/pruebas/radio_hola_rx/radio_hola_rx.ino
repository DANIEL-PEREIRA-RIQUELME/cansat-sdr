// radio_hola_rx - the smallest possible receiver with Rfm69Lite: prints every packet and its RSSI.

#include <SPI.h>
#include <Rfm69Lite.h>
#include <CansatBoard.h>

using namespace rfm69;

Radio radio(RADIO_A_NSS, RADIO_A_RST);

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(SD_CS, OUTPUT);
  digitalWrite(SD_CS, HIGH);       // keep microSD deselected on shared SPI bus
  pinMode(RADIO_B_NSS, OUTPUT);
  digitalWrite(RADIO_B_NSS, HIGH); // keep any second radio deselected on shared SPI bus
  if (!radio.begin(DEFAULT_FREQ_HZ, NETWORK_ID)) {
    Serial.println(F("radio not found: run rfm69_register_dump"));
    while (true) {}
  }
  radio.applyPreset(PRESET_55K);  // must match the transmitter
  radio.startRx();
}

void loop() {
  uint8_t buf[MAX_PAYLOAD + 1], to, from, ctl;
  uint8_t n = radio.readPacket(buf, MAX_PAYLOAD, &to, &from, &ctl);  // 0 = nothing yet
  if (n) {
    buf[n] = 0;
    Serial.print(F("from "));
    Serial.print(from);
    Serial.print(F(" RSSI "));
    Serial.print(radio.lastRssi());  // dBm: -30 very close ... -100 at the limit
    Serial.print(F(" dBm: "));
    Serial.println((char*)buf);
  }
}
