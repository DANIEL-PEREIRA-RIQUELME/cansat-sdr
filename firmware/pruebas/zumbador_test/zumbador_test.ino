// zumbador_test - tells an active buzzer from a passive one and checks the BZ1 pin.
//
// Serial commands (38400 baud, newline):
//   a  -> pin HIGH for 200 ms (DC). An ACTIVE buzzer beeps; a passive one only clicks.
//         (Kept short because a ~42 ohm passive coil can exceed the 40 mA absolute pin limit under DC.)
//   p  -> tone(2048 Hz) for 1 s. A PASSIVE buzzer beeps (an active one also makes noise).
//   b  -> beacon pattern: 3 short beeps (what the CanSat does after landing).
// Current: near the 40 mA absolute maximum of an ATmega328P pin. Short tests only,
// or drive it through an NPN transistor (e.g. 2N2222 + 1 k base resistor).

#ifndef BUZZER_PIN
#define BUZZER_PIN 6   // BZ1 (+) on the round board (verified on PCB copper & live probe)
#endif

void setup() {
  Serial.begin(38400);
  pinMode(BUZZER_PIN, OUTPUT);
  Serial.println(F("\nzumbador_test: a = 200 ms DC (active), p = 2048 Hz tone (passive), b = beacon"));
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 'a') {
    digitalWrite(BUZZER_PIN, HIGH);
    delay(200);
    digitalWrite(BUZZER_PIN, LOW);
  } else if (c == 'p') {
    tone(BUZZER_PIN, 2048, 1000);
  } else if (c == 'b') {
    for (uint8_t i = 0; i < 3; i++) {
      tone(BUZZER_PIN, 2048, 120);  // works for both types (an active one ignores the frequency)
      delay(250);
    }
  } else {
    return;
  }
  Serial.println(F("ok"));
}
