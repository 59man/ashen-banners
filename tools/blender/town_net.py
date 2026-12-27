"""Where people can be in a painted town (owner notes 118, 119): written into places.json by town.py, walked by ui/town_picture.gd.

net     the roads as points and the pairs that touch; exits: the points where a road leaves the picture or the gate
doors   for each layer the ways from its doors to the net, round everything that stands there
guards  for each layer the posts at the gate and before the keep; beats: the stretches of a wall's walk
scenes  what the faction's people do there (town_<kind>.py, SCENES)
A point is [x, y, pixels in a metre, the layers that stand before it (left out when none do)]."""
import heapq
from math import ceil, cos, floor, pi, sin

import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

from town_kit import FEET, GROUND, MARKS, ROADS, TOWN, curve, hull_2d, inside, land  # noqa: F401

CELL = .5


class Net:
    def __init__(self, base, layers, px, per_metre, size, squares):
        self.layers, self.px, self.per_metre, self.size, self.squares = layers, px, per_metre, size, squares
        self.trees = {n: self.tree(l[1]) for n, l in layers.items() if not n.endswith("_work")}
        self.eye = bpy.context.scene.camera.matrix_world.translation.copy()
        self.solid = {}

    @staticmethod
    def tree(objs):
        """All faces of a layer. One tree each: the levels of a building share faces, and a ray through the scene meets only one of two in the same place."""
        at, faces = [], []
        for o in objs:
            if o.type == "MESH":
                k = len(at)
                at += [o.matrix_world @ v.co for v in o.data.vertices]
                faces += [[k + i for i in p.vertices] for p in o.data.polygons]
        return BVHTree.FromPolygons(at, faces) if faces else None

    def ground(self, x, y):
        return max([land(x, y)] + [land(*c) + .2 for c, a, b in self.squares if abs(x - c[0]) < a and abs(y - c[1]) < b])

    def point(self, p, z=None, own=""):
        """`own`: people in the yard of this building are behind it only when it hides them whole, not behind a fence or a rack of spears."""
        q = V((p[0], p[1], self.ground(p[0], p[1]) if z is None else z))
        before = set()
        for n, tree in self.trees.items():
            hidden = 0
            for h in (.5, 1.3):
                way = q + V((0, 0, h)) - self.eye
                hidden += tree is not None and tree.ray_cast(self.eye, way.normalized(), way.length - .35)[0] is not None
            if hidden > (n.rsplit("_", 1)[0] == own):
                before.add(n)
        x, y = self.px(q)
        out = [round(x, 1), round(y, 1), round(self.per_metre(q), 2)]
        return out + [sorted(before)] if before else out

    def fires(self, town):
        """The cells of open fires on the ground, and of the rings people dance in round them."""
        out = set()
        rings = [hull_2d([V((p[0], p[1], 0)) for p in s["at"]]) for s in town.SCENES if s["do"] == "ring"]
        for p, size in MARKS["fire"]:
            if p.z < land(p.x, p.y) + 1 and p.y < TOWN["edge"]:
                rings.append([V((p.x + cos(a * pi / 8) * size, p.y + sin(a * pi / 8) * size)) for a in range(16)])
        for poly in rings:
            x0, x1, y0, y1 = min(p.x for p in poly), max(p.x for p in poly), min(p.y for p in poly), max(p.y for p in poly)
            for i in range(floor(x0 / CELL) - 1, ceil(x1 / CELL) + 2):
                for j in range(floor(y0 / CELL) - 1, ceil(y1 / CELL) + 2):
                    if inside(V((i * CELL, j * CELL)), poly, .5):
                        out.add((i, j))
        return out

    def round(self, solid):
        """The roads' points for walking: round what stands or burns on a road (owner note 131)."""
        out = []
        for line, w in ROADS:
            pts = [p.to_2d() for i, p in enumerate(line) if not (i % 2 and i != len(line) - 1 or p.y > TOWN["edge"] + 12)]
            new, i = pts[:1], 0
            while i < len(pts) - 1:
                j, found = i + 1, None
                if not self.clear(pts[i], pts[j], solid):
                    for j in range(i + 1, len(pts)):  # the next point that can be reached: not in the fire, nor shut in beside it
                        g = (round(pts[j].x / CELL), round(pts[j].y / CELL))
                        if g not in solid:
                            found = self.search((round(pts[i].x / CELL), round(pts[i].y / CELL)), {g: 0}, solid)
                        if found:
                            break
                if found:
                    way = [pts[i]] + self.straight(found, solid)[1:-1] + [pts[j]]
                    for a, b in zip(way, way[1:]):
                        n = max(1, ceil((b - a).length / 2))
                        new += [a.lerp(b, t / n) for t in range(1, n + 1)]
                    i = j
                else:
                    i += 1
                    new.append(pts[i])
            out.append((new, w))
        return out

    @staticmethod
    def clear(a, b, solid):
        n = max(1, ceil((b - a).length / .25))
        return all((round(a.lerp(b, t / n).x / CELL), round(a.lerp(b, t / n).y / CELL)) not in solid for t in range(n + 1))

    def roads(self, solid):
        """The points of all roads inside the town, the pairs one can walk between, and the ways out."""
        at, links, exits, self.nodes = [], [], [], []
        for line, w in self.round(solid):
            last = None
            for p in line:
                x, y = self.px((p.x, p.y, land(p.x, p.y)))
                if not -90 < x < self.size[0] + 90 or y > self.size[1] + 90:
                    last = None
                    continue
                k = len(self.nodes)
                self.nodes.append((p, w, len(at) if last is None else at[last][1]))
                at.append((self.point(p), k if last is None else at[last][1]))
                if last is not None:
                    links.append([last, k])
                if x < -20 or x > self.size[0] + 20 or y > self.size[1] + 20 or p.y > TOWN["edge"] + 9:
                    exits.append(k)
                last = k
        for a, (p, w, road) in enumerate(self.nodes):
            near = {}
            for b, (q, v, other) in enumerate(self.nodes):
                d = (p - q).length
                if other != road and d < max(w, v) / 2 + 1 and d < near.get(other, (99, 0))[0] and (self.clear(p, q, solid) or not self.clear(p, p, solid) or not self.clear(q, q, solid)):
                    near[other] = (d, b)
            links += [[a, b] for _, b in near.values() if [b, a] not in links]
        return [p for p, _ in at], links, exits

    def blocked(self, objs):
        """The cells of CELL metres that something at knee to shoulder height stands on."""
        out = set()
        for o in objs:
            if o.type != "MESH" or o in GROUND or o.name.startswith("earth"):
                continue
            c = [o.matrix_world @ V(b) for b in o.bound_box]
            g = self.ground(sum(p.x for p in c) / 8, sum(p.y for p in c) / 8)
            if max(p.z for p in c) < g + .5 or min(p.z for p in c) > g + 1.7:
                continue
            poly = hull_2d(c)
            if len(poly) < 3:
                continue
            x0, x1, y0, y1 = min(p.x for p in poly), max(p.x for p in poly), min(p.y for p in poly), max(p.y for p in poly)
            for i in range(floor(x0 / CELL) - 1, ceil(x1 / CELL) + 2):
                for j in range(floor(y0 / CELL) - 1, ceil(y1 / CELL) + 2):
                    if inside(V((i * CELL, j * CELL)), poly, .3):
                        out.add((i, j))
        return out

    def way(self, foot, front, own, solid):
        """From a door to the nearest point of a road: [points], the number of that point; None if there is no way."""
        d = (front - foot).to_2d().normalized()
        start = front.to_2d()
        s = (round(start.x / CELL), round(start.y / CELL))
        goals = {}
        for k, (p, w, _) in enumerate(self.nodes):
            if (p - start).length < 26:
                goals.setdefault((round(p.x / CELL), round(p.y / CELL)), k)
        line = self.search(s, goals, solid, 3)
        if line is None:
            return None
        return [foot.to_2d(), start] + self.straight(line, solid)[1:], goals[(round(line[-1].x / CELL), round(line[-1].y / CELL))]

    @staticmethod
    def search(s, goals, solid, doorstep=0):
        """The shortest way over free cells from cell `s` to the nearest of `goals`; None if there is none. `doorstep`: so near `s` every cell is free."""
        free = lambda c: c not in solid or abs(c[0] - s[0]) + abs(c[1] - s[1]) < doorstep
        todo, seen = [(0, s, None)], {}
        while todo:
            cost, c, back = heapq.heappop(todo)
            if c in seen:
                continue
            seen[c] = back
            if c in goals:
                line = [c]
                while seen[line[-1]]:
                    line.append(seen[line[-1]])
                return [V((i * CELL, j * CELL)) for i, j in reversed(line)]
            if len(seen) > 9000:
                return None
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    n = (c[0] + i, c[1] + j)
                    if (i or j) and n not in seen and free(n) and free((c[0] + i, c[1])) and free((c[0], c[1] + j)):
                        heapq.heappush(todo, (cost + (i * i + j * j) ** .5, n, c))
        return None

    def straight(self, pts, solid):
        """The same way without the corners of the cells."""
        out, i = [pts[0]], 0
        while i < len(pts) - 1:
            j = len(pts) - 1
            while j > i + 1:
                if self.clear(pts[i], pts[j], solid):
                    break
                j -= 1
            out.append(pts[j])
            i = j
        return out

    def dense(self, pts, own="", step=1.6):
        """The line as points close enough for what hides it to change along it."""
        out = []
        for a, b in zip(pts, pts[1:]):
            n = max(1, round((b - a).length / step))
            out += [self.point(a.lerp(b, i / n), own=own) for i in range(n)]
        return out + [self.point(pts[-1], own=own)]


def write(places, base, layers, px, per_metre, town):
    net = Net(base, layers, px, per_metre, places["size"], town.SQUARES)
    fixed = net.blocked([o for o in base] + [o for n, l in layers.items() if n.startswith("houses") for o in l[1]]) | net.fires(town)
    pts, links, exits = net.roads(fixed)
    places["net"] = {"at": pts, "links": links, "exits": exits}
    through = [(a, b) for a, b in links if not net.clear(net.nodes[a][0], net.nodes[b][0], fixed)]
    print("NET roads still through something: %d of %d" % (len(through), len(links)), [tuple(round(c) for c in net.nodes[a][0]) for a, _ in through[:12]])
    lost = 0
    for name, (key, objs, marks, _) in layers.items():
        if name.endswith("_work") or name.endswith("_0") or key == "towers":
            continue
        doors = [(a, b, w) for (a, w), (b, _) in zip(marks["door"], marks["front"])]
        info = places["layers"][name]
        if key in ("wall", "keep", "den") and doors:
            wide = [d for d in doors if d[2] >= 2] or doors[:1]
            info["guards"] = []
            for a, b, w in wide:
                f = (b - a).to_2d().normalized()
                for s in (-1, 1):
                    p = a.to_2d() + V((-f.y, f.x)) * s * (w / 2 + 1.2) + f * 1.6
                    info["guards"].append(net.point(p, own=key))
        beats, mine = [], None
        for p, first in marks.get("beat", []):
            if first:
                mine = []
                beats.append(mine)
            mine.append(net.point(p, p.z, key))
        if beats:
            info["beats"] = beats
        if key == "wall":
            continue
        solid = fixed if name.startswith("houses") else fixed | net.blocked(objs)
        ways = []
        for a, b, w in doors:
            x, y = px(a)
            if not 0 < x < places["size"][0] or not 0 < y < places["size"][1]:
                continue
            found = net.way(a, b, key, solid)
            if found is None:
                lost += 1
                print("NET no way from a door of", name, tuple(round(c, 1) for c in a))
                continue
            line, node = found
            ways.append({"at": net.dense(line, "" if name.startswith("houses") else key), "node": node})
        if ways:
            info["doors"] = ways
    scenes = []
    for s in town.SCENES:
        s = dict(s)
        for k in ("at", "spots"):
            if k in s:
                line = s[k]
                if s["do"] in ("ring", "route"):
                    line = curve(line, 1.2)
                elif k == "at":
                    line = [line]
                q = [net.point(p, p[2] + land(p[0], p[1]) if len(p) > 2 else None) for p in line]
                if s["do"] == "ring":  # behind the middle: people there are hidden by the fire
                    mid = sum(p[1] for p in line) / len(line)
                    s["back"] = [int(p[1] > mid) for p in line]
                s[k] = q[0] if k == "at" and s["do"] not in ("ring", "route") else q
        scenes.append(s)
    places["scenes"] = scenes
    print("NET points=%d links=%d exits=%d doors=%d lost=%d scenes=%d" % (len(pts), len(links), len(exits), sum(len(i.get("doors", [])) for i in places["layers"].values()), lost, len(scenes)))
