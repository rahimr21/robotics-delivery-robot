# Setup notes

How our hardware is set up, so anyone on the team can get back to a working state.

## Raspberry Pi (the "second computing system")

| | |
|---|---|
| Board | Raspberry Pi 3 Model A+ (512 MB RAM, one USB-A port, headphone jack) |
| OS | Raspberry Pi OS Lite 32-bit, version 13 "Trixie", flashed with Raspberry Pi Imager. The first SD card died on Dec 3, so it was re-flashed on a new card. |
| Hostname | `deliverypi` (reachable as `deliverypi.local`) |
| User | `rahim` (SSH login uses Rahim's Mac SSH key, no password) |
| Network | Rahim's phone hotspot. The Pi got `10.245.122.233` on Dec 1, but the address can change. |
| Installed | `python3-flask` (web page), `python3-serial` (USB link to the Arduino), `espeak-ng` (speech). `./setup_pi.sh` installs these, copies the code, and makes the app start at power-on. |

Log in from Rahim's Mac (laptop and Pi both on the hotspot):

```bash
ssh -i ~/.ssh/id_ed25519_bc rahim@deliverypi.local
```

If `deliverypi.local` doesn't resolve, find the Pi's address in the phone's hotspot device list (or ask Claude to scan for it) and use that instead.

Say something out loud (speaker or earbuds in the Pi's headphone jack):

```bash
espeak-ng -s 150 "Delivery for stop B has arrived" --stdout | aplay -q -D plughw:0,0
```

Re-doing a Pi from scratch: flash the card with the settings above, boot it, then run `./setup_pi.sh` from the repo folder (asks for the Pi password once).

Power: micro USB, 5 V. Don't pull the power while the green light flickers; cheap cards die that way. On the car it gets its own USB power bank, separate from the car's motor batteries.

## Arduino car

- Elegoo Smart Robot Car V3, Arduino Uno, L298N motor driver.
- **Unplug the HC-06 Bluetooth module.** It uses pins D0/D1, the same serial lines as the USB cable to the Pi.
- Pins: motors ENA 5, ENB 6, IN1 7, IN2 8, IN3 9, IN4 11; line sensors L D2, M D4, R D10; ultrasonic Trig A5, Echo A4; servo D3.
- Upload from Rahim's Mac with the Arduino IDE (or its built-in `arduino-cli`), board "Arduino Uno".

### First test: `arduino/hw_test`

Prints the 3 line sensors and the ultrasonic distance 4 times a second, and runs the motors on one-letter commands. Put the car on a box so the wheels spin in the air, open the Serial Monitor at 9600 baud with "Newline", then type `f`, `b`, `l`, `r`, `s`, or `PING` (answers `PONG`).
