"""The Coiled Throne's town (owner note 71): limestone green with moss in the jungle. A stepped pyramid stands at the end of a straight causeway, stairs
between stone snakes lead up to its temple; a sacred pool with their snake god beside it, terraced gardens, pits and cages."""
from town_kit import *  # noqa: F403
from town_kit import TOWN, GROUND

CAMERA = ((0, -70, 35), 14, 30)
SUN = (5.6, (1, .88, .66), .06)
SKY = (.46, .58, .54)
EXPOSURE = .5
KEEP = (0, 57)
POOL = (-11.5, 13.5)
GATE_X = -24
WALL_Y = 88
SIDE = 82
TOWN.update(mound=(*KEEP, 25, 1.4), edge=WALL_Y + 4, soil=MUD, grass=TURF)

JADE = mat("jade", (.035, .23, .14), .35, scale=3, var=.4, bump=.3)
PAINT = mat("red paint", (.22, .042, .025), .9, scale=2, var=.45, bump=.5, blotch=((.30, .27, .20), .5))
GORE = mat("dried blood", (.085, .010, .007), .55, scale=3, var=.6, bump=.4)
WATER = mat("pool", (.006, .055, .045), .06, scale=1.2, var=.4, bump=.12)
SCALE = mat("scales", (.05, .13, .055), .5, scale=2, var=.45, bump=1.0, rows=(.34, .26))
WEB = mat("web", (.46, .47, .42), .9, scale=6, var=.3)
OBSIDIAN = mat("obsidian", (.012, .013, .016), .12, scale=4, var=.4, bump=.3)


def land_and_roads():
    ground()
    road([(0, -34), (0, -14), (0, 4), (0, 22), (0, 42.5)], 7)  # the causeway
    road([(-72, 21.5), (-55, 23), (-38, 23.5), (-20, 24), (0, 24), (12, 26), (22, 32.5), (38, 33.5), (56, 30.5), (72, 29)], 4.2)
    road([(-66, 9), (-52, 6), (-36, 3), (-18, 2.4), (0, 4), (20, 5), (38, 8.5), (56, 12), (66, 13)], 4)
    road([(-1, 41), (-9, 43), (-15, 48), (-18, 58), (-22, 70), (GATE_X, 82)], 4.2)  # round the pyramid to the gate
    road([(GATE_X, 80), (GATE_X, 95), (-28, 112), (-14, 150), (-34, 196), (-12, 266), (-20, 420)], 4)
    road([(-22, 70), (-36, 63), (-52, 61), (-61, 50), (-60, 36), (-55, 23.5)], 3.4)  # the lane inside the wall, west
    road([(-22, 71), (0, 73.5), (20, 70), (40, 63.5), (56, 57), (61, 45), (57, 31)], 3.4)  # and east
    road([(1, -6), (8, -6.5), (15.5, -6)], 2.8, SOIL)  # to the dart court
    road([(-1, -8), (-8, -8), (-14, -8)], 3, SOIL)  # to the terraces
    road([(-31, 3.4), (-31, 6), (-31, 8.5)], 3, SOIL)  # to the pens
    road([(-48, 23.4), (-47.5, 32), (-47, 41)], 3, SOIL)  # to the brood pit
    road([(33, 7.6), (33, 13), (33, 18)], 3, SOIL)  # to the moulting yard
    road([(19.5, 70), (19.5, 61), (24, 55.6), (28, 55)], 2.4, SOIL)  # to three houses that stand back
    road([(-16, 49), (-21, 47), (-28, 46.6)], 2.4, SOIL)
    road([(59.5, 50), (54, 48.4), (48, 47.6)], 2.4, SOIL)
    with Spot(*POOL):
        sacred_pool()
    for s in (-1, 1):  # snake posts along the causeway
        for y in (-2, 8.4, 33):
            with Spot(s * 4.6, y):
                box((0, 0, .45), (1.1, 1.1, .9), ASHLAR, bev=.04)
                snake_head((0, 0, 1.45), .62)
        for y in (3.4, 31):
            with Spot(s * 4.4, y - 6 + (3 if y < 10 else 0)):
                firebowl(0, 0, 1.3)
    for x, y, h in ((17, 53, 14), (41, 57, 13), (-66, 40, 14), (66, 52, 14), (-43, 14, 11), (48, 2, 13), (-45, -4, 12), (39, -1, 11), (-8, 80, 12), (52, 74, 13), (-54, 71, 13)):
        jungle_tree(x, y, h)
    for i in range(420):  # the jungle outside
        y = R.uniform(104, 330)
        x = R.uniform(-1, 1) * (40 + y * .62)
        if min(abs(x - q.x) for q in ROADS[4][0] if abs(q.y - y) < 6) > 7:
            tree_far_round(x, y, R.uniform(9, 17))
    for x, y in ((9, 7.2), (-20.5, 6.2), (20, 36), (-16.4, 38)):
        with Spot(x, y):
            ferns(0, 0)


# ---- parts ----

def firebowl(x, y, h):
    """A stone bowl of fire on a carved foot."""
    cyl((x, y, 0), (x, y, h), .28, ASHLAR, .2, 10)
    cyl((x, y, h), (x, y, h + .35), .25, ASHLAR, .55, 14)
    cyl((x, y, h + .3), (x, y, h + .38), .47, COALS, .4, 12)
    fire((x, y, h + .35), .6, 130)


def ferns(x, y, n=9, k=1.0):
    """Long leaves that bend out of one root."""
    for i in range(n):
        a = 2 * pi * i / n + R.uniform(-.2, .2)
        l = R.uniform(1.1, 1.8) * k
        d, side = V((cos(a), sin(a), 0)), V((-sin(a), cos(a), 0)) * .17 * k
        p = [V((x, y, .05)) + d * l * q + V((0, 0, l * (1.25 * q - 1.05 * q * q))) for q in (0, .35, .7, 1)]
        v = [c + side * w * s for c, w in zip(p, (.4, 1, .8, .05)) for s in (-1, 1)]
        mesh(v, [(j * 2, j * 2 + 1, j * 2 + 3, j * 2 + 2) for j in range(3)], LEAF)


def jungle_tree(x, y, h):
    """A smooth trunk on board roots, a flat broad crown high up, vines that hang from it."""
    with Spot(x, y):
        cyl((0, 0, -.3), (0, 0, h * .72), h * .035, PLANK, h * .022, 9)
        for i in range(5):
            a = i * 2 * pi / 5 + .3
            d, n = V((cos(a), sin(a), 0)), V((-sin(a), cos(a), 0)) * .07
            mesh([d * .1 + n, d * h * .12 + n - V((0, 0, .3)), V((0, 0, h * .22)) + n, d * .1 - n, d * h * .12 - n - V((0, 0, .3)), V((0, 0, h * .22)) - n], [(0, 1, 2), (3, 5, 4), (1, 4, 5, 2), (0, 3, 4, 1)], PLANK, smooth=False)
        for i in range(22):
            a, r = i * 2.4 + R.uniform(-.3, .3), h * (.05 + .27 * (i / 22) ** .5)
            c = V((cos(a) * r, sin(a) * r, h * (.94 - .9 * (r / h) ** 2 * 3 + R.uniform(-.05, .05))))
            if i % 3 == 0 or i > 8:
                cyl((0, 0, h * .64), c, h * .012, PLANK, .05, 5)
            blob(c, h * R.uniform(.075, .12), LEAF)
            if i > 14 and i % 2:
                cyl(c, c - V((R.uniform(-.2, .2), 0, h * R.uniform(.3, .5))), .035, LEAF, n=5).name = "vine"
        blob((0, 0, h * .86), h * .15, LEAF)


def tree_far_round(x, y, h):
    z = land(x, y)
    cyl((x, y, z - 1), (x, y, z + h * .7), .3, PLANK, .2, 5)
    for i in range(4):
        blob((x + R.uniform(-1, 1) * h * .22, y + R.uniform(-1, 1), z + h * R.uniform(.6, .92)), h * R.uniform(.14, .24), LEAF)


def snake_head(p, r, m=None, feathers=False):
    """A carved snake's head that looks to -y and holds its mouth open; its neck goes back into what carries it."""
    m = m or ASHLAR
    with Spot(p[0], p[1], 0, r, z=p[2]):
        def jaw(z0, z1, wide, front, m_, up):
            """A wedge from the neck (y .7) to the lip (y -front), `up`: how much its lip is raised."""
            v = [(-wide, .7, z0), (wide, .7, z0), (wide, .7, z1), (-wide, .7, z1), (-wide * .95, -.3, z0 + up * .4), (wide * .95, -.3, z0 + up * .4), (wide * .9, -.3, z1 + up * .5), (-wide * .9, -.3, z1 + up * .5),
                 (-wide * .55, -front, z0 + up), (wide * .55, -front, z0 + up), (wide * .5, -front, z1 + up * .75), (-wide * .5, -front, z1 + up * .75)]
            mesh(v, [(0, 3, 2, 1)] + [(k + a, k + b, k + 4 + b, k + 4 + a) for k in (0, 4) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))] + [(8, 9, 10, 11)], m_, smooth=False)
        jaw(-.05, .62, .72, 1.5, m, .12)
        jaw(-.62, -.28, .62, 1.3, m, -.22)
        box((0, .35, -.2), (1.0, .8, .5), GORE, bev=0)  # the throat
        box((0, .5, -.75), (1.05, .8, 1.3), m, (-.12, 0, 0), .04)  # the neck
        for s in (-1, 1):
            ball((s * .58, -.35, .52), .19, JADE, 10, 8)
            box((s * .5, -.42, .72), (.5, .5, .12), m, (.1, s * .3, 0), 0)
            cyl((s * .34, -1.28, .12), (s * .34, -1.36, -.42), .1, BONE, .01, 6)
            cyl((s * .26, -1.1, -.55), (s * .26, -1.16, -.16), .075, BONE, .01, 6)
        if feathers:
            for i in range(9):
                a = pi * (i + .5) / 9
                d = V((cos(a), 0, sin(a)))
                c = V((0, .62, .1)) + d * 1.15
                box(c, (.3, .16, 1.05), (JADE, PAINT)[i % 2], (0, pi / 2 - a, 0), .03)


def coil(x, y, z, r, turns, t, m, head=True):
    """A snake that lies in rings, one on the other, its neck rising from the last."""
    n = 16
    pts = []
    for i in range(int(turns * n) + 1):
        q = i / n
        k = r * (1 - .62 * q / turns)
        pts.append((x + cos(2 * pi * q - pi / 2) * k, y + sin(2 * pi * q - pi / 2) * k, z + t * min(1, .35 + i / (n * .8)) * .9 + q * t * 1.35))
    top = V(pts[-1])
    neck = [top, top + V((0, t * .4, t * 1.6)), V((x, y + t * .3, top.z + t * 3.4)), V((x, y - t * .5, top.z + t * 4.6))]
    line = [V(p) for p in pts] + neck[1:]
    for i, (a, b) in enumerate(zip(line, line[1:])):
        w = t * min(1, .35 + i / (n * .8))
        cyl(a, b, w, m, w, 12), ball(b, w, m, 12, 8)
    if head:
        snake_head((x, y - t * 1.0, line[-1].z + t * .3), t * 1.35, m, True)


def sacred_pool():
    """The pool of their god: steps down to dark water, on a block in it the coiled snake with a crown of feathers."""
    for i, (r, z) in enumerate(((6.1, .34), (5.5, .22))):
        n = 28
        a, b = [(cos(2 * pi * k / n) * r, sin(2 * pi * k / n) * r) for k in range(n)], [(cos(2 * pi * k / n) * (r - .75), sin(2 * pi * k / n) * (r - .75)) for k in range(n)]
        mesh([(x, y, z) for x, y in a] + [(x, y, z) for x, y in b] + [(x, y, -.4) for x, y in a] + [(x, y, -.4) for x, y in b],
             [f for k in range(n) for f in ((k, (k + 1) % n, n + (k + 1) % n, n + k), (2 * n + k, 2 * n + (k + 1) % n, (k + 1) % n, k), (n + k, n + (k + 1) % n, 3 * n + (k + 1) % n, 3 * n + k))], ASHLAR, smooth=False)
    cyl((0, 0, -.3), (0, 0, .12), 4.85, WATER, n=32)
    cyl((0, .8, -.3), (0, .8, .9), 2.0, ASHLAR, 1.8, 12)
    coil(0, .8, .9, 1.35, 2.2, .42, JADE)
    for s in (-1, 1):
        with Spot(s * 5.0, -4.2, z=0):
            firebowl(0, 0, .9)


def slope_box(w, d, z0, z1, lean, m, y=0.0):
    """One step of a pyramid: its sides lean in by `lean`."""
    v = [(q * (w / 2 - lean * a), y + r * (d / 2 - lean * a), z) for a, z in ((0, z0), (1, z1)) for q, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return mesh(v, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4, 5, 6, 7), (3, 2, 1, 0)], m, smooth=False)


def stair(y0, z0, y1, z1, w, m=None, cheeks=True):
    """A flight from (y0, z0) at its foot up to (y1, z1), low walls on both sides that end in snakes' heads."""
    n = max(2, round((z1 - z0) / .32))
    for i in range(n):
        z = z0 + (i + 1) * (z1 - z0) / n
        y = y0 + i * (y1 - y0) / n
        box((0, (y + y1) / 2 + .2, (z0 + z) / 2 - .1), (w, y1 - y + .4, z - z0 + .2), m or ASHLAR, bev=0)
    if cheeks:
        for s in (-1, 1):
            x = s * (w / 2 + .35)
            mesh([(x + q * .36, y, z) for q in (-1, 1) for y, z in ((y0 - .5, z0 - .5), (y0 - .5, z0 + .65), (y1 + .2, z1 + .5), (y1 + .2, z0 - .5))], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)], ROUGH, smooth=False)


def frieze(w, y, z, m=None):
    """A band of stepped signs along a wall that looks to -y."""
    n = max(3, round(w / 1.3))
    for i in range(n):
        x = -w / 2 + (i + .5) * w / n
        box((x - .16, y, z), (.32, .12, .5), m or PAINT, bev=0)
        box((x + .16, y, z - .12), (.32, .12, .26), m or PAINT, bev=0)


def shrine(w, d, h, z, comb=0.0, y=0.0, door=1.5):
    """A stone house of the gods on a step: one dark doorway, a sloping stone roof, on it a comb of pierced stone."""
    box((0, y, z + h / 2), (w, d, h), LIME, bev=0)
    box((0, y - d / 2 + .02, z + h * .38), (door, .2, h * .76), DARK, bev=0)
    for s in (-1, 1):
        box((s * (door / 2 + .2), y - d / 2 - .06, z + h * .38), (.4, .3, h * .76), PAINT, bev=0)
    box((0, y - d / 2 - .06, z + h * .82), (door + 1.2, .34, .36), PAINT, bev=0)
    box((0, y, z + h + .08), (w + .6, d + .6, .24), ASHLAR, bev=0)
    slope_box(w + .3, d + .3, z + h + .18, z + h * 1.42, .62, ASHLAR, y)
    frieze(w * .86, y - d / 2 - .1, z + h * 1.2, JADE)
    if comb:
        t = z + h * 1.4
        box((0, y + .3, t + comb / 2), (w * .72, .5, comb), LIME, bev=0)
        for i in range(4):
            for k in range(max(1, int(comb / 1.1))):
                box((-w * .27 + i * w * .18, y + .3, t + .6 + k * 1.05), (w * .09, .56, .55), DARK if k % 2 else PAINT, bev=0)
        for i in range(5):
            box((-w * .3 + i * w * .15, y + .3, t + comb + .3), (w * .08, .4, .7), ASHLAR, bev=0)
    return z + h * 1.4 + comb


def hut(w, d, c=0, base=.7):
    """A house of the people: a stone foot, limewashed walls with a red foot, a steep hipped roof of palm leaves."""
    box((0, 0, base / 2 - .2), (w + 1.2, d + 1.2, base + .4), ROUGH, bev=0)
    h = base + 2.5
    box((0, 0, (base + h) / 2), (w, d, h - base), LIME, bev=0)
    box((0, 0, base + .3), (w + .08, d + .08, .6), PAINT, bev=0)
    box((c % 3 * .7 - .7, -d / 2 - 1.0, base / 2 - .1), (1.9, .9, base), ROUGH, bev=0)
    Face((-w / 2, -d / 2, base), 0).door(w / 2 + c % 3 * .7 - .7, 1.2, 1.95, DARK)
    for q in (.16, .84):
        box((-w / 2 + q * w, -d / 2 - .02, base + 1.55), (.6, .12, .6), WINDOW if (c + int(q * 2)) % 2 else DARK, bev=0)
    thatch(w, d, h, d * .72)


def thatch(w, d, z, rise, m=None, ridge=.36):
    """A hipped roof of palm leaves, thick at the eaves, a comb along its ridge."""
    m = m or THATCH
    o, r = .75, w * ridge
    v = [(q * (w / 2 + o), s * (d / 2 + o), z - .45 + e) for e in (0, .3) for q, s in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(-r, 0, z + rise), (r, 0, z + rise)]
    mesh(v, [(3, 2, 1, 0)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4, 5, 9, 8), (5, 6, 9), (6, 7, 8, 9), (7, 4, 8)], m, smooth=False)
    box((0, 0, z + rise), (2 * r + .7, .34, .4), PLANK, bev=0)
    for i in range(4):
        x = -r + i * 2 * r / 3
        beam((x - .3, -.35, z + rise - .2), (x + .3, .35, z + rise + .55), .1), beam((x + .3, -.35, z + rise - .2), (x - .3, .35, z + rise + .55), .1)


def open_hall(w, d, h, n, m=None):
    """A roof of palm leaves on posts, open on all sides."""
    for i in range(n + 1):
        for s in (-1, 1):
            cyl((-w / 2 + i * w / n, s * d / 2, -.1), (-w / 2 + i * w / n, s * d / 2, h), .16, BEAM, n=8)
    for s in (-1, 1):
        beam((-w / 2 - .2, s * d / 2, h - .1), (w / 2 + .2, s * d / 2, h - .1), .2)
    for i in range(n + 1):
        beam((-w / 2 + i * w / n, -d / 2, h - .1), (-w / 2 + i * w / n, d / 2, h - .1), .16)
    thatch(w, d, h + .3, d * .55, m)


def cage(w, d, h, m=None, bars=.55, top=True):
    """A cage of poles tied with rope."""
    m = m or PLANK
    for fc, lw in faces(w, d) + [(Face((w / 2, d / 2, 0), pi), w)]:
        n = max(2, round(lw / bars))
        for i in range(n):
            cyl(fc.at(i * lw / n, 0, -.1), fc.at(i * lw / n, 0, h), .07, m, n=6)
        for z in (.3, h * .55, h - .12):
            beam(fc.at(0, 0, z), fc.at(lw, 0, z), .12, m)
    if top:
        for i in range(round(w / bars) + 1):
            x = -w / 2 + min(w, i * bars)
            beam((x, -d / 2, h), (x, d / 2, h), .1, m)


def skull_rack(x, y, w, rows=2):
    """Poles with rows of skulls threaded on them."""
    for s in (-1, 1):
        beam((x + s * w / 2, y, -.1), (x + s * w / 2, y, .8 + rows * .62), .16)
    for k in range(rows):
        z = .75 + k * .62
        beam((x - w / 2 - .15, y, z), (x + w / 2 + .15, y, z), .07)
        n = int(w / .5)
        for i in range(n):
            skull((x - w / 2 + (i + .5) * w / n, y - .02, z), .2)


def village(spots):
    for x, y, turn, w, d, c in spots:
        with Spot(x, y, turn):
            hut(w, d, c)


def houses_1():
    village([(28.5, 59, -14, 7.5, 5, 0), (-28.5, 50.5, 16, 7.5, 5, 1), (-39, 70, 12, 7.5, 5, 2), (12, 80, -2, 7.5, 5, 1), (47.5, 19.5, -20, 7, 5, 0)])


def houses_2():
    village([(48.5, 51.5, -20, 7.5, 5, 2), (30.5, 77, -8, 7.5, 5, 0), (64, 64, -44, 7.5, 5, 1), (-52, 13.8, 10, 7.5, 5, 0), (-68, 55, 66, 7.5, 5, 2), (69, 40, -80, 7, 5, 2)])


HOUSES = (houses_1, houses_2)
SQUARES = []
JOINED = [("wall", "towers"), ("wall", "wall")]


# ---- buildings ----

def keep(lv):
    """The stepped pyramid: three steps, then four, then five with a painted temple under a high comb; the great stair runs red."""
    n = 2 + lv
    w, d, each = (17, 20, 23)[lv - 1], (15, 17.5, 20)[lv - 1], 2.35
    lean = .45
    ledge = (1.55, 1.45, 1.4)[lv - 1]
    for i in range(n):
        ww, dd = w - 2 * i * (ledge + lean), d - 2 * i * (ledge + lean)
        z = i * each
        slope_box(ww, dd, z - (.8 if i == 0 else 0), z + each - .3, lean, ASHLAR)
        box((0, 0, z + each - .15), (ww - 2 * lean + .3, dd - 2 * lean + .3, .3), ROUGH, bev=0)
        if i:
            for s in (-1, 1):  # painted signs beside the stair
                with Spot(s * (ww / 2 + 1.8) / 2, 0, z=0):
                    frieze(ww / 2 - 2.4, -dd / 2 + lean * .5, z + each * .45)
    top = n * each
    front = -d / 2 + (n - 1) * (ledge + lean) + lean
    stair(-d / 2 - 2.6, 0, front, top, 4.2)
    for i in range(3):  # what ran down it
        y0, y1 = -d / 2 - 2.2, front
        mesh([(x + (i - 1) * .8, y, top * (y - y0 + .4) / (y1 - y0 + .4) + .3) for x, y in ((-.22, y1), (.22, y1), (.12 + i * .05, y1 - (y1 - y0) * (.5 + .2 * i)), (-.12, y1 - (y1 - y0) * (.52 + .2 * i)))], [(0, 3, 2, 1)], GORE, smooth=False)
    for s in (-1, 1):
        with Spot(s * 2.45, -d / 2 - 3.2, z=0):
            box((0, .3, -.6), (1.6, 1.8, 2.3), ROUGH, bev=0)
            snake_head((0, 0, 1.05), .85, None, lv > 1)
        with Spot(s * 4.6, -d / 2 - 1.6, z=0):
            firebowl(0, 0, 1.4)
    room = w - 2 * (n - 1) * (ledge + lean) - 2 * lean
    deep = d - 2 * (n - 1) * (ledge + lean) - 2 * lean
    MARKS["door"].append((V((0, -d / 2 - 2.6, 0)), 2.0)), MARKS["front"].append((V((0, -d / 2 - 3.8, 0)), 2.0))
    t = shrine(room * .8, deep * .62, 2.6 + .3 * lv, top, (0, 1.6, 3.2)[lv - 1], deep * .12)
    if lv > 1:
        for s in (-1, 1):  # cloths down the second step
            hang(s * w * .30, -d / 2 + ledge + lean - .1, each * 2 - .2, 1.2, 1.7)
    if lv > 2:
        for s in (-1, 1):  # small shrines at the foot
            with Spot(s * (w / 2 - 1.2), -d / 2 - 2.0, z=0):
                slope_box(4.2, 3.6, -2.5, 1.2, .2, ASHLAR)
                shrine(3, 2.4, 2.0, 1.2, .9, 0, 1.0)
    box((0, front + .5, top + .45), (1.7, .7, .9), OBSIDIAN, bev=.04)  # the stone at the head of the stair
    pole((0, deep * .12 + .3, t - .5), 4.2, 3.0)
    smoke((0, front + .6, top + 1.2), 1.0)


def barracks(lv):
    """The moulting yard: a sunk court with stepped sides where they fight and shed their skins, long houses behind it."""
    yard(17, 14, SOIL)
    for s in (-1, 1):  # the stepped benches of the court
        for i in range(2):
            box((s * (3.6 + i * .8) - 2.2, -2.4, .25 + i * .4), (.8, 6.2, .5 + i * .8), ASHLAR, bev=0)
        with Spot(s * 4.0 - 2.2, -5.9, z=0):
            snake_head((0, 0, .75), .55)
    with Spot(-2.2, 4.0, z=0):
        slope_box(11.5, 5.4, -.4, .9, .2, ASHLAR)
        for s in (-1, 1):
            with Spot(s * 2.9, .1, z=.9) if lv > 1 else Spot(0, 0, z=.9):
                if lv > 1 or s < 0:
                    hut(4.0 if lv > 1 else 7.5, 3.4, 1, .3)
    if lv > 2:
        with Spot(6.2, 3.9, z=0):  # the veterans' house, a step higher and of stone
            slope_box(5.0, 5.0, -.4, 2.4, .5, ASHLAR)
            stair(-4.2, 0, -2.0, 2.4, 1.6, None, False)
            shrine(3.3, 2.8, 2.2, 2.4, 1.4, .3, 1.0)
        hang(6.2 - 1.9, 1.62, 2.1, .7, 1.1)
    skins = [(5.0, -1.4), (6.9, -1.9), (5.6, -4.3)][:lv]
    for x, y in skins:  # shed skins hang over poles to dry
        beam((x - .8, y, 0), (x - .8, y, 2.3), .1), beam((x + .8, y, 0), (x + .8, y, 2.3), .1), beam((x - 1, y, 2.25), (x + 1, y, 2.25), .09)
        for i in range(3):
            plate([(-.17, 0), (.17, 0), (.11, -1.5 - .2 * i), (0, -1.75 - .1 * i), (-.12, -1.45)], (x - .5 + i * .5, y - .08, 2.28), .03, CANVAS, 0)
    spears(-2.2, 1.05, 2.6)
    for i in range(1 + lv):
        straw_man(-3.6 + (i % 2) * 2.6, -4.4 + (i // 2) * 2.4)
    firebowl(7.6, -5.4, 1.2)


def range_(lv):
    """The dart court: a long mat to throw from, clay jars on posts to hit, pots of poison over a small fire."""
    yard(17, 11, TURF)
    with Spot(-4.8, 2.7, z=0):
        open_hall(6, 3.6, 2.4, 3)
        for i in range(5):
            cyl((-2.2 + i * 1.05, .9, 0), (-2.2 + i * 1.05, .9, .75), .3, ROOF, .2, 10)
    for i in range(5):  # shapes of wood and straw to throw at
        x = 1.2 + i * 1.7
        cyl((x, 4.0, -.1), (x, 4.0, 1.9), .09, BEAM, n=6)
        cyl((x, 4.08, 1.35), (x, 3.84, 1.35), .55, STRAW, n=16), cyl((x, 3.85, 1.35), (x, 3.81, 1.35), .3, PAINT, n=14), cyl((x, 3.82, 1.35), (x, 3.79, 1.35), .1, JADE, n=10)
        for _ in range(2):
            a, r = R.uniform(0, 6), R.uniform(.05, .4)
            p = V((x + cos(a) * r, 3.86, 1.35 + sin(a) * r))
            cyl(p, p + V((R.uniform(-.1, .1), -.75, .1)), .02, PLANK, n=5), cyl(p + V((0, -.6, .08)), p + V((0, -.8, .1)), .055, JADE, .02, 5)
    for i in range(4):  # mats
        box((1.8 + i * 1.7, -2.9, .24), (1.0, 1.7, .05), CANVAS if i % 2 else STRAW, bev=0)
    for a in (0, 2.1, 4.2):
        cyl((-2 + cos(a) * .6, -3.2 + sin(a) * .6, 0), (-2, -3.2, 1.7), .05, BEAM, n=5)
    cyl((-2, -3.2, .95), (-2, -3.2, 1.75), .012, ROPE, n=4)
    ball((-2, -3.2, .8), .36, IRON, 12, 8)
    cyl((-2, -3.2, 1.0), (-2, -3.2, 1.05), .26, JADE, n=12)
    fire((-2, -3.2, .1), .4, 90)
    spears(-5.2, -3.4, 2.2)
    torch(7.7, -4.4)


def stable(lv):
    """The brood pit: a round pit hung with webs and eggs; then a snake's den of great stones; then a cage of trunks for the apes."""
    yard(17, 13, SOIL)
    c = V((-3.6, -1.2, 0))
    r, n = 3.6, 20
    ring_ = lambda q, z: [(c.x + cos(2 * pi * i / n) * q, c.y + sin(2 * pi * i / n) * q, z) for i in range(n)]
    mesh(ring_(r + .7, -.3) + ring_(r + .6, 1.0) + ring_(r, 1.0) + ring_(r - .2, .24), [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(3) for i in range(n)], ROUGH, smooth=False)
    cyl(c + V((0, 0, .1)), c + V((0, 0, .26)), r - .1, DARK, n=n)
    for i in range(10):
        a, q = R.uniform(0, 6.3), R.uniform(.4, r - .9)
        ball(c + V((cos(a) * q, sin(a) * q, .45)), R.uniform(.26, .42), WEB, 10, 8)
    posts = [c + V((cos(2 * pi * i / 6 + .3) * (r + .3), sin(2 * pi * i / 6 + .3) * (r + .3), 0)) for i in range(6)]
    for p in posts:
        cyl(p + V((0, 0, .6)), p + V((0, 0, 3.6)), .13, BEAM, .09, 7)
    hub = c + V((0, 0, 3.0))
    for i, p in enumerate(posts):  # the web between them
        a, b = p + V((0, 0, 3.4)), posts[(i + 1) % 6] + V((0, 0, 3.4))
        cyl(a, hub, .025, WEB, n=4)
        for q in (.3, .5, .7, .88):
            cyl(hub.lerp(a, q), hub.lerp(b, q), .018, WEB, n=4)
    skull_rack(-6.6, 4.6, 2.6, 1)
    if lv > 1:
        for x, y, q in ((3.2, 3.6, 2.0), (6.6, 3.4, 2.1), (4.9, 4.9, 2.4)):
            blob((x, y, q * .45), q, ROUGH)
        box((4.9, 3.0, 2.9), (4.8, 2.6, .8), ASHLAR, (.05, 0, .04), .05)  # the great stone over the den
        box((4.9, 2.2, 1.2), (2.3, .4, 2.4), DARK, bev=0)
        line = [V((4.9 + .9 * sin(i * .9) * min(1, i / 3), 2.2 - i * .42, .5)) for i in range(8)]
        for i, (a, b) in enumerate(zip(line, line[1:])):
            k = .36 - i * .042
            cyl(a, b, k, SCALE, k - .04, 10), ball(b, k - .04, SCALE, 10, 6)  # a tail that lies out of it
    if lv > 2:
        with Spot(4.9, -3.4, z=0):
            cage(4.8, 3.2, 3.2, BEAM, .62)
            blob((-1.2, .6, .4), .7, STRAW), blob((1.1, .5, .35), .6, LEAF)
    torch(1.4, -5.4)


def sanctum(lv):
    """The blood altar: a stepped platform with a bowl that is never dry; then a priests' house on it with a snake for a door."""
    yard(16, 14, PAVE)
    slope_box(12, 9.5, -.5, 1.5, .4, ASHLAR, 1.6)
    slope_box(9.4, 7.2, 1.5, 3.0, .4, ASHLAR, 2.2)
    box((0, 1.6, 1.46), (11.5, 9.0, .16), ROUGH, bev=0)
    box((0, 2.2, 2.96), (8.9, 6.7, .16), ROUGH, bev=0)
    stair(-5.6, 0, -1.0, 3.0, 2.8)
    for s in (-1, 1):
        with Spot(s * 3.3, .2, z=0):
            frieze(3.4, -1.32, 2.3)
        with Spot(s * 2.0, -6.0, z=0):
            snake_head((0, 0, .7), .6)
        with Spot(s * 5.0, -1.9, z=1.5):
            firebowl(0, 0, .8)
    cyl((0, .2, 3.0), (0, .2, 3.8), .5, OBSIDIAN, .35, 10), cyl((0, .2, 3.8), (0, .2, 4.25), .4, ASHLAR, 1.0, 16), cyl((0, .2, 4.2), (0, .2, 4.27), .86, GORE, n=16)
    if lv == 1:
        with Spot(0, 3.6, z=3.0):
            for s in (-1, 1):
                box((s * 2.2, 0, 1.6), (.7, .7, 3.2), ASHLAR, bev=.04)
            box((0, 0, 3.4), (5.8, .9, .6), ASHLAR, bev=.04)
            snake_head((0, -.5, 4.3), .7, None, True)
    else:
        shrine(6.6, 3.2, 3.2, 3.0, 2.2, 3.9, 2.0)
        with Spot(0, 2.3, z=0):  # the door is its mouth
            snake_head((0, -.35, 6.1), 1.0, JADE, True)
        for s in (-1, 1):
            hang(s * 2.4, 2.18, 5.9, .9, 1.7)
    skull_rack(-6.2, -5.0, 2.4, 2 if lv > 1 else 1)


def smithy(lv):
    """Workers of black glass and bronze under a roof of palm leaves: a clay furnace, blades on racks; then a stone house for the armourers."""
    yard(14, 11, SOIL)
    with Spot(-2.95, 1.2, z=0):
        open_hall(7.4, 5.2, 2.7, 3)
        cyl((-2, .9, 0), (-2, .9, 1.9), 1.1, ROUGH, .7, 14)
        box((-2, -.15, .55), (.7, .35, .7), COALS, bev=0)
        lamp((-2, -.9, 1.2), 1500, GLOW, .3)
        cyl((-2, .9, 1.8), (-2, .9, 2.4), .55, ROUGH, .5, 12), smoke((-2, 1.2, 4.6), 1.3)
        box((.8, -.8, .4), (1.3, .8, .8), ROUGH, bev=.04)
        for i in range(4):
            cyl((.4 + i * .28, -1.1, .84), (.45 + i * .28, -.5, .84), .07, OBSIDIAN, .01, 5)
    for i in range(3):  # wooden swords edged with black glass
        x = 3.0 + i * .9
        beam((x, -3.4, 0), (x, -3.2, 1.7), .13, PLANK)
        for k in range(5):
            for s in (-1, 1):
                box((x + s * .1, -3.32 + k * .03, .65 + k * .22), (.12, .04, .17), OBSIDIAN, bev=0)
    beam((2.6, -3.1, .95), (5.2, -3.1, .95), .1), beam((2.6, -3.1, 0), (2.6, -3.1, 1), .1), beam((5.2, -3.1, 0), (5.2, -3.1, 1), .1)
    for x, y, q in ((-5.6, -3.4, .5), (-4.8, -3.8, .36), (-5.3, -4.2, .3)):
        blob((x, y, .15), q, OBSIDIAN)
    if lv > 1:
        with Spot(4.4, 2.4, z=0):
            slope_box(5.0, 5.2, -.4, .8, .2, ASHLAR)
            shrine(3.8, 3.8, 2.6, .8, .9, .2, 1.2)
        hang(2.9, .55, 2.95, .6, 1.2)
    torch(1.2, -4.4)


def market(lv):
    """Mats and awnings round a carved pillar; then a long arcade of stone behind them."""
    yard(17, 11, PAVE)
    if lv > 1:
        with Spot(0, 3.7, z=0):
            slope_box(13, 4.6, -.4, .6, .15, ASHLAR)
            for i in range(6):
                box((-5.4 + i * 2.16, -1.4, 1.75), (.7, .7, 2.3), LIME, bev=.03)
            box((0, 1.0, 1.75), (12, .6, 2.3), LIME, bev=0)
            for s in (-1, 1):
                box((s * 5.75, -.2, 1.75), (.5, 2.6, 2.3), LIME, bev=0)
            box((0, -.2, 3.0), (12.6, 3.6, .3), ASHLAR, bev=0)
            slope_box(12.2, 3.2, 3.15, 4.1, .4, ASHLAR, -.2)
            frieze(11, -1.7, 3.6)
            for i in range(3):
                box((-3.2 + i * 3.2, -.4, .95), (1.5, .8, .7), PLANK, bev=0)
                for k in range(3):
                    ball((-3.6 + i * 3.2 + k * .4, -.5, 1.4), .16, (RED, GOLD, JADE)[(i + k) % 3], 8, 6)
    cyl((0, -1.6, -.2), (0, -1.6, .5), 1.0, ASHLAR, .9, 10), cyl((0, -1.6, .5), (0, -1.6, 3.4), .42, ASHLAR, .36, 10)
    for z in (1.2, 2.0, 2.8):
        cyl((0, -1.6, z), (0, -1.6, z + .22), .5, PAINT, n=10)
    snake_head((0, -1.7, 3.8), .5, JADE)
    s = [(-5.6, -1.8, 14, RED, 0), (5.4, -1.8, -14, CLOTH, 1)] + ([(-5.4, 3.4, 26, CLOTH, 2), (5.6, 3.2, -26, RED, 0)] if lv == 1 else [])
    for x, y, t, m, g in s:
        with Spot(x, y, t, z=0):
            stall(m, g)
    for x, y in ((-2.6, -4.2), (2.4, -4.2)):  # goods on mats
        box((x, y, .22), (2.2, 1.3, .1), STRAW, bev=0)
        for i in range(6):
            cyl((x - .8 + (i % 3) * .8, y - .3 + (i // 3) * .6, .24), (x - .8 + (i % 3) * .8, y - .3 + (i // 3) * .6, .57), .16, ROOF if i % 2 else LEATHER, .22, 8)
    torch(3.2, -2.8)


def idol_head(p, r):
    """The great stone face the throwers cast and the rams carry."""
    with Spot(p[0], p[1], 0, r, z=p[2]):
        box((0, 0, 0), (1.7, 1.5, 1.9), ROUGH, bev=.16)
        box((0, -.78, .48), (1.5, .3, .26), ROUGH, bev=.04)
        for s in (-1, 1):
            box((s * .4, -.78, .18), (.4, .1, .26), DARK, bev=0), ball((s * .4, -.78, .18), .1, JADE, 8, 6)
            box((s * .95, 0, .1), (.3, .6, .8), ROUGH, bev=.05)
        box((0, -.85, -.02), (.34, .34, .6), ROUGH, bev=.05)
        box((0, -.77, -.52), (1.0, .1, .34), DARK, bev=0)
        for i in range(5):
            box((-.36 + i * .18, -.8, -.42), (.12, .1, .18), BONE, bev=0)


def workshop(lv):
    """The idol yard: stone faces cut from blocks, rollers and sledges; then the thrower's sling frame under its own roof."""
    yard(18, 13, SOIL)
    with Spot(-3.4, 3.2, z=0):
        open_hall(9, 4.4, 3.0, 3)
        for i in range(3):
            box((-3 + i * 3, .2, .7), (1.7, 1.6, 1.4 - .3 * (i % 2)), ROUGH, bev=.08)
        beam((-3.6, -1.4, 0), (-3.1, -.6, 1.7), .07), beam((3.4, -1.4, 0), (3.1, -.6, 1.5), .07)
    idol_head((-6.0, -3.0, 1.15), 1.2)
    idol_head((-2.6, -3.4, .85), .85)
    with Spot(2.4, -3.0, 10, z=0):  # the ram on its cradle: a trunk with a snake's head, carried by apes
        for y in (-1.6, 1.6):
            beam((-1.0, y, 0), (.5, y, 1.5), .16), beam((1.0, y, 0), (-.5, y, 1.5), .16)
        cyl((0, -2.6, 1.2), (0, 2.8, 1.2), .4, WOOD, n=12)
        for y in (-1.5, 0, 1.5):
            cyl((0, y - .15, 1.2), (0, y + .15, 1.2), .44, ROPE, n=12)
        snake_head((0, -2.9, 1.2), .6)
    if lv > 1:
        with Spot(5.6, 2.4, z=0):  # the frame that swings a stone up
            for s in (-1, 1):
                beam((s * 1.6, -1.8, 0), (s * 1.2, 0, 4.4), .26), beam((s * 1.6, 1.8, 0), (s * 1.2, 0, 4.4), .26)
            beam((-1.7, 0, 4.3), (1.7, 0, 4.3), .28)
            beam((0, 0, 4.2), (0, 0, 2.5), .07, ROPE)
            for s in (-1, 1):
                beam((0, 0, 2.6), (s * .8, 0, 1.9), .06, ROPE)
            idol_head((0, 0, 1.45), .75)
    for i in range(5):
        cyl((5.0, -4.6 + i * .42, .3), (7.8, -4.6 + i * .42, .3), .2, WOOD, n=8)
    torch(-8.2, -.6)


def farm(lv):
    """Gardens in steps, held by low stone walls: maize, gourds; more steps at each level, water runs down between them."""
    yard(21, 12, SOIL)
    for i in range(1 + lv):
        z, y = .35 + i * .55, -3.6 + i * 2.5
        for s in (-1, 1):
            w = 8.6
            x = s * 5.2
            box((x, y + (4.6 - y) / 2, z / 2 - .1), (w, 4.6 - y + 1.2, z + .2), ROUGH, bev=0)
            box((x, y + .75, z + .04), (w - .5, 1.7, .14), SOIL, bev=0)
            for k in range(11):
                for q in (.3, 1.1):
                    p = V((x - w / 2 + .6 + k * .74, y + q, z))
                    if (i + (s > 0)) % 2:  # maize
                        h = R.uniform(1.0, 1.4)
                        cyl(p, p + V((R.uniform(-.06, .06), 0, h)), .04, CROP, .02, 5)
                        for a in range(4):
                            d = V((cos(a * 1.7 + k), sin(a * 1.7 + k), 0))
                            mesh([p + V((0, 0, h * (.3 + a * .13))) + V((-d.y, d.x, 0)) * .04, p + V((0, 0, h * (.3 + a * .13))) - V((-d.y, d.x, 0)) * .04, p + d * .42 + V((0, 0, h * (.42 + a * .12)))], [(0, 1, 2)], CROP, smooth=False)
                        ball(p + V((.06, -.03, h * .7)), .06, GOLD, 6, 5)
                    else:  # gourds
                        blob(p + V((0, 0, .1)), .28, LEAF)
                        if (k + i) % 3 == 0:
                            ball(p + V((.12, -.2, .14)), .17, ROOF, 8, 6)
        box((0, y + .4, z - .16), (.9, 2.3, .1), WATER, bev=0)
    for s in (-1, 1):
        box((s * .62, .3, .35 + lv * .24), (.28, 9.0, .7 + lv * .5), ROUGH, bev=0)
    with Spot(7.4, -4.6, z=0):
        for i in range(3):
            cyl((i * .7 - .7, 0, 0), (i * .7 - .7, 0, .5), .26, C_WICKER, .34, 10), blob((i * .7 - .7, 0, .52), .22, (GOLD, ROOF, LEAF)[i])


C_WICKER = mat("wicker", (.20, .14, .07), .95, scale=9, var=.4, bump=.8)


def captive_pens(lv):
    """Cages of poles on trodden mud, a post with ropes, a watch platform; a cage more at each level."""
    yard(15, 13, SOIL)
    spots = [(-4.4, 2.8, 5.0, 4.0), (2.2, 3.4, 5.0, 3.8), (-4.8, -4.2, 4.2, 2.8)][:lv]
    for k, (x, y, w, d) in enumerate(spots):
        with Spot(x, y, (3, -4, 6)[k], z=0):
            cage(w, d, 2.3, PLANK if k % 2 else BEAM, .5)
            for s in (-1, 1):
                box((s * .55, -d / 2 - .06, 1.1), (.1, .1, 2.2), IRON, bev=0)
            box((.55, -d / 2 - .12, 1.1), (.22, .16, .3), IRON, bev=.02)
            blob((-w * .25, d * .2, .2), .7, STRAW)
            MARKS["door"].append((V((0, -d / 2, 0)), .9)), MARKS["front"].append((V((0, -d / 2 - 1, 0)), .9))
    with Spot(6.2, 1.8, z=0):  # the watch platform
        for q in (-1, 1):
            for r in (-1, 1):
                beam((q * .9, r * .9, -.1), (q * .8, r * .8, 5.0), .17)
        box((0, 0, 3.4), (2.2, 2.2, .14), PLANK, bev=0)
        for z in (3.9, 4.3):
            for q in (-1, 1):
                beam((-1, q * .85, z), (1, q * .85, z), .08), beam((q * .85, -1, z), (q * .85, 1, z), .08)
        thatch(2.0, 2.0, 5.1, 1.2)
        for i in range(9):
            z = .3 + i * .36
            beam((-.3, -1.55 + z / 8, z), (.3, -1.55 + z / 8, z), .06)
        for s in (-1, 1):
            beam((s * .3, -1.55, 0), (s * .3, -1.1, 3.6), .09)
    cyl((1.6, -2.4, -.1), (1.6, -2.4, 2.2), .15, BEAM, n=8)  # the post
    for z in (1.5, 1.7):
        cyl((1.6, -2.4, z), (1.6, -2.4, z + .1), .18, ROPE, n=8)
    beam((1.6, -2.55, 1.6), (2.3, -3.2, .06), .035, ROPE)
    box((3.8, -3.4, .22), (1.8, .7, .44), WOOD, bev=.04), box((3.8, -3.4, .42), (1.5, .45, .06), WATER, bev=0)  # a trough
    if lv > 1:
        skull_rack(5.4, -4.8, 2.2, 1)
    torch(-.8, -4.6)


def wall(lv):
    """The back of the town and both sides: rough stone, then cut stone with painted signs and heads of snakes."""
    h, m = (0, 5.2, 8.0)[lv], (None, ROUGH, ASHLAR)[lv]
    side = 5.0 if lv == 1 else 7.8
    wall_between((-76, 24), (-SIDE, WALL_Y), h, m)
    wall_between((-SIDE, WALL_Y), (GATE_X - side, WALL_Y), h, m)
    wall_between((GATE_X + side, WALL_Y), (SIDE, WALL_Y), h, m, stairs=(14,))
    wall_between((SIDE, WALL_Y), (76, 24), h, m)
    for s in (-1, 1):
        with Spot(s * SIDE, WALL_Y):
            step_tower(6.4, h + 2.2, m, False)
    with Spot(GATE_X, WALL_Y):
        if lv == 1:
            gate(4.8, 2.2, 10.2, h + 1.0, 3.4, m)
            merlons(10.2, 3.4, h + 1.0, m)
            with Spot(0, -1.7, z=0):
                snake_head((0, 0, h + 1.3), .9, None, True)
        else:
            for s in (-1, 1):
                with Spot(s * 5.6, 0, z=0):
                    step_tower(5.2, 9.6, m, True)
                hang(s * 5.6, -2.5, 6.9, 1.3, 3.2)
            gate(4.8, 3.0, 6.6, 8.4, 3.4, m)
            frieze(5.8, -1.76, 7.2)
            merlons(6.6, 3.4, 8.4, m)
            with Spot(0, -1.6, z=0):
                snake_head((0, 0, 9.0), 1.15, JADE, True)
        for s in (-1, 1):
            torch(s * 3.6, -3.4, 2.6)


def step_tower(w, h, m, comb=True):
    """A tower in three leaning steps, a flat top behind battlements; `comb`: a small shrine on it. Returns its top."""
    each = h / 3
    for i in range(3):
        k = w - i * 1.0
        slope_box(k, k, i * each - (1 if i == 0 else .2), (i + 1) * each, .3, m)
        box((0, 0, (i + 1) * each - .05), (k - .3, k - .3, .22), ROUGH if m is ASHLAR else ASHLAR, bev=0)
    for z in (each * 1.5, each * 2.5):
        box((0, -(w - (2 if z < each * 2 else 3)) / 2 - (.35 if z < each * 2 else .5), z), (.4, .5, 1.0), WINDOW if R.random() < .5 else DARK, bev=0)
    if comb:
        shrine(w * .46, w * .42, 1.9, h, .9, 0, .8)
    else:
        merlons(w - 2.3, w - 2.3, h, m, 1.2, (.6, .4, .8))
    return h


def towers(lv):
    for x in ((40, -52) if lv == 1 else (56, 22, -4, -52)):
        with Spot(x, WALL_Y - .5):
            t = step_tower(7.4, 10.5 if lv == 1 else 12.5, ASHLAR if lv > 1 else ROUGH, lv > 1)
            if lv == 1:
                firebowl(0, 0, t + .7)
            else:
                pole((1.7, -1.9, t - .2), 3.8, 2.4)


# key: x, y, turn, the plot and the height of its scaffold (None: no plot, it shows nothing before it is built), levels, what builds it
BUILDINGS = {
    "wall": (0, 0, 0, None, 2, wall),
    "towers": (0, 0, 0, None, 2, towers),
    "keep": (KEEP[0], KEEP[1], 0, (22, 19, 14), 3, keep),
    "stable": (-47, 47, 8, (16, 12, 6), 3, stable),
    "sanctum": (28.5, 45, -8, (15, 13, 9), 2, sanctum),
    "smithy": (48.5, 40.5, -14, (13, 10, 6), 2, smithy),
    "workshop": (-30, 34, 6, (17, 12, 6), 2, workshop),
    "barracks": (33, 23.5, -5, (16, 13, 6), 3, barracks),
    "market": (13.6, 14.5, 0, (16, 11, 6), 2, market),
    "captive_pens": (-31.5, 13.5, 4, (14, 12, 5), 3, captive_pens),
    "range": (24, -5.5, -4, (16, 10, 5), 1, range_),
    "farm": (-25, -8, 3, (21, 12, 5), 3, farm),
}
FOLK = [{"pic": "scaled", "pace": 1.1}, {"pic": "scaled_jar", "pace": 1.0}, {"pic": "hunting_cat", "pace": 2.2}, {"pic": "scaled", "pace": 1.2}]
SCENES = [  # what one sees them do (owner note 119): they kneel at the pool of their god
    {"do": "act", "pic": "snake_priest", "at": (-10.2, 6.2)},
    {"do": "act", "pic": "scaled_kneeler", "at": (-13.0, 5.6)},
    {"do": "act", "pic": "scaled_kneeler", "at": (-15.4, 6.4), "flip": True},
]
