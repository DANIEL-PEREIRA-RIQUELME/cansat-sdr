// prueba_rapida_tx2 - bring-up sketch for the newly soldered 2nd round board (test R00).
//
// Hardware: Arduino Pro Mini 3.3 V / 8 MHz + RFM69HW on U1 (NSS=D10, RST=D3, DIO0/DIO2 not wired)
//           + lambda/4 antenna + FT232RL USB. Nothing else is needed.
// See pruebas_resiliencia/PLAN_PRUEBAS_RESILIENCIA.md (block A, R00).
//
// Console: 38400 baud, LF. "!BOOT" (no newline needed) jumps to the bootloader, so
// firmware/herramientas/cargar.py can re-flash the board even though DTR is tied to GND.
//
// Safety: TX is OFF at boot, power defaults to 0 dBm and is limited to -2..+10 dBm here,
// frequency is limited to the EU SRD band 433.050-434.790 MHz. Never transmit without antenna.
//
// Output lines:
//   EVT,<ms>,<id>,R00,<step>,<desc>   R00 transitions (<step> = END at the end)
//   TX,<ms>,<id>,<seq>,<len>          every beacon packet
//   WARN,VCC_SAG,<mV>                 Vcc < 2950 mV while transmitting
//   # ...  info   |   ok / ! ...  command replies

#include <SPI.h>
#include <Rfm69Lite.h>
#include <CansatBoard.h>
#include <SoftBoot.h>

using namespace rfm69;

#define NODE_ID 'B'                    // second round board
static const uint32_t BAND_MIN_HZ = 433050000UL;
static const uint32_t BAND_MAX_HZ = 434790000UL;
static const uint32_t R00_FREQ_HZ = 433920000UL;
static const uint16_t BEACON_PER_MS = 500;
static const uint16_t VCC_WARN_MV = 2950;
static const uint16_t R00_STEP_MS = 10000;

Radio radio(RADIO_A_NSS, RADIO_A_RST, RADIO_A_DIO2, RADIO_HIGH_POWER);

enum TxMode : uint8_t { M_IDLE, M_CW, M_BEACON };

bool present = false;
uint8_t txMode = M_IDLE;
uint32_t freqHz = DEFAULT_FREQ_HZ;
uint32_t seq = 0, nextAt = 0, txStartMs = 0, lastVccAt = 0, lastWarnAt = 0;
bool pktBusy = false;
uint16_t vccMv = 0;
int8_t r00Step = -1;                   // -1 = R00 not running
uint32_t r00At = 0;

char line[32];
uint8_t lineLen = 0;
uint8_t bootPos = 0;

#define IS(s) (!strcmp_P(cmd, PSTR(s)))

// ----------------------------- helpers -----------------------------
uint16_t readVccMv() {
  // 1.1 V bandgap measured against AVcc (ATmega328P, ADMUX = 0x4E).
  ADMUX = _BV(REFS0) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1);
  delay(2);
  ADCSRA |= _BV(ADSC);
  while (bit_is_set(ADCSRA, ADSC)) {}
  uint16_t r = ADCL;
  r |= ADCH << 8;
  return r ? (uint16_t)(1125300L / r) : 0;
}

void checkVcc(uint32_t now) {
  lastVccAt = now;
  vccMv = readVccMv();
  if (vccMv < VCC_WARN_MV && now - lastWarnAt >= 1000) {
    lastWarnAt = now;
    Serial.print(F("WARN,VCC_SAG,"));
    Serial.println(vccMv);
  }
}

void stopAll() {
  txMode = M_IDLE;
  pktBusy = false;
  radio.stopCw();
  radio.standby();
}

void startCw() {
  stopAll();
  radio.startCw(CW_CENTER);  // Fdev forced to 0 -> carrier exactly at f0 (DIO2 not wired)
  txMode = M_CW;
}

void startBeacon(uint32_t firstAt) {
  stopAll();
  radio.applyPreset(PRESET_1K2);
  nextAt = firstAt;
  txMode = M_BEACON;
}

void evt(const __FlashStringHelper* step, const __FlashStringHelper* desc) {
  Serial.print(F("EVT,"));
  Serial.print(millis());
  Serial.print(F("," ));
  Serial.print((char)NODE_ID);
  Serial.print(F(",R00,"));
  Serial.print(step);
  Serial.print(',');
  Serial.println(desc);
}

// ----------------------------- R00 sequence -----------------------------
// 0-10 s silence, 10-20 s CW 433.92 MHz 0 dBm, 20-30 s 1k2 packets every 500 ms, then standby.
void r00Begin() {
  stopAll();
  freqHz = R00_FREQ_HZ;
  radio.setFrequency(freqHz);
  radio.setPowerDbm(0);
  radio.applyPreset(PRESET_1K2);
  r00Step = 0;
  r00At = millis();
  Serial.println(F("# R00: 3 x 10 s (silence -> CW -> 1k2 beacon)"));
  evt(F("0"), F("off"));
}

void r00End(bool done) {
  stopAll();
  r00Step = -1;
  evt(F("END"), done ? F("done") : F("aborted"));
}

void r00Poll(uint32_t now) {
  if (r00Step < 0 || now - r00At < R00_STEP_MS) return;
  r00At += R00_STEP_MS;
  r00Step++;
  if (r00Step == 1) {
    startCw();
    evt(F("1"), F("cw f_khz=433920 p=0"));
  } else if (r00Step == 2) {
    startBeacon(r00At + 50);
    evt(F("2"), F("pkt f_khz=433920 p=0 br=1200 fd=50000 sh=0 mod=fsk dc=0 per=500"));
  } else {
    r00End(true);
  }
}

// ----------------------------- console -----------------------------
void printStatus() {
  Serial.print(F("# RegVersion=0x"));
  Serial.print(radio.version(), HEX);
  Serial.println(present ? F(" (ok)") : F(" (RADIO NOT DETECTED)"));
  Serial.print(F("# f="));
  Serial.print(radio.frequency());
  Serial.print(F(" Hz p="));
  Serial.print((int)radio.powerDbm());
  Serial.print(F(" dBm vcc_mV="));
  Serial.print(readVccMv());
  if (present) {
    Serial.print(F(" temp_C="));
    Serial.print((int)radio.readTemperatureRaw());  // aborts a packet in flight: harmless here
  }
  Serial.print(F(" mode="));
  Serial.print(txMode == M_CW ? F("cw") : txMode == M_BEACON ? F("beacon") : F("idle"));
  Serial.print(F(" r00="));
  Serial.println(r00Step < 0 ? F("off") : F("running"));
}

void printHelp() {
  Serial.println(F("# prueba_rapida_tx2 commands (38400 baud, LF):"));
  Serial.println(F("#  ?         status (RegVersion, f, p, Vcc, temp, mode)"));
  Serial.println(F("#  cw        toggle CW carrier (default 433.92 MHz, 0 dBm)"));
  Serial.println(F("#  tx        toggle 1k2 FSK beacon every 500 ms"));
  Serial.println(F("#  r00       run R00: 10 s silence -> 10 s CW -> 10 s 1k2 -> standby"));
  Serial.println(F("#  stop      stop TX/CW/R00 and standby"));
  Serial.println(F("#  p <dBm>   power -2..+10      | f <Hz>  433050000..434790000"));
  Serial.println(F("#  dump      SX1231 registers   | help    this text"));
}

void handleLine(char* s) {
  char* cmd = strtok(s, " ");
  if (!cmd) return;
  char* arg = strtok(nullptr, " ");
  if (!arg) arg = (char*)"";

  if (IS("?")) printStatus();
  else if (IS("help")) printHelp();
  else if (IS("stop")) {
    if (r00Step >= 0) r00End(false);
    stopAll();
  }
  else if (IS("dump")) radio.dumpRegisters(Serial);
  else if (r00Step >= 0) {
    Serial.println(F("! R00 running, send stop first"));
    return;
  }
  else if (!present) {
    Serial.println(F("! radio not detected"));
    return;
  }
  else if (IS("r00") || (IS("run") && !strcasecmp_P(arg, PSTR("R00")))) r00Begin();
  else if (IS("cw")) {
    if (txMode == M_CW) stopAll();
    else startCw();
  }
  else if (IS("tx")) {
    if (txMode == M_BEACON) stopAll();
    else startBeacon(millis() + 50);
  }
  else if (IS("p")) {
    if (!*arg) { Serial.println(F("! missing power")); return; }
    int v = atoi(arg);
    if (v < -2 || v > 10) {
      Serial.println(F("! power range -2..+10 dBm on this sketch"));
      return;
    }
    radio.setPowerDbm((int8_t)v);
  }
  else if (IS("f")) {
    if (!*arg) { Serial.println(F("! missing frequency")); return; }
    uint32_t f = strtoul(arg, nullptr, 10);
    if (f < BAND_MIN_HZ || f > BAND_MAX_HZ) {
      Serial.println(F("! f outside EU SRD band 433050000..434790000 Hz"));
      return;
    }
    // Abort an in-flight packet before changing Frf so Rfm69Lite::setFrequency() never re-enters TX with an empty FIFO.
    if (!radio.cwActive() && radio.mode() == MODE_TX) {
      radio.standby();
      pktBusy = false;
    }
    freqHz = f;
    radio.setFrequency(f);
  }
  else {
    Serial.println(F("! unknown command, type help"));
    return;
  }
  Serial.println(F("ok"));
}

void enterBootloader() {
  radio.stopCw();
  radio.standby();  // never leave the PA on while flashing
  softBootJump();
}

void pollSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    // Inline SoftBoot matcher (softBootPoll() would steal the command bytes).
    static const char key[] PROGMEM = "!BOOT";
    bootPos = (c == (char)pgm_read_byte(&key[bootPos])) ? bootPos + 1 : (c == '!' ? 1 : 0);
    if (bootPos == 5) enterBootloader();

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
  // Deselect every SPI device before SPI starts (shared bus with the SD socket).
  pinMode(SD_CS, OUTPUT);
  digitalWrite(SD_CS, HIGH);
  pinMode(RADIO_A_NSS, OUTPUT);
  digitalWrite(RADIO_A_NSS, HIGH);
  Serial.begin(SERIAL_BAUD);

  Serial.println(F("\n# prueba_rapida_tx2 - CANSAT_SDR_ R00 bring-up (2nd round board)"));
  vccMv = readVccMv();
  Serial.print(F("# vcc_mV="));
  Serial.print(vccMv);
  Serial.println(vccMv > 3100 ? F(" (ok, > 3100)") : F(" (LOW: check FT232RL 3.3 V jumper)"));

  present = radio.begin(DEFAULT_FREQ_HZ, NETWORK_ID);
  uint8_t ver = radio.readReg(REG_VERSION);
  Serial.print(F("# RegVersion=0x"));
  Serial.print(ver, HEX);
  Serial.println(ver == CHIP_VERSION ? F(" (expected 0x24: SPI ok)") : F(" (EXPECTED 0x24!)"));
  if (present) {
    radio.applyPreset(PRESET_1K2);
    radio.setPowerDbm(0);
    radio.standby();
    Serial.print(F("# chip temp (coarse) C="));
    Serial.println((int)radio.readTemperatureRaw());
  } else {
    Serial.println(F("! RFM69 NOT DETECTED: check 3V3, NSS=D10, RST=D3, MOSI/MISO/SCK"));
  }
  Serial.println(F("# TX OFF. Type help."));
}

void loop() {
  pollSerial();
  uint32_t now = millis();
  r00Poll(now);
  if (!present || txMode == M_IDLE) return;

  if (txMode == M_CW) {
    if (now - lastVccAt >= 500) checkVcc(now);
    return;
  }
  // Beacon
  bool busy = radio.txBusy();
  if (pktBusy && busy && now - txStartMs > 2500) {
    radio.standby();
    pktBusy = false;
    busy = false;
    Serial.println(F("WARN,TX_TIMEOUT"));
  }
  if (!busy) pktBusy = false;
  if (busy || (int32_t)(now - nextAt) < 0) return;
  char buf[MAX_PAYLOAD + 1];
  int n = snprintf_P(buf, sizeof(buf), PSTR("CS,%c,%06lu,%lu,%d,%lu,%u\n"), NODE_ID, (unsigned long)seq,
                     (unsigned long)now, (int)radio.powerDbm(), (unsigned long)(freqHz / 1000UL), vccMv);
  if (n < 0) n = 0;
  if (n > MAX_PAYLOAD) n = MAX_PAYLOAD;
  bool ok = radio.startPacket(1, 3, buf, (uint8_t)n);
  txStartMs = now;
  pktBusy = ok;
  checkVcc(now);  // measured with the PA on
  Serial.print(F("TX,"));
  Serial.print(now);
  Serial.print(',');
  Serial.print((char)NODE_ID);
  Serial.print(',');
  Serial.print(seq);
  Serial.print(',');
  Serial.println(ok ? n : -1);
  seq++;
  nextAt += BEACON_PER_MS;
  if ((int32_t)(now - nextAt) > (int32_t)BEACON_PER_MS) nextAt = now + BEACON_PER_MS;
}
