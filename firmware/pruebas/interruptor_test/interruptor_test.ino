// interruptor_test - reads the slide switch as a digital input (requirement R11: TX on/off).
//
// Wiring: switch common to SWITCH_PIN, one side to GND. INPUT_PULLUP gives a 1 when open.
//   switch towards GND -> reads 0 -> "TX OFF"
//   switch the other way -> reads 1 -> "TX ON"
// On the round board SW1 is the main power switch, so this test does not apply there.

#ifndef SWITCH_PIN
#define SWITCH_PIN 7   
#endif
#define LED_PIN 9

void setup() {
  Serial.begin(38400);
  pinMode(SWITCH_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  Serial.println(F("\ninterruptor_test"));
}

void loop() {
  static int8_t last = -1;
  int8_t s = digitalRead(SWITCH_PIN);
  if (s != last) {
    Serial.println(s ? F("switch: 1 -> TX ON") : F("switch: 0 -> TX OFF"));
    digitalWrite(LED_PIN, s);
    last = s;
  }
  delay(20);  // simple debounce
}
