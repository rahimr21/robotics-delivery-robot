# Delivery Robot (Robotics final project, group 3)

Option 2: Smart Delivery and Task Scheduling. Landon, Zach, Rahim, Malek.

A Raspberry Pi rides on the robot car and is the brain. It keeps a queue of
delivery requests, picks the next one, plans the route on our tape track, and
sends the route to the Arduino over the USB cable. The Arduino follows the
tape and does the turns. We control it from a web page on a laptop.

Demo: Thu Dec 10. Submit (design doc, reflection, video): Fri Dec 11.
Team plan page: https://claude.ai/artifact/1DkeXnpyc4b1ahKzjstDRN

To understand the code for the professor's questions, read
[docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

## Running it (demo day)

1. Turn on a phone hotspot the Pi knows (see "Wi-Fi" below).
2. Car: Bluetooth module unplugged, USB cable from the Arduino into the Pi,
   car battery switch on. Put the car on HOME facing up (north), with its
   wheels on the crossing.
3. Power the Pi from its power bank. Wait about 90 seconds. Don't unplug the
   Pi while its green light is flickering.
4. Put the laptop on the same hotspot and open http://deliverypi.local:5000
5. Click a stop (A to D), pick Normal or High. Press "Received" when the car
   arrives, or it leaves by itself after 10 seconds.

The app starts by itself when the Pi turns on. If the page says
PRETEND CAR, the Pi can't see the Arduino: check the USB cable.

If deliverypi.local doesn't load, look in the phone's hotspot settings for the
Pi's address and open http://THAT-ADDRESS:5000 instead.

Buttons on the page: "Emergency stop" stops the car. "Car is back at HOME"
tells the Pi you put the car back at HOME facing north (use it after the car
gets lost or after an emergency stop).

## The track

A 3 x 3 grid of black electrical tape on white boards or paper, lines about
18 inches apart. Every intersection must be a full plus sign (+), even at
corners and edges: add a short 1½ inch stub of tape where no road continues. The
car only knows it's at an intersection when all three line sensors see black.

```
 A ------ + ------ B
 |        |        |
 + ------ D ------ +
 |        |        |
HOME ---- + -----> C     (one-way: you can only drive into C on the bottom road)
```

A box on the track tests obstacle stopping.

The page also has a Test drive pad (arrow keys work too) for short moves when
the robot is IDLE or LOST, Live robot readings (the 3 line sensors, the
distance ahead, and when the car last answered), and Pi and connection stats
(car link, the Pi's Wi-Fi and signal, address, CPU temperature, uptime).

## Changing the car (Arduino) code

Edit [arduino/delivery_car/delivery_car.ino](arduino/delivery_car/delivery_car.ino),
then from this folder, on a laptop on the same hotspot as the Pi:

```bash
./flash_car.sh
```

It compiles on the laptop, sends the program to the Pi over Wi-Fi, and the Pi
uploads it into the Arduino through the USB cable that's already plugged in.
No cable swapping. (Or upload the usual way: Arduino IDE, board "Arduino Uno",
cable from the car to your laptop.) The Bluetooth module stays unplugged: it
uses the same pins as USB.

## Power

The Pi needs 5 V and at least 2.5 A: the official Raspberry Pi charger, a
wall charger rated 2.4 A or more with a short cable, or the 2.4 A port of a
power bank. Too little power makes Wi-Fi drop and corrupts SD cards. To
check, run `vcgencmd get_throttled` on the Pi: 0x0 is healthy, an odd number
at the end means under-voltage right now. Keep the car's battery switch on so
the Arduino doesn't draw its power from the Pi.

The numbers to tune on the real track are at the top of that file: speeds,
NUDGE_MS (how far the car rolls onto a crossing before turning), STOP_CM (how
close an obstacle can get), and BLACK (what the sensors read over tape).

[arduino/hw_test](arduino/hw_test) is a simple test program: it prints the
sensors and spins the wheels on one-letter commands in the Serial Monitor.

## Changing the Pi code

The Pi code is in [pi/](pi). After changing it, run `./setup_pi.sh` from this
folder on a laptop that's on the hotspot. It copies the code to the Pi and
restarts the app.

The Pi only lets in laptops whose SSH key it knows. To get access, put your
public key in [keys/](keys) as yourname.pub (see the note in that folder),
push it, and have someone with access run `./setup_pi.sh` once.

Setup details (how the Pi was flashed, pins, packages): [SETUP.md](SETUP.md).

## Wi-Fi

The Pi remembers several hotspots and joins whichever is nearby. To add one,
from a laptop with access:

```bash
ssh -t rahim@deliverypi.local bash delivery/add_wifi.sh
```

It asks for the hotspot name and password and saves them on the Pi only.
Phone hotspot tips: use 2.4 GHz ("Maximize Compatibility" on iPhone) and
WPA2 security on Android.

## Files

| File | What it does |
|---|---|
| arduino/delivery_car | The car program: follows tape, counts intersections, turns, stops for obstacles, talks to the Pi |
| arduino/hw_test | Simple test of the motors and sensors |
| pi/app.py | Starts everything and serves the web page |
| pi/scheduler.py | The queue, picking the next job, the delivery states |
| pi/planner.py | The track map and shortest-path route planning |
| pi/car_link.py | Talks to the Arduino over the USB cable |
| pi/fake_car.py | A pretend car for testing without the track |
| pi/speak.py | Says things out loud (+2 sound bonus) |
| pi/templates/index.html | The web page |
| pi/delivery.service | Makes the app start when the Pi turns on |
| pi/add_wifi.sh | Adds a hotspot to the Pi |
| setup_pi.sh | Sets up or updates the Pi in one command |
| flash_car.sh | Uploads the car program to the Arduino through the Pi, over Wi-Fi |
