# Code cheat sheet

One page per person to read before the demo. For each file: what it does, and
the few functions that matter, in one sentence each. Where it's the same idea
as our labs, it says so.

## The whole thing in 3 sentences

The laptop page sends requests to the Pi. The Pi picks the next job, plans
the route as letters (S straight, L left, R right, X stop), and sends it to the
Arduino over the USB cable. The Arduino follows the tape, does one letter at
each crossing, and reports back.

## Arduino: delivery_car.ino (the car)

- `leftsideMove` / `rightsideMove` / `drive`: same as Lab 6. Positive speed is
  forward, negative is backward. `drive(left, right)` sets both sides.
- `followLine`: same as Lab 5. Middle sensor on tape: straight. Left sensor:
  turn left. Right sensor: turn right. All three on black: we're at a crossing.
- `atIntersection`: at each crossing, tell the Pi (CROSS) and do the next
  letter: S keep going, L or R turn, X stop and say ARRIVED.
- `spinUntilLine`: how it turns. Spin until it's off the old line, keep
  spinning until a side sensor sees the new line, keep going until the middle
  one is on it, brake. If it stopped a bit short or long, nudge toward
  whichever side sensor sees the line. It uses the sensors, not a timer, so it
  still works when the batteries get weaker.
- `checkObstacle`: Lab 5's ultrasonic math (time x 0.034 / 2 = cm). Under
  15 cm: stop and send BLOCKED. Clear for a second: send CLEAR and go on.
- `searchForLine`: lost the tape? Turn toward where it was last seen, then the
  other way. Only if that fails, send LOST.
- `backUpToCrossing`: when the Pi reroutes, the car drives backward until it's
  on the crossing it just passed, then parks on it.
- `handleMessage`: reads one line from the Pi (GO, STOP, SENS, MOVE, PING) and
  acts on it.

## Pi: planner.py (the map)

- The track is a 3 x 3 grid. Each crossing is (column, row). `STOPS` says
  which crossing is HOME, A, B, C, D.
- `ROADS`: every road you can drive. The one-way road into C only goes one way.
- `shortest_path`: breadth-first search. It checks every crossing 1 road away,
  then 2 roads away, and so on, so the first time it reaches the goal is the
  shortest way. It skips closed roads.
- `plan_route`: turns the path into letters. Same direction as before: S.
  Quarter turn clockwise: R. The other way: L.

## Pi: scheduler.py (the brain)

- `add_request`: a click on the page becomes a Job (stop, priority, time).
- `pick_next`: HIGH first, then the closest stop, then whoever asked first.
  A Normal job waiting 60 s counts as High (aging), so nothing waits forever.
- States: IDLE, MOVING, DELIVERING, RETURNING, plus BLOCKED and LOST.
- `on_car_message`: every line from the car changes the state: ARRIVED means
  DELIVERING (or IDLE back home), BLOCKED, CLEAR, LOST.
- `finish_delivery`: after "Received" or 10 s, go straight to the next job if
  there is one, otherwise drive home.
- `replan`: blocked for 5 s? Close that road for a minute, back up, and plan a
  new route around it. No way around: mark the job not delivered and go home.
- `tick`: runs 5 times a second: resend GO if the car didn't ACK in 2 s, end a
  delivery after 10 s, start the next job, reroute if blocked too long.

## Pi: the small files

- `car_link.py`: opens the USB port (like the Serial Monitor), waits for
  READY, sends lines, and reads every line the car sends.
- `app.py`: starts everything and runs the web page (Flask). The page buttons
  call small URLs like /api/request.
- `speak.py`: text to speech on the Pi. The page also reads the same sentences
  out loud on the laptop (our sound bonus).
- `fake_car.py`: pretends to be the car so we could test without the track.

## 10 questions the professor might ask

1. Why two computers? The Arduino is fast and simple (sensors, motors). The Pi
   has memory and Wi-Fi for the queue, map and web page.
2. How do they talk? USB serial at 9600 baud, one line of text per message.
3. How does the car know where it is? It doesn't. The Pi knows where it
   started and which route it sent, and counts the CROSS messages.
4. How do you find the route? Breadth-first search on the grid, skipping the
   wrong way of the one-way road and any closed road.
5. How do you pick the next job? Priority, then distance, then age, with aging.
6. What are the states? IDLE, MOVING, DELIVERING, RETURNING, plus BLOCKED and
   LOST.
7. How does it detect a crossing? All three line sensors on black. That's why
   every crossing is a full plus sign.
8. How does it turn? It spins until the sensors find the new line, not for a
   set time.
9. What if something is in the way? It stops. If it's still there after 5 s,
   it backs up and takes another route, or goes home if there isn't one.
10. What if a message gets lost? No ACK in 2 s: the Pi sends GO again, up to 3
    times.
