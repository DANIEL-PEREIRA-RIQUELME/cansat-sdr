// radio_hola_tx - the smallest possible transmitter with Rfm69Lite: one packet per second.
// Pair it with radio_hola_rx (or rx_node) on a second Pro Mini. Antenna (17.3 cm wire) on ANT first.

#include <SPI.h>
#include <Rfm69Lite.h>
#include <CansatBoard.h>

using namespace rfm69;

Radio radio(RADIO_A_NSS, RADIO_A_RST);  // NSS D10, RESET D3 (CansatBoard.h)
uint16_t count = 0;

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(SD_CS, OUTPUT);
  digitalWrite(SD_CS, HIGH);       // keep microSD deselected on shared SPI bus
  pinMode(RADIO_B_NSS, OUTPUT);
  digitalWrite(RADIO_B_NSS, HIGH); // keep any second radio deselected on shared SPI bus
  if (!radio.begin(DEFAULT_FREQ_HZ, NETWORK_ID)) {  // 433.92 MHz, network 100
    Serial.println(F("radio not found: run rfm69_register_dump"));
    while (true) {}
  }
  radio.applyPreset(PRESET_55K);  // 55.5 kbit/s FSK, Fdev 50 kHz
  radio.setPowerDbm(0);           // 1 mW: plenty on the bench
}

void loop() {
  char msg[24];
  uint8_t n = snprintf(msg, sizeof(msg), "hola %u", count++);
  bool ok = radio.sendPacket(1, 2, msg, n);  // to node 1, from node 2; waits until sent
  Serial.print(msg);
  Serial.println(ok ? F(" -> sent") : F(" -> ERROR"));
  delay(1000);
}
