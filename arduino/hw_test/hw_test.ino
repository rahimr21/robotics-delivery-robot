// hw_test.ino - checks every part of the car before we write the real program.
//
// What it does:
//   * Every 250 ms it prints the 3 line sensors and the ultrasonic distance,
//     so we can see what the sensors read on black tape vs. the floor.
//   * It listens for one-letter commands on the USB serial port (9600 baud)
//     and runs the motors for half a second, so we can check each direction.
//   * "PING" gets the reply "PONG". This is the very first test of the
//     Pi <-> Arduino cable link.
//
// HOW TO USE: put the car on a box so the wheels spin in the air, open the
// Serial Monitor at 9600 baud (newline line ending), and type a command:
//   f = forward   b = backward   l = spin left   r = spin right   s = stop
//   PING          = reply PONG
//
// IMPORTANT: the HC-06 Bluetooth module must be unplugged. It sits on pins
// D0/D1, the same wires the USB cable uses, and the two would talk over
// each other.

// ---- Pins (same as our labs, from the Elegoo V3 wire table) ----
#define ENA 5       // left side speed (PWM)
#define ENB 6       // right side speed (PWM)
#define IN1 7       // left side direction
#define IN2 8
#define IN3 9       // right side direction
#define IN4 11
#define LT_LEFT 2   // line tracking sensors
#define LT_MIDDLE 4
#define LT_RIGHT 10
#define TRIG_PIN A5 // ultrasonic sensor
#define ECHO_PIN A4

#define TEST_SPEED 150      // same speed we used in Lab 5
#define TEST_TIME_MS 1500   // how long each motor test runs (0.5 s was too short for the right side to start)

unsigned long lastPrint = 0;
String line = "";           // characters received so far on the current line

void setup() {
  pinMode(ENA, OUTPUT);
  pinMode(ENB, OUTPUT);
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);
  pinMode(LT_LEFT, INPUT);
  pinMode(LT_MIDDLE, INPUT);
  pinMode(LT_RIGHT, INPUT);
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);

  Serial.begin(9600);
  stopMotors();
  Serial.println("READY");  // the Pi will wait for this line after connecting
}

void loop() {
  readSerial();

  // Print sensor readings 4 times a second.
  if (millis() - lastPrint >= 250) {
    lastPrint = millis();
    Serial.print("L=");
    Serial.print(digitalRead(LT_LEFT));
    Serial.print(" M=");
    Serial.print(digitalRead(LT_MIDDLE));
    Serial.print(" R=");
    Serial.print(digitalRead(LT_RIGHT));
    Serial.print("  dist=");
    Serial.print(getDistanceCM());
    Serial.println(" cm");
  }
}

// Collect characters until a newline, then act on the whole line.
void readSerial() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (line.length() > 0) {
        handleCommand(line);
        line = "";
      }
    } else {
      line += c;
    }
  }
}

void handleCommand(String cmd) {
  cmd.trim();
  if (cmd == "PING") {
    Serial.println("PONG");
  } else if (cmd == "f") {
    testMove("forward", TEST_SPEED, TEST_SPEED);
  } else if (cmd == "b") {
    testMove("backward", -TEST_SPEED, -TEST_SPEED);
  } else if (cmd == "l") {
    testMove("spin left", -TEST_SPEED, TEST_SPEED);
  } else if (cmd == "r") {
    testMove("spin right", TEST_SPEED, -TEST_SPEED);
  } else if (cmd == "LF") {          // left side only, full power, 1 second
    Serial.println("testing left side only at full power");
    leftsideMove(255);
    delay(1000);
    stopMotors();
  } else if (cmd == "RF") {          // right side only, full power, 1 second
    Serial.println("testing right side only at full power");
    rightsideMove(255);
    delay(1000);
    stopMotors();
  } else if ((cmd.startsWith("L") || cmd.startsWith("R")) && cmd.length() > 1 && isDigit(cmd.charAt(1))) {
    // "R180" = right side only at speed 180 for 1 second ("L180" for the left side).
    // Used to find the lowest speed where each side starts to turn.
    int speed = cmd.substring(1).toInt();
    Serial.print("testing ");
    Serial.print(cmd.charAt(0) == 'L' ? "left" : "right");
    Serial.print(" side at speed ");
    Serial.println(speed);
    if (cmd.charAt(0) == 'L') leftsideMove(speed); else rightsideMove(speed);
    delay(1000);
    stopMotors();
  } else if (cmd == "s") {
    stopMotors();
    Serial.println("stopped");
  } else {
    Serial.print("unknown command: ");
    Serial.println(cmd);
  }
}

// Run both sides at the given speeds for TEST_TIME_MS, then stop.
void testMove(const char *name, int leftSpeed, int rightSpeed) {
  Serial.print("testing ");
  Serial.println(name);
  leftsideMove(leftSpeed);
  rightsideMove(rightSpeed);
  delay(TEST_TIME_MS);
  stopMotors();
}

// ---- Motor helpers (same idea as leftsideMove/rightsideMove from Lab 6) ----
// Positive speed = forward, negative = backward, 0 = stop.

void leftsideMove(int speed) {
  analogWrite(ENA, abs(speed));
  if (speed > 0) {          // left forward: IN1 HIGH, IN2 LOW
    digitalWrite(IN1, HIGH);
    digitalWrite(IN2, LOW);
  } else if (speed < 0) {
    digitalWrite(IN1, LOW);
    digitalWrite(IN2, HIGH);
  } else {
    digitalWrite(IN1, LOW);
    digitalWrite(IN2, LOW);
  }
}

void rightsideMove(int speed) {
  analogWrite(ENB, abs(speed));
  if (speed > 0) {          // right forward: IN3 LOW, IN4 HIGH (wired the other way round)
    digitalWrite(IN3, LOW);
    digitalWrite(IN4, HIGH);
  } else if (speed < 0) {
    digitalWrite(IN3, HIGH);
    digitalWrite(IN4, LOW);
  } else {
    digitalWrite(IN3, LOW);
    digitalWrite(IN4, LOW);
  }
}

void stopMotors() {
  leftsideMove(0);
  rightsideMove(0);
}

// ---- Ultrasonic (same math as Lab 5) ----
// Sound travels 0.034 cm per microsecond; the echo goes there and back, so /2.
// Returns 999 if nothing echoes back within 25 ms (about 4 m: open space).
int getDistanceCM() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  long duration = pulseIn(ECHO_PIN, HIGH, 25000);
  if (duration == 0) return 999;
  return duration * 0.034 / 2;
}
