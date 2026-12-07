"""scheduler.py - the delivery queue and the brain of the system.

It keeps the list of waiting jobs, picks which one runs next, sends the car
its route, and tracks what the car is doing:

    IDLE        at HOME, nothing to do
    MOVING      driving to a stop
    DELIVERING  parked at the stop, waiting for "Received" (or 10 seconds)
    RETURNING   driving back to HOME
    BLOCKED     something is in front of the car (it waits until it's clear)
    LOST        the car lost the tape and stopped; someone has to put it back

How the next job is picked:
  1. HIGH priority before NORMAL. A NORMAL job that has waited 60+ seconds
     counts as HIGH ("aging"), so nothing waits forever.
  2. Same priority: the stop closest to where the car is now goes first.
  3. Still tied: the job that came in first.

After a delivery, if more jobs are waiting the car goes straight to the next
stop instead of driving home first (fewer trips). It only returns HOME when
the queue is empty.

Replanning around obstacles: if the car stays BLOCKED for 5 seconds, the road
it's on is marked closed (for 60 seconds), the car backs up to the crossing it
just passed, and takes the shortest route from there that avoids the closed
road. If there's no other way to the stop, that delivery fails and the
car goes home instead.
"""

import threading
import time

import planner

DELIVER_WAIT_S = 10      # how long the car waits at a stop for "Received"
AGING_S = 60             # NORMAL jobs waiting this long count as HIGH
ACK_TIMEOUT_S = 2        # resend GO if the car doesn't ACK within this time
MAX_RESENDS = 3
REPLAN_S = 5             # blocked this long: close that road and find another way
CLOSED_ROAD_S = 60       # how long a blocked road stays closed


class Job:
    def __init__(self, job_id, stop, priority):
        self.id = job_id
        self.stop = stop                  # "A", "B", "C" or "D"
        self.priority = priority          # "HIGH" or "NORMAL"
        self.created = time.time()
        self.started = None
        self.arrived = None
        self.finished = None
        self.failed = None                # reason, if it couldn't be delivered

    def effective_priority(self, now):
        """HIGH, or NORMAL that has waited too long (aging) -> also HIGH."""
        if self.priority == "HIGH" or now - self.created >= AGING_S:
            return "HIGH"
        return "NORMAL"

    def to_dict(self, now=None):
        now = now or time.time()
        return {
            "id": self.id, "stop": self.stop, "priority": self.priority,
            "aged": self.priority == "NORMAL" and self.effective_priority(now) == "HIGH",
            "waited_s": round((self.started or now) - self.created),
            "created": self.created, "started": self.started,
            "arrived": self.arrived, "finished": self.finished, "failed": self.failed,
        }


class Scheduler:
    def __init__(self, car, speak):
        self.car = car                    # CarLink or FakeCar: has .send(line)
        self.speak = speak                # function that says a sentence out loud
        self.lock = threading.RLock()     # web page and car messages arrive on different threads
        self.queue = []                   # waiting jobs
        self.history = []                 # finished jobs, newest first
        self.log = []                     # every message, for completion tracking
        self.next_id = 1

        self.state = "IDLE"
        self.state_before_block = None
        self.node = planner.STOPS["HOME"]  # where the car is (it starts at HOME)
        self.facing = "N"                  # and which way it faces
        self.current = None                # the job being driven / delivered
        self.trip = None                   # (letters, crossings it will reach in order, final heading)
        self.trip_from = None              # the crossing the car set off from on this trip
        self.crossings = 0
        self.blocked_since = None
        self.replanned = False             # already rerouted during this block
        self.closed_roads = {}             # (node, node) -> time it opens again
        self.deliver_started = None
        self.sent_at = None                # when we last sent GO (for the ACK timeout)
        self.acked = True
        self.resends = 0
        self.said = []                     # (id, text) of recent announcements, for the laptop page
        self.said_id = 0
        self.sensors = None                # latest live readings from the car (SENS)
        self.last_heard = None             # when the car last sent anything
        self.last_sens_ask = 0
        self.sens_pending = False          # asked for SENS and still waiting for the answer

    # ---------------- called by the web page ----------------

    def manual_move(self, direction):
        """Test buttons on the page: nudge the car a little. Only when it's not on a job."""
        with self.lock:
            if self.state not in ("IDLE", "LOST"):
                raise ValueError(f"the robot is busy ({self.state})")
            if direction == "S":
                self.car.send("STOP")
            elif direction in ("F", "B", "L", "R"):
                self.car.send(f"MOVE,{direction},400")
            else:
                raise ValueError(f"unknown direction {direction}")
            names = {"F": "forward", "B": "backward", "L": "spin left", "R": "spin right", "S": "stop"}
            self.note(f"manual test: {names[direction]}")

    def add_request(self, stop, priority):
        if stop not in planner.STOPS or stop == "HOME":
            raise ValueError(f"unknown stop {stop}")
        if priority not in ("HIGH", "NORMAL"):
            raise ValueError(f"unknown priority {priority}")
        with self.lock:
            job = Job(self.next_id, stop, priority)
            self.next_id += 1
            self.queue.append(job)
            self.note(f"request #{job.id}: stop {stop}, {priority}")
            return job.id

    def received(self):
        """Someone pressed "Received" at the stop."""
        with self.lock:
            if self.state == "DELIVERING":
                self.finish_delivery("received")

    def emergency_stop(self):
        with self.lock:
            self.car.send("STOP")
            self.note("emergency stop pressed")

    def reset_to_home(self):
        """Use after the car was LOST or stopped: put it back at HOME facing north first."""
        with self.lock:
            if self.current and self.current.finished is None and self.state in ("MOVING", "LOST", "BLOCKED"):
                self.queue.insert(0, self.current)     # try that job again
            self.current = None
            self.trip = None
            self.node, self.facing = planner.STOPS["HOME"], "N"
            self.state = "IDLE"
            self.closed_roads.clear()
            self.car.send("STOP")
            self.note("car reset to HOME")

    # ---------------- called for every line the car sends ----------------

    def on_car_message(self, line):
        with self.lock:
            self.last_heard = time.time()
            parts = line.split(",")
            if parts[0] == "SENS" and len(parts) >= 6:
                # SENS,<L>,<M>,<R>,<cm>,<black>: raw sensor values and what black reads as
                left, middle, right, cm, black = (int(p) for p in parts[1:6])
                self.sens_pending = False
                self.sensors = {"raw": [left, middle, right], "cm": cm, "black": black,
                                "on_tape": [v == black for v in (left, middle, right)],
                                "at": time.time()}
                return                     # 2 per second: too many for the log
            if parts[0] == "MOVED":
                return
            self.note(f"car: {line}")
            kind = parts[0]
            if kind == "ACK":
                self.acked = True
            elif kind == "CROSS":
                self.crossings = int(parts[2])
            elif kind == "BLOCKED":
                if self.state != "BLOCKED":
                    self.state_before_block = self.state
                    self.state = "BLOCKED"
                    self.blocked_since = time.time()
                    self.replanned = False
                    self.say("Obstacle ahead. Waiting.")
            elif kind == "CLEAR":
                if self.state == "BLOCKED":
                    self.state = self.state_before_block
            elif kind == "ARRIVED":
                self.arrived()
            elif kind == "LOST":
                self.state = "LOST"
                self.say("I lost the line. Please put me back at home.")
            elif kind == "READY":
                self.note("car restarted")

    # ---------------- the main loop: runs every 0.2 s ----------------

    def tick(self):
        with self.lock:
            now = time.time()
            # Ask the car for live sensor readings twice a second (for the web page).
            # Only one question at a time: while the car is busy turning it can't
            # read messages, and piled-up questions would overflow its small
            # serial buffer and could garble a route. Ask again after 3 s anyway.
            waiting = self.sens_pending and now - self.last_sens_ask < 3
            if now - self.last_sens_ask >= 0.5 and not waiting:
                self.last_sens_ask = now
                self.sens_pending = True
                self.car.send("SENS")
            # Resend GO if the car never said ACK.
            if not self.acked and now - self.sent_at > ACK_TIMEOUT_S:
                if self.resends < MAX_RESENDS:
                    self.resends += 1
                    self.note(f"no ACK, resending (try {self.resends})")
                    self.send_go()
                else:
                    self.acked = True
                    self.state = "LOST"
                    self.note("car is not answering")

            if (self.state == "BLOCKED" and not self.replanned
                    and now - self.blocked_since > REPLAN_S):
                self.replan()

            if self.state == "DELIVERING" and now - self.deliver_started > DELIVER_WAIT_S:
                self.finish_delivery("timed out")

            if self.state == "IDLE" and self.queue:
                self.start_next_job()

    # ---------------- helpers (always called with the lock held) ----------------

    def pick_next(self):
        """Choose the next job: priority (with aging), then distance, then age."""
        now = time.time()

        def sort_key(job):
            rank = 0 if job.effective_priority(now) == "HIGH" else 1
            distance = planner.route_length(self.node, planner.STOPS[job.stop], self.closed())
            return (rank, distance, job.created)

        return min(self.queue, key=sort_key)

    def start_next_job(self):
        job = self.pick_next()
        self.queue.remove(job)
        self.current = job
        job.started = time.time()
        self.state = "MOVING"
        if not self.drive_to(planner.STOPS[job.stop]):
            self.fail_job(f"no open road to stop {job.stop}")
            return
        self.note(f"job #{job.id}: driving to {job.stop} ({self.trip[0]})")
        self.say(f"Delivering to stop {job.stop}")

    def closed(self):
        """Roads closed by obstacles right now (they open again after CLOSED_ROAD_S)."""
        now = time.time()
        for road in [r for r, until in self.closed_roads.items() if until < now]:
            del self.closed_roads[road]
            self.note(f"road {planner.node_name(road[0])}-{planner.node_name(road[1])} open again")
        return set(self.closed_roads)

    def drive_to(self, goal):
        """Plan from where the car is parked and send it. False if there's no open road."""
        plan = planner.plan_route(self.node, self.facing, goal, self.closed())
        if plan is None:
            return False
        letters, path, heading = plan
        self.trip_from = path[0]
        self.trip = (letters, path[1:] or path, heading)
        self.crossings = 0
        self.resends = 0
        if len(path) == 1:
            self.arrived()                 # already there, nothing to drive
        else:
            self.send_go()
        return True

    def replan(self):
        """Blocked for REPLAN_S: close this road, back up to the crossing the car
        just passed, and take another way from there."""
        self.replanned = True
        reached = self.trip[1]
        if self.crossings >= len(reached):
            return                         # already at the end of the trip
        behind = self.trip_from if self.crossings == 0 else reached[self.crossings - 1]
        ahead = reached[self.crossings]
        self.closed_roads[(behind, ahead)] = time.time() + CLOSED_ROAD_S
        road = f"{planner.node_name(behind)}-{planner.node_name(ahead)}"
        facing = planner.heading_between(behind, ahead)  # still facing the obstacle

        # After backing up, the car is parked on `behind`, facing the blocked
        # road: exactly like a normal start, so plan_route works as usual.
        delivering = self.state_before_block == "MOVING" and self.current is not None
        goal = planner.STOPS[self.current.stop] if delivering else planner.STOPS["HOME"]
        plan = planner.plan_route(behind, facing, goal, self.closed())
        if plan is None and delivering:
            stop = self.current.stop
            self.fail_job(f"road {road} blocked, no other way to stop {stop}", start_next=False)
            self.say(f"No other way to stop {stop}. Going home.")
            self.state_before_block = "RETURNING"
            plan = planner.plan_route(behind, facing, planner.STOPS["HOME"], self.closed())
        if plan is None:
            self.note(f"road {road} blocked and no way around it: waiting for it to clear")
            return
        letters, path, heading = plan
        # B = back up to the crossing first. If the goal is that crossing, just stop there.
        self.trip = ("B" + (letters or "X"), path[1:] or path, heading)
        self.trip_from = behind
        self.crossings = 0
        self.resends = 0
        self.state = self.state_before_block
        self.note(f"road {road} blocked: backing up to {planner.node_name(behind)}, new route {self.trip[0]}")
        if delivering:
            self.say("Road blocked. Taking another way.")
        self.send_go()

    def fail_job(self, reason, start_next=True):
        job = self.current
        job.finished = time.time()
        job.failed = reason
        self.history.insert(0, job)
        self.note(f"job #{job.id} not delivered: {reason}")
        self.current = None
        if start_next:
            self.state = "IDLE"            # tick() starts the next job...
            if not self.queue and self.node != planner.STOPS["HOME"]:
                self.state = "RETURNING"   # ...or, with nothing waiting, go home
                if not self.drive_to(planner.STOPS["HOME"]):
                    self.state = "IDLE"

    def send_go(self):
        job_id = self.current.id if self.current else 0
        self.car.send(f"GO,{job_id},{self.trip[0]}")
        self.sent_at = time.time()
        self.acked = False

    def arrived(self):
        # The car is now at the end of the trip, facing the last heading.
        self.node, self.facing = self.trip[1][-1], self.trip[2]
        if self.state in ("MOVING", "BLOCKED") and self.current and self.current.arrived is None:
            self.current.arrived = time.time()
            self.state = "DELIVERING"
            self.deliver_started = time.time()
            self.say(f"Delivery for stop {self.current.stop} has arrived")
        else:
            self.state = "IDLE"            # back at HOME
            self.say("Back home")

    def finish_delivery(self, how):
        job = self.current
        job.finished = time.time()
        self.history.insert(0, job)
        self.note(f"job #{job.id} done ({how})")
        self.current = None
        if self.queue:
            self.start_next_job()          # go straight to the next stop
        else:
            self.state = "RETURNING"
            if not self.drive_to(planner.STOPS["HOME"]):
                self.state = "IDLE"
                self.note("no open road home: waiting here")

    def say(self, text):
        """Announce something: out loud on the Pi (if a speaker is plugged in), and the
        laptop page reads the same sentence out loud too."""
        self.speak(text)
        self.said_id += 1
        self.said.append((self.said_id, text))
        del self.said[:-10]

    def note(self, text):
        self.log.insert(0, (time.time(), text))
        del self.log[200:]

    # ---------------- for the web page ----------------

    def status(self):
        with self.lock:
            now = time.time()
            waiting = sorted(self.queue, key=lambda j: (
                0 if j.effective_priority(now) == "HIGH" else 1,
                planner.route_length(self.node, planner.STOPS[j.stop]),
                j.created))
            here = [name for name, n in planner.STOPS.items() if n == self.node]
            return {
                "car": getattr(self, "car_kind", "real"),
                "car_port": getattr(self.car, "port", None),
                "last_heard_s": round(now - self.last_heard, 1) if self.last_heard else None,
                "sensors": self.sensors,
                "said": [{"id": i, "text": t} for i, t in self.said],
                "state": self.state,
                "where": here[0] if here else str(self.node),
                "facing": self.facing,
                "current": self.current.to_dict(now) if self.current else None,
                "route": self.trip[0] if self.trip else "",
                "closed_roads": [f"{planner.node_name(a)}-{planner.node_name(b)}" for a, b in self.closed()],
                "crossings": self.crossings,
                "deliver_left_s": max(0, round(DELIVER_WAIT_S - (now - self.deliver_started)))
                if self.state == "DELIVERING" else None,
                "queue": [j.to_dict(now) for j in waiting],
                "history": [j.to_dict(now) for j in self.history[:20]],
                "log": [{"t": t, "text": text} for t, text in self.log[:40]],
            }
