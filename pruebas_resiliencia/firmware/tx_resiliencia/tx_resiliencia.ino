// tx_resiliencia - resilience / RF characterization transmitter for ONE round board.
//
// Implements the timed sequences R00-R12 of pruebas_resiliencia/PLAN_PRUEBAS_RESILIENCIA.md plus a
// full manual console. Two boards running this sketch (id A / id B) cover the dual-TX tests; launch
// them together with scripts/orquestador_tx.py.
//
// Hardware: Pro Mini 3.3 V / 8 MHz + RFM69HW on U1 (NSS=D10, RST=D3, DIO0/DIO2 not wired), FT232RL USB.
// Console: 38400 baud, LF. "!BOOT" (no newline needed) jumps to the bootloader (cargar.py).
//
// Safety guardrails:
//   - TX OFF at boot, 0 dBm default, every sequence ends in standby with default settings.
//   - Power <= +13 dBm unless "unlock" (then <= +17; +18..+20 only for packets, duty forced <= 1 %, never CW).
//   - Manual and automatic frequencies are limited to the EU SRD band 433.050-434.790 MHz.
//   - Fdev + BR/2 <= 500 kHz, OOK bitrate <= 32768 bps (SX1231H limits).
//   - WARN,VCC_SAG,<mV> when Vcc < 2950 mV while transmitting.
//
// Output lines (parsed by orquestador_tx.py):
//   EVT,<ms>,<id>,<test>,<step>,<desc>   at every step start; <step> = END (desc done|aborted) at the end
//   HOP,<ms>,<id>,<f_kHz>                every frequency hop (R06F, R09C)
//   TX,<ms>,<id>,<seq>,<len>             every packet (v on)
//   WARN,VCC_SAG,<mV>
//   # ... info   |   ok / ! ... command replies
//
// Payload pat 0 (LowPowerLab framing, to=1, from=2 (A) / 3 (B)):
//   CS,<id>,<seq>,<ms>,<pwr_dBm>,<f_kHz>,<vcc_mV>,<tag>\n     tag = <test>.<step> or "man"
// R09C hop PRNG (reproducible offline): Galois LFSR 16 bit, taps 0xB400, seed 0xACE1; each hop clocks
// 8 bits (first output bit = MSB) and uses the low 3 bits: f = 433.52 MHz + ch * 100 kHz (ch 4 = 433.92).

#include <SPI.h>
#include <avr/pgmspace.h>
#include <Rfm69Lite.h>
#include <CansatBoard.h>
#include <SoftBoot.h>

using namespace rfm69;

// ----------------------------- limits -----------------------------
static const uint32_t BAND_MIN_HZ = 433050000UL;
static const uint32_t BAND_MAX_HZ = 434790000UL;
static const uint32_t TABLE_BASE_HZ = 433000000UL;  // step tables store kHz above this
static const int8_t PWR_MIN = -2;
static const int8_t PWR_SAFE_MAX = 13;
static const int8_t PWR_UNLOCK_MAX = 17;
static const int8_t PWR_ABS_MAX = 20;
static const uint16_t VCC_WARN_MV = 2950;
static const uint32_t BR_MIN = 1200UL, BR_MAX_FSK = 300000UL, BR_MAX_OOK = 32768UL;
static const uint32_t FD_MIN = 600UL, FD_MAX = 300000UL, SYNTH_MAX = 500000UL;

// ----------------------------- step tables (PROGMEM) -----------------------------
enum Act : uint8_t { ACT_OFF = 0, ACT_PKT = 1, ACT_CW = 2 };
enum Hop : uint8_t { HOP_NONE = 0, HOP_COMB9 = 1, HOP_PRNG8 = 2 };

struct Step {          // 15 bytes in flash
  uint16_t fKhz;       // kHz above 433.000 MHz
  int8_t pwr;          // dBm
  uint8_t flags;       // b0-1 act, b2 ook, b3-4 shaping, b5-6 dc-free
  uint32_t br;         // bit/s
  uint16_t fd100;      // Fdev / 100 Hz
  uint16_t per;        // packet period, ms
  uint8_t off;         // start offset inside the step, ms
  uint8_t len;         // payload length (0 = natural ASCII)
  uint8_t misc;        // b0-1 pattern, b2-3 hop, b4-7 PaRamp
};

#define ST(act, fk, p, br, fd, sh, ook, dc, per, off, len, pat, ramp, hop)                              \
  { (fk), (p), (uint8_t)((act) | ((ook) << 2) | ((sh) << 3) | ((dc) << 5)), (br), (uint16_t)((fd) / 100), \
    (per), (off), (len), (uint8_t)((pat) | ((hop) << 2) | ((ramp) << 4)) }
#define S_OFF ST(ACT_OFF, 920, 0, 55555UL, 50000UL, 0, 0, 0, 100, 0, 0, 0, 9, 0)
#define S_CW(fk, p) ST(ACT_CW, fk, p, 55555UL, 50000UL, 0, 0, 0, 100, 0, 0, 0, 9, 0)
#define S_55K(fk, p, per, off) ST(ACT_PKT, fk, p, 55555UL, 50000UL, 0, 0, 0, per, off, 0, 0, 9, 0)
#define S_4K8(fk, p, per) ST(ACT_PKT, fk, p, 4800UL, 5000UL, 2, 0, 0, per, 0, 0, 0, 9, 0)

// R00 bring-up: silence -> CW -> 1k2 beacon 500 ms
const Step T_R00[] PROGMEM = {S_OFF, S_CW(920, 0), ST(ACT_PKT, 920, 0, 1200UL, 50000UL, 0, 0, 0, 500, 0, 0, 0, 9, 0)};

// R01 Carson staircase, whitening ON, len 50
#define R01(br, fd, sh, per) ST(ACT_PKT, 920, 0, br, fd, sh, 0, 2, per, 0, 50, 0, 9, 0)
const Step T_R01[] PROGMEM = {R01(4800UL, 5000UL, 2, 150),       R01(1200UL, 50000UL, 0, 500),
                              R01(55555UL, 50000UL, 0, 50),      R01(100000UL, 100000UL, 0, 30),
                              R01(150000UL, 150000UL, 0, 25),    R01(250000UL, 250000UL, 0, 25),
                              R01(300000UL, 300000UL, 0, 25)};

// R02 CW -> FSK -> GFSK BT1.0/0.5/0.3 -> OOK 19k2 (no filter, fc=BR), whitening ON, per 60
#define R02F(sh) ST(ACT_PKT, 920, 0, 38400UL, 25000UL, sh, 0, 2, 60, 0, 0, 0, 9, 0)
#define R02O(sh) ST(ACT_PKT, 920, 0, 19200UL, 25000UL, sh, 1, 2, 60, 0, 0, 0, 9, 0)
const Step T_R02[] PROGMEM = {S_CW(920, 0), R02F(0), R02F(1), R02F(2), R02F(3), R02O(0), R02O(1)};

// R03 pattern x DC-free: 38k4, Fdev 30k, BT0.5, per 50, len 40
#define R03(pat, dc) ST(ACT_PKT, 920, 0, 38400UL, 30000UL, 2, 0, dc, 50, 0, 40, pat, 9, 0)
const Step T_R03[] PROGMEM = {R03(1, 0), R03(2, 0), R03(0, 0), R03(1, 2), R03(2, 2), R03(0, 1)};

// R04 PaRamp: 55k5, Fdev 25k, BT0.5, len 12, per 25, whitening ON
#define R04(r) ST(ACT_PKT, 920, 0, 55555UL, 25000UL, 2, 0, 2, 25, 0, 12, 0, r, 0)
const Step T_R04[] PROGMEM = {R04(0), R04(2), R04(4), R04(9), R04(12), R04(15)};

// R05 power staircase, 4k8 GFSK per 500 ms (USB-safe & EU <= +10 dBm ERP; R05H needs unlock + external supply)
const Step T_R05[] PROGMEM = {S_4K8(920, -2, 500), S_4K8(920, 0, 500), S_4K8(920, 2, 500), S_4K8(920, 4, 500),
                              S_4K8(920, 6, 500),  S_4K8(920, 8, 500), S_4K8(920, 10, 500)};
const Step T_R05H[] PROGMEM = {S_4K8(920, 10, 500), S_4K8(920, 12, 500), S_4K8(920, 13, 500), S_4K8(920, 14, 500),
                               S_4K8(920, 15, 500), S_4K8(920, 16, 500), S_4K8(920, 17, 500)};

// R06 frequency comb 433.20..434.64 MHz step 180 kHz (keeps 55k Carson BW + xtal inside EU SRD 433.05..434.79)
// R06F = 250 ms hops (5 packets x 50 ms) over the same 9 channels
const Step T_R06[] PROGMEM = {S_55K(200, 0, 80, 0),  S_55K(380, 0, 80, 0),  S_55K(560, 0, 80, 0),
                              S_55K(740, 0, 80, 0),  S_55K(920, 0, 80, 0),  S_55K(1100, 0, 80, 0),
                              S_55K(1280, 0, 80, 0), S_55K(1460, 0, 80, 0), S_55K(1640, 0, 80, 0)};
const Step T_R06F[] PROGMEM = {ST(ACT_PKT, 200, 0, 55555UL, 50000UL, 0, 0, 0, 50, 0, 0, 0, 9, HOP_COMB9)};

// R07 co-channel capture: A 0 dBm per 100, B OFF -> -2..+12 dBm per 103
// WARNING: +12 dBm exceeds EU 433 MHz SRD limit (10 mW ERP) unless attenuated via shielded coax/attenuator.
const Step T_R07A[] PROGMEM = {S_55K(920, 0, 100, 0), S_55K(920, 0, 100, 0), S_55K(920, 0, 100, 0),
                               S_55K(920, 0, 100, 0), S_55K(920, 0, 100, 0), S_55K(920, 0, 100, 0),
                               S_55K(920, 0, 100, 0), S_55K(920, 0, 100, 0)};
const Step T_R07B[] PROGMEM = {S_OFF,                 S_55K(920, -2, 103, 0), S_55K(920, 0, 103, 0),
                               S_55K(920, 2, 103, 0), S_55K(920, 4, 103, 0),  S_55K(920, 6, 103, 0),
                               S_55K(920, 9, 103, 0), S_55K(920, 12, 103, 0)};

// R08 CW + CW beat and IM3
const Step T_R08A[] PROGMEM = {S_CW(920, 0), S_OFF, S_CW(920, 0), S_CW(820, 0), S_CW(820, 6), S_CW(820, 10)};
const Step T_R08B[] PROGMEM = {S_OFF, S_CW(920, 0), S_CW(920, 0), S_CW(1020, 0), S_CW(1020, 6), S_CW(1020, 10)};

// R09A slow hop collision: A fixed 433.92, B 433.52..434.32 step 100 kHz
const Step T_R09A_A[] PROGMEM = {S_55K(920, 0, 100, 0), S_55K(920, 0, 100, 0), S_55K(920, 0, 100, 0),
                                 S_55K(920, 0, 100, 0), S_55K(920, 0, 100, 0), S_55K(920, 0, 100, 0),
                                 S_55K(920, 0, 100, 0), S_55K(920, 0, 100, 0), S_55K(920, 0, 100, 0)};
const Step T_R09A_B[] PROGMEM = {S_55K(520, 0, 103, 0),  S_55K(620, 0, 103, 0),  S_55K(720, 0, 103, 0),
                                 S_55K(820, 0, 103, 0),  S_55K(920, 0, 103, 0),  S_55K(1020, 0, 103, 0),
                                 S_55K(1120, 0, 103, 0), S_55K(1220, 0, 103, 0), S_55K(1320, 0, 103, 0)};
// R09B X-crossing: A up, B down (they meet at 433.92 in step 4 = 40-50 s)
const Step T_R09B_A[] PROGMEM = {S_55K(520, 0, 100, 0),  S_55K(620, 0, 100, 0),  S_55K(720, 0, 100, 0),
                                 S_55K(820, 0, 100, 0),  S_55K(920, 0, 100, 0),  S_55K(1020, 0, 100, 0),
                                 S_55K(1120, 0, 100, 0), S_55K(1220, 0, 100, 0), S_55K(1320, 0, 100, 0)};
const Step T_R09B_B[] PROGMEM = {S_55K(1320, 0, 103, 0), S_55K(1220, 0, 103, 0), S_55K(1120, 0, 103, 0),
                                 S_55K(1020, 0, 103, 0), S_55K(920, 0, 103, 0),  S_55K(820, 0, 103, 0),
                                 S_55K(720, 0, 103, 0),  S_55K(620, 0, 103, 0),  S_55K(520, 0, 103, 0)};
// R09C fast FHSS (40 s single step): A fixed 4k8 per 120, B PRNG hop on every packet (200 ms)
const Step T_R09C_A[] PROGMEM = {S_4K8(920, 0, 120)};
const Step T_R09C_B[] PROGMEM = {ST(ACT_PKT, 920, 0, 4800UL, 5000UL, 2, 0, 0, 200, 0, 0, 0, 9, HOP_PRNG8)};

// R10 narrowband victim (A) vs wideband aggressor at +150 kHz (B, per 50)
#define R10(br, fd, sh) ST(ACT_PKT, 1070, 0, br, fd, sh, 0, 0, 50, 0, 0, 0, 9, 0)
const Step T_R10A[] PROGMEM = {S_4K8(920, 0, 150), S_4K8(920, 0, 150), S_4K8(920, 0, 150), S_4K8(920, 0, 150),
                               S_4K8(920, 0, 150), S_4K8(920, 0, 150), S_4K8(920, 0, 150)};
const Step T_R10B[] PROGMEM = {S_OFF,
                               R10(4800UL, 5000UL, 2),
                               R10(55555UL, 50000UL, 2),
                               R10(55555UL, 50000UL, 0),
                               R10(100000UL, 100000UL, 0),
                               R10(200000UL, 150000UL, 0),
                               R10(300000UL, 250000UL, 0)};

// R11 FSK victim vs OOK 19k2 (no filter, per 40) approaching from +200 kHz to co-channel
#define R11(fk) ST(ACT_PKT, fk, 0, 19200UL, 5000UL, 0, 1, 0, 40, 0, 0, 0, 9, 0)
const Step T_R11A[] PROGMEM = {S_4K8(920, 0, 150), S_4K8(920, 0, 150), S_4K8(920, 0, 150),
                               S_4K8(920, 0, 150), S_4K8(920, 0, 150), S_4K8(920, 0, 150)};
const Step T_R11B[] PROGMEM = {S_OFF, R11(1120), R11(1020), R11(970), R11(940), R11(920)};

// R12 TDMA clean -> TDMA tight -> ALOHA light/med/sat -> 100 % synced collision
const Step T_R12A[] PROGMEM = {S_55K(920, 0, 200, 0), S_55K(920, 0, 50, 0), S_55K(920, 0, 200, 0),
                               S_55K(920, 0, 80, 0),  S_55K(920, 0, 30, 0), S_55K(920, 0, 100, 0)};
const Step T_R12B[] PROGMEM = {S_55K(920, 0, 200, 100), S_55K(920, 0, 50, 25), S_55K(920, 0, 207, 0),
                               S_55K(920, 0, 83, 0),    S_55K(920, 0, 31, 0),  S_55K(920, 0, 100, 0)};

struct TestDef {
  char name[7];
  uint8_t n;
  uint8_t sec;         // seconds per step
  uint8_t needUnlock;
  const Step* steps;
};
#define TD(nm, arr, sec, ul) {nm, sizeof(arr) / sizeof(arr[0]), sec, ul, arr}
const TestDef TESTS[] PROGMEM = {
    TD("R00", T_R00, 10, 0),       TD("R01", T_R01, 10, 0),       TD("R02", T_R02, 10, 0),
    TD("R03", T_R03, 10, 0),       TD("R04", T_R04, 10, 0),       TD("R05", T_R05, 10, 0),
    TD("R05H", T_R05H, 10, 1),     TD("R06", T_R06, 10, 0),       TD("R06F", T_R06F, 30, 0),
    TD("R07A", T_R07A, 10, 0),     TD("R07B", T_R07B, 10, 0),     TD("R08A", T_R08A, 10, 0),
    TD("R08B", T_R08B, 10, 0),     TD("R09A_A", T_R09A_A, 10, 0), TD("R09A_B", T_R09A_B, 10, 0),
    TD("R09B_A", T_R09B_A, 10, 0), TD("R09B_B", T_R09B_B, 10, 0), TD("R09C_A", T_R09C_A, 40, 0),
    TD("R09C_B", T_R09C_B, 40, 0), TD("R10A", T_R10A, 10, 0),     TD("R10B", T_R10B, 10, 0),
    TD("R11A", T_R11A, 10, 0),     TD("R11B", T_R11B, 10, 0),     TD("R12A", T_R12A, 10, 0),
    TD("R12B", T_R12B, 10, 0),
};
static const uint8_t N_TESTS = sizeof(TESTS) / sizeof(TESTS[0]);

// Modem presets for "m"
struct Preset {
  char name[5];
  uint32_t br, fd;
  uint8_t sh;
};
const Preset PRESETS[] PROGMEM = {
    {"1k2", 1200UL, 50000UL, 0},       {"4k8", 4800UL, 5000UL, 2},         {"55k", 55555UL, 50000UL, 0},
    {"100k", 100000UL, 100000UL, 0},   {"150k", 150000UL, 150000UL, 0},    {"250k", 250000UL, 250000UL, 0},
    {"300k", 300000UL, 300000UL, 0},
};

// ----------------------------- state -----------------------------
Radio radio(RADIO_A_NSS, RADIO_A_RST, RADIO_A_DIO2, RADIO_HIGH_POWER);

struct Cfg {
  uint32_t freqHz, br, fd;
  uint16_t per, off;
  int8_t pwr;
  uint8_t sh, ook, dc, ramp, len, pat, hop;
} cfg;

char nodeId = 'A';
bool present = false, unlocked = false, verbose = true, txOn = false, wasBusy = false;
uint32_t seq = 0, nextAt = 0, quietUntil = 0, txStartMs = 0, lastVccAt = 0, lastWarnAt = 0;
uint16_t vccMv = 0, pktInStep = 0, prbs = 0xACE1, hopLfsr = 0xACE1;
uint8_t hopIdx = 0;

uint8_t rgbMask = 0;  // b0=R(A3), b1=G(A2), b2=B(A1) resting/manual color
bool ledD9 = false, txLedEn = true, txBipEn = false, txFlashOn = false, bzTimed = false;
uint32_t txFlashUntil = 0, bzOffAt = 0;

int8_t runIdx = -1;  // -1 = no sequence running
uint8_t runStep = 0;
uint32_t stepAt = 0;
char runName[8];
char tag[10];

char line[40];
uint8_t lineLen = 0, bootPos = 0;

#define IS(s) (!strcmp_P(cmd, PSTR(s)))
#define ARG(s) (!strcmp_P(arg, PSTR(s)))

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

// Galois LFSR x^16+x^14+x^13+x^11+1, returns 8 output bits (first bit = MSB)
uint8_t lfsrByte(uint16_t& s) {
  uint8_t b = 0;
  for (uint8_t i = 0; i < 8; i++) {
    uint8_t out = s & 1;
    s >>= 1;
    if (out) s ^= 0xB400;
    b = (b << 1) | out;
  }
  return b;
}

bool inBand(uint32_t f) { return f >= BAND_MIN_HZ && f <= BAND_MAX_HZ; }

bool inBandBw(uint32_t f, uint32_t fd, uint32_t br, uint8_t ook, bool cw) {
  if (!inBand(f)) return false;
  // Unfiltered FSK OBW 99 % reaches ~1.39x Carson (measured in R01 S2-S6); add 10 kHz crystal margin.
  uint32_t carsonHalf = ook ? br : (fd + br / 2);
  uint32_t halfBw = cw ? 10000UL : ((carsonHalf * 14UL + 9UL) / 10UL + 10000UL);
  return f >= BAND_MIN_HZ + halfBw && f + halfBw <= BAND_MAX_HZ;
}

void loadDefaults() {
  cfg.freqHz = DEFAULT_FREQ_HZ;
  cfg.br = 55555UL;
  cfg.fd = 50000UL;
  cfg.per = 1000;
  cfg.off = 0;
  cfg.pwr = 0;
  cfg.sh = cfg.ook = cfg.dc = cfg.len = cfg.pat = cfg.hop = 0;
  cfg.ramp = 9;
}

// Write the whole cfg to the radio. Must not be called while CW is on (Fdev must stay 0).
void applyModem() {
  if (radio.mode() == MODE_TX) radio.standby();  // abort a packet in flight
  wasBusy = false;
  radio.setFrequency(cfg.freqHz);
  radio.setPowerDbm(cfg.pwr);
  radio.setBitrate(cfg.br);
  radio.setFdev(cfg.fd);
  radio.setShaping(cfg.sh);                                                  // keeps Rfm69Lite's copy in sync
  radio.writeReg(REG_DATAMODUL, (cfg.ook ? 0x08 : 0x00) | (cfg.sh & 0x03));  // packet mode, FSK/OOK
  radio.writeReg(REG_PACKETCONFIG1, 0x90 | ((cfg.dc & 0x03) << 5));          // var len, CRC on, DcFree
  radio.writeReg(REG_PARAMP, cfg.ramp & 0x0F);
}

void applyRgbPins(uint8_t m) {
  digitalWrite(LED_R_PIN, (m & 1) ? HIGH : LOW);
  digitalWrite(LED_G_PIN, (m & 2) ? HIGH : LOW);
  digitalWrite(LED_B_PIN, (m & 4) ? HIGH : LOW);
}

void setRgbManual(uint8_t m) {
  rgbMask = m & 0x07;
  txFlashOn = false;
  applyRgbPins(rgbMask);
}

void setLedD9Pin(bool on) {
  ledD9 = on;
  digitalWrite(STATUS_LED, on ? HIGH : LOW);
}

void bzStop() {
  noTone(BUZZER_PIN);
  pinMode(BUZZER_PIN, INPUT);  // release passive buzzer coil (low DC resistance)
  bzTimed = false;
}

void bzStart(uint16_t hz, uint16_t durMs) {
  if (durMs > 0) {
    tone(BUZZER_PIN, hz, durMs);
    bzTimed = true;
    bzOffAt = millis() + durMs + 5;
  } else {
    tone(BUZZER_PIN, hz);
    bzTimed = false;
  }
}

void peripheralsPoll(uint32_t now) {
  if (bzTimed && (int32_t)(now - bzOffAt) >= 0) bzStop();
  if (txFlashOn && (int32_t)(now - txFlashUntil) >= 0) {
    txFlashOn = false;
    applyRgbPins(rgbMask);
  }
}

void cwOff() {
  if (!radio.cwActive()) return;
  radio.stopCw();
  applyModem();  // stopCw() restores FSK only: re-apply OOK / DcFree / ramp
  if (txLedEn) applyRgbPins(rgbMask);
}

void stopAll() {
  bzStop();
  txOn = false;
  cwOff();
  radio.standby();
  wasBusy = false;
  txFlashOn = false;
  applyRgbPins(rgbMask);
}

void cwOn() {
  txOn = false;
  radio.startCw(CW_CENTER);  // Fdev forced to 0 -> carrier exactly at f0 (DIO2 not wired)
  if (txLedEn) applyRgbPins(0x04);  // blue while emitting CW
}

void txStart(uint32_t base) {
  cwOff();
  txOn = true;
  nextAt = base + 50 + cfg.off;
  if ((int32_t)(quietUntil - nextAt) > 0) nextAt = quietUntil;
}

void applyAfterChange() {
  if (radio.cwActive()) Serial.println(F("# stored, applied when CW stops"));
  else applyModem();
}

// ----------------------------- printing -----------------------------
void printDesc(uint8_t act) {
  if (act == ACT_OFF) {
    Serial.print(F("off"));
    return;
  }
  Serial.print(act == ACT_CW ? F("cw") : F("pkt"));
  Serial.print(F(" f_khz="));
  Serial.print(cfg.freqHz / 1000UL);
  Serial.print(F(" p="));
  Serial.print((int)cfg.pwr);
  if (act == ACT_CW) return;
  Serial.print(F(" br="));
  Serial.print(cfg.br);
  Serial.print(F(" fd="));
  Serial.print(cfg.fd);
  Serial.print(F(" sh="));
  Serial.print(cfg.sh);
  Serial.print(cfg.ook ? F(" mod=ook") : F(" mod=fsk"));
  Serial.print(F(" dc="));
  Serial.print(cfg.dc);
  Serial.print(F(" ramp="));
  Serial.print(cfg.ramp);
  Serial.print(F(" per="));
  Serial.print(cfg.per);
  Serial.print(F(" off="));
  Serial.print(cfg.off);
  Serial.print(F(" len="));
  Serial.print(cfg.len);
  Serial.print(F(" pat="));
  Serial.print(cfg.pat);
  Serial.print(F(" hop="));
  Serial.print(cfg.hop);
}

void printEvtHead() {
  Serial.print(F("EVT,"));
  Serial.print(millis());
  Serial.print(',');
  Serial.print(nodeId);
  Serial.print(',');
  Serial.print(runName);
  Serial.print(',');
}

void printTestList() {
  Serial.print(F("# tests:"));
  for (uint8_t i = 0; i < N_TESTS; i++) {
    Serial.print(' ');
    Serial.print((const __FlashStringHelper*)TESTS[i].name);
  }
  Serial.println(F("  (R07..R12 without suffix pick the role of this board's id)"));
}

void printStatus() {
  Serial.print(F("# id="));
  Serial.print(nodeId);
  Serial.print(F(" radio="));
  Serial.print(present ? F("ok") : F("NOT_DETECTED"));
  Serial.print(F(" ver=0x"));
  Serial.print(radio.version(), HEX);
  Serial.print(F(" unlocked="));
  Serial.print(unlocked);
  Serial.print(F(" vcc_mV="));
  Serial.println(readVccMv());
  Serial.print(F("# "));
  printDesc(ACT_PKT);
  Serial.println();
  Serial.print(F("# tx="));
  Serial.print(txOn ? F("on") : F("off"));
  Serial.print(F(" cw="));
  Serial.print(radio.cwActive() ? F("on") : F("off"));
  Serial.print(F(" seq="));
  Serial.print(seq);
  Serial.print(F(" run="));
  if (runIdx < 0) Serial.println(F("none"));
  else {
    Serial.print(runName);
    Serial.print('.');
    Serial.println(runStep);
  }
  Serial.print(F("# io rgb="));
  Serial.print((rgbMask & 1) ? '1' : '0');
  Serial.print((rgbMask & 2) ? '1' : '0');
  Serial.print((rgbMask & 4) ? '1' : '0');
  Serial.print(F(" led="));
  Serial.print(ledD9 ? 1 : 0);
  Serial.print(F(" txled="));
  Serial.print(txLedEn ? 1 : 0);
  Serial.print(F(" txbip="));
  Serial.println(txBipEn ? 1 : 0);
}

void printHelp() {
  Serial.println(F("# tx_resiliencia commands (38400 baud, LF):"));
  Serial.println(F("#  ?            status            | help          this text"));
  Serial.println(F("#  id A|B       node id           | v on|off      log every packet"));
  Serial.println(F("#  f <Hz>       433050000..434790000 (EU SRD)"));
  Serial.println(F("#  p <dBm>      -2..+13 (unlock: ..+17; +18..+20 packets only, duty <= 1 %)"));
  Serial.println(F("#  unlock|lock  allow / forbid > +13 dBm (external 3.3 V supply!)"));
  Serial.println(F("#  m 1k2|4k8|55k|100k|150k|250k|300k   modem preset (FSK)"));
  Serial.println(F("#  br <bps>     1200..300000 (OOK <= 32768) | fd <Hz> 600..300000, Fdev+BR/2 <= 500k"));
  Serial.println(F("#  sh 0..3      shaping (OOK: 1 fc=BR, 2 fc=2BR) | mod fsk|ook"));
  Serial.println(F("#  dc 0|1|2     none/manchester/whitening   | ramp 0..15 PaRamp (0=3.4ms, 9=40us, 15=10us)"));
  Serial.println(F("#  per <ms>     packet period     | off <ms>      start offset"));
  Serial.println(F("#  len <n>      payload bytes 0..61 (0 = natural ASCII, patterns 32)"));
  Serial.println(F("#  pat 0..3     0 ASCII telemetry, 1 0x00, 2 0xAA, 3 PRBS"));
  Serial.println(F("#  tx on|off    packets           | cw on|off     carrier at f0"));
  Serial.println(F("#  sync         restart packet schedule now + off"));
  Serial.println(F("#  run <test>   timed sequence (run alone lists tests) | stop  abort + standby"));
  Serial.println(F("#  temp         chip temperature  | dump          register dump"));
  Serial.println(F("#  bz <Hz> [ms]|off  passive buzzer (D6) | rgb <0|1> <0|1> <0|1> (A3/A2/A1) | led on|off (D9)"));
  Serial.println(F("#  txled on|off      blue RGB flash on TX | txbip on|off  15 ms click after TX (per >= 100)"));
}

// ----------------------------- sequences -----------------------------
void endRun(bool done);

void applyStep() {
  TestDef t;
  memcpy_P(&t, &TESTS[runIdx], sizeof(t));
  Step s;
  memcpy_P(&s, &t.steps[runStep], sizeof(s));

  stopAll();
  uint8_t act = s.flags & 0x03;
  cfg.freqHz = TABLE_BASE_HZ + (uint32_t)s.fKhz * 1000UL;
  cfg.pwr = s.pwr;
  cfg.ook = (s.flags >> 2) & 0x01;
  cfg.sh = (s.flags >> 3) & 0x03;
  cfg.dc = (s.flags >> 5) & 0x03;
  cfg.br = s.br;
  cfg.fd = (uint32_t)s.fd100 * 100UL;
  cfg.per = s.per;
  cfg.off = s.off;
  cfg.len = s.len;
  cfg.pat = s.misc & 0x03;
  cfg.hop = (s.misc >> 2) & 0x03;
  cfg.ramp = s.misc >> 4;
  if (!inBandBw(cfg.freqHz, cfg.fd, cfg.br, cfg.ook, act != ACT_PKT) ||
      cfg.pwr > (unlocked ? PWR_UNLOCK_MAX : PWR_SAFE_MAX)) {  // table sanity guard
    Serial.println(F("! step outside safety limits, aborting"));
    endRun(false);
    return;
  }
  applyModem();
  snprintf_P(tag, sizeof(tag), PSTR("%s.%u"), runName, runStep);
  pktInStep = 0;
  hopIdx = 0;
  prbs = 0xACE1;
  hopLfsr = 0xACE1;

  printEvtHead();
  Serial.print(runStep);
  Serial.print(',');
  printDesc(act);
  Serial.println();

  if (act == ACT_CW) cwOn();
  else if (act == ACT_PKT) txStart(stepAt);
}

void endRun(bool done) {
  stopAll();
  printEvtHead();
  Serial.println(done ? F("END,done") : F("END,aborted"));
  runIdx = -1;
  loadDefaults();
  applyModem();
  radio.standby();
  strcpy_P(tag, PSTR("man"));
}

int8_t findTest(const char* name) {
  for (uint8_t i = 0; i < N_TESTS; i++)
    if (!strcmp_P(name, TESTS[i].name)) return (int8_t)i;
  return -1;
}

void cmdRun(char* arg) {
  if (!*arg) {
    printTestList();
    return;
  }
  char nm[9];
  uint8_t k = 0;
  while (arg[k] && k < 6) {
    nm[k] = toupper(arg[k]);
    k++;
  }
  nm[k] = 0;
  int8_t idx = findTest(nm);
  if (idx < 0 && k < 6) {  // "R07" -> "R07A"/"R07B" by node id
    nm[k] = nodeId;
    nm[k + 1] = 0;
    idx = findTest(nm);
  }
  if (idx < 0 && k < 5) {  // "R09A" -> "R09A_A"/"R09A_B"
    nm[k] = '_';
    nm[k + 1] = nodeId;
    nm[k + 2] = 0;
    idx = findTest(nm);
  }
  if (idx < 0) {
    Serial.println(F("! unknown test"));
    printTestList();
    return;
  }
  if (pgm_read_byte(&TESTS[idx].needUnlock) && !unlocked) {
    Serial.println(F("! this test needs unlock (and an external 3.3 V supply)"));
    return;
  }
  strcpy_P(runName, TESTS[idx].name);
  uint8_t n = pgm_read_byte(&TESTS[idx].n), sec = pgm_read_byte(&TESTS[idx].sec);
  Serial.print(F("# run "));
  Serial.print(runName);
  Serial.print(F(": "));
  Serial.print(n);
  Serial.print(F(" x "));
  Serial.print(sec);
  Serial.println(F(" s"));
  seq = 0;
  runIdx = idx;
  runStep = 0;
  stepAt = millis();
  applyStep();
}

void runPoll(uint32_t now) {
  if (runIdx < 0) return;
  uint32_t stepMs = 1000UL * pgm_read_byte(&TESTS[runIdx].sec);
  if ((int32_t)(now - (stepAt + stepMs)) < 0) return;
  stepAt += stepMs;
  if (++runStep >= pgm_read_byte(&TESTS[runIdx].n)) endRun(true);
  else applyStep();
}

// ----------------------------- packet TX -----------------------------
void hopTo(uint32_t f) {
  cfg.freqHz = f;
  radio.setFrequency(f);
  Serial.print(F("HOP,"));
  Serial.print(millis());
  Serial.print(',');
  Serial.print(nodeId);
  Serial.print(',');
  Serial.println(f / 1000UL);
}

uint8_t buildPayload(char* buf) {
  uint8_t n;
  if (cfg.pat == 0) {
    int r = snprintf_P(buf, MAX_PAYLOAD + 1, PSTR("CS,%c,%06lu,%lu,%d,%lu,%u,%s\n"), nodeId, (unsigned long)seq,
                       (unsigned long)millis(), (int)cfg.pwr, (unsigned long)(cfg.freqHz / 1000UL), vccMv, tag);
    n = (r < 0) ? 0 : (r > MAX_PAYLOAD ? MAX_PAYLOAD : (uint8_t)r);
    if (cfg.len) {
      while (n < cfg.len) buf[n++] = '.';
      n = cfg.len;  // pad or truncate to the exact length
    }
  } else {
    n = cfg.len ? cfg.len : 32;
    for (uint8_t i = 0; i < n; i++) buf[i] = cfg.pat == 1 ? 0x00 : cfg.pat == 2 ? (char)0xAA : (char)lfsrByte(prbs);
  }
  return n;
}

void sendOne(uint32_t now) {
  if (cfg.hop == HOP_COMB9 && pktInStep % 5 == 0) {  // 9 channels 433.20..434.64 step 180 kHz, 5 packets per hop
    hopTo(433200000UL + 180000UL * hopIdx);
    if (++hopIdx >= 9) hopIdx = 0;
  } else if (cfg.hop == HOP_PRNG8) {  // 8 channels 433.52..434.22, new channel every packet
    hopTo(433520000UL + 100000UL * (lfsrByte(hopLfsr) & 0x07));
  }
  char buf[MAX_PAYLOAD + 1];
  uint8_t n = buildPayload(buf);
  if (txLedEn) {
    txFlashOn = true;
    txFlashUntil = now + 55;
    applyRgbPins(0x04);  // blue flash on radio TX
  }
  bool ok = radio.startPacket(1, nodeId == 'B' ? 3 : 2, buf, n);
  txStartMs = now;
  wasBusy = ok;
  pktInStep++;
  if (now - lastVccAt >= 500) checkVcc(now);  // measured with the PA on
  if (verbose) {
    Serial.print(F("TX,"));
    Serial.print(now);
    Serial.print(',');
    Serial.print(nodeId);
    Serial.print(',');
    Serial.print(seq);
    Serial.print(',');
    Serial.println(ok ? (int)n : -1);
  }
  seq++;
  nextAt += cfg.per;
  if ((int32_t)(now - nextAt) > (int32_t)cfg.per) nextAt = now + cfg.per;  // resync after long stalls
}

// ----------------------------- commands -----------------------------
bool setPower(int v) {
  int8_t lim = unlocked ? PWR_ABS_MAX : PWR_SAFE_MAX;
  if (v < PWR_MIN || v > lim) {
    Serial.println(unlocked ? F("! power range -2..+20 dBm") : F("! power range -2..+13 dBm (unlock for more)"));
    return false;
  }
  if (v > PWR_UNLOCK_MAX) {
    if (radio.cwActive()) {
      Serial.println(F("! +18..+20 dBm never in CW"));
      return false;
    }
    Serial.println(F("# WARNING +18..+20 dBm: duty cycle forced <= 1 %, VSWR < 3:1, external supply only"));
  } else if (v > PWR_SAFE_MAX) {
    Serial.println(F("# WARNING > +13 dBm: PA1+PA2, up to 95 mA - do not power from the FT232RL"));
  }
  cfg.pwr = (int8_t)v;
  radio.setPowerDbm(cfg.pwr);
  return true;
}

bool modemOk(uint32_t br, uint32_t fd, uint8_t ook, uint8_t sh) {
  if (br < BR_MIN || br > (ook ? BR_MAX_OOK : BR_MAX_FSK)) {
    Serial.println(ook ? F("! OOK bitrate 1200..32768") : F("! FSK bitrate 1200..300000"));
    return false;
  }
  if (fd < FD_MIN || fd > FD_MAX || fd + br / 2 > SYNTH_MAX) {
    Serial.println(F("! Fdev 600..300000 and Fdev + BR/2 <= 500000"));
    return false;
  }
  if (sh > 3 || (ook && sh > 2)) {
    Serial.println(F("! shaping 0..3 (OOK 0..2)"));
    return false;
  }
  if (!inBandBw(cfg.freqHz, fd, br, ook, false)) {
    Serial.println(F("! occupied BW exceeds EU SRD band 433.050..434.790 MHz"));
    return false;
  }
  cfg.br = br;
  cfg.fd = fd;
  cfg.ook = ook;
  cfg.sh = sh;
  applyAfterChange();
  return true;
}

bool cmdPreset(const char* arg) {
  for (uint8_t i = 0; i < sizeof(PRESETS) / sizeof(PRESETS[0]); i++) {
    if (!strcmp_P(arg, PRESETS[i].name)) {
      Preset p;
      memcpy_P(&p, &PRESETS[i], sizeof(p));
      return modemOk(p.br, p.fd, 0, p.sh);
    }
  }
  Serial.println(F("! preset 1k2|4k8|55k|100k|150k|250k|300k"));
  return false;
}

bool needRadio() {
  if (!present) Serial.println(F("! radio not detected"));
  return present;
}

void handleLine(char* s) {
  char* cmd = strtok(s, " ");
  if (!cmd) return;
  char* arg = strtok(nullptr, " ");
  if (!arg) arg = (char*)"";
  long v = atol(arg);
  bool ok = true;

  if (IS("?")) printStatus();
  else if (IS("help")) printHelp();
  else if (IS("stop")) {
    if (runIdx >= 0) endRun(false);
    stopAll();
  }
  else if (IS("v")) verbose = ARG("on");
  else if (IS("sync")) {
    nextAt = millis() + 50 + cfg.off;
    if ((int32_t)(quietUntil - nextAt) > 0) nextAt = quietUntil;
  }
  else if (IS("dump")) radio.dumpRegisters(Serial);
  else if (IS("bz")) {
    if (!*arg || ARG("off") || v <= 0) {
      bzStop();
    } else if (v >= 100 && v <= 10000) {
      char* arg2 = strtok(nullptr, " ");
      long dur = arg2 ? atol(arg2) : 0;
      bzStart((uint16_t)v, dur > 0 ? (uint16_t)(dur > 5000 ? 5000 : dur) : 0);
    } else {
      ok = false;
    }
  }
  else if (IS("rgb")) {
    char* gStr = strtok(nullptr, " ");
    char* bStr = strtok(nullptr, " ");
    if (!*arg || !gStr || !bStr) {
      ok = false;
    } else {
      setRgbManual((atoi(arg) ? 1 : 0) | (atoi(gStr) ? 2 : 0) | (atoi(bStr) ? 4 : 0));
    }
  }
  else if (IS("led")) {
    if (ARG("on") || ARG("off")) setLedD9Pin(ARG("on"));
    else ok = false;
  }
  else if (IS("txled")) {
    if (ARG("on") || ARG("off")) {
      txLedEn = ARG("on");
      if (!txLedEn) { txFlashOn = false; applyRgbPins(rgbMask); }
    } else {
      ok = false;
    }
  }
  else if (IS("txbip")) {
    if (ARG("on") || ARG("off")) txBipEn = ARG("on");
    else ok = false;
  }
  else if (runIdx >= 0) {
    Serial.println(F("! sequence running, send stop first"));
    return;
  }
  else if (IS("id")) {
    char c = toupper(arg[0]);
    if (c == 'A' || c == 'B') nodeId = c;
    else ok = false;
  }
  else if (IS("f")) {
    if (!*arg) { Serial.println(F("! missing frequency")); return; }
    uint32_t f = strtoul(arg, nullptr, 10);
    if (!inBandBw(f, cfg.fd, cfg.br, cfg.ook, radio.cwActive())) {
      Serial.println(F("! f (with occupied BW) outside EU SRD band 433050000..434790000 Hz"));
      return;
    }
    // Abort an in-flight packet before changing Frf so Rfm69Lite::setFrequency() never re-enters TX with an empty FIFO.
    if (!radio.cwActive() && radio.mode() == MODE_TX) {
      radio.standby();
      wasBusy = false;
    }
    cfg.freqHz = f;
    radio.setFrequency(f);
  }
  else if (IS("p")) ok = *arg ? setPower((int)v) : false;
  else if (IS("unlock")) {
    unlocked = true;
    Serial.println(F("# UNLOCKED: up to +17 dBm (+18..+20 packets only). Use an external 3.3 V supply!"));
  }
  else if (IS("lock")) {
    unlocked = false;
    if (cfg.pwr > PWR_SAFE_MAX) setPower(PWR_SAFE_MAX);
  }
  else if (IS("m")) ok = cmdPreset(arg);
  else if (IS("br")) ok = *arg ? modemOk((uint32_t)v, cfg.fd, cfg.ook, cfg.sh) : false;
  else if (IS("fd")) ok = *arg ? modemOk(cfg.br, (uint32_t)v, cfg.ook, cfg.sh) : false;
  else if (IS("sh")) ok = (*arg && v >= 0 && v <= 3) ? modemOk(cfg.br, cfg.fd, cfg.ook, (uint8_t)v) : false;
  else if (IS("mod")) {
    if (ARG("fsk")) ok = modemOk(cfg.br, cfg.fd, 0, cfg.sh);
    else if (ARG("ook")) ok = modemOk(cfg.br, cfg.fd, 1, cfg.sh);
    else ok = false;
  }
  else if (IS("dc")) {
    if (!*arg || v < 0 || v > 2) ok = false;
    else { cfg.dc = (uint8_t)v; applyAfterChange(); }
  }
  else if (IS("ramp")) {
    if (!*arg || v < 0 || v > 15) ok = false;
    else { cfg.ramp = (uint8_t)v; radio.writeReg(REG_PARAMP, cfg.ramp); }
  }
  else if (IS("per")) {
    if (!*arg || v < 10 || v > 60000) ok = false;
    else cfg.per = (uint16_t)v;
  }
  else if (IS("off")) {
    if (!*arg || v < 0 || v > 60000) ok = false;
    else cfg.off = (uint16_t)v;
  }
  else if (IS("len")) {
    if (!*arg || v < 0 || v > MAX_PAYLOAD) ok = false;
    else cfg.len = (uint8_t)v;
  }
  else if (IS("pat")) {
    if (!*arg || v < 0 || v > 3) ok = false;
    else { cfg.pat = (uint8_t)v; prbs = 0xACE1; }
  }
  else if (IS("tx")) {
    if (ARG("on")) {
      if (!needRadio()) return;
      if (!inBandBw(cfg.freqHz, cfg.fd, cfg.br, cfg.ook, false)) {
        Serial.println(F("! f (with occupied BW) outside EU SRD band 433050000..434790000 Hz"));
        return;
      }
      txStart(millis());
    }
    else if (ARG("off")) stopAll();
    else ok = false;
  }
  else if (IS("cw")) {
    if (ARG("on")) {
      if (!needRadio()) return;
      if (cfg.pwr > PWR_UNLOCK_MAX) {
        Serial.println(F("! +18..+20 dBm never in CW, lower p first"));
        return;
      }
      stopAll();
      cwOn();
    }
    else if (ARG("off")) stopAll();
    else ok = false;
  }
  else if (IS("temp")) {
    Serial.print(F("# chip temp (coarse, uncalibrated) C="));
    Serial.println((int)radio.readTemperatureRaw());
  }
  else if (IS("run")) {
    if (!needRadio()) return;
    cmdRun(arg);
    return;
  }
  else {
    Serial.println(F("! unknown command, type help"));
    return;
  }
  Serial.println(ok ? F("ok") : F("! bad argument, type help"));
}

void enterBootloader() {
  bzStop();
  applyRgbPins(0);
  setLedD9Pin(false);
  txOn = false;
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
  pinMode(LED_R_PIN, OUTPUT);
  pinMode(LED_G_PIN, OUTPUT);
  pinMode(LED_B_PIN, OUTPUT);
  pinMode(STATUS_LED, OUTPUT);
  pinMode(BUZZER_PIN, INPUT);
  setRgbManual(0);
  setLedD9Pin(false);
  Serial.begin(SERIAL_BAUD);

  Serial.println(F("\n# tx_resiliencia - CANSAT_SDR_ resilience tests R00-R12"));
  present = radio.begin(DEFAULT_FREQ_HZ, NETWORK_ID);
  loadDefaults();
  strcpy_P(tag, PSTR("man"));
  if (present) {
    applyModem();
    radio.standby();
    setRgbManual(0x02);  // green = board & radio OK
    bzStart(2048, 80);
  } else {
    Serial.println(F("! RFM69 NOT DETECTED: check 3V3, NSS=D10, RST=D3, MOSI/MISO/SCK"));
    setRgbManual(0x01);  // red = radio missing
    tone(BUZZER_PIN, 800, 80);
    delay(140);
    bzStart(600, 120);
  }
  vccMv = readVccMv();
  Serial.println(F("# TX OFF. Type help."));
  printStatus();
}

void loop() {
  pollSerial();
  uint32_t now = millis();
  peripheralsPoll(now);
  runPoll(now);
  if (!present) return;

  if (radio.cwActive()) {
    if (now - lastVccAt >= 500) checkVcc(now);
    return;
  }
  bool busy = radio.txBusy();  // also returns the radio to standby on PacketSent
  if (wasBusy && busy && now - txStartMs > 2500) {
    // Hard watchdog: never allow the PA to stay stuck in TX if PacketSent is missed.
    radio.standby();
    busy = false;
    Serial.println(F("WARN,TX_TIMEOUT"));
  }
  if (wasBusy && !busy) {
    wasBusy = false;
    if (txBipEn && !bzTimed && cfg.per >= 100) bzStart(2500, 15);
    if (cfg.pwr > PWR_UNLOCK_MAX) {  // +18..+20 dBm: enforce duty cycle <= 1 %
      uint32_t q = now + 99UL * (now - txStartMs + 1);
      if ((int32_t)(q - quietUntil) > 0) quietUntil = q;
      if ((int32_t)(quietUntil - nextAt) > 0) nextAt = quietUntil;
    }
  }
  if (!txOn || busy || (int32_t)(now - nextAt) < 0) return;
  sendOne(now);
}
