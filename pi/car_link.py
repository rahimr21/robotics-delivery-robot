"""car_link.py - talks to the Arduino over the USB cable.

The Arduino shows up on the Pi as a serial port (usually /dev/ttyACM0).
We send one line of text per message (e.g. "GO,7,SRSX\n") and a background
thread reads every line the car sends back and hands it to the scheduler.

Opening the port restarts the Arduino (normal for Uno boards), so we wait
for its "READY" line before sending anything.
"""

import glob
import threading
import time

import serial   # the pyserial package


def find_port():
    ports = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*") + glob.glob("/dev/cu.usbmodem*"))
    if not ports:
        raise RuntimeError("No Arduino found. Is the USB cable plugged into the Pi?")
    return ports[0]


class CarLink:
    def __init__(self, on_message, port=None):
        self.on_message = on_message
        self.port = port or find_port()
        self.ser = serial.Serial(self.port, 9600, timeout=0.5)
        self.write_lock = threading.Lock()
        self.wait_for_ready()
        threading.Thread(target=self.read_forever, daemon=True).start()

    def wait_for_ready(self, seconds=6):
        end = time.time() + seconds
        while time.time() < end:
            line = self.ser.readline().decode(errors="ignore").strip()
            if line == "READY":
                print(f"car ready on {self.port}")
                return
        print("car did not say READY, continuing anyway")

    def send(self, line):
        with self.write_lock:
            self.ser.write((line + "\n").encode())
        if line != "SENS":                 # asked twice a second, too noisy to print
            print(f"-> car: {line}")

    def read_forever(self):
        while True:
            line = self.ser.readline().decode(errors="ignore").strip()
            if line:
                if not line.startswith("SENS"):
                    print(f"<- car: {line}")
                self.on_message(line)
