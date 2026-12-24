// cansat_mision - mission firmware of the satellite (round board, Pro Mini 3.3 V / 8 MHz).
//
// Every PERIOD_MS it:
//   1. reads the GY-BMP280 (pressure, temperature -> altitude above the launch point)
//   2. reads the GY-521 / MPU-6050 (acceleration and rotation, 3 axes each)
//   3. appends a CSV line to the microSD card (full data)
//   4. if the slide switch says "TX ON" (requirement R11), sends a short packet by radio
//   5. after landing, beeps the buzzer as a beacon so the can is easy to find
// A module that does not answer at boot is skipped (bit cleared in "flags"), the rest keeps working.
//
// Radio packet (ASCII, <= 61 bytes, starts like tx_node so rx_node counts lost packets for id 'S'):
//   CS,S,<seq>,<ms>,<P_Pa>,<T_cC>,<alt_dm>,<ax_mg>,<ay_mg>,<az_mg>,<flags>
// SD line (LOGnn.CSV):
//   ms,P_Pa,T_cC,alt_dm,ax_mg,ay_mg,az_mg,gx_dds,gy_dds,gz_dds,state,flags
//   (T in centi-degC, altitude in decimetres, gyro in deci-degrees per second)
//
// Pins: wiring of the round board, documented in guia/guia_3D.pdf (Appendix A).
// The radio is soldered on U1 (side B) of the round board, so NSS and RESET are fixed by the PCB traces:
// they are defined below, before CansatBoard.h (same values as its defaults).
// Libraries: Rfm69Lite (firmware/libraries), Adafruit BMP280 + Adafruit Sensor + Adafruit BusIO
// (kit/bmp280/codigo), SD (kit/microsd_hw125/codigo). MPU-6050 read with plain Wire.

#include <SPI.h>
#include <Wire.h>
#include <SD.h>
#include <Adafruit_BMP280.h>
#include <Rfm69Lite.h>
#define RADIO_A_NSS 10     // NSS pad of U1 (pad b7)
#define RADIO_A_RST 3      // RESET pad of U1 (pad a8 -> via in BZ1 -> D3). NEVER use D5 (wired to RST)!
#define SD_CS 4            // CS of SD_ADAPTER1
#define BUZZER_PIN 6       // BZ1 (+) -> D6 (verified on copper & live probe, passive buzzer)
#include <CansatBoard.h>
#include <SoftBoot.h>

// ----------------------------- configuration -----------------------------
#define SWITCH_PIN 7       // Optional TX on/off input (to GND, INPUT_PULLUP). On the round board SW1 is the main
                           // power switch (measured: J1+ -> SW1 -> VCC), so nothing drives this pin: it reads 1 = TX on
#define BIP_TX true        // true = short 15 ms beep after each radio packet; false = silent TX
#define PERIOD_MS 1000     // one sample per second (SD and radio)
#define TX_POWER_DBM 0     // bench: 0 dBm. Flight: +10 dBm max (SRD band limit, 10 mW)
#define BMP_ADDR 0x76
#define MPU_ADDR 0x68
#define FLIGHT_MIN_ALT_DM 50    // enter ST_FLIGHT above 5 m
#define LANDED_MIN_ALT_DM 300   // must have been above 30 m ...
#define LANDED_STILL_DM 5       // ... and then move less than 0.5 m per sample ...
#define LANDED_SAMPLES 10       // ... for 10 samples in a row, below 30 m

using namespace rfm69;

enum Flags : uint8_t { F_BMP = 1, F_MPU = 2, F_SD = 4, F_RADIO = 8, F_TXON = 16 };
enum State : uint8_t { ST_PAD = 0, ST_FLIGHT = 1, ST_LANDED = 2 };

Radio radio(RADIO_A_NSS, RADIO_A_RST, RADIO_A_DIO2, RADIO_HIGH_POWER);
Adafruit_BMP280 bmp;
File logFile;

uint8_t flags = 0;
uint8_t state = ST_PAD;
uint32_t seq = 0;
uint32_t nextSample = 0;
float groundHpa = 1013.25;
int32_t maxAltDm = 0, lastAltDm = 0;
uint8_t stillCount = 0;
uint8_t linesSinceFlush = 0;

struct Sample {
  int32_t pPa, altDm;
  int16_t tcC;
  int16_t a[3];  // mg
  int16_t g[3];  // deci-deg/s
};

// ----------------------------- MPU-6050 (plain Wire) -----------------------------
void mpuWrite(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(reg);
  Wire.write(val);
  Wire.endTransmission();
}

bool mpuBegin() {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x75);  // WHO_AM_I
  if (Wire.endTransmission(false) != 0) return false;
  Wire.requestFrom((uint8_t)MPU_ADDR, (uint8_t)1);
  if (!Wire.available() || Wire.read() != 0x68) return false;
  mpuWrite(0x6B, 0x00);  // wake up
  mpuWrite(0x1A, 0x03);  // DLPF ~44 Hz
  mpuWrite(0x1C, 0x18);  // accelerometer +-16 g (2048 LSB/g): opening shock and landing
  mpuWrite(0x1B, 0x10);  // gyro +-1000 dps (32.8 LSB/dps): a spinning can under the parachute
  return true;
}

void mpuRead(Sample& s) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B);
  Wire.endTransmission(false);
  Wire.requestFrom((uint8_t)MPU_ADDR, (uint8_t)14);
  int16_t v[7];
  for (uint8_t i = 0; i < 7; i++) v[i] = (int16_t)((Wire.read() << 8) | Wire.read());
  for (uint8_t i = 0; i < 3; i++) {
    s.a[i] = (int16_t)((int32_t)v[i] * 1000 / 2048);      // mg
    s.g[i] = (int16_t)((int32_t)v[4 + i] * 10 / 33);      // deci-deg/s (32.8 LSB/dps ~ 33)
  }
}

// ----------------------------- helpers -----------------------------
void rgb(bool r, bool g, bool b) {
  digitalWrite(LED_R_PIN, r ? HIGH : LOW);
  digitalWrite(LED_G_PIN, g ? HIGH : LOW);
  digitalWrite(LED_B_PIN, b ? HIGH : LOW);
}

void bip(uint16_t freq, uint16_t ms) {
  tone(BUZZER_PIN, freq, ms);
  delay(ms + 5);
  noTone(BUZZER_PIN);
  pinMode(BUZZER_PIN, INPUT);  // release passive coil (low DC resistance) before checking !BOOT
  softBootPoll();
}

void beep(uint8_t n, uint16_t ms) {
  for (uint8_t i = 0; i < n; i++) {
    bip(2048, ms);
    softBootDelay(95);
  }
}

bool openLog() {
  char name[] = "LOG00.CSV";
  for (uint8_t i = 0; i < 100; i++) {  // first free name: one file per power-up
    name[3] = '0' + i / 10;
    name[4] = '0' + i % 10;
    if (!SD.exists(name)) {
      logFile = SD.open(name, FILE_WRITE);
      if (!logFile) return false;
      logFile.println(F("ms,P_Pa,T_cC,alt_dm,ax_mg,ay_mg,az_mg,gx_dds,gy_dds,gz_dds,state,flags"));
      logFile.flush();
      Serial.print(F("# log file "));
      Serial.println(name);
      return true;
    }
  }
  return false;
}

void updateState(int32_t altDm) {
  if (altDm > maxAltDm) maxAltDm = altDm;
  if (state == ST_PAD && altDm > FLIGHT_MIN_ALT_DM) state = ST_FLIGHT;  // above launch threshold
  if (state == ST_FLIGHT && maxAltDm > LANDED_MIN_ALT_DM && altDm < LANDED_MIN_ALT_DM) {
    int32_t d = altDm - lastAltDm;
    stillCount = (d < LANDED_STILL_DM && d > -LANDED_STILL_DM) ? stillCount + 1 : 0;
    if (stillCount >= LANDED_SAMPLES) state = ST_LANDED;
  }
  lastAltDm = altDm;
}

// ----------------------------- setup / loop -----------------------------
void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(STATUS_LED, OUTPUT);
  pinMode(LED_R_PIN, OUTPUT);
  pinMode(LED_G_PIN, OUTPUT);
  pinMode(LED_B_PIN, OUTPUT);
  rgb(0, 0, 0);
  pinMode(BUZZER_PIN, INPUT);
  pinMode(SWITCH_PIN, INPUT_PULLUP);
  // Shared SPI bus: deselect every device before any of them is initialised.
  pinMode(RADIO_A_NSS, OUTPUT);
  digitalWrite(RADIO_A_NSS, HIGH);
  pinMode(SD_CS, OUTPUT);
  digitalWrite(SD_CS, HIGH);
  Wire.begin();
  Serial.println(F("\ncansat_mision"));

  if (bmp.begin(BMP_ADDR)) {
    flags |= F_BMP;
    bmp.setSampling(Adafruit_BMP280::MODE_NORMAL, Adafruit_BMP280::SAMPLING_X2, Adafruit_BMP280::SAMPLING_X16,
                    Adafruit_BMP280::FILTER_X4, Adafruit_BMP280::STANDBY_MS_63);
    delay(200);
    float sum = 0;  // reference pressure = launch point: altitudes are relative to the ground
    for (uint8_t i = 0; i < 8; i++) {
      sum += bmp.readPressure();
      delay(70);
    }
    groundHpa = sum / 8 / 100.0;
  }
  if (mpuBegin()) flags |= F_MPU;
  if (SD.begin(SD_CS) && openLog()) flags |= F_SD;
  if (radio.begin(DEFAULT_FREQ_HZ, NETWORK_ID)) {
    flags |= F_RADIO;
    radio.applyPreset(PRESET_55K);  // same as rx_node at boot
    radio.setPowerDbm(TX_POWER_DBM);
  }

  Serial.print(F("# bmp="));
  Serial.print((flags & F_BMP) != 0);
  Serial.print(F(" mpu="));
  Serial.print((flags & F_MPU) != 0);
  Serial.print(F(" sd="));
  Serial.print((flags & F_SD) != 0);
  Serial.print(F(" radio="));
  Serial.print((flags & F_RADIO) != 0);
  Serial.print(F(" ground_hPa="));
  Serial.println(groundHpa, 2);
  // Minimal boot status: green + 1 high beep if BMP280 + MPU-6050 + RFM69HW are OK; red + 2 low beeps otherwise.
  bool coreOk = (flags & F_BMP) && (flags & F_MPU) && (flags & F_RADIO);
  rgb(!coreOk, coreOk, 0);
  bip(coreOk ? 2048 : 800, 80);
  if (!coreOk) {
    softBootDelay(80);
    bip(600, 120);
  }
  nextSample = millis() + PERIOD_MS;
}

void loop() {
  softBootPoll();
  if ((int32_t)(millis() - nextSample) < 0) {
    radio.txBusy();  // returns the radio to standby once the packet is out
    return;
  }
  nextSample += PERIOD_MS;
  uint32_t now = millis();

  Sample s = {};
  if (flags & F_BMP) {
    s.pPa = (int32_t)bmp.readPressure();
    s.tcC = (int16_t)(bmp.readTemperature() * 100);
    s.altDm = (int32_t)(bmp.readAltitude(groundHpa) * 10);
    updateState(s.altDm);
  }
  if (flags & F_MPU) mpuRead(s);
  if (digitalRead(SWITCH_PIN)) flags |= F_TXON;
  else flags &= ~F_TXON;

  if (flags & F_SD) {
    char sdBuf[96];  // wide enough for worst-case signed 16-bit accel/gyro + timestamp + state + flags
    int n = snprintf(sdBuf, sizeof(sdBuf), "%lu,%ld,%d,%ld,%d,%d,%d,%d,%d,%d,%u,%u", (unsigned long)now, (long)s.pPa,
                     s.tcC, (long)s.altDm, s.a[0], s.a[1], s.a[2], s.g[0], s.g[1], s.g[2], state, flags);
    if (n > 0) logFile.println(sdBuf);
    if (++linesSinceFlush >= 10) {  // flush every 10 s: at most 10 lines lost if power fails
      logFile.flush();
      linesSinceFlush = 0;
    }
  }

  char buf[80];

  int n = snprintf(buf, sizeof(buf), "CS,S,%06lu,%lu,%ld,%d,%ld,%d,%d,%d,%u\n", (unsigned long)seq,
                   (unsigned long)now, (long)s.pPa, s.tcC, (long)s.altDm, s.a[0], s.a[1], s.a[2], flags);
  if (n < 0) n = 0;
  if (n >= (int)sizeof(buf)) {
    buf[sizeof(buf) - 2] = '\n';
    buf[sizeof(buf) - 1] = '\0';
    n = (int)sizeof(buf) - 1;
  }
  uint8_t txLen = (n > (int)MAX_PAYLOAD) ? MAX_PAYLOAD : (uint8_t)n;
  Serial.print(buf);
  if ((flags & F_RADIO) && (flags & F_TXON) && !radio.txBusy()) {
    digitalWrite(STATUS_LED, HIGH);
    rgb(0, 0, 1);  // blue flash on radio TX
    radio.startPacket(1, 2, buf, txLen);
    uint32_t t0 = millis();
    while (radio.txBusy() && (millis() - t0 < 250)) softBootPoll();
    if (BIP_TX) bip(2500, 15);  // short click after RF PA turns off (avoids Vcc sag)
    softBootDelay(45);
    digitalWrite(STATUS_LED, LOW);
    bool coreOk = (flags & F_BMP) && (flags & F_MPU) && (flags & F_RADIO);
    rgb(!coreOk, coreOk, 0);
  }
  seq++;

  if (state == ST_LANDED && seq % 2 == 0) {
    rgb(1, 0, 1);  // magenta beacon flash after landing
    beep(3, 120);
    bool coreOk = (flags & F_BMP) && (flags & F_MPU) && (flags & F_RADIO);
    rgb(!coreOk, coreOk, 0);
  }
}
