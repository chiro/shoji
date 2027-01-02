"""Measure the connections that have to be short, along the copper. KiCad's rule
check only knows that they are connected, not that the way round is long.

usage: copper.py
"""
import heapq
import math
import sys

import pcbnew

from generate import HERE

# (pads that belong together, the first one being the chip's; longest way allowed in mm).
# None of them may use a via.
CRITICAL = [
    # Supply pins to their own capacitors
    ([("U1", 1), ("C10", 1)], 4), ([("U1", 10), ("C11", 1)], 4), ([("U1", 22), ("C12", 1)], 4), ([("U1", 33), ("C9", 1)], 4),
    ([("U1", 42), ("C8", 1)], 4), ([("U1", 43), ("U1", 44), ("C15", 1), ("C6", 1)], 4), ([("U1", 48), ("U1", 49), ("C7", 1)], 4),
    ([("U1", 23), ("C14", 1)], 4), ([("U1", 45), ("C16", 1)], 4), ([("U1", 50), ("C13", 1)], 4), ([("U2", 8), ("C5", 1)], 4),
    # Flash
    ([("U1", 51), ("U2", 7)], 14), ([("U1", 52), ("U2", 6)], 14), ([("U1", 53), ("U2", 5)], 14),
    ([("U1", 54), ("U2", 3)], 14), ([("U1", 55), ("U2", 2)], 14), ([("U1", 56), ("U2", 1)], 14),
    # Crystal
    ([("U1", 20), ("Y1", 1), ("C1", 1)], 10), ([("U1", 21), ("R4", 1)], 4), ([("R4", 2), ("Y1", 3), ("C2", 1)], 5),
    # USB, up to the series resistors
    ([("U1", 46), ("R7", 2)], 9), ([("U1", 47), ("R8", 2)], 9),
]
# The chip's supply must arrive over copper at least this wide: net, from, to, mm
TRUNK = ("3V3", ("C4", 1), ("C6", 1), 0.5)

# The USB pair: nets, protection chip, resistors. Between those the two lines stay on
# one layer with their centres at most this far apart, except over this many mm in all
PAIR = ("USBC_DM", "USBC_DP", (("U3", 6), ("U3", 4)), ("R7", "R8"), 0.45, 6)


def walk(board, start, goal, narrowest=0, vias=True, route=None):
    """Length of the shortest way between two pads along tracks, or infinity. Its corners are added to route."""
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    first, last = (next(p for p in fps[r].Pads() if p.GetNumber() == str(n)) for r, n in (start, goal))
    tracks = [t for t in board.GetTracks() if t.GetNetCode() == first.GetNetCode()]
    runs = [t for t in tracks if t.Type() != pcbnew.PCB_VIA_T and t.GetWidth() >= pcbnew.FromMM(narrowest) - 10]
    ends = {(t.GetLayer(), q.x, q.y) for t in runs for q in (t.GetStart(), t.GetEnd())}
    near = {}

    def link(a, b, d):
        near.setdefault(a, []).append((b, d))
        near.setdefault(b, []).append((a, d))
    for t in runs:  # split each track wherever another one starts or ends on it
        a, b = t.GetStart(), t.GetEnd()
        on = []
        for e in ends:
            if e[0] == t.GetLayer() and math.hypot(e[1] - a.x, e[2] - a.y) + math.hypot(e[1] - b.x, e[2] - b.y) - t.GetLength() < 1000:
                on.append((math.hypot(e[1] - a.x, e[2] - a.y), e))
        on.sort()
        for (d, p), (f, q) in zip(on, on[1:]):
            link(p, q, f - d)
    for v in tracks if vias else ():
        if v.Type() == pcbnew.PCB_VIA_T:
            here = [e for e in ends if math.hypot(e[1] - v.GetPosition().x, e[2] - v.GetPosition().y) < pcbnew.FromMM(0.3)]
            for e in here[1:]:
                link(here[0], e, 0)
    for what, p in (("first", first), ("last", last)):
        for e in ends:
            at = pcbnew.VECTOR2I(e[1], e[2])
            if p.IsOnLayer(e[0]) and p.HitTest(at):
                link(what, e, math.hypot(at.x - p.GetPosition().x, at.y - p.GetPosition().y))
    back = {}
    best, heap = {"first": 0}, [(0, 0, "first")]
    count = 0
    while heap:
        d, _, n = heapq.heappop(heap)
        if n == "last":
            while route is not None and back.get(n, "first") != "first":
                n = back[n]
                route.append(n)
            return pcbnew.ToMM(int(d))
        for m, step in near.get(n, ()):
            if d + step < best.get(m, math.inf):
                best[m] = d + step
                back[m] = n
                count += 1
                heapq.heappush(heap, (best[m], count, m))
    return math.inf


def lengths(board):
    return [(pins[0], other, walk(board, pins[0], other, vias=False), most) for pins, most in CRITICAL for other in pins[1:]]


def pair(board):
    """How long the two USB lines are, and over how many mm they run apart."""
    lines, size = [], []
    for top, resistor in zip(PAIR[2], PAIR[3]):
        lines.append([])
        size.append(walk(board, top, (resistor, 1), vias=False, route=lines[-1]))
    if math.inf in size:
        return (*size, math.inf)
    apart = []
    for mine, other in (lines, lines[::-1]):
        far = 0
        for a, b in zip(mine, mine[1:]):
            n = math.ceil(math.dist(a[1:], b[1:]) / 50000) or 1
            for i in range(n):
                x, y = (a[d] + (b[d] - a[d]) * (i + 0.5) / n for d in (1, 2))
                near = min(beside(x, y, c, d) for c, d in zip(other, other[1:]))
                far += math.dist(a[1:], b[1:]) / n * (near > PAIR[4] * 1e6)
        apart.append(far / 1e6)
    return (*size, max(apart))


def beside(x, y, a, b):
    dx, dy = b[1] - a[1], b[2] - a[2]
    d = dx * dx + dy * dy
    u = 0 if d == 0 else max(0, min(1, ((x - a[1]) * dx + (y - a[2]) * dy) / d))
    return math.hypot(x - a[1] - u * dx, y - a[2] - u * dy)


def copper_problems(board):
    out = [f"{a[0]}.{a[1]} to {b[0]}.{b[1]} is {mm:.1f} mm, over {most}" for a, b, mm, most in lengths(board) if mm > most]
    net, a, b, width = TRUNK
    if walk(board, a, b, narrowest=width) == math.inf:
        out.append(f"no {net} trunk {width} mm wide from {a[0]} to {b[0]}")
    one, two, apart = pair(board)
    if not apart <= PAIR[5]:
        out.append(f"the USB lines run apart for {apart:.1f} mm, over {PAIR[5]}, or change layer")
    if not abs(one - two) <= 2:
        out.append(f"the USB lines are {one:.1f} and {two:.1f} mm long")
    return out


if __name__ == "__main__":
    board = pcbnew.LoadBoard(str(HERE / "shoji/shoji.kicad_pcb"))
    for a, b, mm, most in lengths(board):
        print(f"{a[0]}.{a[1]:<3} {b[0]}.{b[1]:<2} {mm:5.1f} mm on one layer, limit {most}")
    print("USB pair {:.1f} and {:.1f} mm on one layer, apart for {:.1f} mm, limit {}".format(*pair(board), PAIR[5]))
    if problems := copper_problems(board):
        sys.exit("COPPER CHECK FAILED\n" + "\n".join(problems))
    print("Copper check passed")
