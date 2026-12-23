// bmp280_test - reads the GY-BMP280 over I2C with the Adafruit library (kit/bmp280/codigo/).
//
// The 6-pin GY-BMP280 has NO regulator: power it from 3.3 V only (Pro Mini VCC), never 5 V.
// Address 0x76 (SDO pulled to GND on the module). The library default is 0x77, hence begin(0x76).
//
// Output (38400 baud): T in degC, P in hPa and barometric altitude in m.
// Test: blow warm air on the sensor (T rises), lift it 1 m (altitude changes by ~1 m, P by ~0.12 hPa).

#include <Wire.h>
#include <Adafruit_BMP280.h>

#define SEA_LEVEL_HPA 1013.25  // set to the local QNH of the day for absolute altitude

Adafruit_BMP280 bmp;

void setup() {
  Serial.begin(38400);
  Serial.println(F("\nbmp280_test"));
  if (!bmp.begin(0x76) && !bmp.begin(0x77)) {
    Serial.println(F("BMP280 not found at 0x76 or 0x77: run i2c_scanner"));
    while (true) {}
  }
  Serial.print(F("chip id 0x"));
  Serial.println(bmp.sensorID(), HEX);  // 0x58 = BMP280 (0x60 would be a BME280)
  // Same settings as the Bosch "indoor navigation" profile: x16 pressure oversampling, IIR filter x16.
  bmp.setSampling(Adafruit_BMP280::MODE_NORMAL, Adafruit_BMP280::SAMPLING_X2, Adafruit_BMP280::SAMPLING_X16,
                  Adafruit_BMP280::FILTER_X16, Adafruit_BMP280::STANDBY_MS_63);
}

void loop() {
  Serial.print(F("T="));
  Serial.print(bmp.readTemperature(), 2);
  Serial.print(F(" C  P="));
  Serial.print(bmp.readPressure() / 100.0, 2);
  Serial.print(F(" hPa  alt="));
  Serial.print(bmp.readAltitude(SEA_LEVEL_HPA), 2);
  Serial.println(F(" m"));
  delay(500);
}
