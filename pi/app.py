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
PI_STATS = {}


def collect_pi_stats():
    """Every 5 seconds: Wi-Fi network and signal, address, CPU temperature, uptime."""
    import socket
    import subprocess
    while True:
        stats = {"hostname": socket.gethostname()}
        try:
            out = subprocess.run(["nmcli", "-t", "-f", "ACTIVE,SSID,SIGNAL", "device", "wifi"],
                                 capture_output=True, text=True, timeout=5).stdout
            for row in out.splitlines():
                if row.startswith("yes:"):
                    ssid, signal = row[4:].rsplit(":", 1)
                    stats["wifi"], stats["signal"] = ssid, int(signal)
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        try:
            stats["ip"] = subprocess.run(["hostname", "-I"], capture_output=True, text=True,
                                         timeout=5).stdout.split()
        except (OSError, subprocess.SubprocessError):
            pass
        try:
            stats["cpu_c"] = round(int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000, 1)
            stats["uptime_min"] = round(float(open("/proc/uptime").read().split()[0]) / 60)
        except OSError:
            pass
        PI_STATS.clear()
        PI_STATS.update(stats)
        time.sleep(5)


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


@app.post("/api/drive")
def drive():
    """Manual test buttons: {"dir": "F"} forward, "B" back, "L"/"R" spin, "S" stop."""
    try:
        scheduler.manual_move(request.get_json(force=True).get("dir"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 409
    return jsonify({"ok": True})


@app.get("/api/pi")
def pi_stats():
    return jsonify(PI_STATS)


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
    threading.Thread(target=collect_pi_stats, daemon=True).start()
    speak("Delivery robot online")
    print("open http://deliverypi.local:5000 on the laptop")
    app.run(host="0.0.0.0", port=5000, threaded=True)


if __name__ == "__main__":
    main()
