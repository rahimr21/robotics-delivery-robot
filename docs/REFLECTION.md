# Reflection: Delivery Robot

CSCI 3347 Robotics, Final Project, Group 3

Draft. Lines marked FILL IN need what actually happened during testing and
the demo. Change anything so it sounds like us.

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
  only two of the three sensors are on tape. We extended every tape line 4 cm
  past the outer crossings so every crossing is a full plus sign.
- Turning at intersections. Our first turn stopped the motors when the middle
  sensor saw the new line, but the car slid past it and got lost. We added an
  early warning (the side sensor sees the line first) and a brake. Then a
  correction step using very short motor pulses made the car jitter in place,
  because the motors need a real push to start moving. We changed it to keep
  spinning smoothly until the middle sensor is on the line, brake, and only
  nudge back with stronger pulses if it slid past.
- FILL IN: anything else that broke during practice runs.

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
  and send a new route the other way, instead of waiting.
- Wheel encoders or a gyro for more accurate turns.
- Let the car carry several deliveries in one trip and plan the best order.
- A physical button at each stop for "Received".
- Use more than one robot, with the Pi coordinating them.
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
