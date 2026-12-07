"""planner.py - the map of the track, and how to get from one spot to another.

The track is a 3 x 3 grid of tape. Every crossing is a "node", named by its
(column, row). Row 0 is the top row, column 0 is the left column:

    (0,0) A ---- (1,0) ------ (2,0) B
      |            |             |
    (0,1) ------ (1,1) D ---- (2,1)
      |            |             |
    (0,2) HOME - (1,2) -----> (2,2) C      <- one-way: you can only drive INTO C here

The car starts at HOME facing north (up). To send it somewhere we:
  1. find the shortest path with breadth-first search (BFS), skipping
     one-way roads driven the wrong way and any road marked as blocked,
  2. turn that path into one letter per intersection for the car:
     S straight, L left, R right, X stop. Small r / l at the start are turns
     in place before driving off.

Example: HOME -> B goes up the left side and along the top: "SRSX".
"""

from collections import deque

# The stops people can request, and where they are on the grid.
STOPS = {
    "HOME": (0, 2),
    "A": (0, 0),
    "B": (2, 0),
    "C": (2, 2),
    "D": (1, 1),
}

# Headings, clockwise. Moving one step in a heading changes (column, row) by:
HEADINGS = ["N", "E", "S", "W"]
STEP = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}

GRID_SIZE = 3
ONE_WAY = {((1, 2), (2, 2))}   # allowed direction only: from (1,2) into C at (2,2)


def roads():
    """Every road you're allowed to drive, as (from_node, to_node) pairs."""
    result = set()
    for col in range(GRID_SIZE):
        for row in range(GRID_SIZE):
            for heading, (dc, dr) in STEP.items():
                nxt = (col + dc, row + dr)
                if 0 <= nxt[0] < GRID_SIZE and 0 <= nxt[1] < GRID_SIZE:
                    result.add(((col, row), nxt))
    # Remove the wrong-way direction of each one-way road.
    for a, b in ONE_WAY:
        result.discard((b, a))
    return result


ROADS = roads()


def heading_between(a, b):
    """Which way you face when you drive from node a to the next node b."""
    move = (b[0] - a[0], b[1] - a[1])
    for heading, step in STEP.items():
        if step == move:
            return heading
    raise ValueError(f"{a} and {b} are not next to each other")


def tape_at(node):
    """Headings that have a real tape road leaving this node (either direction).

    Used when the car spins in place: it stops at every tape line it passes,
    one-way or not, so we count all of them.
    """
    found = set()
    for a, b in ROADS | {(b, a) for a, b in ROADS}:
        if a == node:
            found.add(heading_between(a, b))
    return found


def shortest_path(start, goal, blocked=()):
    """Breadth-first search: the path with the fewest roads, as a list of nodes.

    blocked is a set of (from, to) roads to avoid (for example one with a box on it).
    Returns None if the goal can't be reached.
    """
    usable = {r for r in ROADS if r not in blocked and (r[1], r[0]) not in blocked}
    came_from = {start: None}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if node == goal:
            path = []
            while node is not None:
                path.append(node)
                node = came_from[node]
            return path[::-1]
        for a, b in sorted(usable):          # sorted so the answer is always the same
            if a == node and b not in came_from:
                came_from[b] = node
                queue.append(b)
    return None


def turn_letter(facing, new_heading):
    """S, R or L to go from facing one heading to another at an intersection."""
    diff = (HEADINGS.index(new_heading) - HEADINGS.index(facing)) % 4
    return {0: "S", 1: "R", 3: "L"}[diff]   # 2 (a U-turn) never happens mid-route


def spin_letters(node, facing, want):
    """Turns in place at the start of a route, e.g. "r" or "ll".

    The car spins until its middle sensor finds the next tape line, so if
    there's another road in between, it takes two spins. We try both
    directions and use whichever passes fewer lines.
    """
    if facing == want:
        return ""
    tape = tape_at(node)
    best = None
    for letter, step in (("r", 1), ("l", -1)):
        count = 0
        h = facing
        while True:
            h = HEADINGS[(HEADINGS.index(h) + step) % 4]
            if h in tape:
                count += 1
            if h == want:
                break
        if best is None or count < len(best):
            best = letter * count
    return best


def plan_route(start, facing, goal, blocked=()):
    """Everything the car needs for one trip.

    Returns (letters, path, final_heading), e.g. ("SRSX", [...nodes...], "E"),
    or None if there's no way to get there.
    """
    path = shortest_path(start, goal, blocked)
    if path is None:
        return None
    if len(path) == 1:
        return ("", path, facing)              # already there

    headings = [heading_between(path[i], path[i + 1]) for i in range(len(path) - 1)]
    letters = spin_letters(start, facing, headings[0])
    # One letter for every intersection after the start: S/L/R, then X at the goal.
    for i in range(1, len(headings)):
        letters += turn_letter(headings[i - 1], headings[i])
    letters += "X"
    return (letters, path, headings[-1])


def plan_from_crossing(node, arriving_heading, goal, blocked=()):
    """Route for a car that is driving INTO `node` (facing arriving_heading),
    used when replanning around a blocked road. Unlike plan_route, the first
    letter is the decision at `node` itself.

    Returns (letters, nodes, final_heading), where nodes are the crossings in
    the order the car reaches them (node first), or None if there's no way.
    """
    path = shortest_path(node, goal, blocked)
    if path is None:
        return None
    if len(path) == 1:
        return ("X", path, arriving_heading)         # the goal is the next crossing
    headings = [heading_between(path[i], path[i + 1]) for i in range(len(path) - 1)]
    if (HEADINGS.index(headings[0]) - HEADINGS.index(arriving_heading)) % 4 == 2:
        return None                                   # would mean driving back the way it came
    letters = turn_letter(arriving_heading, headings[0])
    for i in range(1, len(headings)):
        letters += turn_letter(headings[i - 1], headings[i])
    return (letters + "X", path, headings[-1])


def node_name(node):
    """'B' for a stop, otherwise the crossing's (column, row), for the log and page."""
    for name, n in STOPS.items():
        if n == node:
            return name
    return f"({node[0]},{node[1]})"


def route_length(start, goal, blocked=()):
    """How many roads the trip takes (used by the scheduler to pick the closer job)."""
    path = shortest_path(start, goal, blocked)
    return len(path) - 1 if path else 999


if __name__ == "__main__":
    # Quick check: print the route from HOME to every stop and back.
    for name, node in STOPS.items():
        if name == "HOME":
            continue
        there = plan_route(STOPS["HOME"], "N", node)
        back = plan_route(node, there[2], STOPS["HOME"])
        print(f"HOME -> {name}: {there[0]:8}  back: {back[0]}")
