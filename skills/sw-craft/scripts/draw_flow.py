"""Layered layout and right-angle routing for connector drawings, in any reading direction.

Everything is computed on two abstract axes: `u` runs along the flow and `v` across it. A
drawing that reads down maps u to y; one that reads right maps u to x. The steps:

1. rows     every node gets a row along u from the longest path; loops are broken first.
2. order    nodes of one row are ordered to cross as few lines as possible.
3. align    positions across v pull connected nodes into straight lines.
4. route    a line leaves on its own port, bends once in the gap, and enters on its own port.
5. label    each label is set beside a straight run where it touches nothing.

Owner areas are bands: `along` puts one owner after the other down the flow, `across` gives
each owner a lane. A piece that only says "refused" can stand in a side lane beside the step
that refuses, so the main path stays one line. `best` draws several of these plans and keeps
the one with the fewest faults.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable
from dataclasses import dataclass, field

import draw_check
import draw_look
from draw_layout import RIM, balanced, measure, overlaps, rounded

PAD = 24  # owner area: from its edge to a piece
TITLE = 40  # room for an area's title above its pieces
BETWEEN = 10  # between two owner areas
TRACK = 16  # between two parallel runs in one gap
TIP = 2  # between an arrowhead and what it points at
LABEL_LINE = 16
PIECE_GAP = {"down": 40, "right": 30}
MIN_GAP = {"down": 48, "right": 44}
LABEL_WIDTH = {"down": 164, "right": 128}


@dataclass
class FNode:
    id: str
    w: float
    h: float
    draw: Callable | None = None
    lane: int = 0
    exits: str = "ports"  # `tip`: every way on leaves from one point (a decision)
    rim: bool = False
    aside: bool = False  # may stand in the side lane (it only says "refused")
    hub: float = 0  # half size of a mark in the middle that lines run to, instead of the box


@dataclass
class FEdge:
    src: str
    dst: str
    label: str = ""
    end: str | None = "arrow"
    start: str | None = None
    dashed: bool = False
    deco: Callable | None = None
    css: str = ""


@dataclass
class Routed:
    points: list
    back: bool
    lines: list = field(default_factory=list)
    label_at: tuple | None = None  # (rect, anchor)


@dataclass
class Plan:
    place: dict
    routes: list
    bands: list  # (x, y, w, h, lane index, title anchor)
    direction: str


def assign_layers(ids, pairs):
    """(row of each node, pairs that close a loop), by longest path from the first nodes."""
    after = {i: [] for i in ids}
    entering = dict.fromkeys(ids, 0)
    for a, b in pairs:
        if a != b:
            after[a].append(b)
            entering[b] += 1
    state, back = {}, set()

    def visit(node):
        state[node] = "open"
        for nxt in after[node]:
            if nxt not in state:
                visit(nxt)
            elif state[nxt] == "open":
                back.add((node, nxt))
        state[node] = "closed"

    for start in sorted(ids, key=lambda i: (entering[i] > 0, ids.index(i))):
        if start not in state:
            visit(start)
    ahead = [(b, a) if (a, b) in back else (a, b) for a, b in pairs if a != b]
    row = dict.fromkeys(ids, 0)
    for _ in ids:
        for a, b in ahead:
            row[b] = max(row[b], row[a] + 1)
    return row, back


def band_rows(ids, pairs, lane_of, lanes):
    """Rows when owners follow each other: independent owners share a stage, side by side."""
    links = {(lane_of[a], lane_of[b]) for a, b in pairs if lane_of[a] != lane_of[b]}
    stage, _ = assign_layers(list(range(lanes)), sorted(links))
    row, first = {}, 0
    for step in range(max(stage.values()) + 1):
        depth = 0
        for lane in (k for k in range(lanes) if stage[k] == step):
            mine = [i for i in ids if lane_of[i] == lane]
            inner, _ = assign_layers(
                mine, [(a, b) for a, b in pairs if lane_of[a] == lane == lane_of[b]]
            )
            for i in mine:
                row[i] = first + inner[i]
                depth = max(depth, inner[i] + 1)
        first += depth
    back = {(a, b) for a, b in pairs if a != b and row[b] <= row[a]}
    return row, back, stage


def settle(wanted, gaps):
    """Positions nearest to `wanted` that keep order and minimum gaps (pooled averages)."""
    offsets = [0.0]
    for gap in gaps:
        offsets.append(offsets[-1] + gap)
    blocks = []
    for value, offset in zip(wanted, offsets, strict=True):
        blocks.append([value - offset, 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            low, n = blocks.pop()
            high, m = blocks.pop()
            blocks.append([(high * m + low * n) / (m + n), m + n])
    flat = [mean for mean, count in blocks for _ in range(count)]
    return [mean + offset for mean, offset in zip(flat, offsets, strict=True)]


def _span_hits(rect, a, b, pad):
    x0, x1 = min(a[0], b[0]) - pad, max(a[0], b[0]) + pad
    y0, y1 = min(a[1], b[1]) - pad, max(a[1], b[1]) + pad
    return not (
        x1 <= rect[0] or x0 >= rect[0] + rect[2] or y1 <= rect[1] or y0 >= rect[1] + rect[3]
    )


class _Layout:
    """One attempt; the public entry is `layout`."""

    def __init__(self, nodes, edges, direction, bands, lanes, fixed_v, use_aside, families=()):
        self.families = families
        self.nodes = nodes
        self.edges = edges
        self.by = {n.id: n for n in nodes}
        self.right = direction == "right"
        self.direction = direction
        self.bands = bands if lanes else None
        self.lanes = lanes or []
        self.fixed_v = fixed_v
        self.lane_of = {n.id: n.lane for n in nodes}
        self.aside = self._pick_aside() if use_aside else {}
        self.labels = [
            balanced(e.label, 128 if e.dst in self.aside else LABEL_WIDTH[direction], 13)
            if e.label
            else []
            for e in edges
        ]
        self._rows()
        self._chains()
        self._order()

    # ---- abstract sizes ---------------------------------------------------------------------

    def su(self, i):
        if i not in self.by:
            return 0
        n = self.by[i]
        return n.w if self.right else n.h

    def sv(self, i):
        if i not in self.by:
            return 0
        n = self.by[i]
        return n.h if self.right else n.w

    def edge_v(self, i):
        return self.sv(i) / 2 + (RIM if i in self.by and self.by[i].rim else 0)

    def inset(self, i):
        return RIM if self.by[i].rim else 0

    # ---- 1 rows ------------------------------------------------------------------------------

    def _pick_aside(self):
        """Refusals that end the path: one per refusing step, reached from the main path only."""
        leaving = {e.src for e in self.edges}
        chosen, used = {}, set()
        for n in self.nodes:
            sources = [e.src for e in self.edges if e.dst == n.id]
            if not n.aside or n.id in leaving or not sources:
                continue
            host = next((s for s in sources if s not in used), None)
            if host is None or any(self.by[s].aside for s in sources):
                continue
            chosen[n.id] = host
            used.add(host)
        return chosen if len(chosen) < len(self.nodes) - 1 else {}

    def _rows(self):
        self.main = [n.id for n in self.nodes if n.id not in self.aside]
        pairs = [(e.src, e.dst) for e in self.edges if e.src in self.main and e.dst in self.main]
        self.stage = {}
        if self.bands == "along":
            self.row, self.back, self.stage = band_rows(
                self.main, pairs, self.lane_of, len(self.lanes)
            )
        else:
            self.row, self.back = assign_layers(self.main, pairs)
        self.depth = max(self.row.values()) + 1

    def _chains(self):
        """Each edge as a chain of row-to-row hops; long edges pass through empty slots."""
        self.chains, self.slot_row, self.slot_lane = [], {}, {}
        for i, e in enumerate(self.edges):
            if e.src == e.dst or e.dst in self.aside:
                self.chains.append(None)
                continue
            back = (e.src, e.dst) in self.back
            low, high = (e.dst, e.src) if back else (e.src, e.dst)
            if self.row[low] == self.row[high]:
                self.chains.append(None)
                continue
            chain = [low]
            for row in range(self.row[low] + 1, self.row[high]):
                slot = f"~{i}.{row}"
                self.slot_row[slot] = row
                self.slot_lane[slot] = self.lane_of[high if row * 2 > self.row[high] else low]
                chain.append(slot)
            self.chains.append(chain + [high])

    def row_of(self, i):
        return self.row[i] if i in self.row else self.slot_row[i]

    def band_of(self, i):
        lane = self.lane_of[i] if i in self.by else self.slot_lane[i]
        if self.bands == "across":
            return lane
        if self.bands == "along" and i in self.by:
            return lane
        return 0

    # ---- 2 order -----------------------------------------------------------------------------

    def _order(self):
        every = self.main + list(self.slot_row)
        self.hops = [
            (c, a, b)
            for c, chain in enumerate(self.chains)
            for a, b in zip(chain or [], (chain or [])[1:], strict=False)
        ]
        self.above = {i: [] for i in every}
        self.below = {i: [] for i in every}
        for _, a, b in self.hops:
            self.below[a].append(b)
            self.above[b].append(a)
        hosts = set(self.aside.values())
        start = [[i for i in every if self.row_of(i) == r] for r in range(self.depth)]

        def key(i):
            return (self.band_of(i), i in hosts)

        if self.fixed_v is not None:
            self.rows = [sorted(row, key=lambda i: self.fixed_v[i]) for row in start]
            return
        best = None
        for flip in (False, True):
            rows = [sorted(reversed(r) if flip else r, key=key) for r in start]
            for sweep in range(8):
                near = self.above if sweep % 2 == 0 else self.below
                span = range(1, self.depth) if sweep % 2 == 0 else range(self.depth - 2, -1, -1)
                for r in span:
                    spot = {i: k for row in rows for k, i in enumerate(row)}

                    def pull(i, near=near, spot=spot):
                        found = near[i]
                        return sum(spot[n] for n in found) / len(found) if found else spot[i]

                    rows[r] = sorted(rows[r], key=lambda i: (*key(i), pull(i)))
                cost = self._order_cost(rows)
                if best is None or cost < best[0]:
                    best = (cost, [list(row) for row in rows])
            rows = best[1]
            self._swap(rows, key)
            cost = self._order_cost(rows)
            if cost < best[0]:
                best = (cost, [list(row) for row in rows])
        self.rows = best[1]

    def _order_cost(self, rows):
        spot = {i: k for row in rows for k, i in enumerate(row)}
        crossed = 0
        by_gap = {}
        for _, a, b in self.hops:
            by_gap.setdefault(self.row_of(a), []).append((spot[a], spot[b]))
        for pairs in by_gap.values():
            for (a, b), (c, d) in itertools.combinations(pairs, 2):
                crossed += (a - c) * (b - d) < 0
        return crossed

    def _swap(self, rows, key):
        for _ in range(3):
            for row in rows:
                for k in range(len(row) - 1):
                    if key(row[k]) != key(row[k + 1]):
                        continue
                    before = self._order_cost(rows)
                    row[k], row[k + 1] = row[k + 1], row[k]
                    if self._order_cost(rows) >= before:
                        row[k], row[k + 1] = row[k + 1], row[k]

    # ---- 3 align -----------------------------------------------------------------------------

    def _between(self, a, b):
        both = a in self.by and b in self.by
        gap = self.edge_v(a) + self.edge_v(b) + (PIECE_GAP[self.direction] if both else 26)
        if self.bands and self.band_of(a) != self.band_of(b):
            gap += 2 * PAD + BETWEEN + (TITLE - PAD if self.right or self.bands == "along" else 0)
        return gap

    def _align(self):
        if self.fixed_v is not None:
            return dict(self.fixed_v)
        v = {}
        for row in self.rows:
            cursor = 0.0
            for k, i in enumerate(row):
                cursor += self._between(row[k - 1], i) if k else 0
                v[i] = cursor
        middle = max(max((v[i] for i in row), default=0) for row in self.rows) / 2
        for row in self.rows:
            shift = middle - (v[row[-1]] / 2 if row else 0)
            for i in row:
                v[i] += shift
        for sweep in range(24):
            span = range(self.depth) if sweep % 2 == 0 else range(self.depth - 1, -1, -1)
            for r in span:
                row = self.rows[r]
                wanted = []
                for i in row:
                    near = [
                        n
                        for n in self.above[i] + self.below[i]
                        if self.bands != "across" or self.band_of(n) == self.band_of(i)
                    ]
                    if sweep < 12 and near:
                        side = self.above[i] if sweep % 2 == 0 else self.below[i]
                        near = [n for n in near if n in side] or near
                    found = sorted(v[n] for n in near)
                    if not found:
                        wanted.append(v[i])
                    elif len(found) % 2:
                        wanted.append(found[len(found) // 2])
                    else:
                        wanted.append((found[len(found) // 2 - 1] + found[len(found) // 2]) / 2)
                gaps = [self._between(a, b) for a, b in zip(row, row[1:], strict=False)]
                for i, value in zip(row, settle(wanted, gaps), strict=True):
                    v[i] = value
        self._stack(v)
        return v

    def _stack(self, v):
        """Stand two steps exactly in line when neither has another line on that side.

        The one that branches keeps its place: first the steps above it move, then those below.
        """

        def partner(i, near, back):
            """The only neighbour of `i` on one side, when `i` is its only one too."""
            other = near[i][0] if len(near[i]) == 1 else None
            if other is None or len(back[other]) != 1:
                return None
            same = self.bands != "across" or self.band_of(other) == self.band_of(i)
            return other if same else None

        for rows, near, back in (
            (self.rows[-2::-1], self.below, self.above),
            (self.rows[1:], self.above, self.below),
        ):
            for row in rows:
                wanted = []
                for i in row:
                    other = partner(i, near, back)
                    wanted.append(v[i] if other is None or len(back[i]) > 1 else v[other])
                gaps = [self._between(a, b) for a, b in zip(row, row[1:], strict=False)]
                for i, value in zip(row, settle(wanted, gaps), strict=True):
                    v[i] = value

    def _split_lanes(self, v):
        """Push lanes apart so that no lane reaches into the next; returns each lane's range."""
        ranges = {}
        groups = (
            [list(range(len(self.lanes)))]
            if self.bands == "across"
            else [
                [k for k in range(len(self.lanes)) if self.stage[k] == s]
                for s in range(max(self.stage.values()) + 1)
            ]
        )
        head = TITLE if self.right or self.bands == "along" else PAD
        for lanes in groups:
            edge = None
            for lane in lanes:
                mine = [i for i in v if self._sits(i) == lane]
                real = [i for i in mine if i in self.by] or mine
                if not real:
                    ranges[lane] = (edge or 0, (edge or 0) + 60)
                    edge = ranges[lane][1] + BETWEEN
                    continue
                low = min(v[i] - self.edge_v(i) for i in real) - head
                high = max(v[i] + self.edge_v(i) for i in real) + PAD
                if self.bands == "across" and not self.right:
                    need = measure(self.lanes[lane], 13, bold=True) + 36
                    if high - low < need:
                        low, high = low - (need - high + low) / 2, high + (need - high + low) / 2
                shift = 0 if edge is None or (self.bands == "along" and low >= edge) else edge - low
                for i in mine:
                    v[i] += shift
                ranges[lane] = (low + shift, high + shift)
                edge = high + shift + BETWEEN
        return ranges

    def _sits(self, i):
        if i in self.by:
            return self.lane_of[i]
        return self.slot_lane[i] if self.bands == "across" else None

    # ---- 4 route -----------------------------------------------------------------------------

    def _ports(self, v):
        """Where on its side each hop leaves and enters."""
        leave, enter = {}, {}
        for i in v:
            for table, hops, other in (
                (leave, [h for h in self.hops if h[1] == i], 2),
                (enter, [h for h in self.hops if h[2] == i], 1),
            ):
                if not hops:
                    continue
                hops.sort(key=lambda h, other=other: (v[h[other]], h[0]))
                tip = i in self.by and (
                    self.by[i].hub or (self.by[i].exits == "tip" and other == 2)
                )
                usable = max(0, self.sv(i) - 36)
                step = min(56, usable / (len(hops) - 1)) if len(hops) > 1 else 0
                for k, hop in enumerate(hops):
                    spread = 0 if tip or i not in self.by else (k - (len(hops) - 1) / 2) * step
                    table[hop] = v[i] + spread
                self._two_ways(i, hops, table)
        self._straighten(v, leave, enter)
        return leave, enter

    def _two_ways(self, i, hops, table):
        """Lines that come back keep clear of the lines that go, also at a hub."""
        hub = self.by[i].hub if i in self.by else 0
        ways = [self._comes_back(h) for h in hops]
        if hub and any(ways) and not all(ways):
            first = 1 if ways[0] else -1
            for hop, back in zip(hops, ways, strict=True):
                table[hop] += first * (-1 if back else 1) * hub * 0.45

    def _comes_back(self, hop):
        edge = self.edges[hop[0]]
        return (edge.src, edge.dst) in self.back

    def _straighten(self, v, leave, enter):
        """Slide a port or an empty slot sideways where that takes a small jog out of a line."""

        def free(i, spot, table, end, hop):
            """True when `spot` lies on the side of `i` and keeps clear of its other ports."""
            if self.by[i].hub:
                return False
            others = [table[h] for h in table if h[end] == i and h != hop]
            return abs(spot - v[i]) <= self.sv(i) / 2 - 18 and all(
                abs(spot - o) >= 18 for o in others
            )

        for hop in sorted(self.hops, key=lambda h: abs(leave[h] - enter[h])):
            _, a, b = hop
            hubs = [self.by[i].hub for i in (a, b) if i in self.by and self.by[i].hub]
            if len(hubs) == 2 and 0 < abs(leave[hop] - enter[hop]) <= min(hubs) * 0.5:
                if leave[hop] == v[a]:
                    leave[hop] = enter[hop]
                elif enter[hop] == v[b]:
                    enter[hop] = leave[hop]
                continue
            if not 0 < abs(leave[hop] - enter[hop]) < 56:
                continue
            tip = a in self.by and (self.by[a].hub or self.by[a].exits == "tip")
            if b in self.by and free(b, leave[hop], enter, 2, hop):
                enter[hop] = leave[hop]
            elif a in self.by and not tip and free(a, enter[hop], leave, 1, hop):
                leave[hop] = enter[hop]
            elif a not in self.by and self._slot_free(a, enter[hop], v):
                self._shift_slot(a, enter[hop], v, leave, enter)
            elif b not in self.by and self._slot_free(b, leave[hop], v):
                self._shift_slot(b, leave[hop], v, leave, enter)

    def _slot_free(self, slot, spot, v):
        row = self.rows[self.row_of(slot)]
        return all(abs(spot - v[i]) >= self.edge_v(i) + 20 for i in row if i != slot)

    def _shift_slot(self, slot, spot, v, leave, enter):
        v[slot] = spot
        for table, end in ((leave, 1), (enter, 2)):
            for hop in table:
                if hop[end] == slot:
                    table[hop] = spot

    def _tracks(self, leave, enter):
        """Rank of each bending hop inside its gap, chosen to cross the fewest lines."""
        ranks = {}
        for r in range(self.depth - 1):
            hops = [h for h in self.hops if self.row_of(h[1]) == r]
            bent = [h for h in hops if abs(leave[h] - enter[h]) > 0.5]
            straight = [h for h in hops if h not in bent]
            stems = {}
            for h in bent:
                shared = h[1] in self.by and (self.by[h[1]].hub or self.by[h[1]].exits == "tip")
                stem = (h[1], self._comes_back(h)) if shared else h
                stems.setdefault(stem, []).append(h)
            groups = list(stems.values())

            def cost(order, bent=bent, straight=straight):
                rank = {h: k for k, group in enumerate(order) for h in group}
                total = 0
                for h, g in itertools.combinations(bent, 2):
                    if rank[h] == rank[g]:
                        continue
                    first, last = (h, g) if rank[h] < rank[g] else (g, h)
                    lo, hi = sorted((leave[first], enter[first]))
                    total += lo < leave[last] < hi
                    lo, hi = sorted((leave[last], enter[last]))
                    total += lo < enter[first] < hi
                    if abs(enter[first] - leave[last]) < 6:
                        total += 5
                for h in bent:
                    lo, hi = sorted((leave[h], enter[h]))
                    total += sum(lo < leave[s] < hi for s in straight)
                return total

            if len(groups) <= 5:
                order = min(itertools.permutations(groups), key=cost, default=())
            else:
                order = sorted(groups, key=lambda g: -abs(leave[g[0]] - enter[g[0]]))
            for k, group in enumerate(order):
                for h in group:
                    ranks[h] = (k, len(groups))
        return ranks

    def _gap_needs(self, ranks, extra):
        """Room along u between two rows: bends, labels and the edges of owner areas."""
        needs = []
        for r in range(self.depth - 1):
            count = max((ranks[h][1] for h in ranks if self.row_of(h[1]) == r), default=0)
            room = 0
            for c, a, _ in self.hops:
                if self.row_of(a) != r or not self.labels[c] or a not in self.by:
                    continue
                lines = self.labels[c]
                room = max(
                    room,
                    max(measure(t, 13) for t in lines) + 26
                    if self.right
                    else LABEL_LINE * len(lines) + 26,
                )
            bends = 20 + TRACK * max(0, count - 1) if count else 0
            need = max(MIN_GAP[self.direction], room + bends) + extra.get(r, 0)
            rims = max(
                (self.inset(i) for row in self.rows[r : r + 2] for i in row if i in self.by),
                default=0,
            )
            need += 2 * rims
            if self.bands == "along" and self._turns(r):
                need = max(need, 2 * PAD + BETWEEN + (0 if self.right else TITLE - PAD + 18))
            needs.append(need)
        return needs

    def _turns(self, r):
        """True when one owner area ends and the next begins after row r."""
        stage = {self.stage[self.lane_of[i]] for i in self.rows[r] if i in self.by}
        after = {self.stage[self.lane_of[i]] for i in self.rows[r + 1] if i in self.by}
        return stage != after

    def run(self):
        plan = None
        extra = {0: 30} if self.families else {}
        for turn in range(7):
            plan, failed = self._attempt(extra)
            if turn < 2 and self.bands == "along":
                failed |= self.astride
            if not failed:
                return plan
            for r in failed:
                extra[r] = extra.get(r, 0) + 22
        return plan

    def _attempt(self, extra):
        v = self._align()
        ranges = self._split_lanes(v) if self.bands else {}
        leave, enter = self._ports(v)
        self.slot_v = {i: v[i] for i in self.slot_row}
        ranks = self._tracks(leave, enter)
        needs = self._gap_needs(ranks, extra)
        thick = [max((self.su(i) for i in row), default=0) for row in self.rows]
        top, cursor = [], 0.0
        for r in range(self.depth):
            top.append(cursor)
            cursor += thick[r] + (needs[r] if r < self.depth - 1 else 0)
        place = {}  # id -> (u, v, su, sv) of the top corner
        for i in self.main:
            r = self.row[i]
            place[i] = (top[r] + (thick[r] - self.su(i)) / 2, v[i] - self.sv(i) / 2)
            place[i] += (self.su(i), self.sv(i))
        high_v = max(
            [max(p[1] + p[3] + self.inset(i) for i, p in place.items())]
            + [b for _, b in ranges.values()]
            + [v[i] + 14 for i in self.slot_row]
        )
        side = self._place_aside(place, high_v, thick, top)
        routes = []
        for c, e in enumerate(self.edges):
            chain = self.chains[c]
            back = (e.src, e.dst) in self.back
            if chain is None:
                routes.append(Routed(self._special(e, place, side, high_v), False))
                continue
            points = []
            for a, b in zip(chain, chain[1:], strict=False):
                hop = (c, a, b)
                r = self.row_of(a)
                u0 = place[a][0] + place[a][2] if a in place else top[r]
                u1 = place[b][0] if b in place else top[r + 1] + thick[r + 1]
                points.append((u0, leave[hop]))
                if hop in ranks:
                    rank, count = ranks[hop]
                    turn = self._turn_at(top[r] + thick[r], needs[r], rank, count, c, r)
                    points += [(turn, leave[hop]), (turn, enter[hop])]
                points.append((u1, enter[hop]))
            points = self._trim(points, e, chain, back)
            routes.append(Routed(points, back))
        plan = self._to_page(place, routes, ranges, top, thick)
        failed = self._place_labels(plan)
        fences = self._fences(plan)[0]
        self.astride = self._gaps_of(
            c
            for c, route in enumerate(plan.routes)
            if route.label_at and any(_straddles(route.label_at[0], f) for f in fences)
        )
        return plan, self._gaps_of(failed)

    def _gaps_of(self, some):
        """The gaps between rows that these edges pass through."""
        chains = [self.chains[c] for c in some if self.chains[c]]
        return {self.row_of(a) for chain in chains for a in chain[:-1]}

    def _turn_at(self, start, gap, rank, count, c, r):
        """Bends sit near the row they leave, so the label has the longer run after them."""
        rims = max((self.inset(i) for i in self.rows[r] if i in self.by), default=0)
        first = start + rims + 20
        if not any(self.labels):
            first = start + (gap - TRACK * (count - 1)) / 2
        return first + TRACK * rank

    def _trim(self, points, e, chain, back):
        """Stop short of the piece for an arrowhead, and outside a rim for any end mark."""
        first, last = chain[0], chain[-1]
        head, tail = (e.end, e.start) if back else (e.start, e.end)
        mark = e.deco is not None
        if head or mark:
            u, w = points[0]
            points[0] = (u + self.inset(first) + (0 if mark else TIP), w)
        if tail or mark:
            u, w = points[-1]
            points[-1] = (u - self.inset(last) - (0 if mark else TIP), w)
        return points

    def _place_aside(self, place, high_v, thick, top):
        """Stand each refusal beside its step, past everything on the main path."""
        if not self.aside:
            return {}
        reach = 0
        for c, e in enumerate(self.edges):
            if e.dst in self.aside and self.labels[c]:
                lines = self.labels[c]
                wide = max(measure(t, 13) for t in lines) + 30
                reach = max(reach, LABEL_LINE * len(lines) + 34 if self.right else wide)
        extra_runs = sum(e.dst in self.aside for e in self.edges) - len(self.aside)
        lane = high_v + max(56, reach) + TRACK * extra_runs
        if self.bands:
            lane += 12
        order = sorted(self.aside, key=lambda i: place[self.aside[i]][0])
        wanted = [place[self.aside[i]][0] + place[self.aside[i]][2] / 2 for i in order]
        gaps = [
            (self.su(a) + self.su(b)) / 2 + 2 * RIM + 24
            for a, b in zip(order, order[1:], strict=False)
        ]
        for i, middle in zip(order, settle(wanted, gaps), strict=True):
            hub = self.by[i].hub
            near = lane - (self.sv(i) / 2 - hub if hub else 0)  # nothing stands before a hub
            place[i] = (middle - self.su(i) / 2, near, self.su(i), self.sv(i))
        return {i: lane for i in order}

    def _special(self, e, place, side, high_v):
        """Routes that are not row to row: into the side lane, to itself, or within one row."""
        pu, pv, su, sv = place[e.src]
        if e.src == e.dst:
            out = pv + sv
            return [
                (pu + su * 0.3, out),
                (pu + su * 0.3, out + 26),
                (pu + su * 0.7, out + 26),
                (pu + su * 0.7, out + TIP + self.inset(e.src)),
            ]
        qu, qv, tu, _tv = place[e.dst]
        stop = qv - self.inset(e.dst) - TIP
        if e.dst in side:
            sources = [x.src for x in self.edges if x.dst == e.dst]
            host = pu + su / 2
            if self.by[e.dst].hub:
                spot = qu + tu / 2
                if abs(spot - host) < 1:
                    return [(host, pv + sv), (host, stop)]
                run = high_v + 16 + TRACK * sources.index(e.src)
                return [(host, pv + sv), (host, run), (spot, run), (spot, stop)]
            if qu + 14 <= host <= qu + tu - 14:
                return [(host, pv + sv), (host, stop)]
            spot = qu + tu * (0.25 if host < qu else 0.75)
            run = high_v + 16 + TRACK * sources.index(e.src)
            return [(host, pv + sv), (host, run), (spot, run), (spot, stop)]
        # Same row: straight across when they are neighbours.
        middle = pu + su / 2
        if qv > pv:
            return [(middle, pv + sv), (middle, stop)]
        return [(middle, pv), (middle, qv + place[e.dst][3] + self.inset(e.dst) + TIP)]

    # ---- to the page ---------------------------------------------------------------------------

    def _to_page(self, place, routes, ranges, top, thick):
        def rect(u, v, su, sv):
            return (u, v, su, sv) if self.right else (v, u, sv, su)

        boxes = {i: rect(*p) for i, p in place.items()}
        for route in routes:
            route.points = [(u, w) if self.right else (w, u) for u, w in route.points]
        bands = []
        end = top[-1] + thick[-1]
        if self.bands == "across":
            head = PAD if self.right else TITLE
            for lane, (a, b) in ranges.items():
                bands.append((*rect(-head, a, end + head + PAD, b - a), lane, "start"))
        elif self.bands == "along":
            low = min(a for a, _ in ranges.values())
            high = max(b for _, b in ranges.values())
            low = min([low, *(v - 16 for v in self.slot_v.values())])
            high = max([high, *(v + 16 for v in self.slot_v.values())])
            starts = {}
            for s in range(max(self.stage.values()) + 1):
                lanes = [k for k in ranges if self.stage[k] == s]
                rows = [
                    r
                    for r in range(self.depth)
                    if any(i in self.by and self.lane_of[i] in lanes for i in self.rows[r])
                ]
                if not rows:
                    continue
                starts[s] = (top[rows[0]] - (PAD if self.right else TITLE), lanes)
            order = sorted(starts.values(), key=lambda item: item[0])
            for (u0, lanes), after in zip(order, [*order[1:], None], strict=True):
                u1 = after[0] - BETWEEN if after else end + PAD
                for k, lane in enumerate(lanes):
                    a = low if k == 0 else (ranges[lanes[k - 1]][1] + ranges[lane][0]) / 2
                    b = (
                        high
                        if k == len(lanes) - 1
                        else (ranges[lane][1] + ranges[lanes[k + 1]][0]) / 2 - BETWEEN
                    )
                    a += BETWEEN / 2 if k else 0
                    b += BETWEEN / 2 if k < len(lanes) - 1 else 0
                    bands.append((*rect(u0, a, u1 - u0, b - a), lane, "start"))
        return Plan(boxes, routes, bands, self.direction)

    # ---- 5 label -----------------------------------------------------------------------------

    def _place_labels(self, plan):
        """Set titles, then labels, beside the lines; returns the edges left without a place."""
        busy = []
        thick = (draw_look.current().stroke - 2) / 2
        fences = self._fences(plan)
        for k, (x, y, w, h, lane, _) in enumerate(plan.bands):
            wide = measure(self.lanes[lane], 13, bold=True)
            spots = [("start", x + 18), ("end", x + w - 18 - wide)]
            for anchor, left in spots:  # noqa: B007 -- the last one tried is used below
                rect = (left, y + 14, wide, 14)
                if not any(
                    _span_hits(rect, a, b, 3)
                    for r in plan.routes
                    for a, b in draw_check.segments(r.points)
                ):
                    break
            else:
                anchor, rect = "start", (x + 18, y + 14, wide, 14)
            plan.bands[k] = (x, y, w, h, lane, anchor)
            busy.append(rect)
        boxes = [
            (x - self.inset(i), y - self.inset(i), w + 2 * self.inset(i), h + 2 * self.inset(i))
            for i, (x, y, w, h) in plan.place.items()
        ]
        failed = set()
        order = sorted(
            (c for c in range(len(self.edges)) if self.labels[c]),
            key=lambda c: -len(plan.routes[c].points),
        )
        for c in order:
            route, lines = plan.routes[c], self.labels[c]
            route.lines = lines
            wide = max(measure(t, 13) for t in lines)
            tall = LABEL_LINE * len(lines) - 3
            spot = None
            spots = list(self._spots(route, wide, tall, c))
            spots.sort(
                key=lambda s, busy=tuple(busy), c=c: (
                    any(_straddles(s[0], f) for f in fences[self.edges[c].dst in self.aside]),
                    any(overlaps(s[0], b, 14) for b in busy),
                )
            )
            for rect, anchor in spots:
                if any(overlaps(rect, b, 5) for b in boxes) or any(
                    overlaps(rect, b, 6) for b in busy
                ):
                    continue
                if any(
                    _span_hits(rect, a, b, thick + (3 if other is route else 6))
                    for other in plan.routes
                    for a, b in draw_check.segments(other.points)
                ):
                    continue
                spot = (rect, anchor)
                break
            if spot is None:
                failed.add(c)
                (ax, ay), (bx, by) = max(
                    draw_check.segments(route.points),
                    key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]),
                )
                spot = (((ax + bx) / 2 + 8, (ay + by) / 2 - tall - 6, wide, tall), "start")
            route.label_at = spot
            busy.append(spot[0])
        self._widen_bands(plan)
        return failed

    def _fences(self, plan):
        """Area edges a label should not cross: for lines between rows, and into the side lane.

        Areas stacked along the flow can still grow sideways, so there only their ends count.
        """
        exact = [b[:4] for b in plan.bands] + [family_area(plan, f) for f in self.families]
        if self.bands != "along" or len(set(self.stage.values())) < len(self.stage):
            return exact, exact
        far = 1e5
        if self.right:
            return [(x, -far, w, 2 * far) for x, _, w, _ in exact], exact
        return [(-far, y, 2 * far, h) for _, y, _, h in exact], exact

    def _widen_bands(self, plan):
        """Let stacked owner areas reach past the labels written on them."""
        if self.bands != "along" or not plan.bands:
            return
        k = 1 if self.right else 0
        low = min(b[k] for b in plan.bands)
        high = max(b[k] + b[k + 2] for b in plan.bands)
        for e, route in zip(self.edges, plan.routes, strict=True):
            if route.label_at and e.dst not in self.aside:
                rect = route.label_at[0]
                low, high = min(low, rect[k] - 14), max(high, rect[k] + rect[k + 2] + 14)
        first, last = min(b[k] for b in plan.bands), max(b[k] + b[k + 2] for b in plan.bands)
        for i, band in enumerate(plan.bands):
            band = list(band)
            start = low if band[k] < first + 0.5 else band[k]
            stop = high if band[k] + band[k + 2] > last - 0.5 else band[k] + band[k + 2]
            band[k], band[k + 2] = start, stop - start
            plan.bands[i] = tuple(band)

    def _spots(self, route, wide, tall, c):
        """Candidate label places: beside the longest own runs, from their middle outwards."""
        source = self.by[self.edges[c].src]
        shared = (source.exits == "tip" or source.hub) and self.edges[c].dst not in self.aside
        thick = (draw_look.current().stroke - 2) / 2
        runs = draw_check.segments(route.points)
        ranked = sorted(
            range(len(runs)),
            key=lambda k: (
                shared and k == 0 and len(runs) > 1,
                -(abs(runs[k][0][0] - runs[k][1][0]) + abs(runs[k][0][1] - runs[k][1][1])),
            ),
        )
        for k in ranked:
            (ax, ay), (bx, by) = runs[k]
            level = abs(ay - by) < 0.01
            low, high = sorted((ax, bx) if level else (ay, by))
            size = wide if level else tall
            room = high - low - size
            if room < 6:
                continue
            middle = low + room / 2
            steps = [0.0]
            shift = 6.0
            while shift < room / 2:
                steps += [-shift, shift]
                shift += 6
            for step in steps:
                at = middle + step
                if level:
                    yield (at, ay - 7 - thick - tall, wide, tall), "middle"
                    yield (at, ay + 7 + thick, wide, tall), "middle"
                else:
                    yield (ax + 10 + thick, at, wide, tall), "start"
                    yield (ax - 10 - thick - wide, at, wide, tall), "end"


def _straddles(rect, area):
    """True when a text lies partly on an area: it reads better wholly on or off it."""
    inside = _span_hits(rect, area[:2], (area[0] + area[2], area[1] + area[3]), 0)
    return inside and not (
        rect[0] >= area[0] + 4
        and rect[1] >= area[1] + 4
        and rect[0] + rect[2] <= area[0] + area[2] - 4
        and rect[1] + rect[3] <= area[1] + area[3] - 4
    )


def family_area(plan, ids, pad=18):
    """The area around some pieces of a plan."""
    boxes = [plan.place[i] for i in ids]
    x0, y0 = min(b[0] for b in boxes) - pad, min(b[1] for b in boxes) - pad
    x1 = max(b[0] + b[2] for b in boxes) + pad
    y1 = max(b[1] + b[3] for b in boxes) + pad
    return (x0, y0, x1 - x0, y1 - y0)


def layout(
    nodes,
    edges,
    direction="down",
    bands=None,
    lanes=None,
    fixed_v=None,
    aside=False,
    families=(),
):
    """Plan one drawing; see the module text for what each choice means.

    `families` are groups of ids that get an area of their own, for trees.
    """
    return _Layout(nodes, edges, direction, bands, lanes, fixed_v, aside, families).run()


def _reach(route, e, plan, by, tip):
    """The points of a line, run on to a hub in the middle of its box, or cut for its arrowhead."""
    points = list(route.points)
    ends = ((0, 1, e.dst), (-1, -2, e.src)) if route.back else ((0, 1, e.src), (-1, -2, e.dst))
    for at, near, i in ends:
        (x, y), (nx, ny) = points[at], points[near]
        x0, y0, w, h = plan.place[i]
        cx, cy = x0 + w / 2, y0 + h / 2
        head = i == e.dst and bool(e.end)
        ux, uy = (x > nx) - (x < nx), (y > ny) - (y < ny)
        hub = by[i].hub if i in by else 0
        off = abs(cy - y if ux else cx - x)
        if hub and off < hub * 0.6:
            edge = (hub * hub - off * off) ** 0.5 if draw_look.current().round else hub
            stop = edge + (TIP + tip if head else 0)
            points[at] = (cx - ux * stop, y) if ux else (x, cy - uy * stop)
        elif head and tip:
            points[at] = (x - ux * tip, y - uy * tip)
    return points


def draw(cv, plan, nodes, edges, zones=(), names=(), only=None, dx=0.0, dy=0.0):
    """Draw areas, connectors, labels and pieces of a plan into a canvas."""
    by = {n.id: n for n in nodes}
    for x, y, w, h, lane, anchor in plan.bands:
        cv.area(x + dx, y + dy, w, h, zones[lane], names[lane], anchor)
    for c, (e, route) in enumerate(zip(edges, plan.routes, strict=True)):
        if only is not None and not only(c, e):
            continue
        simple = e.end == "arrow" and not (e.start or e.deco)
        points = _reach(route, e, plan, by, cv.look.tip if simple else 0)
        points = [(x + dx, y + dy) for x, y in points]
        d, length = cv.look.line(points, rounded), rounded(points, cv.look.bend)[1]
        looks = "edge" + (" dashed" if e.dashed or route.back else "")
        own = cv.look.line_class(e.src, e.dst) if simple else ""
        looks = " ".join(filter(None, (looks, e.css, own)))
        head, tail = (e.end, e.start) if route.back else (e.start, e.end)
        marks = [
            f'marker-{at}="url(#{cv.look.marker(mark, e.src, e.dst) if simple else mark})"'
            for at, mark in (("start", head), ("end", tail))
            if mark
        ]
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        cv.path(
            d,
            looks,
            "edges",
            " ".join(marks),
            (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)),
        )
        if e.deco:
            e.deco(cv, points, route.back)
        cv.routes.append(points)
        flow = list(reversed(points)) if route.back else points
        if e.end:
            cv.ends.append(flow)
        cv.flows.append((rounded(flow, cv.look.bend)[0], length, e.dst))
        if route.label_at:
            (x, y, w, h), anchor = route.label_at
            at = {"start": x, "middle": x + w / 2, "end": x + w}[anchor] + dx
            cv.ticket_rects.append((x + dx, y + dy, w, h))
            for k, line in enumerate(route.lines):
                cv.text(
                    at,
                    y + dy + 11 + LABEL_LINE * k,
                    line,
                    cv.look.label,
                    anchor,
                    13,
                    layer="tickets",
                    role="label",
                )
    for n in nodes:
        if n.draw:
            x, y, w, h = plan.place[n.id]
            n.draw(cv, x + dx, y + dy, w, h)
    return cv


def cost(cv):
    """How far a finished drawing is from good: faults first, then crossings, bends and shape."""
    x0, y0, x1, y1 = cv.bounds
    w, h = x1 - x0, y1 - y0
    bends = sum(max(0, len(points) - 2) for points in cv.routes)
    run = sum(
        abs(a[0] - b[0]) + abs(a[1] - b[1]) for p in cv.routes for a, b in draw_check.segments(p)
    )
    shape = max(0, w - 920) * 0.6 + max(0, h - 900) * 0.35 + max(0, h / max(w, 1) - 1.3) * 90
    return (
        1000 * len(draw_check.faults(cv))
        + 140 * len(draw_check.crossings(cv))
        + 7 * bends
        + 0.03 * run
        + 0.00012 * w * h
        + shape
    )


def best(candidates):
    """Draw every candidate (a callable returning a canvas) and keep the cheapest."""
    found = None
    for candidate in candidates:
        cv = candidate()
        price = cost(cv) + getattr(cv, "handicap", 0)
        if found is None or price < found[0]:
            found = (price, cv)
    return found[1]
