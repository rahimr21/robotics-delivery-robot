# Video narration

Each person records their own part on their phone (Voice Memos is fine).
Read it like you're explaining it to a friend; change any words so it sounds
like you. Quiet room, phone about a hand's length from your mouth.

Name the files like `1_landon.m4a`, `2_rahim.m4a` and so on, and AirDrop them
to Rahim's Mac. Rahim puts them in the `video/raw` folder with the footage.

About 4 to 5 minutes in total.

## Part 1: Overview (Landon, about 40 seconds)

Over: the whole track, then the car.

"This is our project for Option 2, a smart delivery robot. You request a
delivery from a web page on a laptop, and the robot drives itself to that
stop on our tape track, tells you it arrived, and then goes to the next
request or back home. There are three parts: the laptop, a Raspberry Pi
that rides on the car and acts as the brain, and the car's Arduino, which
does the driving. The Pi is our second computing system, and it talks to the
Arduino over a USB cable."

## Part 2: Setup (Landon, about 40 seconds)

Over: close-ups of the Pi, the cable, the sensors, the track labels.

"The car is the Elegoo kit from our labs. Underneath it has three line
sensors and on the front an ultrasonic sensor. We took the Bluetooth module
off, because it uses the same serial pins as the USB cable. The track is a 3
by 3 grid of black tape with HOME and stops A, B, C and D. Every crossing is
a full plus sign, so all three sensors see black there, and that's how the
car knows it reached a crossing. The bottom road into C is one-way."

## Part 3: The web page and scheduling (Rahim, about 50 seconds)

Over: the screen recording of the page.

"This is the page the Pi serves. You pick a stop and Normal or High
priority. Requests go into a queue on the Pi. The Pi always picks High
priority first, then the closest stop, then whoever asked first. A Normal
request that waits more than a minute counts as High, so nothing waits
forever. The page shows the robot's state: idle, moving, delivering,
returning, or blocked. It also shows the queue, finished deliveries, live
sensor readings and a log of every message."

## Part 4: Routes and messages (Zach, about 50 seconds)

Over: the screen recording, zoomed on the route letters and the log, then
planner.py.

"The Pi has the track stored as a grid. To send the car somewhere it finds
the shortest path with breadth-first search, and it never uses the one-way
road the wrong way. It turns that path into one letter per crossing: S for
straight, L for left, R for right, X for stop. For example HOME to B is
SRSX. The Pi sends that to the car as one line of text, like GO,7,SRSX. The
car answers with ACK, reports each crossing it passes, and says ARRIVED at
the end. If the car doesn't answer, the Pi sends it again."

## Part 5: How the car drives (Malek, about 50 seconds)

Over: the car driving, then delivery_car.ino.

"The car follows the tape the same way as our Lab 5: middle sensor on the
tape means go straight, left sensor means turn left, right sensor means turn
right. When all three see black, it's at a crossing, so it does the next
letter. To turn, it spins until its sensors find the new line instead of
turning for a fixed time, so it still works when the batteries get weaker.
The ultrasonic sensor checks 10 times a second, and if something is closer
than 15 centimeters the car stops and tells the Pi it's blocked. When the
path is clear it keeps going."

## Part 6: Demo (everyone, or no voice)

Over: the main take, side by side with the screen.

"Now the full demo. We ask for C. While the car is driving, we add A, then B
as High priority. B goes before A even though A was asked for first. On the
way to B something is in the way, so the car stops and waits, and then
continues. After A the queue is empty, so it drives back home."

The robot's own announcements play here too ("Delivering to stop C",
"Delivery for stop C has arrived", and so on).

## What Rahim needs on the Mac (in `video/raw`)

1. The main take, filmed from the floor (phone video).
2. The screen recording of the page from the same take.
3. Short clips: the car up close, the Pi and cable, the sensors underneath,
   the track with its labels. 5 to 10 seconds each is plenty.
4. The 5 voice files above.
