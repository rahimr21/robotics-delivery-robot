# Reflection: Delivery Robot

CSCI 3347 Robotics, Final Project, Group 3

Draft. The one line marked FILL IN is for the demo on Dec 10. Change
anything so it sounds like us.

## Challenges

- Getting the Pi online. Our first Raspberry Pi (a 3 Model A+) kept failing to
  join the phone hotspot, and one SD card stopped working completely. We
  re-flashed cards, checked the Wi-Fi settings, and tried Ethernet. The real
  cause was power: the Pi's own check (`vcgencmd get_throttled`) showed
  under-voltage. Low power makes Wi-Fi drop and can corrupt SD cards. We moved
  to a Raspberry Pi 3 Model B and a stronger power source.
- The Bluetooth module and the USB cable use the same serial pins (D0 and D1)
  on the Arduino, so the Bluetooth module had to come off for the USB link to
  work.
- Uploading new Arduino code meant moving the USB cable from the Pi to a
  laptop and back. We fixed this by installing avrdude on the Pi and writing a
  script that sends the compiled program to the Pi over Wi-Fi and uploads it
  from there.
- Corners didn't trigger intersection detection at first, because at a corner
  only two of the three sensors are on tape. We extended every tape line 1½ inches
  past the outer crossings so every crossing is a full plus sign.
- Turning at intersections. Our first turn stopped the motors when the middle
  sensor saw the new line, but the car slid past it and got lost. We added an
  early warning (the side sensor sees the line first) and a brake. Then a
  correction step using very short motor pulses made the car jitter in place,
  because the motors need a real push to start moving. We changed it to keep
  spinning smoothly until the middle sensor is on the line, brake, and only
  nudge back with stronger pulses if it slid past.
- Corners again: coming into A from the right, the car drove straight past
  it, because A was missing its short stub on the top side. Every crossing
  needs tape on all four sides.
- The ultrasonic sensor stops the car for anything within 15 cm (6 in): a wall past
  the edge of the track, a bag, or our own feet. We kept the area around the
  track clear.
- Dead car batteries: the car stopped moving completely while the Arduino
  still answered over USB. Weak batteries also made turns less reliable.
- Starting direction: after the Pi restarts, it assumes the car is at HOME
  facing up. Once the car was really facing down, so every turn went the wrong
  way. Now we always put the car at HOME facing up and press "Car is back at
  HOME" after a restart, and we check that only the middle sensor is on the
  tape before starting.
- We built rerouting (if blocked for 5 seconds, back up and take another
  road), but backing up without following the line wasn't reliable on our
  track: once it reversed past the crossing and the Pi lost track of where it
  was. It wasn't required for Option 2, so we took it out and kept the simple
  behavior: stop, wait, continue when clear.

## Lessons learned

- Splitting the work between two computers works well when each does what
  it's good at: the Arduino for fast sensor and motor control, the Pi for
  memory, planning and networking.
- A simple text protocol over serial is easy to debug, because you can read
  every message.
- Building a pretend car let us test the scheduler and web page before the
  track existed.
- Check power first. Most of our Pi problems came from not enough power, not
  from software.
- Using sensors to finish a turn (spin until the tape is found) is more
  reliable than timing it.

## Potential improvements

- Replan around obstacles: if the car stays BLOCKED, mark that road as closed
  and send a new route the other way, instead of waiting (see challenges: we
  tried it).
- Wheel encoders or a gyro for more accurate turns.
- Let the car carry several deliveries in one trip and plan the best order.
- A physical button at each stop for "Received".
- Use more than one robot, with the Pi coordinating them.
- Make backing up follow the line (for example with sensors at the back) so
  rerouting is reliable.
- Let the car check its own position, for example a colored marker at each
  stop, so a wrong starting direction can't confuse it.
- FILL IN: anything from the demo.

## Resources used

Hardware
- Elegoo Smart Robot Car Kit V3 (Arduino Uno, L298N motor driver, line
  tracking module, HC-SR04 ultrasonic sensor), and the course wire connection
  table
- Raspberry Pi 3 Model B (first tried a Raspberry Pi 3 Model A+)
- USB power bank, phone hotspot, black electrical tape, poster boards

Software and libraries
- Arduino IDE and arduino-cli, Arduino AVR core
- avrdude (uploading to the Arduino from the Pi)
- Raspberry Pi OS Lite (32-bit) and Raspberry Pi Imager
- Python 3, Flask (web server), pyserial (serial link)
- espeak-ng and aplay (text to speech)
- systemd (starting the app at boot), NetworkManager / nmcli (Wi-Fi)
- Git and GitHub

Course material
- Our own Lab 5 (line following, obstacle stop) and Lab 6 (chassisMove and
  side motor functions) code
- Robot Car lab handouts and the Elegoo wire connection table from the course
  Drive
- Final project description from Prof. Biswas

AI tools
- Claude (Anthropic), used to plan the system, write and explain code, set
  up the Raspberry Pi over SSH, debug the Wi-Fi and power problems, and draft
  this document. Every team member reviewed the code and can explain it.

Documentation
- Raspberry Pi documentation (headless setup, power requirements)
- Flask and pyserial documentation
