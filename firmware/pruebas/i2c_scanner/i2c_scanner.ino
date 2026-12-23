// i2c_scanner - lists every device that answers on the I2C bus (A4 = SDA, A5 = SCL).
//
// Expected on the CanSat kit:
//   0x68 -> GY-521 / MPU-6050 (AD0 to GND)     0x69 if AD0 is tied to VCC
//   0x76 -> GY-BMP280         (SDO to GND)     0x77 if SDO is tied to VCC
// Nothing found -> check VCC/GND of the module, SDA/SCL swapped, missing pull-ups.
//
// Board: Pro Mini 3.3 V / 8 MHz or UNO. Serial: 38400 baud.

#include <Wire.h>

void setup() {
  Serial.begin(38400);
  Wire.begin();
  Serial.println(F("\ni2c_scanner"));
}

void loop() {
  uint8_t found = 0;
  for (uint8_t addr = 1; addr < 127; addr++) {
    Wire.beginTransmission(addr);
    uint8_t err = Wire.endTransmission();  // 0 = ACK received
    if (err == 0) {
      Serial.print(F("found 0x"));
      if (addr < 0x10) Serial.print('0');
      Serial.print(addr, HEX);
      if (addr == 0x68 || addr == 0x69) Serial.print(F("  (MPU-6050)"));
      if (addr == 0x76 || addr == 0x77) Serial.print(F("  (BMP280)"));
      Serial.println();
      found++;
    }
  }
  Serial.print(found);
  Serial.println(F(" device(s). Next scan in 5 s."));
  delay(5000);
}
