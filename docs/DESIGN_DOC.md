# System Design Document: Delivery Robot

CSCI 3347 Robotics, Final Project, Option 2 (Smart Delivery and Task Scheduling)
Group 3: Landon Pepe, Zachary Caldwell, Rahim Rashid, Malek Aloulou

## 1. Overview

Our robot car delivers items to stops on a taped grid. People request
deliveries from a web page on a laptop. A Raspberry Pi on the car keeps the
requests in a queue, decides which one to do next, plans the route, and sends
it to the car's Arduino over a USB cable. The Arduino follows the tape, turns
at intersections, stops for obstacles, and reports back. The Pi announces each
delivery out loud.

The robot runs on its own once a request is made. Nobody touches it during a
delivery.

## 2. System architecture

There are three parts:

| Part | Hardware | Software | Job |
|---|---|---|---|
| Laptop | any laptop | a web browser | request deliveries, watch status, press "Received" |
| Dispatch station (second computing system) | Raspberry Pi 3 Model B, on the car, on a USB power bank | Python 3 with Flask, pyserial, espeak-ng | job queue, scheduling, route planning, delivery states, web page, speech |
| Robot car | Elegoo Smart Robot Car V3: Arduino Uno, L298N motor driver, 4 DC motors, 3 IR line sensors, HC-SR04 ultrasonic sensor | Arduino C++ | line following, intersection counting, turns, obstacle stop |

How they connect:

- Laptop to Pi: Wi-Fi through a phone hotspot. The laptop opens the Pi's web
  page at http://deliverypi.local:5000.
- Pi to Arduino: a USB cable, used as a serial link at 9600 baud. Each message
  is one line of text.

(Insert the system diagram from the plan page here.)

## 3. The environment

The track is a 3 by 3 grid of black electrical tape on a light surface, with
lines 18 inches apart. The 9 crossings are the places the car can go. Five are
named: HOME (bottom left, where the car starts), Stop A (top left), Stop B
(top right), Stop C (bottom right) and Stop D (center).

Constraints the robot has to handle:

- One-way road: the bottom-right road can only be driven toward C. The planner
  never uses it the other way, so the trip back from C goes around.
- Obstacles: a box can be placed on the track. The car must stop and wait.
- Priority: some requests are HIGH and must jump the queue.
- More requests than the robot can handle at once: they wait in a queue.

Every crossing is a full plus sign (the tape runs 1½ inches past the outer
crossings). That way all three line sensors see black at every crossing,
which is how the car knows it reached one.

## 4. Key design decisions

1. The Pi plans, the Arduino drives. The Arduino is good at fast, timing
   critical work: reading sensors and driving motors many times a second. It
   has only 2 KB of memory and no network. The Pi can hold the queue, run the
   web page and search the map, and Python is easier to write and explain for
   that. So the car only ever holds one route.
2. Routes are sent as letters, one per intersection: S (straight), L (left),
   R (right), X (stop). For example HOME to B is SRSX. This keeps the
   Arduino code small and the messages easy to read while debugging.
3. The car does not know where it is. The Pi tracks the car's position and
   which way it faces, from where it started and the routes it sent.
4. Route planning uses breadth-first search on the grid graph, which finds the
   path with the fewest roads and respects the one-way road.
5. Turns stop on the tape, not on a timer. To turn, the car spins until its
   middle sensor leaves the current line and then finds the next one. This
   keeps working as the batteries drain, unlike fixed turn times.
6. USB cable instead of Bluetooth. A cable is simpler and more reliable than
   pairing a Bluetooth module, and the professor approved it. The car's HC-06
   Bluetooth module had to come off, because it uses the same serial pins
   (D0 and D1) as USB.
7. The web page is served by the Pi, so the laptop needs no setup.

## 5. Behavior

### Delivery states (on the Pi)

| State | Meaning | Goes to |
|---|---|---|
| IDLE | at HOME, nothing to do | MOVING when a job is waiting |
| MOVING | driving to a stop | DELIVERING when the car reports ARRIVED |
| DELIVERING | parked at the stop, announced out loud | the next job, or RETURNING, after "Received" or 10 seconds |
| RETURNING | driving back to HOME | IDLE when the car reports ARRIVED |
| BLOCKED | obstacle in front, car stopped | back to the previous state when it clears |
| LOST | the car lost the tape | IDLE after someone puts it back at HOME |

If more jobs are waiting after a delivery, the car goes straight to the next
stop instead of driving home first. This saves trips.

### Scheduling

The next job is picked by:

1. Priority: HIGH before NORMAL.
2. Aging: a NORMAL job that has waited 60 seconds counts as HIGH, so it can't
   wait forever.
3. Distance: among equal priority, the stop with the shortest route from where
   the car is now.
4. Age: if still tied, the request that came first.

### Messages between the Pi and the car

| From | Message | Meaning |
|---|---|---|
| car | READY | just started |
| Pi | GO,7,SRSX | job 7, drive this route |
| car | ACK,7 | got it |
| car | CROSS,7,2 | passed intersection 2 |
| car | ARRIVED,7 | at the end of the route |
| car | BLOCKED / CLEAR | obstacle in front / gone |
| car | LOST,7 | lost the tape and stopped |
| Pi | STOP | emergency stop |
| Pi | SENS | send sensor readings (for the web page) |
| Pi | MOVE,F,400 | short test move (only when not on a job) |

If the car doesn't answer GO with ACK within 2 seconds, the Pi sends it again,
up to 3 times. The Pi logs every message with a time, which is our completion
tracking.

### On the car

- Line following (from our Lab 5): middle sensor on the tape, drive straight;
  left sensor on it, turn left; right sensor, turn right.
- All three sensors on black: an intersection. Report CROSS and do the next
  route letter.
- Ultrasonic sensor checked 10 times a second. Closer than 15 cm (6 in): stop and send
  BLOCKED. Clear (over 20 cm, 8 in) for a full second: send CLEAR and keep going.
- No sensor on the tape for 0.6 seconds: stop and send LOST.

### Human-robot interaction

- Requests: pick a stop and Normal or High on the web page. Several can be
  queued.
- Feedback: the page shows the car's state, its route with progress, the
  queue in run order, finished deliveries with times, live sensor readings,
  and a log. The Pi also speaks: "Delivering to stop B", "Delivery for stop B
  has arrived", "Obstacle ahead".
- Controls: "Received", "Emergency stop", "Car is back at HOME", and test-drive
  buttons for setup.

Sound is our bonus feature: the announcements are spoken through the Pi's
audio jack when a speaker is plugged in, and the web page reads the same
announcements out loud through the laptop's speakers (press "Sound on").

## 6. Code

| File | What it does |
|---|---|
| arduino/delivery_car/delivery_car.ino | the car program |
| pi/app.py | starts everything, serves the web page |
| pi/scheduler.py | queue, scheduling, delivery states |
| pi/planner.py | track map, BFS route planning, route letters |
| pi/car_link.py | USB serial link to the Arduino |
| pi/speak.py | spoken announcements |
| pi/fake_car.py | pretend car for testing without the track |
| pi/templates/index.html | the web page |
