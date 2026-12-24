// rx_node - reference receiver / ground station for the RF characterization.
//
// Runs on the Pro Mini of the square board, with the RFM69HW soldered on its U1
// (guia/guia_3D.pdf, Appendix A). (An Arduino UNO would need 5 V -> 3.3 V level shifting on
// MOSI/SCK/NSS/RESET: the RFM69HW does not tolerate 5 V.)
//
// Output (CSV on serial, 38400 baud):
//   RX,<ms>,<from>,<to>,<len>,<rssi_dBm>,<id>,<seq>,<gap>,<payload...>
//   STAT,<ms>,<id>,<received>,<lost>,<per_percent>          every 'stat' seconds per transmitter id
//   FEI,<ms>,<fei_Hz>,<rssi_dBm>                            in "fei on" mode (CW measurements)
// Lines starting with '#' are comments/status. Log with: pruebas_resiliencia/analisis/serial_logger.py

#include <SPI.h>
#include <Rfm69Lite.h>
#include <CansatBoard.h>
#include <SoftBoot.h>

using namespace rfm69;

Radio radio(RADIO_A_NSS, RADIO_A_RST, RADIO_A_DIO2, RADIO_HIGH_POWER);
bool present = false;
bool feiMode = false;
uint16_t statPeriodS = 10;
uint32_t nextStat = 0;
uint32_t nextFei = 0;

struct Track {
  char id;
  bool seen;
  uint32_t lastSeq;
  uint32_t received;
  uint32_t lost;
};
// 'S' = satellite running firmware/cansat_mision
Track tracks[5] = {{'A', false, 0, 0, 0}, {'B', false, 0, 0, 0}, {'C', false, 0, 0, 0}, {'D', false, 0, 0, 0}, {'S', false, 0, 0, 0}};

Track* trackFor(char id) {
  for (Track& t : tracks)
    if (t.id == id) return &t;
  return nullptr;
}

// Parses "CS,<id>,<seq>,..." ; returns false if the payload is not one of ours.
bool parseHeader(const char* p, uint8_t n, char& id, uint32_t& seq) {
  if (n < 6 || p[0] != 'C' || p[1] != 'S' || p[2] != ',' || p[4] != ',') return false;
  id = p[3];
  seq = strtoul(p + 5, nullptr, 10);
  return true;
}

void printStats() {
  uint32_t now = millis();
  for (Track& t : tracks) {
    if (!t.seen) continue;
    uint32_t total = t.received + t.lost;
    Serial.print(F("STAT,"));
    Serial.print(now);
    Serial.print(',');
    Serial.print(t.id);
    Serial.print(',');
    Serial.print(t.received);
    Serial.print(',');
    Serial.print(t.lost);
    Serial.print(',');
    // PER with 2 decimals without floats in printf
    uint32_t perX100 = total ? (uint32_t)((10000ULL * t.lost) / total) : 0;
    Serial.print(perX100 / 100);
    Serial.print('.');
    if (perX100 % 100 < 10) Serial.print('0');
    Serial.println(perX100 % 100);
  }
}

void resetStats() {
  for (Track& t : tracks) {
    t.seen = false;
    t.received = t.lost = t.lastSeq = 0;
  }
}

void printStatus() {
  Serial.print(F("# f="));
  Serial.print(radio.frequency());
  Serial.print(F(" br="));
  Serial.print(radio.bitrate());
  Serial.print(F(" fdev="));
  Serial.print(radio.fdev());
  Serial.print(F(" rxbw=0x"));
  Serial.print(radio.readReg(REG_RXBW), HEX);
  Serial.print(F(" net="));
  Serial.print(radio.readReg(REG_SYNCVALUE2));
  Serial.print(F(" boost="));
  Serial.print(radio.readReg(REG_TESTLNA) == 0x2D ? F("on") : F("off"));
  Serial.print(F(" fei="));
  Serial.println(feiMode ? F("on") : F("off"));
}

void printHelp() {
  Serial.println(F("# Commands: ?  help  f <Hz>  m 1k2|55k|4k8  br <bps>  fd <Hz>  bw <hex>"));
  Serial.println(F("#           net <id>  boost on|off  fei on|off  stat <s>  reset  dump"));
}

char line[40];
uint8_t lineLen = 0;

void handleLine(char* s) {
  char* cmd = strtok(s, " ");
  char* arg = strtok(nullptr, " ");
  if (!cmd) return;
  if (!arg) arg = (char*)"";
  if (!strcmp(cmd, "?")) printStatus();
  else if (!strcmp(cmd, "help")) printHelp();
  else if (!strcmp(cmd, "f")) radio.setFrequency(strtoul(arg, nullptr, 10));
  else if (!strcmp(cmd, "m")) {
    if (!strcmp(arg, "1k2")) radio.applyPreset(PRESET_1K2);
    else if (!strcmp(arg, "55k")) radio.applyPreset(PRESET_55K);
    else if (!strcmp(arg, "4k8")) radio.applyPreset(PRESET_4K8);
  }
  else if (!strcmp(cmd, "br")) radio.setBitrate(strtoul(arg, nullptr, 10));
  else if (!strcmp(cmd, "fd")) radio.setFdev(strtoul(arg, nullptr, 10));
  else if (!strcmp(cmd, "bw")) radio.setRxBw((uint8_t)strtoul(arg, nullptr, 16));
  else if (!strcmp(cmd, "net")) radio.setNetworkId((uint8_t)atoi(arg));
  else if (!strcmp(cmd, "boost")) radio.setSensitivityBoost(!strcmp(arg, "on"));
  else if (!strcmp(cmd, "fei")) feiMode = !strcmp(arg, "on");
  else if (!strcmp(cmd, "stat")) statPeriodS = (uint16_t)max(1, atoi(arg));
  else if (!strcmp(cmd, "reset")) resetStats();
  else if (!strcmp(cmd, "dump")) radio.dumpRegisters(Serial);
  else {
    Serial.println(F("! unknown command"));
    return;
  }
  radio.startRx();
  Serial.println(F("ok"));
}

void pollSerial() {
  static const char bootKey[] = "!BOOT";
  static uint8_t bootPos = 0;
  while (Serial.available()) {
    char c = Serial.read();
    bootPos = (c == bootKey[bootPos]) ? bootPos + 1 : (c == bootKey[0] ? 1 : 0);
    if (bootKey[bootPos] == 0) softBootJump();
    if (c == '\r') continue;
    if (c == '\n') {
      line[lineLen] = 0;
      handleLine(line);
      lineLen = 0;
    } else if (lineLen < sizeof(line) - 1) {
      line[lineLen++] = c;
    }
  }
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(SD_CS, OUTPUT);
  digitalWrite(SD_CS, HIGH);     // keep microSD deselected on shared SPI bus
  pinMode(RADIO_B_NSS, OUTPUT);  // keep any second module on the bus deselected
  digitalWrite(RADIO_B_NSS, HIGH);
  Serial.println(F("\nrx_node - CANSAT characterization project"));
  present = radio.begin(DEFAULT_FREQ_HZ, NETWORK_ID);
  if (!present) {
    Serial.println(F("# radio NOT DETECTED - run rfm69_register_dump"));
    return;
  }
  radio.applyPreset(PRESET_55K);
  radio.startRx();
  printHelp();
  printStatus();
  nextStat = millis() + 1000UL * statPeriodS;
}

void loop() {
  if (!present) return;
  pollSerial();
  uint32_t now = millis();

  uint8_t buf[MAX_PAYLOAD + 1];
  uint8_t to, from, ctl;
  uint8_t n = radio.readPacket(buf, MAX_PAYLOAD, &to, &from, &ctl);
  if (n) {
    buf[n] = 0;
    char id = '?';
    uint32_t seq = 0;
    long gap = 0;
    if (parseHeader((const char*)buf, n, id, seq)) {
      Track* t = trackFor(id);
      if (t) {
        if (t->seen && seq > t->lastSeq) gap = (long)(seq - t->lastSeq - 1);
        else if (t->seen && seq <= t->lastSeq) gap = -1;  // transmitter restarted or duplicate
        if (gap > 0) t->lost += gap;
        t->received++;
        t->lastSeq = seq;
        t->seen = true;
      }
    }
    Serial.print(F("RX,"));
    Serial.print(now);
    Serial.print(',');
    Serial.print(from);
    Serial.print(',');
    Serial.print(to);
    Serial.print(',');
    Serial.print(n);
    Serial.print(',');
    Serial.print(radio.lastRssi());
    Serial.print(',');
    Serial.print(id);
    Serial.print(',');
    Serial.print(seq);
    Serial.print(',');
    Serial.print(gap);
    Serial.print(',');
    for (uint8_t i = 0; i < n; i++) {
      char c = (char)buf[i];
      if (c == '\n' || c == '\r') continue;
      Serial.print((c >= 32 && c < 127) ? c : '?');
    }
    Serial.println();
  }

  if (feiMode && (int32_t)(now - nextFei) >= 0) {
    nextFei = now + 200;
    int32_t fei = radio.measureFei();
    Serial.print(F("FEI,"));
    Serial.print(now);
    Serial.print(',');
    if (fei == INT32_MIN) Serial.print(F("nan"));
    else Serial.print(fei);
    Serial.print(',');
    Serial.println(radio.rssiNow());
  }

  if ((int32_t)(now - nextStat) >= 0) {
    nextStat = now + 1000UL * statPeriodS;
    printStats();
  }
}
