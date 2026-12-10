# Delivery Robot

Final project for CSCI 3347 Robotics (Option 2, Smart Delivery and Task Scheduling).
Group 3: Landon Pepe, Zachary Caldwell, Rahim Rashid, Malek Aloulou.

A robot car delivers to stops on a tape track. A Raspberry Pi rides on the car
and does the thinking: it keeps a list of delivery requests, decides which one
to do next, plans the route, and sends it to the Arduino over a USB cable. The
Arduino follows the tape, turns at crossings and stops if something is in the
way. You send requests from a web page on a laptop.

The track is a 3 x 3 grid of black tape with crossings 18 inches apart:

```
 A ------ + ------ B
 |        |        |
 + ------ D ------ +
 |        |        |
HOME ---- + -----> C     (one-way into C)
```

## What's in here

- `arduino/delivery_car` - the car code (line following, turns, obstacle stop)
- `arduino/hw_test` - a small program to test the motors and sensors
- `pi/` - the Pi code: web page, request queue, scheduling, route planning, and the USB link to the car
- `setup_pi.sh` - installs our code on the Pi
- `flash_car.sh` - uploads the car code through the Pi over Wi-Fi
- `docs/` - design doc, reflection, setup guide and notes

## How to run it

1. Put the car on HOME facing up, with the USB cable from the Arduino to the Pi.
2. Turn on the car battery and the Pi. Wait about 90 seconds.
3. On a laptop on the same hotspot, open http://deliverypi.local:5000
4. Click a stop and pick Normal or High.

The full setup steps are in the [setup guide](docs/final/Delivery%20Robot%20-%20Setup%20Guide.pdf).
How the code works is explained in [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).
