"""Route the placed board. usage: route.py

The key area follows a fixed pattern: columns run down the front, rows run
across the back, and seven back lanes take the columns to the controller strip.
Inside that strip a grid search connects everything else. The connections that
have to be short (CRITICAL) go first, on the back only, and then stay put. Nets that get in each
other's way are ripped up and retried, and contested spots become more expensive
each time. Ground is a pour on both sides, and every ground pad gets its own via.
"""
import heapq
import math
import os
import pathlib
import subprocess
import sys

import pcbnew

from copper import CRITICAL, PAIR, TRUNK, copper_problems
from generate import CFG, HERE, LAYOUT, matrix

name = "shoji"
path = str(HERE / name / f"{name}.kicad_pcb")
board = pcbnew.LoadBoard(path)
F, B = pcbnew.F_Cu, pcbnew.B_Cu
LAYERS = (F, B)
MM = pcbnew.FromMM
CLEAR, VIA, DRILL = 0.16, 0.6, 0.3  # the rule is 0.15; diagonals cut between grid points
WIDTHS = {"3V3": 0.3, "1V1": 0.22, "GND": 0.22, "5V": 0.5, "VBUS": 0.5, "VBUS_FUSED": 0.5}  # mm; the rest use SIGNAL
SIGNAL = 0.2
PIN = 0.22      # supply pins of the chip
STEP = 0.1
# Chip pins whose critical route must pass these points, in mm from the chip's centre:
# the outer flash lines go round the outside of the lower pads, or they would cross the inner ones
THROUGH = {("U1", 51): [(0.3, -8.2), (-2.4, -8.2), (-3.5, -9.3)], ("U1", 52): [(0.5, -8.6), (-2.4, -8.6), (-3.1, -9.3)],
           ("U1", 55): [(6.4, -9.2)], ("U1", 56): [(6.8, -9.2)]}
# The USB pair runs as one wide track from below its protection chip to above its
# resistors: the middle of both ends, in mm from the chip's centre, the lines' distance
# from that middle, and the space the pair takes up
PAIR_ENDS, PAIR_HALF, PAIR_WIDTH = ((0, -45.2), (-5.5, -10.7)), 0.2, 0.64
PAIR_SHADE, BIAS = 0.9, 5  # mm beside the pair, and how much dearer the front is there
TO_CHIP = ("C8",)  # its ground pad gets a track to the chip's, as the key matrix lines fence it in
SHARED = ("C16", "C15", "C6")
SCREW = 2.0     # radius kept clear under a screw head
LANE, PITCH = 7.45, 0.7  # first column lane below a key centre, lane spacing
ROW_BUS = 6.8   # row track below a key centre
# Front copper costs more, which keeps the ground plane whole. If one factor fails
# the design rule check or cuts off a piece of ground, the script starts over with the next.
FACTORS = [2.5, 5.0, 4.0, 3.5, 3.0, 2.0]
FRONT = float(sys.argv[1]) if len(sys.argv) > 1 else FACTORS[0]
VIA_COST = 120  # a 0.1 mm step costs 10


def xy(v):
    return pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)


fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
gx, gy = xy(fps["U1"].GetPosition())  # the grid is centred on the chip, so its pins sit on it


def snap(v, origin):
    return origin + round((v - origin) / STEP) * STEP


def pad(ref, number):
    return next(p for p in fps[ref].Pads() if p.GetNumber() == str(number))


def short(net):
    return net.lstrip("/")


def track(net, layer, width, *pts):
    for a, b in zip(pts, pts[1:]):
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 1e-4:
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I_MM(*a))
        t.SetEnd(pcbnew.VECTOR2I_MM(*b))
        t.SetLayer(layer)
        t.SetWidth(MM(width))
        t.SetNet(net)
        board.Add(t)


def via(net, at):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I_MM(*at))
    v.SetWidth(MM(VIA))
    v.SetDrill(MM(DRILL))
    v.SetNet(net)
    board.Add(v)


def start_over(why):
    print(f"{name}: {why}, front factor {FRONT}", flush=True)
    later = FACTORS[FACTORS.index(FRONT) + 1:]
    if not later:
        sys.exit(f"{name}: out of ideas")
    os.execv(sys.executable, [sys.executable, sys.argv[0], str(later[0])])


# ------------------------------------------------------------- key area
keys = matrix()
pins = CFG["matrix"]
centre = {(r, c): xy(fps[f"SW{n}"].GetPosition()) for n, (r, c, *_) in enumerate(keys, 1)}
cols = len(pins["cols"])
# Where the fixed pattern hands over to the grid search
border = snap(centre[0, cols - 1][0] + (LAYOUT["spacing"]["pitch_x"] / 2 - 1.2), gx)

targets = {}  # net: [(x, y, layers)]
for n, (r, c, *_) in enumerate(keys, 1):
    x, y = centre[r, c]
    contact, anode, cathode = pad(f"SW{n}", 2), pad(f"D{n}", 2), pad(f"D{n}", 1)
    cx, cy = xy(contact.GetPosition())
    ax, ay = xy(anode.GetPosition())
    track(contact.GetNet(), B, SIGNAL, (cx, cy), (x + 7, cy + x + 7 - cx), (x + 7, ay - 1), (x + 6, ay), (ax, ay))
    kx, ky = xy(cathode.GetPosition())
    track(cathode.GetNet(), B, SIGNAL, (kx, ky), (kx, snap(y + ROW_BUS, gy)))
for r in range(len(pins["rows"])):
    nums = [n for n, k in enumerate(keys, 1) if k[0] == r]
    net = pad(f"D{nums[0]}", 1).GetNet()
    y = snap(centre[r, keys[nums[0] - 1][1]][1] + ROW_BUS, gy)
    xs = sorted([xy(pad(f"D{n}", 1).GetPosition())[0] for n in nums] + [border])
    track(net, B, SIGNAL, *[(x, y) for x in xs])
    targets[net.GetNetname()] = [(border, y, (B,))]
# Lanes sit between the second and third key rows, where there are no screws.
for c in range(cols):
    nums = [n for n, k in enumerate(keys, 1) if k[1] == c]
    net = pad(f"SW{nums[0]}", 1).GetNet()
    x = xy(pad(f"SW{nums[0]}", 1).GetPosition())[0]
    lane = snap(centre[1, c][1] + LANE + PITCH * c, gy)
    ys = [centre[keys[n - 1][:2]][1] for n in nums]
    for n, y in zip(nums, ys):
        track(net, B, SIGNAL, xy(pad(f"SW{n}", 1).GetPosition()), (x, y))
        via(net, (x, y))
    via(net, (x, lane))
    track(net, F, SIGNAL, *[(x, y) for y in sorted(ys + [lane])])
    track(net, B, SIGNAL, (x, lane), (border, lane))
    targets[net.GetNetname()] = [(border, lane, (B,))]
# Ground vias under the chip, in the gaps of its solder paste pattern
GND = board.FindNet("/GND")
CHIP_VIAS = (0, 0), (0.8, 0), (-0.8, 0), (0, 0.8), (0, -0.8)
for dx, dy in CHIP_VIAS:
    via(GND, (gx + dx, gy + dy))

# The capacitors between the USB lines and the supply share one ground via
row = [xy(pad(ref, 2).GetPosition()) for ref in SHARED]
row.append((row[-1][0] - 0.9, row[-1][1]))
track(GND, B, 0.3, *row)
via(GND, row[-1])

# ------------------------------------------------------- controller strip
box = board.GetBoardEdgesBoundingBox()
half = 0.05  # half the outline's line width
ex0, ey0, ex1, ey1 = (pcbnew.ToMM(box.GetLeft()) + half, pcbnew.ToMM(box.GetTop()) + half,
                      pcbnew.ToMM(box.GetRight()) - half, pcbnew.ToMM(box.GetBottom()) - half)
lo, hi = border - 0.3, ex1
x0, y0 = gx - math.ceil((gx - lo) / STEP) * STEP, gy - math.ceil((gy - ey0) / STEP) * STEP
W, H = math.ceil((hi - x0) / STEP) + 1, math.ceil((ey1 - y0) / STEP) + 1
SIZE = W * H


def cell(x, y):
    return round((y - y0) / STEP) * W + round((x - x0) / STEP)


def point(k):
    k %= SIZE
    return x0 + k % W * STEP, y0 + k // W * STEP


holes, pads, ground = [], [], []
for ref in sorted(fps):  # a fixed order, so that the same board always gives the same routes
    fp = fps[ref]
    for p in sorted(fp.Pads(), key=lambda p: (p.GetNumber(), p.GetPosition().x, p.GetPosition().y)):
        x, y = xy(p.GetPosition())
        if not x0 - 4 < x < x0 + W * STEP + 4:
            continue
        net = p.GetNetname()
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            r = SCREW + 0.05 if fp.GetReference()[0] == "H" else pcbnew.ToMM(p.GetDrillSize().x) / 2 + 0.1
            holes.append((x, y, r))
            continue
        bb = p.GetBoundingBox()
        on = tuple(l for l in (0, 1) if p.IsOnLayer(LAYERS[l]))
        if not on:
            continue  # paste only
        pads.append((net, on, *(pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))))
        if x0 < x < x0 + (W - 1) * STEP and net and not net.startswith("unconnected"):
            if net != "/GND":
                targets.setdefault(net, []).append((x, y, tuple(LAYERS[l] for l in on)))
            elif len(on) == 1 and ref not in SHARED and not (ref == "U1" and p.GetNumber() == "57"):
                ground.append((fp.GetReference(), x, y))
nets = {n: t for n, t in targets.items() if len(t) > 1} | {"/GND": ground}
ids = {n: i for i, n in enumerate(nets, 1)}
width = {n: WIDTHS.get(short(n), SIGNAL) for n in nets}
radii = sorted({w / 2 for w in width.values()} | {PIN / 2, TRUNK[3] / 2, PAIR_WIDTH / 2}) + [VIA / 2 + 0.001]  # the last one stands for vias
VIA_R = radii[-1]


def seg_distance(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = dx * dx + dy * dy
    u = 0 if d == 0 else max(0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / d))
    return math.hypot(px - a[0] - u * dx, py - a[1] - u * dy)


# owner[radius][layer][cell]: 0 free, a net's id if only that net may pass, -1 blocked
owner = {r: [[0] * SIZE, [0] * SIZE] for r in radii}


def stamp(r, layer, xa, ya, xb, yb, reach, far, who):
    grid = owner[r][layer]
    for j in range(max(0, int((ya - reach - y0) / STEP)), min(H - 1, int((yb + reach - y0) / STEP) + 1) + 1):
        for i in range(max(0, int((xa - reach - x0) / STEP)), min(W - 1, int((xb + reach - x0) / STEP) + 1) + 1):
            k = j * W + i
            if grid[k] not in (who, -1) and far(x0 + i * STEP, y0 + j * STEP) < reach - 1e-6:
                grid[k] = who if grid[k] == 0 else -1


for r in radii:
    for l in (0, 1):
        g = owner[r][l]
        m = r + 0.5
        for k in range(SIZE):
            x, y = point(k)
            if k % W in (0, W - 1) or k // W in (0, H - 1) or min(y - ey0, ey1 - y, x - ex0, ex1 - x) < m - 1e-6:
                g[k] = -1
        for x, y, hr in holes:
            stamp(r, l, x, y, x, y, hr + r + 0.15, lambda px, py: math.hypot(px - x, py - y), -1)
        for net, on, a0, b0, a1, b1 in pads:
            def far(px, py):
                return math.hypot(max(a0 - px, 0, px - a1), max(b0 - py, 0, py - b1))
            if l in on:
                stamp(r, l, a0, b0, a1, b1, r + CLEAR, far, ids.get(net, -1))
            if r == VIA_R and l in on:  # no vias in solder pads, even of the same net
                stamp(r, l, a0, b0, a1, b1, r + 0.05, far, -1)
        for t in board.GetTracks():
            a, b = xy(t.GetStart()), xy(t.GetEnd())
            is_via = t.Type() == pcbnew.PCB_VIA_T
            if not is_via and t.GetLayer() != LAYERS[l]:
                continue
            tr = VIA / 2 if is_via else pcbnew.ToMM(t.GetWidth()) / 2
            stamp(r, l, min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]), r + CLEAR + tr,
                  lambda px, py: seg_distance(px, py, a, b), ids.get(t.GetNetname(), -1))

used, mine, routes, history = {}, {}, {}, []
rough = [0] * (2 * SIZE)  # extra cost of a cell, to keep routes out without forbidding them


def fresh():
    """Forget every route that is not on the board."""
    used.update({r: [0] * (2 * SIZE) for r in radii})  # how many other nets are too close, per cell
    mine.clear()    # net: {radius: cells it occupies}
    routes.clear()  # net: [(width, cells along the path)]
    history[:] = rough


def disc(radius):
    n = int(radius / STEP) + 1
    return [j * W + i for i in range(-n, n + 1) for j in range(-n, n + 1) if math.hypot(i, j) * STEP < radius - 1e-6]


discs = {(r, o): disc(r + CLEAR + o) for r in radii for o in radii}


def claim(net, paths):
    routes[net] = paths
    mine[net] = {}
    for r in radii:
        cells = set()
        for w, p in paths:
            for n, k in enumerate(p):
                cells.update([k + d for d in discs[r, w / 2]])
                if n and abs(p[n - 1] - k) == SIZE:
                    for base in (k % SIZE, k % SIZE + SIZE):
                        cells.update([base + d for d in discs[r, VIA_R]])
        mine[net][r] = {c for c in cells if 0 <= c < 2 * SIZE}
        for c in mine[net][r]:
            used[r][c] += 1


def release(net):
    routes.pop(net)
    for r, cells in mine.pop(net).items():
        for c in cells:
            used[r][c] -= 1


def conflicts(net):
    """Contested cells on a net's route."""
    bad = set()
    for w, p in routes[net]:
        for n, k in enumerate(p):
            if used[w / 2][k] > 1:
                bad.add(k)
            if n and abs(p[n - 1] - k) == SIZE:
                bad |= {c for c in (k % SIZE, k % SIZE + SIZE) if used[VIA_R][c] > 1}
    return bad


MOVES = [(1, 10), (-1, 10), (W, 10), (-W, 10), (W + 1, 14), (W - 1, 14), (1 - W, 14), (-W - 1, 14)]


def search(net, w, starts, goals, penalty, drop=None, flat=False):
    """Cheapest path from starts to goals; with drop, to any new via that drop accepts. Flat: no vias."""
    me, r = ids[net], w / 2
    own, near = owner[r], used[r]
    via_own, via_near = owner[VIA_R], used[VIA_R]
    if goals:
        gi = [g % SIZE % W for g in goals]
        gj = [g % SIZE // W for g in goals]
        i0, i1, j0, j1 = min(gi), max(gi), min(gj), max(gj)

    def guess(k):
        if not goals:
            return 0
        k %= SIZE
        i, j = k % W, k // W
        dx = i0 - i if i < i0 else i - i1 if i > i1 else 0
        dy = j0 - j if j < j0 else j - j1 if j > j1 else 0
        return 10 * dx + 4 * dy if dx > dy else 10 * dy + 4 * dx
    best = dict.fromkeys(starts, 0)
    back = {}
    heap = [(guess(s), s) for s in starts]
    heapq.heapify(heap)
    done = set()
    while heap:
        _, s = heapq.heappop(heap)
        if s in done:
            continue
        done.add(s)
        if s in goals or (drop and s in back and abs(back[s] - s) == SIZE):
            out = [s]
            while s in back:
                s = back[s]
                out.append(s)
            return out[::-1]
        cost = best[s]
        l, k = divmod(s, SIZE)
        grid = own[l]
        scale = 1 if l else FRONT
        for d, c in MOVES:
            if grid[k + d] not in (0, me):
                continue
            t = s + d
            new = cost + c * scale * (1 + history[t]) * (1 + penalty * near[t])
            if new < best.get(t, 1e18):
                best[t] = new
                back[t] = s
                heapq.heappush(heap, (new + guess(t), t))
        if not flat and via_own[0][k] in (0, me) and via_own[1][k] in (0, me) and (not drop or drop(k)):
            t = k + (1 - l) * SIZE
            if own[1 - l][k] in (0, me):
                new = cost + VIA_COST * (1 + history[k] + history[k + SIZE]) * (1 + penalty * (via_near[k] + via_near[k + SIZE]))
                if new < best.get(t, 1e18):
                    best[t] = new
                    back[t] = s
                    heapq.heappush(heap, (new + guess(t), t))
    start_over(f"no path for {net} from {[point(s) for s in list(starts)[:1]]}")


def pad_cells(net, x, y, layers, w):
    """A pad's centre, where its own net may always go."""
    cells = {cell(x, y) + LAYERS.index(l) * SIZE for l in layers}
    for k in cells:
        owner[w / 2][k // SIZE][k % SIZE] = ids[net]
    return cells


def tree(net, w, ends, penalty, flat=False):
    """Join all the ends, which are sets of cells."""
    joined, rest, paths = set(ends[0]), list(ends[1:]), []
    while rest:
        p = search(net, w, joined, set().union(*rest), penalty, flat=flat)
        paths.append((w, p))
        joined |= set(p)
        for e in [e for e in rest if p[-1] in e]:
            joined |= e
            rest.remove(e)
    return paths


def merged(sets):
    """Join the sets that share a cell."""
    out = []
    for s in sets:
        s = set(s)
        for o in [o for o in out if o & s]:
            s |= o
            out.remove(o)
        out.append(s)
    return out


def spot(ref, number):
    p = pad(ref, number)
    return (*xy(p.GetPosition()), tuple(l for l in LAYERS if p.IsOnLayer(l)))


def route_critical(net, penalty):
    paths = []
    for pins, _ in critical[net]:
        w = PIN if short(net) in ("3V3", "1V1") else SIGNAL
        ends = [pad_cells(net, *spot(*p), w) for p in pins]
        for x, y in THROUGH.get(pins[0], []):
            between = {cell(gx + x, gy + y) + SIZE}
            paths += tree(net, w, [ends[0], between], penalty, flat=True)
            ends[0] = between
        paths += tree(net, w, ends, penalty, flat=True)
    return paths


def route_rest(net, penalty):
    w = width[net]
    if net == "/GND":
        paths, drops = [], []
        for ref, x, y in nets[net]:
            p = search(net, w, {cell(x, y) + SIZE}, set(), penalty,
                       lambda k: all(k == d or math.dist(point(k), point(d)) > DRILL + 0.25 for d in drops))
            drops.append(p[-1] % SIZE)
            paths.append((w, p))
            if ref in TO_CHIP:
                middle = {cell(gx + dx, gy + dy) + l for dx, dy in CHIP_VIAS for l in (0, SIZE)}
                paths.append((w, search(net, w, set(p), middle, penalty)))
        return paths
    paths = []
    parts = merged([pad_cells(net, *p, w) for p in nets[net]] + laid.get(net, []))
    return paths + tree(net, w, parts, penalty)


def span(net):
    pts = nets[net]
    return 1e9 if net == "/GND" else max(p[0] for p in pts) - min(p[0] for p in pts) + max(p[1] for p in pts) - min(p[1] for p in pts)


def negotiate(what, names, route):
    fresh()
    order = sorted(names, key=span)
    for n in order:
        claim(n, route(n, 0.5))
    for attempt in range(1, 60):
        bad = {n: c for n in order if (c := conflicts(n))}
        print(f"{name}: {what} pass {attempt}, {len(bad)} nets in conflict: {' '.join(map(short, bad))}", flush=True)
        if not bad:
            break
        for k in set().union(*bad.values()):
            history[k] += 1
        for n in bad:
            release(n)
            claim(n, route(n, 0.5 * 1.3 ** min(attempt, 20)))
    else:
        start_over("nets still in conflict")
    history[:] = rough  # straighten: nothing is contested any more
    for n in order:
        release(n)
        claim(n, route(n, 1e4))
    for n, paths in routes.items():
        info = board.FindNet(n)
        seen = set()
        for w, p in paths:
            k = 0
            while k < len(p) - 1:
                d = p[k + 1] - p[k]
                if abs(d) == SIZE:
                    if p[k] % SIZE not in seen:
                        via(info, point(p[k]))
                    seen.add(p[k] % SIZE)
                    k += 1
                    continue
                e = k + 1
                while e + 1 < len(p) and p[e + 1] - p[e] == d:
                    e += 1
                track(info, LAYERS[p[k] // SIZE], w, point(p[k]), point(p[e]))
                k = e


critical = {}
for job in CRITICAL:
    critical.setdefault(pad(*job[0][0]).GetNetname(), []).append(job)
negotiate("critical", critical, route_critical)
laid = {}


def settle():
    """Turn the routes into obstacles for the other nets."""
    for n, paths in routes.items():
        laid.setdefault(n, []).extend(set(p) for _, p in paths)
        for w, p in paths:
            for k in p:
                x, y = point(k)
                for r in radii:
                    stamp(r, k // SIZE, x, y, x, y, r + CLEAR + w / 2, lambda px, py: math.hypot(px - x, py - y), ids[n])


settle()

# ---------------------------------------------------------------- USB pair
fresh()
ids["pair"] = len(ids) + 1
first, last = (cell(gx + x, gy + y) + SIZE for x, y in PAIR_ENDS)
middle = search("pair", PAIR_WIDTH, {first}, {last}, 0, flat=True)


def clear(a, b):
    """Whether the pair fits along a straight line."""
    n = math.ceil(math.dist(a, b) / 0.03)
    for i in range(n + 1):
        u, v = ((a[d] + (b[d] - a[d]) * i / n - o) / STEP for d, o in ((0, x0), (1, y0)))
        for j in {math.floor(v + 1e-6), math.ceil(v - 1e-6)}:
            if any(owner[PAIR_WIDTH / 2][1][j * W + k] for k in {math.floor(u + 1e-6), math.ceil(u - 1e-6)}):
                return False
    return True


pts = [point(k) for k in middle]
line, at = [pts[0], (pts[0][0], pts[0][1] + 3 * STEP)], 3  # both ends run straight down the board
goal = (pts[-1][0], pts[-1][1] - 3 * STEP)
pts = pts[:-3] + [goal]
while line[-1] != goal:  # replace the steps of the grid by the longest straight lines that fit
    at = next(i for i in range(len(pts) - 1, 0, -1) if i > at and clear(line[-1], pts[i]) or i == at + 1)
    line.append(pts[at])
line.append(point(last))
for net, side in zip(PAIR[:2], (1, -1)):
    net = "/" + net
    out = []
    for i, (x, y) in enumerate(line):
        dirs = [((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)) for a, b in zip(line[max(i - 1, 0):i + 1], line[max(i, 1):i + 2])]
        (ax, ay), (bx, by) = dirs[0], dirs[-1]
        s = side * PAIR_HALF / (1 + ax * bx + ay * by)
        out.append((x - (ay + by) * s, y + (ax + bx) * s))
    track(board.FindNet(net), B, SIGNAL, *out)
    for a, b in zip(out, out[1:]):
        for r in radii:
            stamp(r, 1, min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]), r + CLEAR + SIGNAL / 2,
                  lambda px, py: seg_distance(px, py, a, b), ids[net])
        # The ground on the front carries the pair's return current: cross it, don't run along it
        for k in range(SIZE):
            if seg_distance(*point(k), a, b) < PAIR_SHADE:
                rough[k] = BIAS
    laid[net] = [{cell(*out[0]) + SIZE, cell(*out[-1]) + SIZE}]


def route_ends(net, penalty):
    resistor = {"/" + n: ref for n, ref in zip(PAIR[:2], PAIR[3])}[net]
    top, bottom = ({k} for k in sorted(laid[net][0]))
    pads = {(x, y, l) for x, y, l in nets[net]}
    low = spot(resistor, 1)
    high = [pad_cells(net, *p, SIGNAL) for p in sorted(pads) if math.dist(p[:2], low[:2]) > 0.1]
    return tree(net, SIGNAL, [top] + high, penalty, flat=True) + tree(net, SIGNAL, [bottom, pad_cells(net, *low, SIGNAL)], penalty, flat=True)


negotiate("USB", ["/" + n for n in PAIR[:2]], route_ends)
settle()
negotiate("trunk", ["/" + TRUNK[0]], lambda net, penalty: tree(
    net, TRUNK[3], [pad_cells(net, *spot(*p), TRUNK[3]) for p in TRUNK[1:3]], penalty, flat=True))
settle()
negotiate("rest", nets, route_rest)

# --------------------------------------------------------------- ground
for ref in ("J1", "J2"):  # the shells carry the plugging force, so their legs join the pour solidly
    for p in fps[ref].Pads():
        if p.GetNumber() == "S1":
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
for layer in LAYERS:
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(GND)
    zone.SetLocalClearance(MM(0.2))
    zone.SetMinThickness(MM(0.2))
    zone.SetThermalReliefGap(MM(0.25))
    zone.SetThermalReliefSpokeWidth(MM(0.3))
    shape = zone.Outline()
    shape.NewOutline()
    for x, y in ((ex0, ey0), (ex1, ey0), (ex1, ey1), (ex0, ey1)):
        shape.Append(MM(x), MM(y))
    board.Add(zone)
board.BuildConnectivity()
pcbnew.ZONE_FILLER(board).Fill(board.Zones())

# Tie the two pours together wherever both have room for a via: first
# where that joins separate pieces of ground, then about every 6 mm.
fills = [z.GetFilledPolysList(z.GetLayer()) for z in board.Zones()]
room = [f.CloneDropTriangulation() for f in fills]
for f in room:
    f.Deflate(MM(VIA / 2 + 0.05), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MM(0.01))
drilled = [xy(t.GetPosition()) for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
pad_boxes = [p.GetBoundingBox() for p in board.GetPads()]
for b in pad_boxes:
    b.Inflate(MM(VIA / 2 + 0.05))


def fits(x, y):
    at = pcbnew.VECTOR2I_MM(x, y)
    return all(f.Contains(at) for f in room) and not any(b.Contains(at) for b in pad_boxes) \
        and all(math.dist((x, y), d) > DRILL + 0.25 for d in drilled)


# Join pieces that no ground via or plated hole connects yet
pieces = [(l, f.Outline(n)) for l, f in enumerate(fills) for n in range(f.OutlineCount())]
group = list(range(len(pieces)))


def inside(x, y):
    return [n for n, (_, o) in enumerate(pieces) if o.PointInside(pcbnew.VECTOR2I_MM(x, y)) or o.PointOnEdge(pcbnew.VECTOR2I_MM(x, y), MM(0.45))]


def join(members):
    roots = {group[m] for m in members}
    for n, g in enumerate(group):
        if g in roots:
            group[n] = min(roots)


links = [xy(t.GetPosition()) for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "/GND"]
links += [xy(p.GetPosition()) for p in board.GetPads() if p.GetNetname() == "/GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
for at in links:
    join(inside(*at))
biggest = max(range(len(pieces)), key=lambda n: pieces[n][1].Area())
for n in range(len(pieces)):
    if group[n] == group[biggest]:
        continue
    b = pieces[n][1].BBox()
    for j in range(int(pcbnew.ToMM(b.GetHeight()) / 0.2) + 1):
        for i in range(int(pcbnew.ToMM(b.GetWidth()) / 0.2) + 1):
            spot = pcbnew.ToMM(b.GetLeft()) + 0.2 * i, pcbnew.ToMM(b.GetTop()) + 0.2 * j
            if group[n] != group[biggest] and pieces[n][1].PointInside(pcbnew.VECTOR2I_MM(*spot)) and fits(*spot) and len({group[m] for m in inside(*spot)}) > 1:
                via(GND, spot)
                drilled.append(spot)
                join(inside(*spot))
for n, (l, o) in enumerate(pieces):
    if group[n] != group[biggest]:
        b = o.BBox()
        print(f"{name}: ground piece left on its own, {('front', 'back')[l]}:", *(round(pcbnew.ToMM(v), 1) for v in (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())))
ties = list(drilled)
for j in range(int((ey1 - ey0) / 1.5)):
    for i in range(int((ex1 - ex0) / 1.5)):
        spot = (round(ex0 + 1 + 1.5 * i, 2), round(ey0 + 1 + 1.5 * j, 2))
        if all(math.dist(spot, d) > 6 for d in ties) and fits(*spot):
            via(GND, spot)
            ties.append(spot)
            drilled.append(spot)
board.BuildConnectivity()
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.BuildConnectivity()
if problems := copper_problems(board):
    start_over("; ".join(problems))
if missing := board.GetConnectivity().GetUnconnectedCount(False):
    start_over(f"{missing} connections missing")
unrouted = pathlib.Path(path).read_bytes()
pcbnew.SaveBoard(path, board, True)
if subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--exit-code-violations", "-o", f"/tmp/{name}-drc.rpt", path], stdout=subprocess.DEVNULL).returncode:
    pathlib.Path(path).write_bytes(unrouted)
    start_over("design rule violations")
length = {}
for t in board.GetTracks():
    length[short(t.GetNetname())] = length.get(short(t.GetNetname()), 0) + pcbnew.ToMM(t.GetLength())
print(f"{name}: mm of track:", ", ".join(f"{n} {length[n]:.0f}" for n in ("XIN", "XOUT", "XTAL", "USB_DP", "USB_DM", "USBC_DP", "USBC_DM", "FLASH_CLK", "FLASH_CS", "1V1", "5V")))
vias = sum(t.Type() == pcbnew.PCB_VIA_T for t in board.GetTracks())
print(f"{name}: {len(board.GetTracks()) - vias} track pieces, {vias} vias")
