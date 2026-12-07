// delivery_car.ino - the program that runs on the robot car's Arduino.
//
// The car does NOT decide where to go. The Raspberry Pi does that and sends
// the car a route as a list of letters, one letter per intersection:
//   S = go straight   L = turn left   R = turn right   X = stop here (arrived)
// A B at the very start means: back up to the crossing you just passed first
// (the Pi sends this when rerouting around an obstacle).
// Small letters at the very start are turns in place before driving off:
//   r = spin right to the next line   l = spin left to the next line
// (the Pi knows the map, so it works out how many lines a turn will pass)
// Example: "GO,7,SRSX" means job 7: straight, right, straight, then stop.
// Example: "GO,8,lSLSX" means: spin left onto the next line, then go.
//
// The car follows the black tape (same logic as our Lab 5), counts
// intersections (all three sensors on black), does the next letter at each
// one, and stops for obstacles (like Lab 5 part 2.2).
//
// Messages, one line each over the USB cable at 9600 baud:
//   Pi -> car:  PING            car -> Pi:  PONG
//               GO,<job>,<route>            ACK,<job>
//               STOP                        CROSS,<job>,<n>   (passed intersection n)
//                                           ARRIVED,<job>
//                                           BLOCKED / CLEAR   (obstacle in front / gone)
//                                           LOST,<job>        (lost the line, stopped)
//                                           READY             (just started up)
//               SENS                        SENS,<L>,<M>,<R>,<cm>,<black>
//                                             (raw line sensor readings, distance, and
//                                              what the sensors read over black tape)
//               MOVE,<F|B|L|R>,<ms>         MOVED  (manual test drive, only when idle)
//
// The HC-06 Bluetooth module must be unplugged: it uses the same pins (D0/D1)
// as the USB cable.

// ---------------- Pins (Elegoo V3, same as our labs) ----------------
#define ENA 5
#define ENB 6
#define IN1 7
#define IN2 8
#define IN3 9
#define IN4 11
#define LT_LEFT 2
#define LT_MIDDLE 4
#define LT_RIGHT 10
#define TRIG_PIN A5
#define ECHO_PIN A4

// ---------------- Settings to tune on the real track ----------------
#define BLACK LOW              // what a line sensor reads over black tape (Lab 5 used LOW).
                               // If the car acts backwards on the tape, change to HIGH.
#define DRIVE_SPEED 150        // straight driving (Lab 5)
#define STEER_SPEED 180        // small corrections while following (Lab 5 turns)
#define SPIN_SPEED 180         // turning at an intersection (fast part)
#define MIN_SPIN_MS 200        // always turn at least this long before looking for the new line
#define BRAKE_MS 25            // short push the other way to stop the spin quickly
#define CREEP_SPEED 255        // correcting after a turn: short strong nudges...
#define CREEP_ON_MS 70         // ...motors on this long (shorter pulses don't move the car)...
#define CREEP_OFF_MS 40        // ...then off this long, then check the sensor again
#define NUDGE_MS 250           // drive forward this long at an intersection so the
                               // wheels are on the crossing before turning
#define CLEAR_CROSS_MS 200     // after "S", drive this long to get off the crossing
#define TURN_TIMEOUT_MS 4000   // give up on a turn if no line is found by then
#define BACKUP_MAX_MS 2500     // backing up to a crossing: give up (LOST) after this long
#define LOST_MS 600            // all sensors off the line this long = start searching
#define SEARCH_MS 600          // when searching, sweep this long toward the last side seen
#define STOP_CM 15             // obstacle closer than this = stop (Lab 5)
#define GO_CM 20               // obstacle must be farther than this to go again

// ---------------- What the car is doing ----------------
enum State { IDLE, FOLLOWING, BLOCKED, MANUAL };
State state = IDLE;
unsigned long manualUntil = 0;   // when a manual test move ends
int lastDistance = 999;          // last ultrasonic reading, for SENS

String route = "";        // the letters still to do
int job = 0;              // job number from the Pi, echoed back in replies
int crossings = 0;        // intersections passed on this job
unsigned long ignoreCrossUntil = 0;  // don't count the same crossing twice
unsigned long offLineSince = 0;      // when all sensors last went off the line
int lastSide = 1;                    // which side the tape was last seen on (-1 left, 1 right)
unsigned long lastSonar = 0;
unsigned long clearSince = 0;
String inLine = "";       // serial characters received so far

void setup() {
  pinMode(ENA, OUTPUT); pinMode(ENB, OUTPUT);
  pinMode(IN1, OUTPUT); pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT); pinMode(IN4, OUTPUT);
  pinMode(LT_LEFT, INPUT); pinMode(LT_MIDDLE, INPUT); pinMode(LT_RIGHT, INPUT);
  pinMode(TRIG_PIN, OUTPUT); pinMode(ECHO_PIN, INPUT);
  Serial.begin(9600);
  stopMotors();
  Serial.println("READY");
}

void loop() {
  readSerial();                       // handle any message from the Pi

  if (state == FOLLOWING) {
    checkObstacle();
    if (state == FOLLOWING) followLine();
  } else if (state == BLOCKED) {
    waitForClear();
  } else if (state == MANUAL && millis() > manualUntil) {
    stopMotors();                     // manual test move is over
    state = IDLE;
  }
}

// =================== Messages from the Pi ===================

void readSerial() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (inLine.length() > 0) handleMessage(inLine);
      inLine = "";
    } else {
      inLine += c;
    }
  }
}

void handleMessage(String msg) {
  msg.trim();
  if (msg == "PING") {
    Serial.println("PONG");
  } else if (msg == "SENS") {
    // Live readings for the web page. While driving we reuse the last distance
    // instead of measuring again, so the line following isn't slowed down.
    if (state == IDLE || state == MANUAL) lastDistance = getDistanceCM();
    Serial.print("SENS,");
    Serial.print(digitalRead(LT_LEFT)); Serial.print(",");
    Serial.print(digitalRead(LT_MIDDLE)); Serial.print(",");
    Serial.print(digitalRead(LT_RIGHT)); Serial.print(",");
    Serial.print(lastDistance); Serial.print(",");
    Serial.println(BLACK);
  } else if (msg.startsWith("MOVE,")) {
    // MOVE,F,400 = drive forward for 400 ms (test buttons on the web page)
    if (state != IDLE && state != MANUAL) { Serial.println("ERROR,busy"); return; }
    char d = msg.charAt(5);
    int ms = constrain(msg.substring(7).toInt(), 50, 2000);
    if (d == 'F') drive(DRIVE_SPEED, DRIVE_SPEED);
    else if (d == 'B') drive(-DRIVE_SPEED, -DRIVE_SPEED);
    else if (d == 'L') drive(-SPIN_SPEED, SPIN_SPEED);
    else if (d == 'R') drive(SPIN_SPEED, -SPIN_SPEED);
    else { Serial.println("ERROR,bad MOVE"); return; }
    state = MANUAL;
    manualUntil = millis() + ms;
    Serial.println("MOVED");
  } else if (msg == "STOP") {
    stopMotors();
    state = IDLE;
    route = "";
    Serial.println("STOPPED");
  } else if (msg.startsWith("GO,")) {
    // GO,<job>,<route>  e.g. GO,7,SRSX
    int comma = msg.indexOf(',', 3);
    if (comma < 0) { Serial.println("ERROR,bad GO"); return; }
    job = msg.substring(3, comma).toInt();
    route = msg.substring(comma + 1);
    crossings = 0;
    Serial.print("ACK,"); Serial.println(job);
    startRoute();
  } else {
    Serial.print("ERROR,unknown "); Serial.println(msg);
  }
}

void startRoute() {
  // B at the start: the Pi is rerouting us around an obstacle. Back up to the
  // crossing we just passed and park on it, as if we had just arrived there.
  if (route.startsWith("B")) {
    route.remove(0, 1);
    if (!backUpToCrossing()) {
      route = "";
      state = IDLE;
      Serial.print("LOST,"); Serial.println(job);
      return;
    }
    if (route == "X") {                      // the stop was that crossing itself
      route = "";
      state = IDLE;
      Serial.print("ARRIVED,"); Serial.println(job);
      return;
    }
  }
  // Turns in place before driving off. The car is parked centered on an
  // intersection, so each spin stops on the next tape line it reaches.
  while (route.length() > 0 && (route.charAt(0) == 'r' || route.charAt(0) == 'l')) {
    spinUntilLine(route.charAt(0) == 'r' ? 1 : -1);
    route.remove(0, 1);
  }
  state = FOLLOWING;
  offLineSince = 0;
  ignoreCrossUntil = millis() + 400;  // we may start on top of an intersection
}

// Drive straight backward until all three sensors are on black again (the
// crossing we passed last), then roll forward like when arriving at a stop,
// so the middle of the car sits on the crossing and spins work cleanly.
// Returns false if it didn't find the crossing within BACKUP_MAX_MS: then we
// stop and report LOST rather than end up at the wrong crossing.
bool backUpToCrossing() {
  unsigned long start = millis();
  drive(-DRIVE_SPEED, -DRIVE_SPEED);
  // Reversing doesn't follow the line, so the car may drift a little: count it
  // as the crossing as soon as BOTH side sensors see black (the crossing's bar).
  while (!(onBlack(LT_LEFT) && onBlack(LT_RIGHT))) {
    if (millis() - start > BACKUP_MAX_MS) {
      stopMotors();
      return false;
    }
  }
  stopMotors();
  delay(150);
  drive(DRIVE_SPEED, DRIVE_SPEED);
  delay(NUDGE_MS);                           // same parking move as at a stop
  stopMotors();
  delay(100);
  return true;
}

// =================== Line following (from Lab 5) ===================

bool onBlack(int pin) { return digitalRead(pin) == BLACK; }

void followLine() {
  bool left = onBlack(LT_LEFT);
  bool middle = onBlack(LT_MIDDLE);
  bool right = onBlack(LT_RIGHT);

  // All three on black = we are on an intersection.
  if (left && middle && right) {
    if (millis() > ignoreCrossUntil) atIntersection();
    else drive(DRIVE_SPEED, DRIVE_SPEED);
    return;
  }

  if (left || middle || right) offLineSince = 0;

  if (middle) {
    drive(DRIVE_SPEED, DRIVE_SPEED);           // line under the middle: straight
  } else if (left) {
    drive(-STEER_SPEED, STEER_SPEED);          // line drifted left: turn left (Lab 5)
    lastSide = -1;
  } else if (right) {
    drive(STEER_SPEED, -STEER_SPEED);          // line drifted right: turn right (Lab 5)
    lastSide = 1;
  } else {
    // No sensor on the line. Keep going briefly (gaps, small wobbles).
    // If it's still gone, stop and look for it before giving up.
    if (offLineSince == 0) offLineSince = millis();
    if (millis() - offLineSince > LOST_MS) {
      if (searchForLine()) {
        offLineSince = 0;                      // found it: keep following
      } else {
        stopMotors();
        state = IDLE;
        Serial.print("LOST,"); Serial.println(job);
      }
    }
  }
}

// Lost the tape: turn in place toward the side we last saw it on, then
// sweep the other way, stopping as soon as any sensor finds black again.
// Only if the line isn't anywhere close do we give up and report LOST.
bool searchForLine() {
  stopMotors();
  delay(100);
  int side = lastSide;
  if (sweepFor(side, SEARCH_MS)) return true;          // look where it went
  if (sweepFor(-side, 2 * SEARCH_MS)) return true;     // back past the start and beyond
  return false;
}

// Spin one way for up to ms milliseconds; stop (with a brake) as soon as any
// line sensor is on black. Returns true if it found the tape.
bool sweepFor(int direction, unsigned long ms) {
  unsigned long start = millis();
  drive(direction * SPIN_SPEED, -direction * SPIN_SPEED);
  while (millis() - start < ms) {
    if (onBlack(LT_LEFT) || onBlack(LT_MIDDLE) || onBlack(LT_RIGHT)) {
      brakeSpin(direction);
      return true;
    }
  }
  stopMotors();
  delay(80);
  return false;
}

// What to do at an intersection: the next letter of the route.
void atIntersection() {
  crossings++;
  Serial.print("CROSS,"); Serial.print(job); Serial.print(","); Serial.println(crossings);

  char next = route.length() > 0 ? route.charAt(0) : 'X';
  if (route.length() > 0) route.remove(0, 1);

  if (next == 'X') {                           // arrived
    drive(DRIVE_SPEED, DRIVE_SPEED);
    delay(NUDGE_MS);                           // park with the wheels on the crossing,
    stopMotors();                              // so the next job can spin cleanly
    state = IDLE;
    Serial.print("ARRIVED,"); Serial.println(job);
    return;
  }
  if (next == 'S') {                           // straight across
    drive(DRIVE_SPEED, DRIVE_SPEED);
    delay(CLEAR_CROSS_MS);
  } else if (next == 'L' || next == 'R') {     // turn onto the side line
    drive(DRIVE_SPEED, DRIVE_SPEED);
    delay(NUDGE_MS);                           // wheels onto the crossing
    spinUntilLine(next == 'R' ? 1 : -1);
  }
  ignoreCrossUntil = millis() + 400;
}

// Turning in place, so it ends with the middle sensor on the new line
// instead of sliding past it or stopping short:
//   1. spin for a moment, then until ALL three sensors are off the line we
//      were on (otherwise the old line can look like the new one)
//   2. keep spinning until the LEADING side sensor (the right one when
//      spinning right) touches the next line: the early warning
//   3. keep spinning smoothly (the car is already moving) until the MIDDLE
//      sensor is on the line, then brake
//   4. if the middle sensor isn't on the line, look at the side sensors:
//      line under the leading one = stopped short, nudge forward;
//      line under the trailing one = slid past, nudge back
// direction: 1 = right (clockwise), -1 = left.
// At a crossing the next line is the side road (a 90 degree turn). With no
// road in between, the same steps turn the car all the way around.
void spinUntilLine(int direction) {
  int leading = direction > 0 ? LT_RIGHT : LT_LEFT;
  unsigned long start = millis();

  drive(direction * SPIN_SPEED, -direction * SPIN_SPEED);
  delay(MIN_SPIN_MS);                                                        // step 1: turn a bit first,
  while ((onBlack(LT_LEFT) || onBlack(LT_MIDDLE) || onBlack(LT_RIGHT))      // then until ALL sensors are
         && millis() - start < TURN_TIMEOUT_MS) {}                           // off the old line, so it
  delay(60);                                                                 // can't be mistaken for the new one
  while (!onBlack(leading) && !onBlack(LT_MIDDLE)
         && millis() - start < TURN_TIMEOUT_MS) {}                           // step 2
  unsigned long seen = millis();
  while (!onBlack(LT_MIDDLE) && millis() - seen < 1500) {}                  // step 3
  brakeSpin(direction);
  delay(80);                                                                 // let it settle

  if (!onBlack(LT_MIDDLE)) {                                                 // step 4
    int trailing = direction > 0 ? LT_LEFT : LT_RIGHT;
    if (onBlack(leading)) {
      creepUntilMiddle(direction, 2500);       // stopped short: the line is still ahead
    } else if (onBlack(trailing)) {
      creepUntilMiddle(-direction, 2500);      // slid past: the line is behind
    } else if (!creepUntilMiddle(-direction, 1200)) {
      creepUntilMiddle(direction, 2400);       // can't see it: try back, then forward
    }
  }
  stopMotors();
  delay(100);
}

// A quick push the opposite way, so the car stops turning right away
// instead of coasting past the line.
void brakeSpin(int direction) {
  drive(-direction * SPIN_SPEED, direction * SPIN_SPEED);
  delay(BRAKE_MS);
  stopMotors();
}

// Turn in tiny steps (on, off, look) until the middle sensor is on the tape.
// Reading the sensor while stopped is more accurate than while spinning.
// Returns true if it found the line before the time ran out.
bool creepUntilMiddle(int direction, unsigned long timeoutMs) {
  unsigned long start = millis();
  while (millis() - start < timeoutMs) {
    if (onBlack(LT_MIDDLE)) return true;
    drive(direction * CREEP_SPEED, -direction * CREEP_SPEED);
    unsigned long pulse = millis();
    while (millis() - pulse < CREEP_ON_MS) {   // stop the moment the middle lands on the tape
      if (onBlack(LT_MIDDLE)) { stopMotors(); return true; }
    }
    stopMotors();
    delay(CREEP_OFF_MS);
  }
  return onBlack(LT_MIDDLE);
}

// =================== Obstacles (from Lab 5 part 2.2) ===================

void checkObstacle() {
  if (millis() - lastSonar < 100) return;      // measure 10 times a second
  lastSonar = millis();
  lastDistance = getDistanceCM();
  if (lastDistance < STOP_CM) {
    stopMotors();
    state = BLOCKED;
    clearSince = 0;
    Serial.println("BLOCKED");
  }
}

void waitForClear() {
  if (millis() - lastSonar < 100) return;
  lastSonar = millis();
  lastDistance = getDistanceCM();
  if (lastDistance > GO_CM) {
    if (clearSince == 0) clearSince = millis();
    if (millis() - clearSince > 1000) {        // clear for a full second
      Serial.println("CLEAR");
      state = FOLLOWING;
      offLineSince = 0;
    }
  } else {
    clearSince = 0;
  }
}

int getDistanceCM() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  long duration = pulseIn(ECHO_PIN, HIGH, 25000);
  if (duration == 0) return 999;               // no echo = nothing in front
  return duration * 0.034 / 2;
}

// =================== Motors (leftsideMove/rightsideMove from Lab 6) ===================
// Positive = forward, negative = backward, 0 = stop.

void drive(int leftSpeed, int rightSpeed) {
  leftsideMove(leftSpeed);
  rightsideMove(rightSpeed);
}

void stopMotors() { drive(0, 0); }

void leftsideMove(int speed) {
  speed = constrain(speed, -255, 255);
  analogWrite(ENA, abs(speed));
  if (speed > 0)      { digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW); }
  else if (speed < 0) { digitalWrite(IN1, LOW);  digitalWrite(IN2, HIGH); }
  else                { digitalWrite(IN1, LOW);  digitalWrite(IN2, LOW); }
}

void rightsideMove(int speed) {
  speed = constrain(speed, -255, 255);
  analogWrite(ENB, abs(speed));
  if (speed > 0)      { digitalWrite(IN3, LOW);  digitalWrite(IN4, HIGH); }
  else if (speed < 0) { digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW); }
  else                { digitalWrite(IN3, LOW);  digitalWrite(IN4, LOW); }
}
