// mpu6050_test - reads the GY-521 (MPU-6050) with plain Wire calls, no library needed.
//
// Registers (MPU-6000/6050 Register Map rev 4.0):
//   0x6B PWR_MGMT_1  write 0x00 to leave sleep mode (the chip powers up sleeping)
//   0x75 WHO_AM_I    must read 0x68
//   0x3B..0x48       ACCEL_X/Y/Z, TEMP, GYRO_X/Y/Z (big endian, 16-bit signed)
// Default ranges: +-2 g (16384 LSB/g) and +-250 dps (131 LSB/dps).
//
// Test: board flat on the table -> az ~ +1.00 g, ax ~ ay ~ 0. Turn it upside down -> az ~ -1.00 g.
// Rotate it by hand -> gyro values move away from ~0.

#include <Wire.h>

const uint8_t MPU = 0x68;  // 0x69 if AD0 is tied to VCC

void writeReg(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(MPU);
  Wire.write(reg);
  Wire.write(val);
  Wire.endTransmission();
}

uint8_t readReg(uint8_t reg) {
  Wire.beginTransmission(MPU);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom(MPU, (uint8_t)1);
  return Wire.available() ? Wire.read() : 0xFF;
}

void setup() {
  Serial.begin(38400);
  Wire.begin();
  Serial.println(F("\nmpu6050_test"));
  uint8_t who = readReg(0x75);
  Serial.print(F("WHO_AM_I = 0x"));
  Serial.println(who, HEX);
  if (who != 0x68) {
    Serial.println(F("MPU-6050 not answering: run i2c_scanner"));
    while (true) {}
  }
  writeReg(0x6B, 0x00);  // wake up, internal 8 MHz oscillator
  writeReg(0x1A, 0x03);  // DLPF ~44 Hz: less vibration noise
}

void loop() {
  Wire.beginTransmission(MPU);
  Wire.write(0x3B);
  Wire.endTransmission(false);
  Wire.requestFrom(MPU, (uint8_t)14);
  int16_t v[7];
  for (uint8_t i = 0; i < 7; i++) v[i] = (int16_t)((Wire.read() << 8) | Wire.read());

  Serial.print(F("a[g]="));
  for (uint8_t i = 0; i < 3; i++) {
    Serial.print(v[i] / 16384.0, 2);
    Serial.print(' ');
  }
  Serial.print(F(" T="));
  Serial.print(v[3] / 340.0 + 36.53, 1);  // formula of the register map, section 4.18
  Serial.print(F("C  g[dps]="));
  for (uint8_t i = 4; i < 7; i++) {
    Serial.print(v[i] / 131.0, 1);
    Serial.print(' ');
  }
  Serial.println();
  delay(200);
}
