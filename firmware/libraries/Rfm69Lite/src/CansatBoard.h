// CansatBoard.h - verified pin map shared by all sketches of this repo.
// Matches the copper traces of BOTH kit PCBs:
//   - Round board  (2250789A-Y8-201103, satellite)
//   - Square board (2250789A_Y6, ground station)
// See guia/guia_3D.pdf (chapter 2 and Appendix A).
// Override any value with a #define BEFORE including this header.
//
// Arduino Pro Mini 3.3 V / 8 MHz (ATmega328P).
//   Hardware SPI: D11 MOSI, D12 MISO, D13 SCK.
//   I2C:          A4 SDA, A5 SCL (LOWER interior pad pair next to A2/A3).
//   CRITICAL PCB QUIRKS (copper-verified on both bare PCBs; electrically measured on round board):
//     * D5 is hardwired to Pro Mini RST! NEVER drive D5 LOW (triggers external reset).
//     * P1.1 and F6 (DTR) are tied to GND by design (auto-reset via P1 is unavailable;
//       leave FT232RL pin 6 DTR disconnected and use SoftBoot + cargar.py or manual reset).

#ifndef CANSAT_BOARD_H
#define CANSAT_BOARD_H

// ---- Radio A (U1, soldered on both round and square boards) ----
#ifndef RADIO_A_NSS
#define RADIO_A_NSS 10     // U1 b7 (round) / r2 (square)
#endif
#ifndef RADIO_A_RST
#define RADIO_A_RST 3      // U1 a8 (round) / l1 (square), active HIGH. NEVER use D5 (= RST)!
#endif
#ifndef RADIO_A_DIO2
#define RADIO_A_DIO2 0xFF  // Not wired on either PCB (D4 is SD_CS)
#endif
#ifndef RADIO_A_DIO0
#define RADIO_A_DIO0 0xFF  // Not wired on either PCB (D2 is MPU_6050 INT)
#endif

// ---- Satellite / shared peripherals ----
#ifndef SD_CS
#define SD_CS 4            // CS of SD_ADAPTER1 (both boards)
#endif
#ifndef BUZZER_PIN
#define BUZZER_PIN 6       // BZ1 (+) on round board (expansion D6 on square board)
#endif
#ifndef MPU_INT_PIN
#define MPU_INT_PIN 2      // INT of MPU_6050 (both boards)
#endif

// ---- Radio B (optional external second radio for bench dual-TX tests) ----
#ifndef RADIO_B_NSS
#define RADIO_B_NSS 8
#endif
#ifndef RADIO_B_RST
#define RADIO_B_RST 0xFF   // Set explicitly if a second radio is wired (avoid D3, D5, D6)
#endif
#ifndef RADIO_B_DIO2
#define RADIO_B_DIO2 0xFF
#endif
#ifndef RADIO_B_DIO0
#define RADIO_B_DIO0 0xFF
#endif

// ---- Misc ----
#ifndef STATUS_LED
#define STATUS_LED 9       // D13 is SCK, so the on-board LED blinks with SPI traffic; D9 goes to SERIE1 pin 1
#endif
#ifndef LED_R_PIN
#define LED_R_PIN A3       // S12 LED RGB pin 1 (square) -> R1 (100 ohm) -> A3 (common cathode at pin 2 GND)
#endif
#ifndef LED_G_PIN
#define LED_G_PIN A2       // S12 LED RGB pin 3 -> R3 (100 ohm) -> A2
#endif
#ifndef LED_B_PIN
#define LED_B_PIN A1       // S12 LED RGB pin 4 -> R2 (100 ohm) -> A1
#endif

#ifndef SERIAL_BAUD
#define SERIAL_BAUD 38400  // 115200 has >3 % error at 8 MHz; 38400 has 0.2 % error on Pro Mini 3.3 V
#endif

#ifndef RADIO_HIGH_POWER
#define RADIO_HIGH_POWER true   // true for RFM69HW / RFM69HCW, false for RFM69W / RFM69CW
#endif

#ifndef DEFAULT_FREQ_HZ
#define DEFAULT_FREQ_HZ 433920000UL   // inside 433.05-434.79 MHz SRD band
#endif

#ifndef NETWORK_ID
#define NETWORK_ID 100     // same as qbcan examples (sync word 0x2D 0x64)
#endif

#endif  // CANSAT_BOARD_H
