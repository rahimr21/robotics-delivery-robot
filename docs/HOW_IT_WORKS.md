# How it works (study guide)

The professor will ask each of us about the code. Read this, then open each
file and follow along. The comments in the files say the same things in more
detail.

## The big picture

There are three devices:

- The laptop only shows a web page. No code of ours runs on it.
- The Raspberry Pi is the brain. It runs our Python program (app.py). It
  keeps the job queue, decides which job is next, plans routes, and tracks
  what state the delivery is in.
- The Arduino on the car only drives. It follows tape, counts intersections,
  turns when told, and stops for obstacles.

The laptop talks to the Pi over Wi-Fi (a phone hotspot). The Pi talks to the
Arduino over the USB cable, one line of text per message, at 9600 baud.

Why split it like this: the Arduino is good at fast, simple, timing-critical
work (reading sensors and driving motors many times a second). The Pi is good
at things that need memory and decisions (a queue, a map, a web server), and
Python is easier for that.

## The messages on the cable

| Who sends it | Message | Meaning |
|---|---|---|
| car | READY | the Arduino just started |
| Pi | PING / car: PONG | "are you there?" / "yes" |
| Pi | GO,7,SRSX | job 7, drive this route |
| car | ACK,7 | got it |
| car | CROSS,7,2 | passed intersection number 2 |
| car | ARRIVED,7 | at the end of the route |
| car | BLOCKED / CLEAR | obstacle in front / it's gone |
| car | LOST,7 | lost the tape, stopped |
| Pi | STOP | emergency stop |
| Pi | SENS / car: SENS,1,0,1,32,0 | "send your sensors": left, middle, right raw readings, distance in cm, and what black tape reads as. The Pi asks twice a second for the web page |
| Pi | MOVE,F,400 / car: MOVED | test drive: forward (F), back (B), spin left (L) or right (R) for 400 ms. Only allowed when the car isn't on a job |

If the car doesn't send ACK within 2 seconds, the Pi sends GO again (up to 3
times). The Pi logs every message with the time. That log is our completion
tracking.

## Route letters

The car doesn't know the map. The Pi sends one letter per intersection:
S straight, L left, R right, X stop. Small r or l at the start mean "spin in
place to the next tape line" before driving off. Example: HOME to B is SRSX:
straight past the first crossing, right at A, straight, stop at B.

## Arduino: delivery_car.ino

- loop() runs over and over: read messages from the Pi, then if we're driving,
  check for obstacles and follow the line.
- followLine() is our Lab 5 logic. Middle sensor on the tape: go straight.
  Left sensor on it: turn left. Right sensor: turn right. All three on black:
  we're on an intersection, so do the next route letter (atIntersection()).
- atIntersection() reports CROSS, takes the next letter, and goes straight,
  turns, or stops (X, then ARRIVED).
- spinUntilLine() turns in place in 4 steps, using the sensors instead of a
  timer (so it still works as the batteries drain):
  1. Spin for a moment, then until all three sensors are off the line it was
     on. Otherwise the old line could pass under the middle sensor and look
     like the new one.
  2. Keep spinning until the leading side sensor (the right one when turning
     right) touches the new line. That's the early warning.
  3. Keep spinning until the middle sensor is on the line, then brake (a very
     short push the other way so it doesn't coast past).
  4. If the middle sensor still isn't on the line, look at the side sensors.
     Line under the leading one: it stopped short, so nudge forward. Line under
     the trailing one: it slid past, so nudge back. The nudges are short,
     strong motor pulses that stop the moment the middle sensor lands on it.
  This took several tries on the real track. The first version overshot, the
  second jittered because short pulses don't move the motors, the third
  sometimes stopped on the line it started on.
- Before turning, the car rolls forward a little (NUDGE_MS) so its wheels sit
  on the crossing. Then it spins around the crossing's center.
- checkObstacle() uses the ultrasonic sensor 10 times a second (Lab 5 math:
  time x 0.034 / 2 = cm). Under 15 cm (6 in): stop and send BLOCKED. It only goes
  again after the path is clear (over 20 cm, 8 in) for a full second, so it doesn't
  jitter.
- If no sensor sees tape for 0.6 s, the car searches before giving up
  (searchForLine): it turns toward the side it last saw the tape on, then
  sweeps the other way, and keeps following if it finds it. Only if the line
  isn't close does it stop and send LOST.
- leftsideMove / rightsideMove are from Lab 6: positive speed is forward,
  negative is backward. The right side's wires are flipped, so its HIGH/LOW
  are the other way round.

## Pi: planner.py (route planning)

- The track is a 3 x 3 grid. Each crossing is a node named (column, row).
- ROADS is every road you're allowed to drive. The one-way road into C is only
  allowed in one direction.
- shortest_path() is breadth-first search (BFS). It explores roads one step at
  a time from the start, so the first time it reaches the goal is the path
  with the fewest roads.
- plan_route() turns the path into letters. At each intersection it compares
  the direction we came in with the direction we leave: same is S, a
  clockwise quarter turn is R, the other way is L.
- spin_letters() handles the start, when the car is parked facing the wrong
  way. It counts how many tape lines the car will pass while spinning each way
  and picks the shorter one.

## Pi: scheduler.py (the brain)

- Every request becomes a Job with a stop, a priority (HIGH or NORMAL), and a
  time it was made.
- pick_next() chooses the next job: HIGH before NORMAL, then the stop that is
  the shortest drive from where the car is now, then whoever asked first.
- Aging: a NORMAL job that waited 60 seconds counts as HIGH, so a job can't
  wait forever behind a stream of HIGH ones.
- States: IDLE, MOVING, DELIVERING, RETURNING, plus BLOCKED and LOST.
  IDLE + a job in the queue: start it (MOVING). ARRIVED while MOVING:
  DELIVERING (it announces it and waits for "Received", or 10 seconds).
  After delivering: if more jobs wait, go straight to the next one (saves a
  trip home), otherwise drive home (RETURNING). ARRIVED while RETURNING: IDLE.
- tick() runs 5 times a second: resend GO if there was no ACK, end a delivery
  after 10 seconds, start the next job when idle.
- A lock (threading.Lock) protects the queue, because web requests and car
  messages arrive on different threads at the same time.

## Pi: the rest

- app.py: starts the car link (or the pretend car if no Arduino is plugged
  in), the scheduler, a loop that calls tick(), and the Flask web server. The
  web page calls a few small URLs: /api/status (everything the page shows, once
  a second), /api/request, /api/received, /api/stop, /api/reset.
- car_link.py: opens the USB serial port with pyserial, waits for READY
  (opening the port restarts the Arduino), sends lines, and has a background
  thread that reads every line from the car and gives it to the scheduler.
- fake_car.py: answers like the real car (ACK, CROSS every second, ARRIVED) so
  we could build and test the Pi side before the track existed.
- speak.py: espeak-ng turns text into speech, aplay plays it on the headphone
  jack. It runs in the background so the program never waits on it. This is
  our sound bonus.
- delivery.service: a systemd service, which is how Linux runs a program at
  startup and restarts it if it crashes.

## Questions the professor might ask

- Why is the queue on the Pi and not the Arduino? The Arduino has 2 KB of
  memory and no network. The Pi can hold the queue, run the web page, and plan
  routes, and the car stays simple: one route at a time.
- How does the car know where it is? It doesn't. The Pi tracks it: it knows
  where the car started, which way it faced, and the route it sent, so after
  ARRIVED it knows the new spot and heading.
- What happens if a message is lost? No ACK in 2 seconds means the Pi resends
  GO, up to 3 times, then marks the car as not answering.
- What if there's an obstacle? The car stops and sends BLOCKED. The Pi shows
  BLOCKED and says it out loud. When the path is clear for a second the car
  sends CLEAR and keeps going.
- How do you pick the next job? Priority, then distance, then age, with aging
  so NORMAL jobs don't starve.
- How do you plan the route? BFS on the grid graph, skipping the wrong way of
  the one-way road, then convert the path into turn letters.
- What's the baud rate and why does the Pi wait for READY? 9600. Opening the
  serial port resets an Uno, so anything sent before READY would be lost.
