"""fake_car.py - pretends to be the car, so we can test without the track.

It answers exactly like the real Arduino program: ACK when it gets a route,
CROSS at each intersection (one per second), ARRIVED at the end.
Run the app with --fake to use it.
"""

import threading
import time


class FakeCar:
    SECONDS_PER_CROSSING = 1.0

    def __init__(self, on_message):
        self.on_message = on_message
        self.trip = 0                      # bumps on every GO/STOP so an old trip stops
        threading.Timer(0.5, on_message, args=("READY",)).start()

    def reply(self, line):
        # Answer from another thread, like the real car does, so the scheduler
        # never waits on itself.
        threading.Thread(target=self.on_message, args=(line,), daemon=True).start()

    def send(self, line):
        if line == "SENS":                 # pretend: all sensors on the floor, nothing in front
            self.reply("SENS,1,1,1,999,0")
            return
        print(f"-> fake car: {line}")
        if line.startswith("MOVE,"):
            self.reply("MOVED")
        elif line.startswith("GO,"):
            _, job, route = line.split(",", 2)
            self.trip += 1
            threading.Thread(target=self.drive, args=(self.trip, job, route), daemon=True).start()
        elif line == "STOP":
            self.trip += 1
            self.reply("STOPPED")
        elif line == "PING":
            self.reply("PONG")

    def drive(self, trip, job, route):
        self.on_message(f"ACK,{job}")
        crossings = 0
        for letter in route:
            if letter in "rlB":
                time.sleep(0.5)            # spinning in place
                continue
            time.sleep(self.SECONDS_PER_CROSSING)
            if trip != self.trip:
                return                     # a new command replaced this trip
            crossings += 1
            self.on_message(f"CROSS,{job},{crossings}")
        self.on_message(f"ARRIVED,{job}")
