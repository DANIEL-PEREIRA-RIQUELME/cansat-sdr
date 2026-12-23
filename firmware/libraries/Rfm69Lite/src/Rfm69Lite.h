// Rfm69Lite - minimal multi-instance driver for HopeRF RFM69 (Semtech SX1231 / SX1231H)
//
// Why not the LowPowerLab RFM69 library?
//   LowPowerLab keeps state in static members (_mode, DATA, RSSI...), so two radios on the
//   same MCU interfere with each other's bookkeeping. For the dual-transmitter tests of this
//   project every radio must be fully independent, so this small driver keeps all state per
//   instance and polls status registers instead of relying on interrupts (DIO0 is optional).
//
// On-air compatibility:
//   Packet format = LowPowerLab RFM69 (v1.6.0) defaults:
//     preamble 3 x 0xAA | sync 0x2D, networkId | length(N+3) | to | from | ctl | payload(N) | CRC16
//   so a node running the LowPowerLab library (without AES) can receive these frames.
//
// References (see kit/rfm69hw/):
//   RFM69HW datasheet (HopeRF) and SX1231H datasheet (Semtech) - register map and PA_BOOST power table.
//   LowPowerLab RFM69 library v1.6.0 - RFM69.cpp initialize() CONFIG table.

#ifndef RFM69LITE_H
#define RFM69LITE_H

#include <Arduino.h>
#include <SPI.h>

namespace rfm69 {

// ---- Register addresses (SX1231) -------------------------------------------------------------
enum Reg : uint8_t {
  REG_FIFO = 0x00, REG_OPMODE = 0x01, REG_DATAMODUL = 0x02,
  REG_BITRATEMSB = 0x03, REG_BITRATELSB = 0x04, REG_FDEVMSB = 0x05, REG_FDEVLSB = 0x06,
  REG_FRFMSB = 0x07, REG_FRFMID = 0x08, REG_FRFLSB = 0x09, REG_OSC1 = 0x0A,
  REG_VERSION = 0x10, REG_PALEVEL = 0x11, REG_PARAMP = 0x12, REG_OCP = 0x13,
  REG_LNA = 0x18, REG_RXBW = 0x19, REG_AFCBW = 0x1A, REG_AFCFEI = 0x1E,
  REG_AFCMSB = 0x1F, REG_AFCLSB = 0x20, REG_FEIMSB = 0x21, REG_FEILSB = 0x22,
  REG_RSSICONFIG = 0x23, REG_RSSIVALUE = 0x24, REG_DIOMAPPING1 = 0x25, REG_DIOMAPPING2 = 0x26,
  REG_IRQFLAGS1 = 0x27, REG_IRQFLAGS2 = 0x28, REG_RSSITHRESH = 0x29,
  REG_PREAMBLEMSB = 0x2C, REG_PREAMBLELSB = 0x2D, REG_SYNCCONFIG = 0x2E,
  REG_SYNCVALUE1 = 0x2F, REG_SYNCVALUE2 = 0x30,
  REG_PACKETCONFIG1 = 0x37, REG_PAYLOADLENGTH = 0x38, REG_FIFOTHRESH = 0x3C,
  REG_PACKETCONFIG2 = 0x3D, REG_TEMP1 = 0x4E, REG_TEMP2 = 0x4F,
  REG_TESTLNA = 0x58, REG_TESTPA1 = 0x5A, REG_TESTPA2 = 0x5C, REG_TESTDAGC = 0x6F
};

// OpMode values (bits 4..2), sequencer on, listen off
enum Mode : uint8_t { MODE_SLEEP = 0x00, MODE_STANDBY = 0x04, MODE_SYNTH = 0x08, MODE_TX = 0x0C, MODE_RX = 0x10 };

// Gaussian shaping for FSK (RegDataModul bits 1..0)
enum Shaping : uint8_t { SHAPING_NONE = 0, SHAPING_BT_1_0 = 1, SHAPING_BT_0_5 = 2, SHAPING_BT_0_3 = 3 };

// Continuous-wave (unmodulated) options
enum CwTone : int8_t { CW_LOW = -1, CW_CENTER = 0, CW_HIGH = 1 };

static const uint32_t FXOSC_HZ = 32000000UL;   // 32 MHz crystal (datasheet table 5)
static const uint8_t  MAX_PAYLOAD = 61;         // LowPowerLab limit (66 FIFO - 1 len - 3 hdr = 62 max; CRC is outside FIFO)
static const uint8_t  CHIP_VERSION = 0x24;      // RegVersion of SX1231/SX1231H

// Modem presets used across the project (see notes/20_rf-fundamentals/fsk-gfsk-modulation.md)
struct ModemConfig {
  uint32_t bitrate;   // bit/s
  uint32_t fdev;      // Hz
  uint8_t  rxbw;      // raw RegRxBw value
  uint8_t  shaping;   // Shaping enum
  const char* name;
};

extern const ModemConfig PRESET_1K2;   // 1200 bit/s, Fdev 50 kHz, FSK
extern const ModemConfig PRESET_55K;     // 55555 bit/s, Fdev 50 kHz, FSK  (LowPowerLab default)
extern const ModemConfig PRESET_4K8;  // 4800 bit/s, Fdev 5 kHz, GFSK BT0.5 (datasheet sensitivity condition)

class Radio {
 public:
  // nss: SPI chip select. rst: RESET pin (active HIGH) or 0xFF if not wired.
  // dio2: data pin for continuous mode (optional, 0xFF if not wired). highPower: true for RFM69HW/HCW.
  Radio(uint8_t nss, uint8_t rst = 0xFF, uint8_t dio2 = 0xFF, bool highPower = true);

  // Reset, verify RegVersion and load the LowPowerLab-compatible base configuration.
  // Returns false if the chip does not answer (wiring problem) or is not an SX1231.
  bool begin(uint32_t freqHz, uint8_t networkId = 100);
  uint8_t version();

  // ---- Configuration ----
  void setFrequency(uint32_t hz);        // resolution FSTEP = 61.035 Hz
  uint32_t frequency();
  void setBitrate(uint32_t bps);
  uint32_t bitrate();
  void setFdev(uint32_t hz);
  uint32_t fdev();
  void setShaping(uint8_t shaping);
  void setRxBw(uint8_t rawRegValue);     // e.g. 0x42 = 125 kHz single-side (DCC 4%, mant 16, exp 2)
  void applyPreset(const ModemConfig& cfg);
  int8_t setPowerDbm(int8_t dbm);        // returns the value actually applied
  int8_t powerDbm() const { return _powerDbm; }
  void setNetworkId(uint8_t id);
  void setPreambleBytes(uint16_t n);
  void setSensitivityBoost(bool on);     // RegTestLna 0x2D / 0x1B

  // ---- Packet TX (non-blocking) ----
  bool startPacket(uint8_t to, uint8_t from, const void* data, uint8_t len, uint8_t ctl = 0);
  bool txBusy();                          // true while the packet is on air; returns to standby when done
  bool sendPacket(uint8_t to, uint8_t from, const void* data, uint8_t len, uint16_t timeoutMs = 2000);

  // ---- Continuous wave (characterisation) ----
  // CW_HIGH / CW_LOW: continuous mode, DIO2 held high/low -> tone at f0 +/- Fdev (needs dio2 wired).
  // CW_CENTER: Fdev forced to 0 -> carrier exactly at f0 (works without DIO2).
  void startCw(int8_t tone);
  void stopCw();
  bool cwActive() const { return _cw; }

  // ---- RX ----
  void startRx();
  // Returns payload length (0 if nothing). Copies header fields. Restarts RX automatically.
  uint8_t readPacket(uint8_t* buf, uint8_t maxLen, uint8_t* to, uint8_t* from, uint8_t* ctl);
  int16_t lastRssi() const { return _lastRssi; }
  int16_t rssiNow();                      // dBm, instantaneous (RX mode)
  int32_t measureFei(uint16_t timeoutMs = 50);  // Hz, needs RX mode and a signal present
  uint8_t mode() const { return _mode; }

  // ---- Misc ----
  int8_t readTemperatureRaw();            // coarse on-chip sensor (uncalibrated, ~1 C/LSB)
  void standby();
  void sleep();
  uint8_t readReg(uint8_t addr);
  void writeReg(uint8_t addr, uint8_t value);
  void dumpRegisters(Stream& out);

 private:
  void setMode(uint8_t m);
  void setHighPowerRegs(bool on);
  void select();
  void unselect();

  uint8_t _nss, _rst, _dio2;
  bool _highPower;
  int8_t _powerDbm;
  uint8_t _mode;
  bool _cw;
  uint8_t _savedFdevMsb, _savedFdevLsb, _shaping;
  int16_t _lastRssi;
  SPISettings _spi;
};

}  // namespace rfm69

#endif  // RFM69LITE_H
