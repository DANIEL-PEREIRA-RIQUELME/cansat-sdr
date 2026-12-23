// Rfm69Lite - see Rfm69Lite.h for rationale and references.

#include "Rfm69Lite.h"

namespace rfm69 {

// RxBw raw values: DccFreq=010 (0x40) | RxBwMant (00=16, 01=20, 10=24) << 3 | RxBwExp
// RxBw(FSK, single side) = FXOSC / (Mant * 2^(Exp+2))
//   0x42 -> 32e6/(16*16)  = 125.0 kHz   (LowPowerLab default)
//   0x53 -> 32e6/(24*32)  =  41.7 kHz
const ModemConfig PRESET_1K2  = {1200UL,  50000UL, 0x42, SHAPING_NONE,   "1k2_fdev50k"};
const ModemConfig PRESET_55K    = {55555UL, 50000UL, 0x42, SHAPING_NONE,   "55k5_fdev50k"};
const ModemConfig PRESET_4K8 = {4800UL,  5000UL,  0x53, SHAPING_BT_0_5, "4k8_fdev5k_BT05"};

Radio::Radio(uint8_t nss, uint8_t rst, uint8_t dio2, bool highPower)
    : _nss(nss), _rst(rst), _dio2(dio2), _highPower(highPower), _powerDbm(0),
      _mode(MODE_STANDBY), _cw(false), _savedFdevMsb(0), _savedFdevLsb(0),
      _shaping(SHAPING_NONE), _lastRssi(0), _spi(4000000, MSBFIRST, SPI_MODE0) {}

// ------------------------------------------------------------------------------------------------
// Low level SPI
// ------------------------------------------------------------------------------------------------
void Radio::select() {
  SPI.beginTransaction(_spi);
  digitalWrite(_nss, LOW);
}

void Radio::unselect() {
  digitalWrite(_nss, HIGH);
  SPI.endTransaction();
}

uint8_t Radio::readReg(uint8_t addr) {
  select();
  SPI.transfer(addr & 0x7F);
  uint8_t v = SPI.transfer(0);
  unselect();
  return v;
}

void Radio::writeReg(uint8_t addr, uint8_t value) {
  select();
  SPI.transfer(addr | 0x80);
  SPI.transfer(value);
  unselect();
}

// ------------------------------------------------------------------------------------------------
// Init
// ------------------------------------------------------------------------------------------------
bool Radio::begin(uint32_t freqHz, uint8_t networkId) {
  pinMode(_nss, OUTPUT);
  digitalWrite(_nss, HIGH);
  if (_dio2 != 0xFF) {
    pinMode(_dio2, OUTPUT);
    digitalWrite(_dio2, LOW);
  }
  SPI.begin();

  // Manual reset (datasheet 7.2.2): RESET high for 100 us, then wait 5 ms.
  if (_rst != 0xFF) {
    pinMode(_rst, OUTPUT);
    digitalWrite(_rst, HIGH);
    delayMicroseconds(200);
    digitalWrite(_rst, LOW);
    delay(10);
  }

  // Check the SPI link with the same write/read-back trick as LowPowerLab, then the version.
  uint32_t t0 = millis();
  do { writeReg(REG_SYNCVALUE1, 0xAA); } while (readReg(REG_SYNCVALUE1) != 0xAA && millis() - t0 < 50);
  if (readReg(REG_SYNCVALUE1) != 0xAA) return false;
  if (version() != CHIP_VERSION) return false;

  // Base configuration = LowPowerLab RFM69 v1.6.0 initialize() table (packet mode, FSK).
  writeReg(REG_OPMODE, MODE_STANDBY);                         // sequencer on, listen off
  writeReg(REG_DATAMODUL, 0x00);                              // packet mode, FSK, no shaping
  writeReg(REG_RXBW, 0x42);                                   // 125 kHz single side
  writeReg(REG_AFCBW, 0x41);                                  // 250 kHz single side for FEI/AFC range
  writeReg(REG_DIOMAPPING1, 0x40);                            // DIO0 = PayloadReady in RX (unused: we poll)
  writeReg(REG_DIOMAPPING2, 0x07);                            // ClkOut off
  writeReg(REG_IRQFLAGS2, 0x10);                              // clear FIFO overrun -> resets FIFO
  writeReg(REG_RSSITHRESH, 220);                              // -110 dBm
  writeReg(REG_PREAMBLEMSB, 0x00);
  writeReg(REG_PREAMBLELSB, 0x03);                            // 3 bytes 0xAA
  writeReg(REG_SYNCCONFIG, 0x88);                             // sync on, 2 bytes, 0 tolerance
  writeReg(REG_SYNCVALUE1, 0x2D);
  writeReg(REG_SYNCVALUE2, networkId);
  writeReg(REG_PACKETCONFIG1, 0x90);                          // variable length, CRC on, no whitening, no addr filter
  writeReg(REG_PAYLOADLENGTH, 66);
  writeReg(REG_FIFOTHRESH, 0x8F);                             // TX start on FIFO not empty
  writeReg(REG_PACKETCONFIG2, 0x10);                          // RX restart delay 2 bits, AES off
  writeReg(REG_TESTDAGC, 0x30);                               // improved DAGC for AfcLowBetaOn=0 (0x20 if low beta=1)
  writeReg(REG_TESTLNA, 0x1B);                                // normal sensitivity

  setFrequency(freqHz);
  applyPreset(PRESET_55K);
  setPowerDbm(0);
  setMode(MODE_STANDBY);
  t0 = millis();
  while (!(readReg(REG_IRQFLAGS1) & 0x80) && millis() - t0 < 50) {}  // ModeReady
  return true;
}

uint8_t Radio::version() { return readReg(REG_VERSION); }

// ------------------------------------------------------------------------------------------------
// Configuration
// ------------------------------------------------------------------------------------------------
void Radio::setFrequency(uint32_t hz) {
  // Frf = hz / FSTEP = hz * 2^19 / FXOSC  (64-bit to keep full resolution on AVR)
  uint32_t frf = (uint32_t)(((uint64_t)hz << 19) / FXOSC_HZ);
  uint8_t prev = _mode;
  if (prev == MODE_TX) setMode(MODE_STANDBY);  // datasheet: change Frf outside TX
  writeReg(REG_FRFMSB, (uint8_t)(frf >> 16));
  writeReg(REG_FRFMID, (uint8_t)(frf >> 8));
  writeReg(REG_FRFLSB, (uint8_t)frf);          // new Frf takes effect on LSB write
  if (prev == MODE_TX || prev == MODE_RX) {
    // force the PLL to re-lock on the new frequency
    setMode(MODE_SYNTH);
    setMode(prev);
  }
}

uint32_t Radio::frequency() {
  uint32_t frf = ((uint32_t)readReg(REG_FRFMSB) << 16) | ((uint32_t)readReg(REG_FRFMID) << 8) | readReg(REG_FRFLSB);
  return (uint32_t)(((uint64_t)frf * FXOSC_HZ) >> 19);
}

void Radio::setBitrate(uint32_t bps) {
  if (bps < 500) bps = 500;
  uint16_t reg = (uint16_t)((FXOSC_HZ + bps / 2) / bps);
  writeReg(REG_BITRATEMSB, reg >> 8);
  writeReg(REG_BITRATELSB, reg & 0xFF);
}

uint32_t Radio::bitrate() {
  uint16_t reg = ((uint16_t)readReg(REG_BITRATEMSB) << 8) | readReg(REG_BITRATELSB);
  return reg ? FXOSC_HZ / reg : 0;
}

void Radio::setFdev(uint32_t hz) {
  // Truncates to FSTEP (e.g. 5000 Hz -> 0x0051 = 4943.8 Hz; datasheet rounds to 0x0052).
  uint32_t reg = (uint32_t)((((uint64_t)hz) << 19) / FXOSC_HZ);
  if (reg > 0x3FFF) reg = 0x3FFF;
  writeReg(REG_FDEVMSB, (uint8_t)(reg >> 8));
  writeReg(REG_FDEVLSB, (uint8_t)reg);
  _savedFdevMsb = (uint8_t)(reg >> 8);
  _savedFdevLsb = (uint8_t)reg;
}

uint32_t Radio::fdev() {
  uint32_t reg = ((uint32_t)(readReg(REG_FDEVMSB) & 0x3F) << 8) | readReg(REG_FDEVLSB);
  return (uint32_t)(((uint64_t)reg * FXOSC_HZ) >> 19);
}

void Radio::setShaping(uint8_t shaping) {
  _shaping = shaping & 0x03;
  uint8_t v = readReg(REG_DATAMODUL);
  writeReg(REG_DATAMODUL, (v & 0xFC) | _shaping);
}

void Radio::setRxBw(uint8_t rawRegValue) { writeReg(REG_RXBW, rawRegValue); }

void Radio::applyPreset(const ModemConfig& cfg) {
  setBitrate(cfg.bitrate);
  setFdev(cfg.fdev);
  setRxBw(cfg.rxbw);
  setShaping(cfg.shaping);
}

int8_t Radio::setPowerDbm(int8_t dbm) {
  // Mapping from the RFM69HW / SX1231H datasheet power amplifier table:
  //   PA0 (RFIO, only W/CW modules):     -18..+13 dBm, Pout = -18 + OutputPower
  //   PA1 (PA_BOOST):                     -2..+13 dBm, Pout = -18 + OutputPower
  //   PA1+PA2 (PA_BOOST):                 +2..+17 dBm, Pout = -14 + OutputPower
  //   PA1+PA2 + high power regs:          +5..+20 dBm, Pout = -11 + OutputPower (duty cycle <= 1 %!)
  uint8_t pa;
  if (_highPower) {
    if (dbm < -2) dbm = -2;
    if (dbm > 20) dbm = 20;
    if (dbm <= 13)      pa = 0x40 | (uint8_t)(dbm + 18);
    else if (dbm <= 17) pa = 0x60 | (uint8_t)(dbm + 14);
    else                pa = 0x60 | (uint8_t)(dbm + 11);
    writeReg(REG_OCP, dbm > 17 ? 0x0F : 0x1A);  // OCP off only for the +18..+20 dBm mode
  } else {
    if (dbm < -18) dbm = -18;
    if (dbm > 13) dbm = 13;
    pa = 0x80 | (uint8_t)(dbm + 18);
    writeReg(REG_OCP, 0x1A);
  }
  writeReg(REG_PALEVEL, pa);
  _powerDbm = dbm;
  if (_mode == MODE_TX) setHighPowerRegs(true);
  return dbm;
}

void Radio::setHighPowerRegs(bool on) {
  if (!_highPower) return;
  bool boost = on && _powerDbm > 17;
  writeReg(REG_TESTPA1, boost ? 0x5D : 0x55);
  writeReg(REG_TESTPA2, boost ? 0x7C : 0x70);
}

void Radio::setNetworkId(uint8_t id) { writeReg(REG_SYNCVALUE2, id); }

void Radio::setPreambleBytes(uint16_t n) {
  writeReg(REG_PREAMBLEMSB, n >> 8);
  writeReg(REG_PREAMBLELSB, n & 0xFF);
}

void Radio::setSensitivityBoost(bool on) { writeReg(REG_TESTLNA, on ? 0x2D : 0x1B); }

// ------------------------------------------------------------------------------------------------
// Modes
// ------------------------------------------------------------------------------------------------
void Radio::setMode(uint8_t m) {
  if (m == MODE_TX) setHighPowerRegs(true);
  else if (m == MODE_RX) setHighPowerRegs(false);  // datasheet: boost regs must be off in RX
  writeReg(REG_OPMODE, (readReg(REG_OPMODE) & 0xE3) | m);
  if (_mode == MODE_SLEEP) {
    uint32_t t0 = millis();
    while (!(readReg(REG_IRQFLAGS1) & 0x80) && millis() - t0 < 20) {}
  }
  _mode = m;
}

void Radio::standby() {
  setMode(MODE_STANDBY);
  setHighPowerRegs(false);
}

void Radio::sleep() {
  setMode(MODE_SLEEP);
  setHighPowerRegs(false);
}

// ------------------------------------------------------------------------------------------------
// Packet TX
// ------------------------------------------------------------------------------------------------
bool Radio::startPacket(uint8_t to, uint8_t from, const void* data, uint8_t len, uint8_t ctl) {
  if (_cw) stopCw();
  if (len > MAX_PAYLOAD) len = MAX_PAYLOAD;
  setMode(MODE_STANDBY);
  uint32_t t0 = millis();
  while (!(readReg(REG_IRQFLAGS1) & 0x80)) {  // ModeReady
    if (millis() - t0 > 20) return false;
  }
  writeReg(REG_IRQFLAGS2, 0x10);  // flush FIFO

  select();
  SPI.transfer(REG_FIFO | 0x80);
  SPI.transfer(len + 3);
  SPI.transfer(to);
  SPI.transfer(from);
  SPI.transfer(ctl);
  const uint8_t* p = (const uint8_t*)data;
  for (uint8_t i = 0; i < len; i++) SPI.transfer(p[i]);
  unselect();

  setMode(MODE_TX);
  return true;
}

bool Radio::txBusy() {
  if (_mode != MODE_TX || _cw) return false;
  if (readReg(REG_IRQFLAGS2) & 0x08) {  // PacketSent
    standby();
    return false;
  }
  return true;
}

bool Radio::sendPacket(uint8_t to, uint8_t from, const void* data, uint8_t len, uint16_t timeoutMs) {
  if (!startPacket(to, from, data, len)) return false;
  uint32_t t0 = millis();
  while (txBusy()) {
    if (millis() - t0 > timeoutMs) {
      standby();
      return false;
    }
  }
  return true;
}

// ------------------------------------------------------------------------------------------------
// Continuous wave
// ------------------------------------------------------------------------------------------------
void Radio::startCw(int8_t tone) {
  setMode(MODE_STANDBY);
  // DataMode = 11 (continuous, no bit synchronizer): the modulator follows DIO2 directly.
  writeReg(REG_DATAMODUL, 0x60);  // FSK, no shaping -> clean tones
  if (tone == CW_CENTER || _dio2 == 0xFF) {
    writeReg(REG_FDEVMSB, 0);
    writeReg(REG_FDEVLSB, 0);
  } else {
    writeReg(REG_FDEVMSB, _savedFdevMsb);
    writeReg(REG_FDEVLSB, _savedFdevLsb);
  }
  if (_dio2 != 0xFF) digitalWrite(_dio2, tone > 0 ? HIGH : LOW);
  _cw = true;
  setMode(MODE_TX);
}

void Radio::stopCw() {
  if (!_cw) return;
  standby();
  writeReg(REG_DATAMODUL, 0x00 | _shaping);  // back to packet mode
  writeReg(REG_FDEVMSB, _savedFdevMsb);
  writeReg(REG_FDEVLSB, _savedFdevLsb);
  if (_dio2 != 0xFF) digitalWrite(_dio2, LOW);
  _cw = false;
}

// ------------------------------------------------------------------------------------------------
// RX
// ------------------------------------------------------------------------------------------------
void Radio::startRx() {
  if (_cw) stopCw();
  if (readReg(REG_IRQFLAGS2) & 0x04) {  // PayloadReady pending: restart RX to avoid deadlock
    writeReg(REG_PACKETCONFIG2, (readReg(REG_PACKETCONFIG2) & 0xFB) | 0x04);
  }
  writeReg(REG_DIOMAPPING1, 0x40);
  setMode(MODE_RX);
}

uint8_t Radio::readPacket(uint8_t* buf, uint8_t maxLen, uint8_t* to, uint8_t* from, uint8_t* ctl) {
  if (_mode != MODE_RX) startRx();
  if (!(readReg(REG_IRQFLAGS2) & 0x04)) return 0;  // PayloadReady (only set if CRC ok: CrcAutoClear on)
  _lastRssi = -(int16_t)readReg(REG_RSSIVALUE) / 2;
  setMode(MODE_STANDBY);

  select();
  SPI.transfer(REG_FIFO & 0x7F);
  uint8_t len = SPI.transfer(0);
  uint8_t t = SPI.transfer(0);
  uint8_t f = SPI.transfer(0);
  uint8_t c = SPI.transfer(0);
  uint8_t n = (len >= 3) ? len - 3 : 0;
  if (n > MAX_PAYLOAD) n = MAX_PAYLOAD;
  uint8_t copied = 0;
  for (uint8_t i = 0; i < n; i++) {
    uint8_t b = SPI.transfer(0);
    if (copied < maxLen) buf[copied++] = b;
  }
  unselect();
  if (to) *to = t;
  if (from) *from = f;
  if (ctl) *ctl = c;
  startRx();
  return copied;
}

int16_t Radio::rssiNow() {
  writeReg(REG_RSSICONFIG, 0x01);
  uint32_t t0 = millis();
  while (!(readReg(REG_RSSICONFIG) & 0x02) && millis() - t0 < 5) {}
  return -(int16_t)readReg(REG_RSSIVALUE) / 2;
}

int32_t Radio::measureFei(uint16_t timeoutMs) {
  if (_mode != MODE_RX) startRx();
  writeReg(REG_AFCFEI, 0x20);  // FeiStart
  uint32_t t0 = millis();
  while (!(readReg(REG_AFCFEI) & 0x40)) {  // FeiDone
    if (millis() - t0 > timeoutMs) return INT32_MIN;
  }
  int16_t fei = (int16_t)(((uint16_t)readReg(REG_FEIMSB) << 8) | readReg(REG_FEILSB));
  // FEI [Hz] = FSTEP * FeiValue ; FSTEP = 32e6 / 2^19 = 61.03515625 Hz
  return (int32_t)(((int64_t)fei * FXOSC_HZ) >> 19);
}

// ------------------------------------------------------------------------------------------------
// Misc
// ------------------------------------------------------------------------------------------------
int8_t Radio::readTemperatureRaw() {
  uint8_t prev = _mode;
  if (prev == MODE_TX || prev == MODE_RX) setMode(MODE_STANDBY);  // sensor only works in standby/synth
  writeReg(REG_TEMP1, 0x08);
  uint32_t t0 = millis();
  while ((readReg(REG_TEMP1) & 0x04) && millis() - t0 < 10) {}
  // Same coarse conversion as LowPowerLab: ~value + COURSE_TEMP_COEF(-90). Needs a per-chip offset.
  int8_t t = (int8_t)(~readReg(REG_TEMP2)) - 90;
  if (prev == MODE_RX) startRx();
  else if (prev == MODE_TX && _cw) setMode(MODE_TX);
  return t;
}

void Radio::dumpRegisters(Stream& out) {
  for (uint8_t a = 0x01; a <= 0x4F; a++) {
    uint8_t v = readReg(a);
    if (a < 0x10) out.print('0');
    out.print(a, HEX);
    out.print(F(": "));
    if (v < 0x10) out.print('0');
    out.print(v, HEX);
    out.print((a % 8 == 0) ? '\n' : ' ');
  }
  out.println();
}

}  // namespace rfm69
