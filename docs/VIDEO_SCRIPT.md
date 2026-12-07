# Video plan

The handout asks the video to explain: system overview, setup, logic and
interaction between components, and the final demonstration. Aim for about 5
to 7 minutes. Each person talks about the part they own.

## 1. System overview (about 1 minute)

Shot: the whole track with the car on HOME, then the laptop page.

Say: what Option 2 is. A Raspberry Pi on the car takes delivery requests from a
web page, picks the next one, plans the route and tells the Arduino how to
drive it. The Arduino follows the tape and stops for obstacles. Point to the
laptop, the Pi and the Arduino.

## 2. Setup (about 1 minute)

Shots: close-up of the Pi and power bank on the car, the USB cable to the
Arduino, the line sensors under the car, the ultrasonic sensor, the tape grid
with HOME and stops A to D, the one-way road.

Say: the parts, why the Bluetooth module is off (same pins as USB), the 3 by
3 grid, why every crossing is a plus sign, the phone hotspot.

## 3. Logic and interaction (2 to 3 minutes)

Shots: screen recording of the web page and the log, plus the code in an
editor. Zoom in on the parts being explained.

- Request flow: click a stop, the job appears in the queue, the Pi plans the
  route (show the route letters, like SRSX), the car ACKs and drives.
- Route planning: BFS on the grid and the one-way road (planner.py).
- Scheduling: priority, aging, and distance (scheduler.py, pick_next).
- States: IDLE, MOVING, DELIVERING, RETURNING, BLOCKED (show the page change).
- The messages on the cable (show the log).
- The car: line following and intersection counting (delivery_car.ino,
  followLine and atIntersection), turning until the tape is found.

## 4. Final demonstration (about 2 minutes, one take, nobody touches the car)

1. Car on HOME. Queue three requests: C (Normal), A (Normal), then B (High).
2. Show B going first, then the others. Let the speaker be heard at each stop.
3. During one trip, put the box on the line. Show BLOCKED on the page and the
   car waiting, take the box away, show it continue.
4. Show the car going home when the queue is empty, and the finished list on
   the page with times.

Tips: film the track from above if you can (a phone on a chair or a shelf),
and record the laptop screen at the same time so you can show both side by
side.
