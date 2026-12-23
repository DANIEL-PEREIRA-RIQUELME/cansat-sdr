// shield_test - checks every part of the UNO test bench (shield on the Arduino UNO, 5 V).
//
//   * the 3 LEDs (D1-D3) light one after the other at start-up
//   * SW1 lights LED1 while pressed, SW2 lights LED2 (pull-ups RPU1/RPU2: pressed = 0)
//   * the potentiometer (RV1) sets the brightness of LED3 (if its pin has PWM) and is printed
// UNO shield (practice bench). Pin numbers below follow the shield silkscreen; adjust if needed.
// Board: Arduino UNO. Serial: 38400 baud.

const uint8_t LED[3] = {5, 6, 9};   // UNO pins reached by D1, D2, D3 (PWM pins: 3 5 6 9 10 11)
const uint8_t SW[2] = {2, 3};       // UNO pins reached by SW1, SW2
const uint8_t POT = A0;             // analog pin reached by the RV1 wiper

void setup() {
  Serial.begin(38400);
  Serial.println(F("\nshield_test"));
  for (uint8_t i = 0; i < 3; i++) {
    pinMode(LED[i], OUTPUT);
    digitalWrite(LED[i], HIGH);
    delay(300);
    digitalWrite(LED[i], LOW);
  }
  for (uint8_t i = 0; i < 2; i++) pinMode(SW[i], INPUT);  // external pull-ups on the shield
}

void loop() {
  bool s1 = digitalRead(SW[0]) == LOW;
  bool s2 = digitalRead(SW[1]) == LOW;
  digitalWrite(LED[0], s1);
  digitalWrite(LED[1], s2);

  int raw = analogRead(POT);                // 0..1023 for 0..5 V
  analogWrite(LED[2], raw / 4);             // 0..255 duty cycle
  static uint32_t next = 0;
  if (millis() >= next) {
    next = millis() + 250;
    Serial.print(F("SW1="));
    Serial.print(s1);
    Serial.print(F(" SW2="));
    Serial.print(s2);
    Serial.print(F(" pot="));
    Serial.print(raw);
    Serial.print(F(" ("));
    Serial.print(raw * 5.0 / 1023, 2);
    Serial.println(F(" V)"));
  }
}
