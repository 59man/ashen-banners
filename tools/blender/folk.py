"""The people and animals that walk through the painted towns: eight drawings of one walk, side by side, looking right.

blender -b -P tools/blender/folk.py -- [--only guard,dog] [--samples 24]
    assets/ui/town/folk/<name>.webp   8 x 128 px wide, 128 px high; 2.4 m is the whole cell, the feet at 94 % of it
"""
import argparse
import os
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paint  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--only", default="")
ap.add_argument("--samples", type=int, default=24)
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
S = paint.start()
from paint import *  # noqa: E402,F403

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "ui", "town", "folk")
C = {k: mat(k, c, .9, scale=9, var=.35, bump=.3) for k, c in {
    "brown": (.16, .09, .045), "green": (.07, .10, .045), "ochre": (.30, .20, .08), "blue": (.045, .08, .20), "grey": (.16, .155, .15), "rust": (.24, .08, .035),
    "black": (.035, .033, .036), "bone": (.50, .45, .34), "skin": (.42, .25, .17), "fur": (.15, .095, .055), "wool": (.46, .42, .35), "hog": (.13, .09, .07), "red": (.26, .03, .02), "ash": (.25, .24, .23), "sack": (.17, .12, .06), "scale": (.32, .215, .10), "band": (.62, .53, .35), "jade": (.03, .24, .14), "feather": (.42, .05, .03), "yellow": (.75, .50, .04), "spotted": (.30, .185, .06), "wicker": (.20, .12, .045)}.items()}
TORCH = mat("torch flame", (1, .22, .01), var=.3, emit=1.6)  # FLAME of paint.py is lamp glass: here it read as a white ball
STEPS = 8


def limb(a, b, r, m, r2=None):
    cyl(a, b, r, m, r2, 10)
    ball(b, r2 or r, m, 10, 6)


def skirt_cone(hip, k, length, legs, coat, w):
    """A long coat as rings that stretch fore and aft to where the legs are: the thighs cut through a round cone."""
    top, hem = hip.z + .1 * k, hip.z - length * k
    rings = []
    for f in (0, .34, .67, 1):
        z = top + (hem - top) * f
        xs = []
        for h, knee, foot in legs:  # the x of each leg at this height
            a, b = (h, knee) if z > knee.z else (knee, foot)
            xs.append(a.x + (b.x - a.x) * min(1, max(0, (a.z - z) / (a.z - b.z))))
        lo, hi = min(xs), max(xs)
        base = (.15 + .10 * f) * k
        x0, x1 = min(hip.x - base, lo - .1 * k), max(hip.x + base, hi + .1 * k)
        if f == 1:
            x0, x1 = x0 + .02 * sin(w), x1 + .02 * sin(w)
        sq = lambda v: abs(v) ** .65 * (1 if v > 0 else -1)
        rings.append([((x0 + x1) / 2 + (x1 - x0) / 2 * sq(cos(2 * pi * i / 14)), base * sq(sin(2 * pi * i / 14)), z) for i in range(14)])
    faces = [(j * 14 + i, (j + 1) * 14 + i, (j + 1) * 14 + (i + 1) % 14, j * 14 + (i + 1) % 14) for j in range(len(rings) - 1) for i in range(14)]
    mesh([v for ring_ in rings for v in ring_], faces, C[coat])


def man(t, coat="brown", legs="black", skirt=0.0, hood=None, skin="skin", hold=None, k=1.0, lean=0.0, thin=1.0, horns=False, snake=None):
    """A walker at `t` (0..1) of his two steps, looking to +x."""
    w = 2 * pi * t
    hip = V((0, 0, .92 * k + .025 * cos(2 * w)))
    neck = hip + V((sin(lean) * .6, 0, .56 * cos(lean))) * k
    walked = []
    for s in (-1, 1):
        q = w + (pi if s > 0 else 0)
        swing, bend = .46 * sin(q), .75 * max(0, cos(q)) ** 1.5
        h = hip + V((0, s * (.07 if skirt > .4 else .1), 0)) * k
        girth = .8 if skirt > .4 else 1.0
        knee = h + V((sin(swing), 0, -cos(swing))) * .45 * k
        foot = knee + V((sin(swing - bend), 0, -cos(swing - bend))) * .45 * k
        walked.append((h, knee, foot))
        if not snake:  # a snake has no legs (note 141)
            limb(h, knee, .085 * girth * thin * k, C[legs], .065 * girth * thin * k)
            limb(knee, foot, .062 * girth * thin * k, C[legs], .045 * thin * k)
            box(foot + V((.05, 0, 0)) * k, (.24 * k, .1 * k, .09 * k), C[legs if legs == "bone" else "black"], (0, 0, 0), .02)  # bare bones wear no shoes
        if s > 0 and hold == "spear":
            hand = neck + V((.26, .2, -.32)) * k
            limb(neck + V((0, .2, -.06)) * k, hand, .055 * k, C[coat], .045 * k)
            cyl((hand.x, hand.y, .1), (hand.x + .05, hand.y, 2.05), .02, WOOD, n=6)
            cyl((hand.x + .05, hand.y, 2.05), (hand.x + .055, hand.y, 2.3), .045, STEEL, .004, 6)
        elif s < 0 and hold == "sack":
            elbow, hand = neck + V((.2, -.24, -.2)) * k, neck + V((.06, -.21, .08)) * k
            limb(neck + V((0, -.2, -.06)) * k, elbow, .058 * k, C[coat], .05 * k)
            limb(elbow, hand, .048 * k, C[coat], .042 * k)
            ball(hand, .05 * k, C[skin], 8, 6)
            ball(neck + V((-.2, -.08, -.02)) * k, .2 * k, C["sack"], 10, 8)
            limb(neck + V((-.14, -.14, .09)) * k, hand, .06 * k, C["sack"], .03 * k)  # its gathered neck, in the hand
        elif s > 0 and hold in ("basket", "torch"):
            hand = neck + V((.26, .14, -.36)) * k
            limb(neck + V((0, .2, -.06)) * k, hand, .055 * k, C[coat], .045 * k)
            if hold == "basket":
                cyl(hand + V((.04, 0, -.14)), hand + V((.04, 0, .03)), .13, C["wicker"], .19, 12)
            else:
                cyl(hand, hand + V((.05, 0, .5)), .025, WOOD, n=6)
                cyl(hand + V((.05, 0, .48)), hand + V((.02, 0, .74)), .07, TORCH, .004, 8)
        else:
            a = .5 * sin(q + pi)
            sh = neck + V((0, s * .2, -.06)) * k
            el = sh + V((sin(a), 0, -cos(a))) * .28 * k
            hand = el + V((sin(a + .5), 0, -cos(a + .5))) * .25 * k
            limb(sh, el, .058 * thin * k, C[coat], .05 * thin * k)
            limb(el, hand, .045 * thin * k, C[skin if thin < 1 else coat], .04 * thin * k)
    cyl(hip + V((0, 0, -.1)) * k, neck, .155 * thin * k, C[coat], .19 * thin * k, 12)
    if skirt:
        skirt_cone(hip, k, skirt, walked, coat, w)
    cyl(hip + V((0, 0, .02)) * k, hip + V((0, 0, .08)) * k, (.19 if skirt else .172) * thin * k, C["black"], n=14)  # the belt lies on the coat
    head = neck + V((.05 + sin(lean) * .1, 0, .17)) * k
    limb(neck + V((0, 0, -.03)) * k, head, .05 * k * thin, C[skin])  # the neck: the head floated over the shoulders
    ball(head, .115 * k, C[skin], 12, 8)
    if hood:
        ball(head + V((-.025, 0, .02)) * k, .14 * k, C[hood], 12, 8)
        cyl(neck + V((0, 0, -.12)) * k, neck + V((0, 0, .1)) * k, .24 * k, C[hood], .12 * k, 12)
        ball(head + V((.06, 0, -.005)) * k, .095 * k, C[skin], 10, 8)
    if horns:
        for s in (-1, 1):
            cyl(head + V((0, s * .08, .07)), head + V((-.14, s * .2, .24)), .035, C["bone"], .006, 7)
        limb(head, head + V((.15, 0, -.05)), .07, C[skin], .05)
    if snake:
        snake_parts(head, hip, k, skin, snake, w)


def snake_parts(head, hip, k, skin, crest, w, down=0.0):
    """What makes a man one of the Coiled Throne: a long flat snout, a crest of feathers in the colour `crest`, and from the hips down a banded snake that
    winds along behind him."""
    limb(head + V((-.02, 0, .01)) * k, head + V((.2, 0, -.035)) * k, .095 * k, C[skin], .06 * k)
    ball(head + V((.06, 0, .01)) * k, .118 * k, C[skin], 10, 6)
    for s in (-1, 1):
        ball(head + V((.1, s * .075, .06)) * k, .024 * k, C["yellow"], 6, 5)
    for i in range(3):
        cyl(head + V((-.06 - i * .03, 0, .09 - i * .03)) * k, head + V((-.2 - i * .06, 0, .28 - i * .11)) * k, .03 * k, C[crest], .008, 5)
    n = 16
    top = hip.z / k
    path = [V((x, 0, z)) for x, z in ((0, top), (.05, top * .62), (.02, top * .30), (-.14, .135), (-.40, .10), (-.66, .08), (-.90, .05))]
    def at(t):
        t *= len(path) - 1
        i = min(int(t), len(path) - 2)
        p = path[i].lerp(path[i + 1], t - i)
        return V((p.x, .10 * min(1, max(0, -p.x * 3)) * sin(w + p.x * 7), p.z)) * k
    for i in range(n):
        girth = lambda t: (.150 if t < .5 else .150 - .27 * (t - .5)) * k
        limb(at(i / n), at((i + 1) / n), girth(i / n), C[(skin, skin, "black", "band", "black")[i % 5]], girth((i + 1) / n))


def beast(t, l=.6, h=.5, r=.14, coat="fur", head=.1, neck=.18, tail=.3, snout=.13, woolly=False, tusk=False, sabre=False):
    """A four-legged animal, trotting to +x."""
    w = 2 * pi * t
    z = h + .015 * cos(2 * w)
    for x in (-l / 2, l / 2):
        for s in (-1, 1):
            a = .5 * sin(w + (0 if (x > 0) == (s > 0) else pi))
            top = V((x, s * r * .55, z - r * .3))
            knee = top + V((sin(a), 0, -cos(a))) * (top.z * .5)
            foot = V((knee.x + sin(a * .6) * .5 * knee.z, knee.y, max(.02, .06 * max(0, cos(w + (0 if (x > 0) == (s > 0) else pi))))))
            limb(top, knee, r * .36, C["black" if woolly else coat], r * .24)
            limb(knee, foot, r * .22, C["black" if woolly else coat], r * .17)
    n = 5
    for i in range(n):
        ball((-l / 2 + l * i / (n - 1), 0, z + (.02 * sin(i * 2) if woolly else 0)), r * (1.15 if woolly else (1, .95, .9, 1, 1.08)[i]), C[coat], 12, 8)
    cyl((-l / 2, 0, z), (l / 2, 0, z), r * .95, C[coat], r, 12)
    hd = V((l / 2 + neck * .8, 0, z + neck))
    limb((l / 2, 0, z + r * .2), hd, r * .7, C["black" if woolly else coat], head * .85)
    ball(hd, head, C["black" if woolly else coat], 12, 8)
    limb(hd, hd + V((head + snout, 0, -.05)), head * .6, C["black" if woolly else coat], head * .42)
    for s in (-1, 1):
        cyl(hd + V((-.02, s * head * .6, head * .5)), hd + V((-.05, s * head * .9, head * 1.35)), head * .3, C["black" if woolly else coat], .01, 6)
        if sabre:
            cyl(hd + V((head + snout * .75, s * .035, -.07)), hd + V((head + snout * .6, s * .035, -.24)), .018, C["bone"], .003, 5)
        if tusk:
            cyl(hd + V((head + snout * .7, s * .05, -.06)), hd + V((head + snout * .9, s * .08, .06)), .018, C["bone"], .003, 5)
    if tail:
        limb((-l / 2 - r * .6, 0, z + r * .3), (-l / 2 - r * .6 - tail * .7, .04 * sin(2 * w), z + r * .3 + tail * (.5 if not tusk else -.2)), .03, C[coat], .015)


def turned(old, deg, dz=0.0):
    """Turns what was made since `old`: 0 looks right, -90 to us, 90 away from us."""
    m = Matrix.Translation((0, 0, dz)) @ Matrix.Rotation(rad(deg), 4, "Z")
    for o in MADE[old:]:
        o.matrix_basis = m @ o.matrix_basis


def pose(coat="brown", legs="black", skirt=0.0, hood=None, skin="skin", k=1.0, lean=0.0, thin=1.0, horns=False, left=(.1, -.05, -.62), right=(.1, .05, -.62),
         kneel=False, step=0.0, lift=(0, 0), nod=0.0, turn=0, dz=0.0, hold=None, snake=None):
    """A body in one place, looking to +x. `left`, `right`: where the hands are, from the middle of the shoulders; `step`: how far the feet are apart fore
    and aft; `lift`: how high each foot is raised; `hold(l, r)` makes what the hands hold; `nod`: how far the head hangs. Returns nothing."""
    old = len(MADE)
    hip = V((0, 0, (.5 if kneel else .92) * k))
    neck = hip + V((sin(lean) * .58, 0, .56 * cos(lean))) * k
    walked = []
    for i, s in enumerate((-1, 1)):
        h = hip + V((0, s * .1, 0)) * k
        if kneel:
            knee, foot = V((.2 * k, h.y, .08)), V((-.26 * k, h.y, .07))
        else:
            foot = V((s * step / 2 * k, h.y * 1.15, .06 + lift[i]))
            knee = (h + foot) / 2 + V((.06 + lift[i] * .7, 0, lift[i] * .25)) * k
        walked.append((h, knee, foot))
        if not snake:
            limb(h, knee, .085 * thin * k, C[legs], .065 * thin * k)
            limb(knee, foot, .062 * thin * k, C[legs], .045 * thin * k)
            box(foot + V((.05, 0, 0)) * k, (.24 * k, .1 * k, .09 * k), C[legs if legs == "bone" else "black"], (0, 0, 0), .02)
    hands = []
    for s, h in ((-1, left), (1, right)):
        sh, hand = neck + V((0, s * .2, -.06)) * k, neck + V(h) * k + V((0, s * .2, 0)) * k
        d = hand - sh
        if d.length > .53 * k:
            hand = sh + d.normalized() * .53 * k
        bend = max(0, (.27 * k) ** 2 - ((hand - sh).length / 2) ** 2) ** .5
        el = (sh + hand) / 2 + V((-.35, s * .5, -.75)).normalized() * bend
        limb(sh, el, .058 * thin * k, C[coat], .05 * thin * k)
        limb(el, hand, .046 * thin * k, C[coat], .042 * thin * k)
        ball(hand, .052 * thin ** .5 * k, C[skin], 8, 6)
        hands.append(hand)
    cyl(hip + V((0, 0, -.1)) * k, neck, .155 * thin * k, C[coat], .19 * thin * k, 12)
    if skirt and kneel:  # the coat lies on the ground round him
        cyl((-.06, 0, .0), hip + V((0, 0, .1)) * k, .36 * k, C[coat], .17 * k, 14)
    elif skirt:
        skirt_cone(hip, k, skirt, walked, coat, 0)
    cyl(hip + V((0, 0, .02)) * k, hip + V((0, 0, .08)) * k, (.19 if skirt else .172) * thin * k, C["black"], n=14)
    head = neck + V((.05 + sin(lean + nod) * .14, 0, .17 * cos(nod))) * k
    limb(neck + V((0, 0, -.03)) * k, head, .05 * k * thin, C[skin])
    ball(head, .115 * k, C[skin], 12, 8)
    if hood:
        ball(head + V((-.025, 0, .02)) * k, .14 * k, C[hood], 12, 8)
        cyl(neck + V((0, 0, -.12)) * k, neck + V((0, 0, .1)) * k, .24 * k, C[hood], .12 * k, 12)
        ball(head + V((.06, 0, -.005)) * k, .095 * k, C[skin], 10, 8)
    if horns:
        for s in (-1, 1):
            cyl(head + V((0, s * .08, .07)), head + V((-.14, s * .2, .24)), .035, C["bone"], .006, 7)
        limb(head, head + V((.15, 0, -.05)), .07, C[skin], .05)
    if snake:
        snake_parts(head, hip, k, skin, snake, 0)
    if hold:
        hold(*hands)
    turned(old, turn, dz)


def pike(l, r):
    """A spear with its butt on the ground, upright in the hand."""
    cyl((r.x, r.y, .03), (r.x, r.y, 2.05), .022, WOOD, n=6)
    cyl((r.x, r.y, 2.05), (r.x, r.y, 2.32), .05, STEEL, .004, 6)


def shield(l, r):
    pike(l, r)
    cyl(l + V((.05, 0, .05)), l + V((.1, 0, .05)), .26, C["blue"], .24, 14)
    ball(l + V((.1, 0, .05)), .06, STEEL, 8, 6)


def guard(t, **k):
    """Stands at his post, breathes, shifts his weight and looks to both sides."""
    w = sin(2 * pi * t)
    pose(right=(.2, .1, -.3 + .008 * w), turn=-90 + 14 * w, **k)


def rod_of(a, b, r, m, r2=None):
    cyl(a, b, r, m, r2, 8)


def torch_of(at, h=.5):
    cyl(at + V((0, 0, -.12)), at + V((0, 0, h)), .025, WOOD, n=6)
    cyl(at + V((0, 0, h - .02)), at + V((0, 0, h + .24)), .07, TORCH, .004, 8)


def lantern(l, r):
    cyl(r + V((0, 0, .5)), r + V((0, 0, -.45)), .02, WOOD, n=6)  # a staff with a lamp hung on it
    cyl(r + V((0, 0, .5)), r + V((.24, 0, .54)), .016, WOOD, n=6)
    cyl(r + V((.24, 0, .3)), r + V((.24, 0, .46)), .075, TORCH, .06, 8)
    cyl(r + V((.24, 0, .46)), r + V((.24, 0, .54)), .085, IRON, .01, 8)


def kneeler(t):
    """Down to the earth before the idol and up again."""
    b = (1 - cos(2 * pi * t)) / 2
    pose("ash", "black", .8, "ash", kneel=True, lean=.15 + .95 * b, nod=.5 * b, turn=62, left=(.3 + .1 * b, .1, -.12 - .28 * b), right=(.3 + .1 * b, -.1, -.12 - .28 * b))


def priest(t):
    """Lifts his arms to the idol, his back to us."""
    b = (1 - cos(2 * pi * t)) / 2
    pose("red", "black", .85, "black", k=1.08, turn=80, lean=-.08 * b, nod=-.3 * b, left=(.18, -.12 - .1 * b, -.2 + .62 * b), right=(.18, .12 + .1 * b, -.2 + .62 * b))


def raiser(t):
    """The necromancer: his staff goes up over the graves, his free hand draws the dead out."""
    b = (1 - cos(2 * pi * t)) / 2
    def staff(l, r):
        cyl((r.x, r.y, r.z - 1.12), (r.x, r.y, r.z + .5), .024, WOOD, n=6)
        ball((r.x, r.y, r.z + .57), .09, GREEN, 10, 8)
        ball(l + V((.04, 0, .06)), .05 + .03 * b, GREEN, 8, 6)
    pose("black", "black", .85, "black", "bone", k=1.06, turn=-70, lean=.1 - .12 * b, left=(.34, -.08, -.42 + .5 * b), right=(.2, .1, -.27 + .22 * b), hold=staff)


def climb(t):
    """A skeleton out of its grave: a hand, the skull, the whole body, and it stands. The ground hides what is still below it."""
    u = t * STEPS / (STEPS - 1)
    up = min(1, u / .8) ** .8
    reach = max(0, 1 - u * 1.35)
    pose("bone", "bone", skin="bone", thin=.55, turn=-80, dz=-1.72 * (1 - up), lean=.5 * (1 - up) + .1, lift=(.3 * max(0, sin(pi * u)), 0),
         left=(.22 * (1 - u) + .06, -.02, .42 * reach - .5 * (1 - reach)), right=(.16 * (1 - u) + .06, .02, .3 * reach - .5 * (1 - reach)))
    ground = mesh([(-1.2, -3, 0), (1.2, -3, 0), (1.2, .3, 0), (-1.2, .3, 0)], [(0, 1, 2, 3)], C["black"], smooth=False)
    ground.is_holdout = True


def dancer(t):
    """Round the fire: hops from hoof to hoof, arms flung up."""
    w = 2 * pi * t
    pose("fur", "fur", .2, None, "fur", 1.05, .12 + .12 * sin(2 * w), horns=True, dz=.1 * abs(sin(w)), step=.34 * cos(w), lift=(.3 * max(0, sin(w)), .3 * max(0, -sin(w))),
         left=(.14, -.14, .18 + .26 * sin(w)), right=(.14, .14, .18 - .26 * sin(w)))


def drummer(t):
    """A great drum before him, a blow with each hand in turn."""
    w = 2 * pi * t
    def drum(l, r):
        for h, q in ((l, .18), (r, .18)):
            cyl(h, h + V((q, 0, -.1)), .018, WOOD, n=6), ball(h + V((q, 0, -.1)), .04, C["bone"], 8, 6)
        cyl((.46, 0, .02), (.46, 0, .74), .27, C["rust"], .34, 14), cyl((.46, 0, .74), (.46, 0, .78), .35, C["bone"], .34, 14)
        for z in (.2, .55):
            cyl((.46, 0, z), (.46, 0, z + .04), .3 + z * .07, C["black"], n=14)
    pose("hog", "fur", .15, None, "hog", .95, .16, horns=True, turn=-8, left=(.36, .02, -.2 + .24 * max(0, sin(w))), right=(.36, -.02, -.2 + .24 * max(0, -sin(w))), hold=drum)


def rammer(t):
    """Drives the charge down the barrel: the rod goes in and comes out."""
    b = (1 + cos(2 * pi * t)) / 2  # 1: drawn out
    def rod(l, r):
        a = (l + r) / 2
        d = V((.98, 0, -.05)).normalized()
        cyl(a - d * .6, a + d * .72, .022, WOOD, n=6), cyl(a + d * .6, a + d * .77, .07, C["wool"], .07, 10)
    pose("ochre", "brown", .2, None, k=1.02, lean=.32 - .3 * b, step=.5, left=(.42 - .2 * b, .14, -.2), right=(.3 - .26 * b, -.14, -.22), hold=rod)
    hat("rust", 1.02, .32 - .3 * b)


def hat(m, k, lean):
    """A broad hat with a feather, the Crown's gunners wear it."""
    q = V((sin(lean) * .58 + .05 + sin(lean) * .14, 0, .92 + .56 * cos(lean) + .27)) * k
    cyl(q, q + V((0, 0, .03)), .25 * k, C[m], .24 * k, 14), cyl(q + V((0, 0, .02)), q + V((0, 0, .15)), .13 * k, C[m], .11 * k, 12)
    cyl(q + V((0, .12, .05)), q + V((-.26, .16, .22)), .035, C["wool"], .008, 6)


def gunner(t):
    """Carries the ball in both arms and leans to look down the barrel."""
    b = (1 - cos(2 * pi * t)) / 2
    pose("ochre", "brown", .2, None, lean=.05 + .22 * b, step=.2, turn=35, left=(.3, .16, -.3), right=(.3, -.16, -.3), hold=lambda l, r: ball((l + r) / 2 + V((.06, 0, .06)), .16, IRON, 12, 8))


def matchman(t):
    """Holds the burning match on its staff ready, and blows on it."""
    b = (1 - cos(2 * pi * t)) / 2
    def match(l, r):
        cyl(r + V((-.1, 0, -.55)), r + V((.12, 0, .55)), .02, WOOD, n=6), cyl(r + V((.12, 0, .55)), r + V((.15, 0, .72)), .035, TORCH, .006, 6)
    pose("ochre", "black", .3, None, lean=.04 + .1 * b, turn=20, left=(.05, -.12, -.5), right=(.32, .02, -.24 + .14 * b), hold=match)
    hat("ochre", 1, .04)


def lighter(t):
    """The lamplighter: his long pole with a flame goes up to the lamp."""
    b = .5 + .5 * sin(2 * pi * t)
    def pole_(l, r):
        d = V((.32, 0, .95)).normalized()
        a = (l + r) / 2
        cyl(a - d * .5, a + d * .8, .018, WOOD, n=6), cyl(a + d * .78, a + d * .92, .045, TORCH, .004, 8)
    pose("blue", "grey", .5, "grey", lean=-.05, left=(.26, .12, -.02 + .1 * b), right=(.22, -.1, -.26 + .1 * b), hold=pole_)


def lampbearer(t):
    man(t, "wool", "grey", .82, "blue", k=.97)
    w = 2 * pi * t
    neck = V((0, 0, .92 * .97 + .025 * cos(2 * w) + .54))
    hand = neck + V((.34, .14, -.12))
    limb(neck + V((0, .2, -.06)), hand, .052, C["wool"], .042)
    lantern(None, hand)


def snake_priest(t):
    """Lifts a bowl to the god in the pool, her back to us."""
    b = (1 - cos(2 * pi * t)) / 2
    def bowl(l, r):
        a = (l + r) / 2
        cyl(a, a + V((0, 0, .1)), .07, C["black"], .17, 12), cyl(a + V((0, 0, .09)), a + V((0, 0, .105)), .15, C["red"], n=12)
    pose("wool", "scale", .8, None, "scale", 1.08, -.05 * b, turn=100, nod=-.2 * b, left=(.3, -.03, -.2 + .55 * b), right=(.3, .03, -.2 + .55 * b), hold=bowl, snake="feather")


def scaled_kneeler(t):
    """Bows down to the stones before the pool and up again."""
    b = (1 - cos(2 * pi * t)) / 2
    pose("scale", "scale", .3, None, "scale", kneel=True, lean=.15 + .95 * b, nod=.5 * b, turn=58, left=(.3 + .1 * b, .1, -.12 - .28 * b), right=(.3 + .1 * b, -.1, -.12 - .28 * b), snake="jade")


GREEN = mat("corpse light", (.10, 1, .32), var=.3, emit=2.0)
STILL = {  # those who stay in one place
    "scaleguard_post": lambda t: guard(t, coat="jade", legs="scale", skin="scale", skirt=.28, k=1.06, hold=pike, snake="feather"),
    "scaleguard": lambda t: man(t, "jade", "scale", .28, None, "scale", hold="spear", k=1.06, snake="feather"),
    "snake_priest": snake_priest, "scaled_kneeler": scaled_kneeler,
    "guard_post": lambda t: guard(t, coat="blue", legs="grey", skirt=.24, hood="grey", k=1.04, left=(.2, 0, -.3), hold=shield),
    "crownguard_post": lambda t: guard(t, coat="ochre", legs="rust", skirt=.3, hood="grey", k=1.04, hold=pike),
    "bones_post": lambda t: guard(t, coat="bone", legs="bone", skin="bone", thin=.55, hold=pike),
    "zealot_post": lambda t: guard(t, coat="red", legs="black", skirt=.5, hood="red", hold=pike),
    "goatman_post": lambda t: guard(t, coat="fur", legs="fur", skirt=.2, skin="fur", horns=True, k=1.08, hold=pike),
    "kneeler": kneeler, "priest": priest, "raiser": raiser, "climb": climb, "dancer": dancer, "drummer": drummer,
    "rammer": rammer, "gunner": gunner, "matchman": matchman, "lighter": lighter, "lampbearer": lampbearer,
    "crownguard": lambda t: man(t, "ochre", "rust", .3, "grey", hold="spear", k=1.04),
}

FOLK = {
    "scaled": lambda t: man(t, "scale", "scale", .25, None, "scale", snake="jade", lean=.12),
    "scaled_jar": lambda t: man(t, "ochre", "scale", .6, None, "scale", hold="basket", snake="feather", k=.95, lean=.08),
    "hunting_cat": lambda t: beast(t, .72, .52, .20, "spotted", .15, .13, .12, .12, sabre=True),
    "townsman": lambda t: man(t, "ochre", "brown", .22, "brown", hold="sack"),
    "townswoman": lambda t: man(t, "green", "brown", .78, "wool", hold="basket", k=.94),
    "guard": lambda t: man(t, "blue", "grey", .24, "grey", hold="spear", k=1.04),
    "dog": lambda t: beast(t),
    "sheep": lambda t: beast(t, .62, .52, .2, "wool", .1, .12, .06, .1, woolly=True),
    "bones": lambda t: man(t, "bone", "bone", skin="bone", thin=.55, lean=.12, hold="spear"),
    "shroud": lambda t: man(t, "ash", "black", .82, "black", "bone", lean=.2),
    "gravedigger": lambda t: man(t, "black", "black", .3, "black", "bone", hold="sack", lean=.3),
    "rat": lambda t: beast(t, .34, .16, .09, "grey", .06, .04, .4, .07),
    "penitent": lambda t: man(t, "ash", "black", .8, "ash", lean=.28, hold="torch"),
    "zealot": lambda t: man(t, "red", "black", .5, "red", hold="spear"),
    "pilgrim": lambda t: man(t, "rust", "brown", .7, "black", hold="sack", lean=.2, k=.96),
    "goatman": lambda t: man(t, "fur", "fur", .2, skin="fur", horns=True, hold="spear", k=1.05, lean=.12),
    "goatling": lambda t: man(t, "hog", "fur", .15, skin="hog", horns=True, hold="sack", k=.82, lean=.2),
    "boar": lambda t: beast(t, .8, .52, .26, "hog", .17, .06, .16, .2, tusk=True),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    cam = bpy.data.cameras.new("cam")
    cam.type, cam.ortho_scale = "ORTHO", 2.4 * STEPS
    co = bpy.data.objects.new("cam", cam)
    a = rad(20)  # the towns are seen from above
    co.rotation_euler = (pi / 2 - a, 0, 0)
    up = V((0, sin(a), cos(a)))
    co.location = V((2.4 * STEPS / 2, 0, 0)) + up * 2.4 * .44 - V((0, cos(a), -sin(a))) * 30
    S.collection.objects.link(co)
    S.camera = co
    S.render.resolution_x, S.render.resolution_y = 128 * STEPS, 128
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.color, sun.angle = 6, (1, .86, .68), .06
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (rad(48), 0, rad(-42))
    S.collection.objects.link(so)
    world((.50, .57, .68), .62)
    S.view_settings.view_transform, S.view_settings.look, S.view_settings.exposure = "AgX", "AgX - Medium High Contrast", .25
    S.render.film_transparent = True
    S.render.image_settings.file_format, S.render.image_settings.quality = "WEBP", 92
    for name, fn in (FOLK | STILL).items():
        if A.only and name not in A.only.split(","):
            continue
        for i in range(STEPS):
            old = len(MADE)
            fn(i / STEPS)
            for o in MADE[old:]:
                o.location.x += 2.4 * (i + .5)
        render(os.path.join(OUT, name + ".webp"), A.samples)
        for o in MADE:
            bpy.data.objects.remove(o)
        MADE.clear()
        print("FOLK", name)


main()
