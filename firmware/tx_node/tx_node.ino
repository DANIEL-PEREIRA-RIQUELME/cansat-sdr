// tx_node - configurable transmitter for the RF characterization.
//
// One or two RFM69HW radios (433 MHz) on one Arduino Pro Mini. Each radio can:
//   - send numbered test packets (own frame format of this project, no AES)
//   - emit a continuous wave (CW) at f0, f0+Fdev or f0-Fdev
// Everything is configurable at run time from the serial console (38400 baud, newline).
//
// Payload (ASCII, ends with '\n'; padded with '.' up to 'len' if set):
//   CS,<id>,<seq>,<ms>,<pwr_dBm>,<freq_kHz>,<vcc_mV>
//
// Wiring: round or square board (pins in CansatBoard.h, see guia/guia_3D.pdf).
// Safety: start with low power and an antenna on every radio. Never transmit with ANT unconnected.

#include <SPI.h>
#include <Rfm69Lite.h>
#include <CansatBoard.h>
#include <SoftBoot.h>

// ----------------------------- compile-time options -----------------------------
#define DUAL_RADIO 1        // 0 if only radio A is wired
#define BOOT_TX_ENABLED 0   // 1 = start transmitting at power-up. 0 = wait for "tx on" (bench)

using namespace rfm69;

struct Channel {
  Radio radio;
  char id;
  bool present;
  bool txEnabled;
  uint16_t periodMs;
  uint16_t offsetMs;
  uint8_t padLen;
  uint8_t toAddr;
  uint8_t fromAddr;
  uint32_t seq;
  uint32_t nextAt;
  uint32_t txStartedAt;
  uint32_t freqHz;
  const char* preset;
};

Channel ch[2] = {
    {Radio(RADIO_A_NSS, RADIO_A_RST, RADIO_A_DIO2, RADIO_HIGH_POWER), 'A', false, false, 1000, 0, 0, 1, 2, 0, 0, 0, DEFAULT_FREQ_HZ, ""},
    {Radio(RADIO_B_NSS, RADIO_B_RST, RADIO_B_DIO2, RADIO_HIGH_POWER), 'B', false, false, 1000, 0, 0, 1, 3, 0, 0, 0, 434020000UL, ""},
};
const uint8_t N_CH = DUAL_RADIO ? 2 : 1;
uint8_t selMask = 0x01;  // bit0 = A, bit1 = B
bool verbose = true;

// ----------------------------- helpers -----------------------------
long readVccMv() {
  // Measure the 1.1 V bandgap against AVcc (ATmega328P datasheet, ADMUX = 0x4E).
  ADMUX = _BV(REFS0) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1);
  delay(2);
  ADCSRA |= _BV(ADSC);
  while (bit_is_set(ADCSRA, ADSC)) {}
  uint16_t r = ADCL;
  r |= ADCH << 8;
  return r ? 1125300L / r : 0;  // 1.1 * 1023 * 1000 (calibrate the 1.1 V if you need accuracy)
}

uint8_t buildPayload(Channel& c, char* buf, uint8_t maxLen) {
  int n = snprintf(buf, maxLen, "CS,%c,%06lu,%lu,%d,%lu,%ld\n", c.id, (unsigned long)c.seq, (unsigned long)millis(),
                   (int)c.radio.powerDbm(), (unsigned long)(c.freqHz / 1000UL), readVccMv());
  if (n < 0) n = 0;
  if (n > maxLen) n = maxLen;
  while (c.padLen > n && n < maxLen) buf[n++] = '.';
  return (uint8_t)n;
}

void printStatus() {
  for (uint8_t i = 0; i < N_CH; i++) {
    Channel& c = ch[i];
    Serial.print(F("# radio "));
    Serial.print(c.id);
    if (!c.present) {
      Serial.println(F(": NOT DETECTED"));
      continue;
    }
    Serial.print(F(": f="));
    Serial.print(c.radio.frequency());
    Serial.print(F(" Hz p="));
    Serial.print(c.radio.powerDbm());
    Serial.print(F(" dBm br="));
    Serial.print(c.radio.bitrate());
    Serial.print(F(" fdev="));
    Serial.print(c.radio.fdev());
    Serial.print(F(" shaping="));
    Serial.print(c.radio.readReg(REG_DATAMODUL) & 0x03);
    Serial.print(F(" rxbw=0x"));
    Serial.print(c.radio.readReg(REG_RXBW), HEX);
    Serial.print(F(" preset="));
    Serial.print(c.preset);
    Serial.print(F(" tx="));
    Serial.print(c.txEnabled ? F("on") : F("off"));
    Serial.print(F(" cw="));
    Serial.print(c.radio.cwActive() ? F("on") : F("off"));
    Serial.print(F(" period="));
    Serial.print(c.periodMs);
    Serial.print(F(" offset="));
    Serial.print(c.offsetMs);
    Serial.print(F(" len="));
    Serial.print(c.padLen);
    Serial.print(F(" seq="));
    Serial.println(c.seq);
  }
  Serial.print(F("# selected: "));
  Serial.print((selMask & 1) ? F("A ") : F(""));
  Serial.println((selMask & 2) ? F("B") : F(""));
  Serial.print(F("# vcc_mV: "));
  Serial.println(readVccMv());
}

void printHelp() {
  Serial.println(F("# Commands (one per line):"));
  Serial.println(F("#  ?            status            | help         this text"));
  Serial.println(F("#  sel a|b|ab   radios affected by next commands"));
  Serial.println(F("#  f <Hz>       frequency         | p <dBm>      power (-2..20, RFM69HW)"));
  Serial.println(F("#  m 1k2|55k|4k8             modem preset"));
  Serial.println(F("#  br <bps>     bitrate           | fd <Hz>      deviation"));
  Serial.println(F("#  sh 0..3      shaping none/BT1.0/BT0.5/BT0.3 | bw <hex> RegRxBw raw"));
  Serial.println(F("#  per <ms>     packet period     | off <ms>     start offset (sync start)"));
  Serial.println(F("#  len <n>      pad payload to n bytes (0 = no padding, max 61)"));
  Serial.println(F("#  tx on|off    packets           | cw hi|lo|c|off  continuous wave"));
  Serial.println(F("#  sync         restart all enabled radios now (aligned with their offsets)"));
  Serial.println(F("#  temp         chip temperature  | dump         register dump"));
  Serial.println(F("#  v on|off     log every packet"));
}

void restartSchedule() {
  uint32_t now = millis();
  for (uint8_t i = 0; i < N_CH; i++) ch[i].nextAt = now + 50 + ch[i].offsetMs;
}

// ----------------------------- command parser -----------------------------
char line[48];
uint8_t lineLen = 0;

void applyToSelected(void (*fn)(Channel&, const char*), const char* arg) {
  for (uint8_t i = 0; i < N_CH; i++)
    if ((selMask & (1 << i)) && ch[i].present) fn(ch[i], arg);
}

void cmdFreq(Channel& c, const char* a) {
  uint32_t f = strtoul(a, nullptr, 10);
  bool okBand = (f >= 290000000UL && f <= 340000000UL) ||
                (f >= 424000000UL && f <= 510000000UL) ||
                (f >= 862000000UL && f <= 1020000000UL);
  if (!okBand) {
    Serial.println(F("! frequency out of SX1231H bands (290-340, 424-510, 862-1020 MHz)"));
    return;
  }
  if (f < 433050000UL || f > 434790000UL) {
    Serial.println(F("! WARNING: outside EU 433.05-434.79 MHz SRD band (use shielded cable/load only)"));
  }
  c.freqHz = f;
  if (c.radio.txBusy()) c.radio.standby();
  c.radio.setFrequency(f);
}
void cmdPower(Channel& c, const char* a) {
  int8_t req = (int8_t)atoi(a);
  if (c.radio.cwActive() && req > 17) {
    Serial.println(F("! > +17 dBm blocked while CW is active (duty cycle limit 1 %; stop CW first)"));
    return;
  }
  int8_t applied = c.radio.setPowerDbm(req);
  if (applied > 17) Serial.println(F("! +18..+20 dBm: datasheet limits duty cycle to 1 % and needs VSWR < 3:1"));
}
void cmdPreset(Channel& c, const char* a) {
  if (!strcmp(a, "1k2")) { c.radio.applyPreset(PRESET_1K2); c.preset = PRESET_1K2.name; }
  else if (!strcmp(a, "55k")) { c.radio.applyPreset(PRESET_55K); c.preset = PRESET_55K.name; }
  else if (!strcmp(a, "4k8")) { c.radio.applyPreset(PRESET_4K8); c.preset = PRESET_4K8.name; }
  else Serial.println(F("! unknown preset"));
}
void cmdBitrate(Channel& c, const char* a) { c.radio.setBitrate(strtoul(a, nullptr, 10)); c.preset = "custom"; }
void cmdFdev(Channel& c, const char* a) { c.radio.setFdev(strtoul(a, nullptr, 10)); c.preset = "custom"; }
void cmdShaping(Channel& c, const char* a) { c.radio.setShaping((uint8_t)atoi(a)); c.preset = "custom"; }
void cmdRxBw(Channel& c, const char* a) { c.radio.setRxBw((uint8_t)strtoul(a, nullptr, 16)); }
void cmdPeriod(Channel& c, const char* a) { c.periodMs = (uint16_t)max(20L, atol(a)); }
void cmdOffset(Channel& c, const char* a) { c.offsetMs = (uint16_t)atol(a); }
void cmdLen(Channel& c, const char* a) { c.padLen = (uint8_t)min(61, atoi(a)); }
void cmdTx(Channel& c, const char* a) {
  c.txEnabled = !strcmp(a, "on");
  if (c.txEnabled) {
    c.radio.stopCw();
    c.nextAt = millis() + 50 + c.offsetMs;
  } else {
    c.radio.standby();
  }
}
void cmdCw(Channel& c, const char* a) {
  c.txEnabled = false;
  if (!strcmp(a, "off")) { c.radio.stopCw(); return; }
  if (c.radio.powerDbm() > 17) {
    Serial.println(F("! CW blocked at +18..+20 dBm (datasheet limits duty cycle to 1 %; lower power with p <= 17)"));
    return;
  }
  if (!strcmp(a, "hi")) c.radio.startCw(CW_HIGH);
  else if (!strcmp(a, "lo")) c.radio.startCw(CW_LOW);
  else c.radio.startCw(CW_CENTER);
}
void cmdTemp(Channel& c, const char*) {
  Serial.print(F("# chip temp (coarse, uncalibrated) "));
  Serial.print(c.id);
  Serial.print(F(": "));
  Serial.println(c.radio.readTemperatureRaw());
}
void cmdDump(Channel& c, const char*) {
  Serial.print(F("# registers radio "));
  Serial.println(c.id);
  c.radio.dumpRegisters(Serial);
}

void handleLine(char* s) {
  char* cmd = strtok(s, " ");
  char* arg = strtok(nullptr, " ");
  if (!cmd) return;
  if (!arg) arg = (char*)"";
  if (!strcmp(cmd, "?")) printStatus();
  else if (!strcmp(cmd, "help")) printHelp();
  else if (!strcmp(cmd, "sel")) {
    selMask = 0;
    if (strchr(arg, 'a') || strchr(arg, 'A')) selMask |= 1;
    if (strchr(arg, 'b') || strchr(arg, 'B')) selMask |= 2;
    if (!selMask) selMask = 1;
  }
  else if (!strcmp(cmd, "f")) applyToSelected(cmdFreq, arg);
  else if (!strcmp(cmd, "p")) applyToSelected(cmdPower, arg);
  else if (!strcmp(cmd, "m")) applyToSelected(cmdPreset, arg);
  else if (!strcmp(cmd, "br")) applyToSelected(cmdBitrate, arg);
  else if (!strcmp(cmd, "fd")) applyToSelected(cmdFdev, arg);
  else if (!strcmp(cmd, "sh")) applyToSelected(cmdShaping, arg);
  else if (!strcmp(cmd, "bw")) applyToSelected(cmdRxBw, arg);
  else if (!strcmp(cmd, "per")) applyToSelected(cmdPeriod, arg);
  else if (!strcmp(cmd, "off")) applyToSelected(cmdOffset, arg);
  else if (!strcmp(cmd, "len")) applyToSelected(cmdLen, arg);
  else if (!strcmp(cmd, "tx")) applyToSelected(cmdTx, arg);
  else if (!strcmp(cmd, "cw")) applyToSelected(cmdCw, arg);
  else if (!strcmp(cmd, "temp")) applyToSelected(cmdTemp, arg);
  else if (!strcmp(cmd, "dump")) applyToSelected(cmdDump, arg);
  else if (!strcmp(cmd, "sync")) restartSchedule();
  else if (!strcmp(cmd, "v")) verbose = !strcmp(arg, "on");
  else {
    Serial.println(F("! unknown command, type help"));
    return;
  }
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

// ----------------------------- main -----------------------------
void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(STATUS_LED, OUTPUT);
  // Deselect every SPI device before SPI starts (shared bus).
  pinMode(SD_CS, OUTPUT);
  digitalWrite(SD_CS, HIGH);
  pinMode(RADIO_A_NSS, OUTPUT);
  digitalWrite(RADIO_A_NSS, HIGH);
  pinMode(RADIO_B_NSS, OUTPUT);
  digitalWrite(RADIO_B_NSS, HIGH);

  Serial.println(F("\ntx_node - CANSAT characterization project"));
  for (uint8_t i = 0; i < N_CH; i++) {
    Channel& c = ch[i];
    c.present = c.radio.begin(c.freqHz, NETWORK_ID);
    if (c.present) {
      c.radio.applyPreset(PRESET_55K);
      c.preset = PRESET_55K.name;
      c.radio.setPowerDbm(0);  // safe default, raise with "p"
      c.txEnabled = BOOT_TX_ENABLED;
    }
    Serial.print(F("# radio "));
    Serial.print(c.id);
    Serial.println(c.present ? F(" ok") : F(" NOT DETECTED"));
  }
  restartSchedule();
  printHelp();
  printStatus();
}

void loop() {
  pollSerial();
  uint32_t now = millis();
  for (uint8_t i = 0; i < N_CH; i++) {
    Channel& c = ch[i];
    if (!c.present) continue;
    bool busy = c.radio.txBusy();  // also returns the radio to standby when PacketSent
    if (busy && (uint32_t)(now - c.txStartedAt) > 2500UL) {
      c.radio.standby();
      busy = false;
      Serial.print(F("! TX watchdog reset radio "));
      Serial.println(c.id);
    }
    if (!c.txEnabled || busy || c.radio.cwActive()) continue;
    if ((int32_t)(now - c.nextAt) < 0) continue;

    char payload[MAX_PAYLOAD + 1];
    uint8_t n = buildPayload(c, payload, MAX_PAYLOAD);
    digitalWrite(STATUS_LED, HIGH);
    bool ok = c.radio.startPacket(c.toAddr, c.fromAddr, payload, n);
    if (ok) c.txStartedAt = now;
    digitalWrite(STATUS_LED, LOW);
    c.nextAt += c.periodMs;
    if ((int32_t)(now - c.nextAt) > (int32_t)c.periodMs) c.nextAt = now + c.periodMs;  // resync after long stalls
    if (verbose) {
      Serial.print(F("TX,"));
      Serial.print(now);
      Serial.print(',');
      Serial.print(c.id);
      Serial.print(',');
      Serial.print(c.seq);
      Serial.print(',');
      Serial.print(n);
      Serial.println(ok ? F(",ok") : F(",ERR"));
    }
    c.seq++;
  }
}
