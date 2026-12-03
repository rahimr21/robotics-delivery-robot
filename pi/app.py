"""app.py - starts everything and serves the web page for the laptop.

Run on the Pi:
    python3 app.py           (real car on the USB cable)
    python3 app.py --fake    (pretend car, for testing without the track)

Then on the laptop (same hotspot) open:  http://deliverypi.local:5000

The web page only talks to these small URLs ("API"):
    GET  /api/status     everything the page shows, as JSON, polled every second
    POST /api/request    {"stop": "B", "priority": "HIGH"} -> new delivery request
    POST /api/received   the person at the stop pressed "Received"
    POST /api/stop       emergency stop
    POST /api/reset      the car was put back at HOME facing north
"""

import sys
import threading
import time

from flask import Flask, jsonify, render_template, request

from scheduler import Scheduler
from speak import speak

app = Flask(__name__)
scheduler = None


@app.get("/")
def page():
    return render_template("index.html")


@app.get("/api/status")
def status():
    return jsonify(scheduler.status())


@app.post("/api/request")
def new_request():
    data = request.get_json(force=True)
    try:
        job_id = scheduler.add_request(data.get("stop"), data.get("priority", "NORMAL"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"id": job_id})


@app.post("/api/received")
def received():
    scheduler.received()
    return jsonify({"ok": True})


@app.post("/api/stop")
def stop():
    scheduler.emergency_stop()
    return jsonify({"ok": True})


@app.post("/api/reset")
def reset():
    scheduler.reset_to_home()
    return jsonify({"ok": True})


def main():
    global scheduler
    fake = "--fake" in sys.argv

    # The car and the scheduler need each other: the car hands every line it
    # receives to the scheduler, and the scheduler sends commands to the car.
    def on_message(line):
        if scheduler:
            scheduler.on_car_message(line)

    car_kind = "pretend"
    if not fake:
        try:
            from car_link import CarLink
            car = CarLink(on_message)
            car_kind = "real"
        except Exception as e:             # no Arduino plugged in: keep the page usable
            print(f"real car not available ({e}), using the pretend car")
            fake = True
    if fake:
        from fake_car import FakeCar
        car = FakeCar(on_message)

    scheduler = Scheduler(car, speak)
    scheduler.car_kind = car_kind
    if car_kind == "pretend":
        scheduler.note("using the PRETEND car (no Arduino on the USB cable)")

    def tick_forever():
        while True:
            scheduler.tick()
            time.sleep(0.2)

    threading.Thread(target=tick_forever, daemon=True).start()
    speak("Delivery robot online")
    print("open http://deliverypi.local:5000 on the laptop")
    app.run(host="0.0.0.0", port=5000, threaded=True)


if __name__ == "__main__":
    main()
