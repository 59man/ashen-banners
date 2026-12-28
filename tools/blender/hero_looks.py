"""The heroes in pieces (owner note 175): what a hero wears, carries and has lived through can be seen on him.

blender -b -P tools/blender/hero_looks.py -- [--only hero,marshal]
    assets/models/<faction>/<key>_look.glb   one mesh for each piece, named <slot>_<item>; view/hero_look.gd puts them together

Pieces: horse (of a rider); head; armour_<a> (legs, trunk, shoulders), arms_<grip>_<a>; weapon_, helmet_, shield_, shieldback_, banner_, trinket_<item>, `own` in place of
an item for what he starts with; keep_<grip> (what he goes on carrying beside an item's weapon of that grip: the lamp); rank_1 to rank_4; mark_<effect kind of Heroes.EFFECT_KEYS>, mark_wounded. A shooter (`bow`) has arms_bow_<a> too, and
his weapon hangs on him until a foe is near (Model.gear). Built with the kit of units.py.
"""
import argparse
import math
import os
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units as U  # noqa: E402
from units import *  # noqa: E402,F403
from units import V, X, RZ, L, R, cos, sin, pi, rad, Matrix  # noqa: E402

ARMOURS = ("own", "boiled_leather", "mail_brigandine", "grave_plate")
SLEEVES = {"boiled_leather": ("padded", "leather", "leather"), "mail_brigandine": ("mail", "mail", "leather"), "grave_plate": ("char", "char", "steel")}
WAIST = (.44, .28)  # the belt, the same under every armour: the marks hang on it
SADDLE = .70  # how much higher than a standing man a mounted hero (LOOKS `mount`) sits: every piece but the horse is built as for a man on foot and lifted


def legs(m, **k):
    """The legs of an armour: a man's on foot, or round the barrel of his horse; hoofed for a beast, none for a centaur (his are his `mount`)."""
    if m.legs == "none":
        return
    if m.legs == "hoofed":
        return hoof_legs(m, k["trousers"][0], stance=k["stance"], fy=k["fy"], r=k["r"], shank=(k.get("shin") or k["boots"])[0])
    if getattr(m, "rides", False):
        seat(m, sx_leg=.40, foot_y=-.06, trousers=k["trousers"][0], boots=(k.get("shin") or k["boots"])[0], r=k["r"])
    else:
        U.legs(m, **k)


# ---------------------------------------------------------------- armour
def collar(m, mat_, r=.20):
    m.limb((0, 0, 1.45), (0, 0, 1.585), r, r * .74, mat_, n=8)


def rivets(m, rows, y, r=.013, mat_="steel"):
    for z, half, n in rows:
        for i in range(n):
            m.blob((-half + 2 * half * i / (n - 1), y, z), r, mat_, n=4)


def boiled_leather(m):
    legs(m, trousers=("padded", "padded"), shin=("leather", "leather"), boots=("leather", "leather"), stance=.18, fy=(-.13, .12), r=.082)
    torso(m, ["padded", "leather", "leather"], bulk=1.14, d=.135)
    for i, z in enumerate((1.12, 1.22, 1.32)):  # three hardened plates laced over the chest, each over the one below
        m.box((0, -.128 - .010 * i, z), (.36 + .02 * i, .035, .115), "hide", rot=(.10, 0, 0), taper=1.04)
    for z in (1.10, 1.20, 1.30, 1.38):  # the lacing
        m.box((0, -.168, z), (.07, .02, .014), "cloth", rot=(0, .5, 0))
    for i in range(5):  # a skirt of leather strips
        a = rad(-150 + 30 * i)
        m.box((.22 * cos(a), .165 * sin(a), .80), (.095, .022, .30 - .03 * (i % 2)), "leather", rot=(0, 0, a + pi / 2))
    for sx in (L, R):
        m.blob((sx * .30, 0, 1.45), (.13, .13, .08), "leather", n=6)
        m.blob((sx * .325, 0, 1.40), (.11, .12, .06), "hide", n=6)
    collar(m, "padded", .17)


def mail_brigandine(m):
    legs(m, trousers=("mail", "mail"), shin=("steel", "leather"), boots=("leather", "leather"), stance=.18, fy=(-.13, .12), r=.083)
    torso(m, ["mail", "cloth_dark", "cloth_dark"], bulk=1.18, d=.14)
    skirt(m, "mail", 1.02, .76 if getattr(m, "rides", False) else .62, .19, .14, n=10, flare=1.32, mud=None, jit=(0, .03, .01, .04))
    m.box((0, -.135, 1.25), (.34, .035, .36), "cloth_dark", rot=(.03, 0, 0), taper=1.08)  # the coat of plates, its rivets in rows
    rivets(m, ((1.12, .14, 6), (1.20, .145, 6), (1.28, .15, 6), (1.36, .155, 6)), -.157)
    for sx in (L, R):
        m.blob((sx * .31, 0, 1.45), (.14, .13, .09), "mail", n=8)
        m.box((sx * .10, -.150, 1.41), (.045, .03, .13), "leather", rot=(.25, 0, 0))  # its straps
    collar(m, "mail", .19)


def grave_plate(m):
    legs(m, trousers=("char", "char"), shin=("char", "char"), boots=("char", "char"), stance=.19, fy=(-.13, .12), r=.090, boot_h=.34)
    torso(m, ["mail", "char", "char"], bulk=1.26, d=.145)
    m.blob((0, -.11, 1.29), (.21, .075, .18), "char", n=8)
    for k in range(4):  # ribs of bone laid over the breastplate, a breastbone between them
        z = 1.40 - .065 * k
        for sx in (L, R):
            w = .17 - .012 * k
            m.limb((sx * .012, -.192, z), (sx * w * .6, -.176, z + .012), .013, .012, "bone", n=4)
            m.limb((sx * w * .6, -.176, z + .012), (sx * w, -.125, z - .03), .012, .006, "bone", n=4)
    m.limb((0, -.186, 1.44), (0, -.190, 1.15), .016, .010, "bone", n=4)
    for i, x in enumerate((-.15, -.05, .05, .15)):
        m.box((x, -.16, .77 - (i % 2) * .03), (.092, .025, .30), "char", rot=(.12, 0, 0))
    for sx in (L, R):  # shoulders in three overlapping plates with an edge of worn steel
        for k in range(3):
            m.blob((sx * (.32 + .035 * k), 0, 1.50 - .055 * k), (.165 - .015 * k, .165 - .01 * k, .065), "char" if k != 1 else "steel", n=8)
        m.limb((sx * .36, 0, 1.53), (sx * .45, 0, 1.70), .028, 0, "bone", n=5)
    collar(m, "char", .21)


BODIES = {"boiled_leather": boiled_leather, "mail_brigandine": mail_brigandine, "grave_plate": grave_plate}


# ---------------------------------------------------------------- arms: the grip comes with the weapon, the sleeves with the armour
def arms(m, grip, sleeves):
    if grip == "one":  # the weapon in the right fist, the left arm on guard with or without a shield
        arm(m, L, (.24, -.34, 1.12), *sleeves, r=.058)
        arm(m, R, (-.27, -.32, 1.20), *sleeves, r=.058)
    else:
        with wield(m, grip, sleeves, sleeves, r=.058):
            pass


@contextmanager
def fist(m, grip):
    """Builds a weapon in the fist of `grip`, without the arms: gives (fist, along the weapon, towards its edge). `m.worn`: where he wears it instead."""
    if getattr(m, "worn", False):
        if grip == "one":  # in a loop at his left hip
            d = V((.05, .42, -.90)).normalized()
            m.box((WAIST[0] / 2 + .012, -.05, .97), (.055, .075, .10), "leather")
            yield V((WAIST[0] / 2 + .045, -.05, .97)) - d * .15, d, d.cross(V((1, 0, 0))).normalized()
        else:  # across his back, outside the quivers
            d = V((.50, 0, .87)).normalized()
            for z in (1.02, 1.30):
                m.box((.58 * (z - 1.15), .30, z), (.07, .13, .06), "leather")
            yield V((0, .335, 1.15)) - d * .25, d, V((d.z, 0, -d.x))
        return
    if grip == "one":
        g, d = V((-.27, -.32, 1.20)), V((0, -.5, .87)).normalized()
        with m.part(ARM_R, (-.25, 0, 1.40)):
            yield g, d, V((0, -d.z, d.y))
        return
    f, up, side = HOLDS[grip][:3]
    f, e, a = V(f), rad(up), rad(side)
    with m.part(BODY, f), m.swing(f), m.loose(POLE):
        yield f, V((sin(a) * cos(e), -cos(a) * cos(e), sin(e))), V((sin(a) * sin(e), -cos(a) * sin(e), -cos(e)))


def blade(m, at, d, edge, pts, t, mat_):
    """A flat blade: pts = (towards the edge, along the weapon) from `at`."""
    m.plate(pts, t, mat_, Matrix.Translation(at) @ Matrix((edge, d.cross(edge).normalized(), d)).transposed().to_4x4())


def rusted_falchion(m):
    with fist(m, "one") as (g, d, e):
        m.limb(g - d * .07, g + d * .10, .021, .021, "leather", n=5)
        m.blob(g - d * .09, .034, "rust", n=5)
        m.limb(g + d * .11 - e * .085, g + d * .11 + e * .10, .017, .017, "rust", n=4)
        blade(m, g + d * .12, d, e, [(-.028, 0), (.028, 0), (.036, .16), (.022, .18), (.042, .21), (.058, .38), (.044, .40), (.070, .44), (.088, .58), (.070, .68), (.0, .80), (-.034, .60)], .020, "rust")
        blade(m, g + d * .13, d, e, [(.024, .24), (.058, .30), (.066, .37), (.030, .34)], .024, "steel")  # where the whetstone has been


def warden_glaive(m):
    with fist(m, "pole") as (g, d, e):
        a, b = g - d * .50, g + d * 1.15  # its end stays under a long cloak
        m.limb(a, b, .024, .021, "wood", n=6)
        m.limb(a, a + d * .12, .032, .020, "steel", n=6)
        for k in (.28, .62):
            m.limb(g + d * k, g + d * (k + .035), .029, .029, "brass", n=6)
        m.limb(b - d * .16, b + d * .04, .034, .034, "steel", n=6)
        blade(m, b, d, e, [(-.022, 0), (.03, 0), (.075, .08), (.100, .24), (.085, .40), (-.035, .66), (-.012, .40), (-.02, .20)], .022, "steel")
        blade(m, b, d, e, [(-.015, .05), (-.02, .15), (-.10, .13), (-.075, .08)], .020, "steel")  # the hook behind it
        s = d.cross(e).normalized()
        m.limb(b + d * .13 + e * .028 - s * .02, b + d * .13 + e * .028 + s * .02, .032, .032, "brass", n=8)  # the wardens' disc
        m.plate([(0, 0), (.055, -.03), (.045, -.24), (.015, -.19), (-.02, -.27), (-.045, -.04)], .02, "team", Matrix.Translation(b - d * .13 - e * .02))


def oathbreaker_axe(m):
    with fist(m, "great") as (g, d, e):
        a, b = g - d * .34, g + d * .86
        m.limb(a, b, .025, .023, "wood", n=6)
        m.limb(a - d * .03, a + d * .05, .036, .030, "char", n=6)
        m.limb(g - d * .22, g + d * .06, .029, .029, "leather", n=6)
        m.limb(b - d * .26, b + d * .03, .040, .040, "char", n=6)  # the socket round the haft
        c = b - d * .11
        blade(m, c, d, e, [(.0, .07), (.11, .09), (.22, .21), (.22, -.27), (.10, -.10), (.0, -.09)], .036, "char")
        blade(m, c, d, e, [(.21, .215), (.29, .26), (.335, .07), (.33, -.12), (.27, -.34), (.21, -.275)], .018, "steel")
        m.limb(c - e * .03, c - e * .20, .036, 0, "steel", n=4)
        m.limb(b + d * .02, b + d * .15, .028, 0, "steel", n=4)
        s = d.cross(e).normalized()
        for k in range(3):  # the broken oath: a snapped chain with its seal still on it
            m.blob(b - d * (.29 + .045 * k) + e * .035 + s * .012 * (k % 2), (.018, .018, .024), "brass", n=5)
        m.limb(b - d * .42 + e * .04 - s * .012, b - d * .42 + e * .04 + s * .012, .038, .038, "rust", n=7)


GRIPS = {"rusted_falchion": "one", "warden_glaive": "pole", "oathbreaker_axe": "great"}
WEAPONS = {"rusted_falchion": rusted_falchion, "warden_glaive": warden_glaive, "oathbreaker_axe": oathbreaker_axe}


# ---------------------------------------------------------------- helmets, on a head at z (its middle)
def over_muzzle(m, z, mat_, k=1.22):
    """The front of a closed helmet drawn out over a beast's muzzle (Model.muzzle: how far it reaches, how thick it is, how far it drops). Returns its end."""
    end, r = V((0, -m.muzzle[0] - .035, z - m.muzzle[2])), m.muzzle[1]
    m.limb((0, -.08, z - .3 * m.muzzle[2]), end, r * k * 1.15, r * k, mat_, n=4)
    return end


def iron_helm(m, z):
    m.lathe([(.122, -.05), (.130, .02), (.112, .11), (.055, .19), (0, .235)], 8, "steel", X((0, -.01, z)))
    m.lathe([(.136, .0), (.140, .02), (.134, .045)], 8, "rust", X((0, -.01, z)))
    if not m.muzzle:
        m.box((0, -.137, z - .005), (.032, .026, .13), "steel", taper=1.3)  # the nasal
    a, b = (crescent(0, cy, h, rx, ry, .022, rad(-28), rad(208), 7) for h, cy, rx, ry in ((z - .18, .03, .150, .145), (z + .02, .0, .128, .125)))
    m.loft([a, b], "mail")  # mail over the neck and the ears, the face is free


def crowned_helm(m, z):
    m.lathe([(.128, -.13), (.142, .0), (.138, .11), (.085, .175), (0, .195)], 8, "steel", X((0, -.01, z)))
    m.box((0, -.140, z + .03), (.19, .03, .022), "char")  # the slit
    if m.muzzle:
        e = over_muzzle(m, z, "steel")
        m.limb((0, -.150, z + .070), e + V((0, .02, .064)), .014, .012, "brass", n=4)
        for sx in (L, R):
            m.blob(e + V((sx * .022, -.002, .012)), (.012, .010, .014), "char", n=5)
    for sx in () if m.muzzle else (L, R):
        for k in range(3):
            m.box((sx * .055, -.134, z - .035 - .032 * k), (.034, .02, .009), "char")
    if not m.muzzle:
        m.box((0, -.146, z - .045), (.024, .024, .13), "brass")
    m.lathe([(.143, .07), (.150, .08), (.150, .115), (.143, .125)], 8, "brass", X((0, -.01, z)))
    for k in range(8):  # the crown's points
        a = k * pi / 4 + pi / 8
        c = V((.137 * cos(a), -.01 + .137 * sin(a), z + .115))
        m.limb(c, c + V((.012 * cos(a), .012 * sin(a), .10 if k % 2 else .065)), .026, 0, "brass", n=4)
        if k % 2:
            m.blob(c + V((.014 * cos(a), .014 * sin(a), .03)), .012, "team", n=4)


def death_mask(m, z):
    m.lathe([(.126, -.10), (.136, .02), (.118, .12), (0, .175)], 8, "char", X((0, .005, z)))  # a black hood of iron behind the face
    skirt(m, "mail", z - .04, z - .20, .122, .115, n=8, flare=1.14, band=.04, mud=None, jit=(0,), cy=.02)
    m.blob((0, -.075, z + .050), (.098, .075, .085), "bone", n=8)  # brow
    m.box((0, -.128, z + .037), (.165, .035, .022), "bone", rot=(-.15, 0, 0))  # the ridge over the eyes
    for sx in (L, R):
        m.blob((sx * (.062 if m.muzzle else .042), -.128, z + (.012 if m.muzzle else .004)), (.027, .022, .023), "char", n=6)  # deep sockets
        m.blob((sx * .066, -.108, z - .036), (.030, .030, .019), "bone", n=5)  # cheekbones
    if m.muzzle:  # the skull of a beast like him: a long muzzle, its nose hole at the end, teeth along both sides
        e = over_muzzle(m, z, "bone", 1.16)
        m.blob(e + V((0, -.002, .014)), (.026, .012, .018), "char", n=5)
        for sx in (L, R):
            for k in range(4):
                c = V((sx * m.muzzle[1] * .80, -.135 - .032 * k, z - .008 - m.muzzle[2] - .010 * k))
                m.limb(c, c - V((0, 0, .034)), .012, 0, "bone", n=4)
        return
    m.limb((0, -.144, z + .008), (0, -.150, z - .030), .010, .015, "char", n=3)  # the hole of the nose
    m.box((0, -.100, z - .052), (.090, .07, .050), "bone", taper=1.35)
    m.box((0, -.140, z - .074), (.075, .012, .034), "char")
    for k in range(5):
        x = -.028 + .014 * k
        m.box((x, -.144, z - .066), (.010, .014, .017), "bone")
        m.box((x, -.142, z - .087), (.010, .014, .013), "bone")
    m.box((0, -.110, z - .108), (.078, .062, .030), "bone", taper=1.15)  # the jaw


HELMETS = {"iron_helm": iron_helm, "crowned_helm": crowned_helm, "death_mask": death_mask}


# ---------------------------------------------------------------- shields, round a middle M (its face towards -Y)
def oaken_targe(m, M):
    D = M @ Matrix.Rotation(pi / 2, 4, "X")
    m.lathe([(.27, -.022), (.27, .022)], 12, "wood", D)
    m.lathe([(.284, -.030), (.284, .030)], 12, "rust", D)
    m.lathe([(.262, .024), (.262, .034), (0, .036)], 12, "wood", D)
    for x in (-.13, 0, .13):  # the gaps between the planks
        m.box(M @ V((x, -.036, 0)), (.010, .012, .46 if x == 0 else .40), "hair", rot=M.to_euler())
    m.box(M @ V((0, -.040, 0)), (.50, .012, .045), "rust", rot=M.to_euler())
    m.blob(M @ V((0, -.045, 0)), (.075, .055, .075), "steel", n=8)
    for k in range(8):
        m.blob(M @ V((.225 * cos(k * pi / 4 + .39), -.036, .225 * sin(k * pi / 4 + .39))), .016, "steel", n=4)


def iron_wall(m, M):
    w, h = .25, .37
    pts = [(-w, h), (w, h), (w, h * .05), (w * .62, -h * .62), (0, -h), (-w * .62, -h * .62), (-w, h * .05)]
    m.plate([(u * 1.07, v * 1.05) for u, v in pts], .040, "char", M)
    m.plate(pts, .070, "steel", M)
    m.box(M @ V((0, -.040, .02)), (.055, .03, .68), "steel", rot=M.to_euler())
    m.box(M @ V((0, -.040, .12)), (.46, .03, .055), "steel", rot=M.to_euler())
    m.blob(M @ V((0, -.055, .12)), (.07, .05, .07), "brass", n=8)
    for u, v in ((-.8, .8), (.8, .8), (-.8, .12), (.8, .12), (-.48, -.52), (.48, -.52)):
        m.blob(M @ V((w * u, -.036, h * v)), .020, "brass", n=5)


def tower_shield(m, M):
    e = M.to_euler()
    m.box(M @ V((0, .01, 0)), (.50, .045, 1.02), "wood", rot=e)
    m.box(M @ V((0, -.018, 0)), (.42, .03, .92), "team", rot=e)
    for z in (-.49, .49):
        m.box(M @ V((0, -.006, z)), (.53, .070, .06), "steel", rot=e)
    for x in (-.24, .24):
        m.box(M @ V((x, -.006, 0)), (.05, .066, .96), "steel", rot=e)
    m.box(M @ V((0, -.036, 0)), (.045, .02, .90), "steel", rot=e)
    m.blob(M @ V((0, -.045, .05)), (.085, .06, .085), "steel", n=8)
    for z in (-.30, .36):  # two old bolts still in it
        m.limb(M @ V((.11, -.03, z)), M @ V((.15, -.20, z + .06)), .010, .010, "wood", n=4)


SHIELDS = {"oaken_targe": oaken_targe, "iron_wall": iron_wall, "tower_shield": tower_shield}


def on_arm(m, build):
    with m.part(ARM_L, (.25, 0, 1.40)):
        build(m, X((.30, -.40, 1.08), (0, 0, -.30)))
        m.box((.27, -.355, 1.10), (.15, .06, .05), "leather", rot=(0, 0, -.30))  # the straps his forearm goes through


def on_back(m, build, at=(.47, 1.18, -.27)):
    y, z, lean = at
    if getattr(m, "rides", False):
        z += .14  # clear of the horse
    build(m, X((0, y, z), (lean, 0, pi)))  # it leans on the cloak as that falls
    for sx in (L, R):
        m.limb((sx * .10, .42, 1.38), (sx * .17, .10, 1.51), .016, .016, "leather", n=4)


# ---------------------------------------------------------------- banners, on a pole on his back
def pole(m, top):
    m.limb((0, .27, .92), (0, .27, top), .027, .022, "wood", n=6)
    for z in (1.02, 1.40):  # the socket and the strap that hold it
        m.box((0, .24, z), (.09, .10, .06), "leather")


def cloth(m, pts, mat_, z, t=.022):
    m.plate(pts, t, mat_, X((0, .27, z)))


def torn_standard(m):
    pole(m, 3.10)
    m.limb((-.40, .27, 3.00), (.40, .27, 2.96), .018, .018, "wood", n=5)
    cloth(m, [(-.37, 0), (.02, -.01), (.0, -.30), (-.04, -.52), (-.10, -.40), (-.16, -.74), (-.22, -.50), (-.30, -.86), (-.37, -.62)], "team", 2.98)
    cloth(m, [(.07, -.02), (.37, -.03), (.36, -.34), (.31, -.28), (.27, -.60), (.20, -.38), (.13, -.50), (.09, -.22)], "team", 2.98)
    cloth(m, [(-.30, -.16), (-.12, -.14), (-.10, -.30), (-.28, -.33)], "cloth", 2.98, .034)  # a patch
    m.limb((0, .27, 3.10), (0, .27, 3.26), .036, 0, "rust", n=4)


def blood_banner(m):
    pole(m, 3.30)
    m.limb((-.45, .27, 3.18), (.45, .27, 3.18), .021, .021, "char", n=6)
    for sx in (L, R):
        m.blob((sx * .46, .27, 3.18), .036, "brass", n=5)
    cloth(m, [(-.42, 0), (.42, 0), (.42, -.86), (.24, -1.16), (.0, -.84), (-.24, -1.16), (-.42, -.86)], "coral_scale_band", 3.17)
    cloth(m, [(-.42, 0), (.42, 0), (.42, -.07), (-.42, -.07)], "brass", 3.17, .034)
    drop = [(0, -.20), (.10, -.44), (.12, -.55), (.07, -.65), (0, -.68), (-.07, -.65), (-.12, -.55), (-.10, -.44)]
    cloth(m, drop, "bone", 3.17, .036)
    cloth(m, [(u * .55, -.47 + (v + .47) * .55) for u, v in drop], "coral_scale_band", 3.17, .046)
    m.limb((0, .27, 3.28), (0, .27, 3.58), .045, 0, "steel", n=4, wide=(1, .4))


def ashen_banner(m):
    pole(m, 3.45)
    m.limb((-.50, .27, 3.32), (.50, .27, 3.32), .023, .023, "char", n=6)
    cloth(m, [(-.47, 0), (.47, 0), (.45, -.80), (.38, -1.10), (.31, -.92), (.20, -1.26), (.08, -.98), (-.05, -1.32), (-.17, -1.0), (-.28, -1.22), (-.38, -.95), (-.45, -1.05)], "ash", 3.31)
    for u, v, w in ((.37, -1.03, .05), (.20, -1.18, .05), (-.05, -1.24, .05), (-.28, -1.15, .045)):  # the hem still burns
        cloth(m, [(u - w, v + .10), (u + w, v + .10), (u, v - .10)], "char", 3.31, .034)
        cloth(m, [(u - w * .4, v + .0), (u + w * .4, v + .0), (u, v - .085)], "ember", 3.31, .044)
    sun = [(.17 * cos(k * pi / 8) * (1 if k % 2 == 0 else .62), -.44 + .17 * sin(k * pi / 8) * (1 if k % 2 == 0 else .62)) for k in range(16)]
    cloth(m, sun, "char", 3.31, .036)
    m.blob((0, .27, 3.54), (.075, .08, .09), "char", n=6)
    m.limb((0, .27, 3.60), (0, .27, 3.80), .05, 0, "ember", n=5)


def pennon(m):
    pole(m, 2.36)
    cloth(m, [(0, 0), (.44, -.05), (.30, -.13), (.42, -.22), (0, -.24)], "team", 2.34)
    m.limb((0, .27, 2.36), (0, .27, 2.52), .035, 0, "steel", n=4)


BANNERS = {"torn_standard": torn_standard, "blood_banner": blood_banner, "ashen_banner": ashen_banner}


# ---------------------------------------------------------------- trinkets: on the chest, in front of every armour
def cord(m, mat_, low=1.30):
    for sx in (L, R):
        m.limb((sx * .15, -.14, 1.50), (sx * .02, -.215, low), .010, .010, mat_, n=4)


def bone_charm(m):
    cord(m, "leather")
    for k, (x, a) in enumerate(((-.040, -.25), (0, 0), (.040, .25))):  # three finger bones on a cord
        for j in range(2):
            c = V((x + a * .05 * j, -.222, 1.285 - .055 * j - .01 * (k == 1)))
            m.limb(c, c + V((a * .05, 0, -.046)), .012, .010, "bone", n=5)
    m.blob((0, -.222, 1.305), .020, "rust", n=5)


def lodestone(m):
    cord(m, "steel")
    m.lathe([(.062, -.014), (.062, .014)], 10, "brass", X((0, -.225, 1.25), (pi / 2, 0, 0)))
    m.blob((0, -.240, 1.25), (.042, .026, .048), "obsidian", n=6, rot=(0, .4, 0))
    m.limb((0, -.262, 1.268), (0, -.262, 1.232), .008, 0, "steel", n=4)


def raven_eye(m):
    for sx in (L, R):  # a clasp of two feathers that closes the cloak, the eye between them
        for k in range(3):
            m.limb((sx * .035, -.205, 1.425), (sx * (.15 - .02 * k), -.185, 1.455 - .040 * k), .020, .004, "obsidian", n=4, wide=(1, .4))
    m.blob((0, -.215, 1.42), (.048, .026, .038), "obsidian", n=8)
    m.blob((0, -.234, 1.42), (.027, .016, .025), "lamp", n=8)
    m.blob((0, -.248, 1.42), (.009, .006, .019), "char", n=5)


TRINKETS = {"bone_charm": bone_charm, "lodestone": lodestone, "raven_eye": raven_eye}


# ---------------------------------------------------------------- rank: the cloak and what is on it, four steps
def saddle_cloak(m, zb, wide, mats, torn):
    """A rider's cloak: down his back, then over the cantle and the croup as far as its length reaches, its sides down the horse's flanks."""
    if m.legs == "none" and m.skeleton == "spider":
        zb = max(zb, .70)  # the spider's back rises behind her
    zs = [(1.585, .17, .12, .02, 0), (1.53, .29, .20, .05, 0), (1.30, .33, .25, .08, 0), (1.08, .35, .28, .13, .03), (.97, .36, .32, .18, .08), (.88, .38, .42, .28, .20), (.81, .38, .54, .40, .28)]
    if zb > .4:  # a short one ends on the cantle, with a narrow torn hem
        zs = zs[:4] + ([(1.00, .355, .30, .155, .05)] if zb > .6 else [zs[4], (.90, .375, .39, .25, .15)]) + [(.95, .36, .32, .175, .08) if zb > .6 else (.86, .38, .42, .28, .20)]
    jit = (.06, .0, .10, .03, .13, .02, .08, .05, .11, .02, .06, .0)
    rings = []
    for i, (z, rx, ry, cy, fall) in enumerate(reversed(zs)):
        pts = crescent(0, cy, z, rx * wide, ry * wide, .040, rad(-10), rad(190), 9)
        rings.append([p + V((0, 0, torn * jit[j % 12] * (i == 0) - fall * min(1.0, abs(p.x) / (rx * wide)) ** 2)) for j, p in enumerate(pts)])
    m.foot = rings[0]
    m.loft(rings, [mats[0]] + [mats[1]] * (len(rings) - 2))


def cloak(m, zb, wide, mats, back=0.0, torn=1.0):
    """A cloak open in front, from the shoulders down to zb; mats: (hem, cloth)."""
    if getattr(m, "rides", False):
        return saddle_cloak(m, zb, wide, mats, torn)
    back += .07 if m.legs == "hoofed" else 0.0  # the hock of a hoofed leg reaches further back in a lunge
    zs = [(1.585, .17, .12, .02), (1.53, .29, .20, .05), (1.30, .33, .25, .08), (.95, .36, .29, .12 + back), (.60, .40, .33, .15 + back), (.30, .44, .37, .18 + back), (.10, .46, .39, .20 + back)]
    if getattr(m, "slim", False):  # it lies close under the quivers
        zs[:5] = [(1.585, .16, .10, .0), (1.53, .27, .13, .01), (1.30, .30, .13, .01), (.95, .35, .175, .035), (.60, .40, .28, .12)]
    zs = [q for q in zs if q[0] > zb + .12] + [(zb, *[a for a in min(zs, key=lambda q: abs(q[0] - zb))[1:]])]
    jit = (.06, .0, .10, .03, .13, .02, .08, .05, .11, .02, .06, .0)
    rings = []
    for i, (z, rx, ry, cy) in enumerate(reversed(zs)):
        pts = crescent(0, cy, z, rx * wide, ry * wide, .040, rad(-10), rad(190), 7)
        rings.append([p + V((0, 0, torn * jit[j % 12] * (i == 0))) for j, p in enumerate(pts)])
    m.loft(rings, [mats[0]] + [mats[1]] * (len(rings) - 2))


def hem(m, zb, wide, mat_, cy, rx, ry):
    """A trimmed edge along the foot of the cloak."""
    if getattr(m, "rides", False):
        edge = m.foot[:len(m.foot) // 2]
        for a, b in zip(edge, edge[1:]):
            m.limb(a, b, .030, .030, mat_, n=5)
        return
    a = crescent(0, cy, zb, rx * wide * 1.02, ry * wide * 1.02, .060, rad(-10), rad(190), 7)
    m.loft([a, [p + V((0, 0, .055)) for p in a]], mat_)


def k_turn(p):
    return math.atan2(p.y, p.x)


def fur_collar(m, mat_, r=.075):
    pts = [V(((.25 + .03 * (k % 2)) * cos(rad(a)), .03 + (.17 + .03 * (k % 2)) * sin(rad(a)), 1.55 - .03 * (k % 2))) for k, a in enumerate(range(-40, 221, 20))]
    for a in pts:
        if getattr(m, "slim", False) and a.y > .10:
            continue  # the quivers are there
        m.blob(a, (r * 1.1, r * 1.1, r * .8), mat_, n=5, rot=(0, .3, k_turn(a)))


def medal(m, x, z, mat_="brass"):
    m.box((x, -.200, z + .045), (.034, .016, .07), "team")
    m.limb((x, -.200, z), (x, -.222, z), .028, .028, mat_, n=7)


def rank_1(m):
    cloak(m, .78, 1.0, ("mud", "team"))


def rank_2(m):
    cloak(m, .46, 1.0, ("mud", "team"))
    for sx in (L, R):
        m.limb((sx * .19, -.10, 1.50), (sx * .19, -.145, 1.47), .032, .032, "steel", n=7)  # the clasps
    medal(m, -.13, 1.33)


def rank_3(m):
    cloak(m, .30, 1.04, ("team", "team"), torn=0)
    hem(m, .30, 1.06, "brass", .18, .44, .37)
    for sx in (L, R):
        m.limb((sx * .19, -.10, 1.50), (sx * .19, -.150, 1.47), .038, .038, "brass", n=8)
    medal(m, -.15, 1.33), medal(m, -.10, 1.33, "steel")
    fur_collar(m, "hide", .055)


def rank_4(m):
    cloak(m, .12, 1.10, ("team", "team"), torn=0)
    hem(m, .12, 1.12, "brass", .20, .46, .39)
    hem(m, .21, 1.115, "brass", .19, .455, .385)
    fur_collar(m, "grey", .085)
    chain = [V((.20 * cos(rad(a)), -.10 + .125 * sin(rad(a)), 1.47 - .075 * abs(sin(rad(a))) ** 2)) for a in range(180, 361, 20)]
    for a, b in zip(chain, chain[1:]):  # the chain of office
        m.limb(a, b, .013, .013, "brass", n=4)
    for p in chain[1:-1:2]:
        m.blob(p, (.026, .018, .026), "brass", n=6)
    medal(m, -.16, 1.33), medal(m, -.115, 1.33, "steel"), medal(m, -.07, 1.33)


RANKS = (rank_1, rank_2, rank_3, rank_4)


# ---------------------------------------------------------------- marks: one for each kind of effect a skill or a story gave him
def at_belt(deg, out=.045, z=.97):
    a = rad(deg)
    return V(((WAIST[0] / 2 + out) * cos(a), (WAIST[1] / 2 + out) * sin(a), z))


def hero_hp(m):  # a wound that healed: the cloth is still tied round his thigh
    hip, ank = V((.10, 0, .92)), V((.18, -.13, .11))
    knee, _ = ik(hip, ank, .46, .46, (0, -1, 0))
    if getattr(m, "rides", False):
        hip, knee = V((.11, .04, .92)), V((.43, -.20, .60))
    d = (knee - hip).normalized()
    with m.part(LEG_L, hip):
        c = hip + d * .24
        m.limb(c, c + d * .11, .112, .106, "bone", n=8)
        m.limb(c + d * .035, c + d * .070, .116, .114, "coral_scale_band", n=8)
        m.limb(c + V((.10, -.03, -.02)), c + V((.15, -.06, -.17)), .022, .010, "bone", n=4)


def skull(m, c, k=1.0):
    """A man's skull at c, k times as large as a fist, looking ahead."""
    v = lambda *a: tuple(x * k for x in a)
    at = lambda *a: c + V(v(*a))
    m.blob(at(0, 0, .012), v(.046, .056, .046), "bone", n=8, flat=.72)
    m.box(at(0, -.046, .018), v(.066, .022, .012), "bone")  # the brow
    m.box(at(0, -.030, -.036), v(.050, .045, .038), "bone", taper=1.2)
    for sx in (L, R):
        m.blob(at(sx * .019, -.048, .002), v(.013, .012, .012), "char", n=5)
    m.limb(at(0, -.052, -.008), at(0, -.054, -.024), .005 * k, .008 * k, "char", n=3)
    m.box(at(0, -.052, -.040), v(.040, .008, .006), "char")


def hero_dmg(m):  # the skull of somebody he beat
    c = at_belt(-66, .06, .885)
    m.limb(c + V((0, .02, .06)), at_belt(-66, .02, .98), .009, .009, "leather", n=4)
    skull(m, c)


def army_dmg(m):  # two daggers, crossed
    c = at_belt(-122, .055, .93)
    for sx in (L, R):
        d = V((sx * .45, 0, -1)).normalized()
        g = c - d * .02 + V((0, -.012 * sx, 0))
        m.limb(g - d * .11, g, .013, .013, "leather", n=5)
        m.limb(g - V((.035, 0, .0)), g + V((.035, 0, 0)), .010, .010, "brass", n=4)
        m.limb(g, g + d * .20, .026, .008, "hide", n=4, wide=(1, .5))


def army_armour(m):  # a collar of rings over whatever he wears
    m.lathe([(.205, -.05), (.215, -.02), (.165, .055), (.140, .055)], 10, "mail", X((0, -.005, 1.485)))
    m.lathe([(.219, -.062), (.219, -.040)], 10, "brass", X((0, -.005, 1.485)))


def army_speed(m):  # spurs
    for sx, y in ((L, -.13), (R, .12)):
        with m.part(LEG_L if sx == L else LEG_R, (sx * .10, 0, .92)):
            a = V((sx * .40, -.06, .21)) if getattr(m, "rides", False) else V((sx * .185, y, .16))
            m.limb(a + V((0, .06, 0)), a + V((0, .17, .02)), .014, .011, "brass", n=5)
            m.limb(a + V((-.010, .185, .02)), a + V((.010, .185, .02)), .038, .038, "brass", n=6)
            m.lathe([(.098, -.018), (.098, .018)], 8, "leather", X(a))


def army_morale(m):  # a war horn at his left hip, its strap over the right shoulder
    pts = [V((.30, .10, .90)), V((.33, .0, .84)), V((.33, -.12, .84)), V((.30, -.23, .92)), V((.27, -.29, 1.02))]
    tube(m, pts, .016, .055, "horn", n=7)
    for i, r in ((1, .034), (3, .052)):
        d = (pts[i + 1] - pts[i]).normalized()
        m.limb(pts[i] - d * .012, pts[i] + d * .012, r, r, "brass", n=7)
    m.limb(pts[3], V((.10, -.185, 1.22)), .011, .011, "leather", n=4)
    m.limb(V((.10, -.185, 1.22)), V((-.17, -.13, 1.50)), .011, .011, "leather", n=4)


def spell_power(m):  # a little lamp that burns without oil
    c = at_belt(-152, .075, .90)
    m.limb(c + V((0, 0, .05)), at_belt(-152, .02, .99), .007, .007, "steel", n=4)
    m.limb(c - V((0, 0, .055)), c - V((0, 0, .042)), .034, .034, "steel", n=6)
    m.limb(c + V((0, 0, .035)), c + V((0, 0, .062)), .034, .008, "steel", n=6)
    m.blob(c, (.021, .021, .036), "lamp", n=6)
    for k in range(4):
        a = k * pi / 2 + .4
        m.limb(c + V((.029 * cos(a), .029 * sin(a), -.045)), c + V((.029 * cos(a), .029 * sin(a), .04)), .004, .004, "steel", n=3)


def summon_max(m):  # a ring of small bells
    c = at_belt(-178, .05, .90)
    for k in range(3):
        m.limb(at_belt(-178, .02, .98), c + V((.0, .035 * (k - 1), -.02 * (k == 1))), .005, .005, "leather", n=3)
        m.limb(c + V((0, .035 * (k - 1), .012 - .02 * (k == 1))), c + V((0, .035 * (k - 1), -.030 - .02 * (k == 1))), .008, .019, "brass", n=6)


def points(m, side=R):  # map cases behind the right shoulder, outside the cloak
    for k, (x, l) in enumerate(((.20, .56), (.27, .46))):
        a = V((side * x, .33, 1.10))
        b = a + V((side * .10, -.10, l))
        m.limb(a, b, .036, .036, "leather", n=7)
        m.limb(b, b + (b - a).normalized() * .035, .041, .041, "brass", n=7)
        m.limb(a - (b - a).normalized() * .02, a + (b - a).normalized() * .02, .041, .041, "brass", n=7)
    m.limb((side * .24, .31, 1.32), (side * .20, .06, 1.52), .014, .014, "leather", n=4)


def sight(m):  # a spyglass
    c = at_belt(-168, .055, .99)
    d = V((-.12, -.30, -1)).normalized()
    m.limb(c - d * .05, c + d * .10, .028, .028, "leather", n=8)
    m.limb(c + d * .10, c + d * .19, .023, .023, "brass", n=8)
    m.limb(c + d * .19, c + d * .27, .018, .018, "brass", n=8)
    m.limb(c - d * .07, c - d * .045, .033, .033, "brass", n=8)


def upkeep(m):  # a bread bag
    c = at_belt(-22, .075, .87)
    m.box(c, (.075, .15, .15), "cloth", rot=(0, 0, .15), taper=.85)
    m.box(c + V((.008, 0, .05)), (.082, .156, .07), "padded", rot=(0, 0, .15))
    m.blob(c + V((.046, -.02, .035)), .013, "bone", n=5)
    m.box(at_belt(-22, .03, .965), (.03, .07, .05), "leather")


def loot(m):  # a fat purse
    c = at_belt(-44, .065, .885)
    m.blob(c, (.048, .044, .052), "leather", n=7)
    m.limb(c + V((0, 0, .040)), c + V((0, 0, .072)), .020, .030, "leather", n=7)
    m.limb(c + V((0, 0, .046)), c + V((0, 0, .054)), .026, .026, "brass", n=7)
    m.limb(c + V((0, 0, .07)), at_belt(-44, .02, .985), .008, .008, "leather", n=3)
    for x, z in ((-.018, .035), (.022, .020)):
        m.blob(c + V((x, -.040, z)), (.012, .006, .012), "brass", n=6)


def deathless(m):  # the noose that did not hold
    m.lathe([(.150, -.020), (.172, .0), (.150, .020), (.135, .0)], 10, "padded", X((0, -.005, 1.565), (.12, 0, 0)))
    m.limb((.09, -.155, 1.545), (.10, -.215, 1.36), .022, .020, "padded", n=6)
    m.limb((.10, -.215, 1.36), (.11, -.225, 1.24), .013, .017, "padded", n=5)


def ability(m):  # ribbons, for what he can do that others cannot
    for k, (x, l, c) in enumerate(((-.085, .24, "team"), (-.055, .30, "cloth"), (-.025, .21, "coral_scale_band"))):
        m.box((x, -.195, .96 - l / 2), (.026, .012, l), c, rot=(.06, .05 * (k - 1), 0))
    m.limb((-.055, -.185, .97), (-.055, -.205, .97), .038, .038, "rust", n=8)


def wounded(m):  # a bandage from the right shoulder round the chest, bled through
    pts = [V((-.20, .06, 1.52)), V((-.19, -.11, 1.52)), V((-.10, -.205, 1.41)), V((.05, -.222, 1.25)), V((.20, -.15, 1.09)), V((.25, .0, 1.04))]
    tube(m, pts, .050, .050, "bone", n=4, wide=(1, .40))
    m.blob((-.02, -.226, 1.325), (.052, .010, .060), "coral_scale_band", n=9)


MARKS = {f.__name__: f for f in (hero_hp, hero_dmg, army_dmg, army_armour, army_speed, army_morale, spell_power, summon_max, points, sight, upkeep, loot,
                                 deathless, ability, wounded)}


# ---------------------------------------------------------------- the heroes: what is their own
def captain_armour(m):
    legs(m, trousers=("cloth_dark", "cloth_dark"), shin=("steel", "steel"), boots=("steel", "leather"), stance=.19, fy=(-.13, .12), r=.085, boot_h=.34)
    torso(m, ["mail", "steel", "steel"], bulk=1.22, d=.14)
    m.blob((0, -.12, 1.30), (.20, .06, .17), "steel", n=6)
    for i, x in enumerate((-.14, -.045, .045, .14)):  # tassets, uneven
        m.box((x, -.17, .87 - (i % 2) * .02), (.085, .02, .20 - (i % 2) * .04), "steel", rot=(-.35, 0, 0))
    m.blob((.37, 0, 1.46), (.20, .17, .13), "steel", n=6)  # the huge left pauldron
    m.blob((.37, 0, 1.62), (.05, .05, .16), "rust", n=5, flat=.3)
    m.blob((-.34, 0, 1.46), (.12, .12, .09), "cloth_dark", n=5)
    collar(m, "steel")


def great_sword(m, mat_="steel", guard="steel", length=1.30, w=.045):
    with fist(m, "great") as (h, d, e):
        g = h - d * .26
        m.limb(g, g + d * .40, .022, .022, "leather", n=4)
        great_blade(m, g + d * .43, d, e, length, .22, w, mat_)  # after the grip: the wear of a face goes by its number, these stay bright
        m.blob(g, .045, "rust", n=5)
        m.limb(g + d * .40 - e * .17, g + d * .40 + e * .17, .02, .02, guard)


def captain_helm(m, z):
    m.lathe([(.135, -.08), (.145, .05), (.12, .13), (0, .19)], 6, "steel", X((0, -.01, z + .01)))  # a battered great bascinet with a crest
    m.box((0, -.136, z - .01), (.15, .02, .03), "mud")
    m.plate([(-.17, 0), (.17, 0), (.19, .20), (.08, .26), (-.04, .19), (-.12, .29), (-.19, .14)], .035, "team", X((0, 0, z + .15)) @ RZ)


def warhorse(m):
    """The Captain's: a trapper in his colours, a battered face plate, a crest as on his helmet."""
    horse(m, "hide")
    barrel_cloth(m, "team", .92, -.62, k=1.15, steps=8, drops=(.06, .24, .10, .28, .14, .26, .10, .18))
    with neck(m):
        m.limb((0, -1.10, 1.70), (0, -1.55, 1.50), .128, .078, "steel", n=4, wide=(.95, 1.0))
        m.box((0, -.80, 1.76), (.20, .28, .10), "steel", rot=(-.5, 0, 0))
        m.plate([(-.05, 0), (.05, 0), (.08, .22), (.02, .30), (-.05, .24)], .035, "team", X((0, -1.03, 1.90)) @ RZ)
    m.box((0, .08, 1.55), (.36, .54, .10), "leather")


def pauldrons(m, x, size):
    for sx in (L, R):
        m.blob((sx * x, 0, 1.47), size, "steel", n=6)


def marshal_armour(m):
    legs(m, trousers=("cloth_dark", "cloth_dark"), shin=("steel", "steel"), boots=("steel", "steel"), stance=.18, fy=(-.13, .12), r=.082)
    torso(m, ["steel", "steel", "steel"], bulk=1.18, d=.135)
    tabard(m, "team", zt=1.47, zb=.55, w=.17)
    pauldrons(m, .34, (.17, .15, .10))
    collar(m, "steel", .18)


def marshal_sword(m):
    with fist(m, "one") as (g, d, e):
        sword(m, g, d, blade=.85)


def marshal_helm(m, z):
    kettle(m, z + .05, .84)  # its brim ends before the banner's pole
    m.plate([(-.04, 0), (.04, 0), (.07, .30), (-.03, .40), (-.08, .26)], .03, "team", X((0, -.01, z + .20)) @ RZ)


def heater(m, M):
    w, h = .24, .36
    pts = [(-w, h), (w, h), (w, h * .15), (w * .55, -h * .55), (0, -h), (-w * .55, -h * .55), (-w, h * .15)]
    m.plate([(u * 1.06, v * 1.05) for u, v in pts], .034, "steel", M)
    m.plate(pts, .055, ("team", "wood", "wood"), M)
    m.blob(M @ V((0, -.045, h * .15)), .06, "steel", n=6, flat=.45)
    for u, v in ((-.82, .82), (.82, .82), (-.82, .2), (.82, .2), (0, -.82)):
        m.blob(M @ V((w * u, -.030, h * v)), .018, "steel", n=4)


def castellan_armour(m):
    legs(m, trousers=("mail", "mail"), shin=("steel", "steel"), boots=("steel", "steel"), stance=.19, fy=(-.13, .12), r=.084)
    torso(m, ["mail", "steel", "steel"], bulk=1.24, d=.14)
    tabard(m, "team", zt=1.47, zb=.50, w=.18)
    pauldrons(m, .36, (.18, .16, .11))
    collar(m, "steel", .19)


def war_hammer(m):
    with fist(m, "one") as (g, d, e):
        m.limb(g - d * .22, g + d * .66, .022, .022, "wood", n=6)
        m.limb(g - d * .08, g + d * .08, .028, .028, "leather", n=6)
        c = g + d * .60
        m.limb(c - e * .02, c + e * .15, .058, .066, "steel", n=6)
        m.limb(c - e * .02, c - e * .20, .045, 0, "steel", n=4)
        m.limb(c - d * .07, c + d * .06, .036, .036, "rust", n=6)
        m.limb(c + d * .06, c + d * .20, .026, 0, "steel", n=4)


def castellan_helm(m, z):
    m.lathe([(.125, -.13), (.142, .0), (.140, .13), (.10, .17), (0, .18)], 8, "steel", X((0, -.01, z)))
    m.box((0, -.145, z + .03), (.17, .02, .025), "cloth_dark")  # its slit
    m.box((0, -.147, z - .04), (.022, .02, .12), "rust")
    m.lathe([(.125, 0), (.152, .02), (.152, .07), (.125, .08)], 8, "rust", X((0, -.01, z + .15)))
    for k in range(8):  # the battlements of the crown
        a = k * pi / 4 + pi / 8
        m.box((.137 * cos(a), -.01 + .137 * sin(a), z + .255), (.055, .03, .06), "rust", rot=(0, 0, a + pi / 2))


def gate_shield(m, M):
    e = M.to_euler()
    m.box(M @ V((0, 0, 0)), (.44, .05, .98), "wood", rot=e)
    m.box(M @ V((0, -.022, .02)), (.32, .025, .80), "team", rot=e)
    for z in (-.38, .38):
        m.box(M @ V((0, -.026, z)), (.46, .03, .05), "steel", rot=e)
    m.blob(M @ V((0, -.045, 0)), (.07, .04, .07), "steel", n=6)


def keys(m):  # the ring of keys at his belt
    c = V((.012, -.215, .86))
    m.limb(c + V((0, .02, .05)), (.012, -.15, .97), .008, .008, "leather", n=4)
    for k in range(6):
        a, b = k * pi / 3, (k + 1) * pi / 3
        m.limb(c + V((.05 * cos(a), 0, .05 * sin(a))), c + V((.05 * cos(b), 0, .05 * sin(b))), .009, .009, "steel", n=3)
    for k in (-1, 0, 1):
        m.limb(c + V((k * .025, 0, -.042)), c + V((k * .042, -.01, -.17)), .010, .010, "steel", n=3)
        m.box(c + V((k * .042 + .014, -.01, -.16)), (.035, .012, .03), "steel")


def ranger_leathers(m):
    legs(m, trousers=("leather", "leather"), boots=("leather", "mud"), stance=.17, fy=(-.13, .12))
    torso(m, ["leather", "padded", "leather"], bulk=1.06)
    m.limb((0, -.015, 1.43), (0, -.02, 1.53), .125, .095, "cloth_dark", n=8)  # a scarf wound close round the neck


def ranger_blade(m):
    if getattr(m, "worn", False):
        m.box((WAIST[0] / 2 + .012, -.05, .97), (.055, .075, .10), "leather")
        return short_sword(blade=.75)(m, V((WAIST[0] / 2 + .03, -.05, .97)), False)
    with fist(m, "one") as (g, d, e):
        sword(m, g, d, blade=.75)


def quivers(m):
    quiver(m, (.12, .20, 1.10), (.10, .22, 1.52), arrows=3)
    quiver(m, (-.12, .20, 1.10), (-.10, .22, 1.50), arrows=3, mat_="rust")


def robe(m):
    n = 8
    jit = (0, .08, .03, .12, .05, .10, .0, .07)
    bot = [p + V((0, 0, jit[i])) for i, p in enumerate(ring(0, .02, .0, .34, .29, n))]
    m.loft([bot, ring(0, .02, .16, .29, .24, n), ring(0, 0, .95, .20, .14, n), ring(0, 0, 1.30, .22, .14, n), ring(0, -.01, 1.47, .11, .10, n)], ["mud", "cloth", "cloth", "cloth"])
    m.box((0, -.180, .74), (.17, .02, .66), "team", rot=(.08, 0, 0))  # the stole down the front
    skirt(m, "cloth_dark", 1.49, 1.10, .23, .15, n=8, flare=1.28, mud=None, jit=(0, .09, .02, .12, .04, .1, .0, .07))  # mantle
    m.lathe([(.23, -.05), (.19, .02), (.12, .07)], 8, "steel", X((0, -.01, 1.47)))  # gorget over the mantle


def candle_hood(m, z):
    hood(m, "cloth_dark", z + .02)
    m.lathe([(.132, -.015), (.140, .0), (.132, .015)], 10, "brass", X((0, -.01, z + .09)))  # the circlet that carries the candles
    for k in range(6):
        a = k * pi / 3 + pi / 6
        c = V((.128 * cos(a), -.01 + .128 * sin(a), z + .09))
        m.limb(c, c + V((0, 0, .11)), .018, .016, "bone", n=5)
        m.limb(c + V((0, 0, .105)), c + V((0, 0, .165)), .014, 0, "lamp", n=4)


def great_lamp(m, b, d):
    """The great lamp on the end b of a staff that points along d."""
    lantern(m, b + d * .19 + V((0, 0, .33)), 1.65)
    m.limb(b, b + V((0, 0, .19)), .05, .045, "bone", n=6)  # the thick candle its light stands on
    m.lathe([(.03, -.10), (.055, -.02), (.10, .0), (.10, .02)], 6, "steel", X(b))


def yoke_of_lamps(m, b, d):
    great_lamp(m, b, V((0, 0, 1)))
    y = b - d * .18
    m.limb(y - V((.25, 0, 0)), y + V((.25, 0, 0)), .016, .016, "steel", n=5)  # the yoke with the two small ones
    for sx in (L, R):
        m.limb(y + V((sx * .15, 0, 0)), b - d * .04, .010, .010, "steel", n=3)
        lantern(m, y + V((sx * .24, 0, 0)), .85)


def staff(m, top, side=R, hand=(-.27, -.32, 1.20), out=0.0):
    """A staff held upright in the hand of `side`, `top(m, its end, along it)` on it."""
    d = V((side * out, -.05, 1)).normalized()
    g = V(hand)
    with m.part(ARM_R if side == R else ARM_L, (side * .25, 0, 1.40)):
        m.limb(g - d * (1.02 if side == R else .62), g + d * 1.02, .026, .024, "wood", n=6)  # in the left hand shorter: it swings back in a blow
        top(m, g + d * 1.02, d)


def staff_on_back(m, top):  # it lights the way over his left shoulder while his hands are full
    a, b = V((.10, .25, .98)), V((.62, .20, 1.96))
    m.limb(a, b, .026, .024, "wood", n=6)
    m.box(a.lerp(b, .14), (.09, .10, .06), "leather")
    m.box(a.lerp(b, .42), (.09, .10, .06), "leather")
    top(m, b, (b - a).normalized())


def kept(top, back=None):
    """`keep` of a hero who goes on carrying his staff beside an item's weapon."""
    on = lambda m: staff_on_back(m, back or top)
    return dict(one=lambda m: staff(m, top, L, (.24, -.34, 1.12), .30), pole=on, great=on)


# ---------------------------------------------------------------- the Hollow Host
def cairn_armour(m):  # a barrow king: rusted plate over bone
    legs(m, trousers=("cloth_dark", "mud"), shin=("rust", "rust"), boots=("rust", "mud"), stance=.19, fy=(-.13, .12), r=.082)
    torso(m, ["rust", "rust", "steel"], bulk=1.24, d=.14)
    for i in range(4):  # his ribs show through the breastplate
        z, w = 1.36 - i * .065, .135 - .012 * i
        m.limb((-w, -.150, z), (0, -.178, z + .012), .014, .015, "bone", n=4)
        m.limb((0, -.178, z + .012), (w, -.150, z), .015, .014, "bone", n=4)
    for i, x in enumerate((-.14, -.045, .045, .14)):
        m.box((x, -.165, .82 - (i % 2) * .03), (.088, .022, .26 - (i % 2) * .05), "rust", rot=(.14, 0, 0))
    for sx in (L, R):
        m.blob((sx * .37, 0, 1.47), (.18, .16, .12), "rust", n=6)
        m.limb((sx * .40, 0, 1.55), (sx * .46, 0, 1.78), .05, 0, "bone", n=5)  # a spike of bone on each
    collar(m, "rust")


def cairn_helm(m, z):  # the crown he was buried in, two great horns grown through it
    m.lathe([(.14, -.10), (.15, .03), (.12, .11), (0, .15)], 8, "rust", X((0, -.01, z + .02)))
    m.box((0, -.146, z), (.17, .022, .030), "glow")
    m.lathe([(.150, .0), (.158, .02), (.152, .045)], 8, "brass", X((0, -.01, z + .055)))
    for k in range(5):
        a = rad(-90 + (k - 2) * 36)
        m.limb((.148 * cos(a), -.01 + .148 * sin(a), z + .09), (.158 * cos(a), -.01 + .158 * sin(a), z + .175 + .03 * (k == 2)), .022, 0, "brass", n=4)
    for sx in (L, R):
        m.limb((sx * .115, 0, z + .10), (sx * .26, -.04, z + .24), .045, .032, "bone", n=6)
        m.limb((sx * .26, -.04, z + .24), (sx * .25, -.14, z + .42), .032, 0, "bone", n=6)


def gown(m):  # a long pale gown, frayed at the foot, a mantle over it
    n = 8
    jit = (0, .12, .04, .18, .06, .14, .0, .09)
    bot = [p + V((0, 0, jit[i])) for i, p in enumerate(ring(0, .02, .0, .35, .31, n))]
    m.loft([bot, ring(0, .02, .18, .30, .25, n), ring(0, 0, .95, .19, .135, n), ring(0, 0, 1.30, .22, .14, n), ring(0, -.01, 1.47, .11, .10, n)], ["mud", "bone", "cloth", "bone"])
    m.box((0, -.178, .72), (.15, .02, .70), "team", rot=(.08, 0, 0))
    skirt(m, "team", 1.49, 1.10, .23, .15, n=8, flare=1.30, mud=None, jit=(0, .09, .02, .12, .05, .1, .0, .07))
    m.limb((0, 0, 1.44), (0, 0, 1.515), .155, .115, "bone", n=8)  # low: his jaw shows


def crook_and_lantern(m, b, d):  # the light the dead follow
    m.limb(b - d * .03, b + d * .06, .032, .020, "bone", n=6)
    c = b + V((0, -.22, .06))
    m.limb(b + d * .02, c, .019, .015, "wood", n=5)
    m.limb(b - d * .16, b.lerp(c, .55), .012, .012, "wood", n=4)
    lantern(m, c, 1.15)


def book_of_names(m):
    m.limb((.15, -.14, .98), (.17, -.215, .82), .012, .012, "leather", n=3)
    m.box((.17, -.235, .73), (.15, .05, .20), "leather")
    m.box((.17, -.235, .73), (.135, .056, .18), "bone")
    m.box((.17, -.266, .73), (.05, .012, .05), "rust")


def warden_garb(m):  # a tomb-keeper: mail, a sack-cloth apron, a mantle
    legs(m, trousers=("cloth_dark", "mud"), shin=("mail", "rot"), boots=("mud", "leather"), stance=.18, fy=(-.13, .12), r=.084)
    torso(m, ["mail", "cloth", "mail"], bulk=1.26, d=.14)
    skirt(m, "cloth", 1.02, .46, .19, .145, n=8, flare=1.34, jit=(0, .1, .02, .08, .12, .01, .06, .03))
    skirt(m, "team", 1.52, 1.14, .24, .17, n=8, flare=1.32, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))
    for sx in (L, R):
        m.blob((sx * .345, 0, 1.47), (.165, .15, .10), "mail", n=7)
    collar(m, "mail", .18)


def grave_spade(m):  # it digs, and it cuts
    with fist(m, "one") as (g, d, e):
        x = d.cross(e).normalized()
        m.limb(g - d * .40, g + d * .62, .023, .023, "wood", n=6)
        m.limb(g - d * .40 - x * .075, g - d * .40 + x * .075, .020, .020, "wood", n=6)  # the handle across its end
        b = g + d * .58
        m.limb(b - d * .06, b + d * .10, .032, .028, "rust", n=6)
        M = Matrix.Translation(b + d * .06) @ Matrix((x, x.cross(d).normalized(), d)).transposed().to_4x4()
        m.plate([(-.115, 0), (.115, 0), (.135, .20), (.085, .32), (0, .37), (-.085, .32), (-.135, .20)], .022, "steel", M)
        m.plate([(-.122, -.012), (.122, -.012), (.120, .03), (-.120, .03)], .040, "rust", M)  # the step for his foot


def tomb_lid(m, M):  # a round shield of iron, once the lid of an urn
    K = M @ Matrix.Rotation(-pi / 2, 4, "X")
    m.lathe([(.31, -.016), (.32, .02), (.30, .06)], 10, ["team", "wood"], K)
    m.lathe([(.320, .0), (.338, .012), (.325, .034)], 10, "steel", K)
    m.blob(M @ V((0, -.045, 0)), (.075, .055, .075), "steel", n=7)
    for k in range(5):
        a = rad(90 + 72 * k)
        m.blob(M @ V((.225 * cos(a), -.022, .225 * sin(a))), .022, "steel", n=4)


def reeve_coat(m):  # the tally-keeper: a mould-green coat hanging open over ribs and shins
    n = 8
    jit = (0, .10, .03, .15, .05, .12, .0, .08)
    bot = [p + V((0, 0, jit[i])) for i, p in enumerate(ring(0, .02, .02, .33, .29, n))]
    m.loft([bot, ring(0, .02, .20, .29, .24, n), ring(0, 0, .95, .19, .135, n), ring(0, 0, 1.30, .22, .14, n), ring(0, -.01, 1.47, .11, .10, n)], ["mud", "rot", "rot", "cloth_dark"])
    m.box((0, -.172, .62), (.15, .02, .84), "char", rot=(.14, 0, 0))  # where it hangs open: thigh, knee and shin
    for sx in (L, R):
        k = V((sx * .036, -.192, .56))
        m.limb((sx * .030, -.150, .95), k, .017, .015, "bone", n=5)
        m.limb(k, (sx * .036, -.240, .20), .015, .013, "bone", n=5)
        m.blob(k, (.026, .022, .028), "bone", n=6)
    for k in range(3):
        m.limb((-.11, -.150, 1.02 + k * .055), (.11, -.150, 1.02 + k * .055), .014, .014, "bone", n=4)
    skirt(m, "team", 1.49, 1.16, .23, .15, n=8, flare=1.26, mud=None, jit=(0, .08, .02, .11, .04, .09, .0, .06))
    m.limb((0, 0, 1.44), (0, 0, 1.515), .155, .115, "cloth_dark", n=8)


def rake_head(m, b, d):  # it gathers what a battle leaves
    m.limb(b - d * .05, b + d * .04, .034, .034, "leather", n=6)
    m.limb(b - V((.25, 0, 0)), b + V((.25, 0, 0)), .024, .024, "bone", n=6)
    for sx in (L, R):
        m.blob(b + V((sx * .25, 0, 0)), .034, "bone", n=5)
        m.limb(b + V((sx * .15, 0, 0)), b - d * .15, .010, .010, "leather", n=3)
    for k in range(5):
        x = -.21 + k * .105
        m.limb(b + V((x, 0, 0)), b + V((x, -.16, -.10)), .019, 0, "bone", n=5)


def broad_hat(m, z):  # its brim ends before the banner's pole
    M = X((0, -.055, z + .085), (-.08, 0, 0))
    m.lathe([(.28, -.018), (.285, .0), (.128, .04), (.118, .16), (.07, .21), (0, .22)], 10, "cloth_dark", M)
    m.lathe([(.126, .045), (.128, .085)], 10, "team", M)


def ember_eyes(m, z):
    for sx in (L, R):
        m.blob((sx * .038, -.108, z + .022), (.020, .014, .018), "glow", n=6)


def pannier(m):  # behind his right shoulder, beside a banner's pole: the bones he has counted; the ledger hangs at his belt
    c = V((-.185, .300, .98))
    m.lathe([(.095, 0), (.130, .38), (.142, .40), (.130, .41)], 8, "leather", X(c))
    m.lathe([(.120, -.012), (.120, .012)], 8, "wood", X(c + V((0, 0, .20))))
    for x in (-.11, .02):
        m.limb(c + V((x + .03, -.10, .34)), V((-.16 + x * .3, .06, 1.53)), .016, .016, "leather", n=4)
    for k, (x, y, lean) in enumerate(((-.05, -.03, -.06), (.04, .04, .02), (.05, -.05, .05), (-.02, .06, -.03))):
        a = c + V((x, y, .16))
        b = a + V((lean, .02, .44 + .05 * (k % 2)))
        m.limb(a, b, .020, .018, "bone", n=5)
        for q in (-.014, .014):
            m.blob(b + V((q, 0, .008)), (.021, .021, .020), "bone", n=5)
    k = c + V((-.02, .02, .47))
    m.blob(k, (.058, .068, .058), "bone", n=8)  # a skull on the heap, looking back
    m.box(k + V((0, .045, -.045)), (.060, .050, .040), "bone")
    for sx in (L, R):
        m.blob(k + V((sx * .024, .058, .0)), (.016, .014, .015), "char", n=5)
    book_of_names(m)


def map_cases_left(m):  # the pannier is on the right
    points(m, L)




def prayer_book(m):
    m.limb((.15, -.14, .98), (.17, -.205, .80), .012, .012, "leather", n=3)
    m.box((.17, -.225, .73), (.13, .05, .17), "leather")
    m.box((.17, -.252, .73), (.03, .012, .15), "brass")


def bound_arm(m):  # a robe hides his thigh: the cloth is round his arm
    sh = V((.25, 0, 1.40))
    el, _ = ik(sh, V((.24, -.34, 1.12)), .30, .28, (.3, .4, -1))
    d = (el - sh).normalized()
    with m.part(ARM_L, sh):
        c = sh + d * .13
        m.limb(c, c + d * .10, .082, .080, "bone", n=8)
        m.limb(c + d * .032, c + d * .064, .087, .086, "coral_scale_band", n=8)
        m.limb(c + V((.075, 0, 0)), c + V((.12, .0, -.14)), .020, .010, "bone", n=4)


def hung_spurs(m):  # and his heels
    for k in (0, 1):
        c = at_belt(14 + 20 * k, .05, .86 - .05 * k)
        m.limb(c, at_belt(14 + 20 * k, .02, .98), .007, .007, "leather", n=3)
        m.limb(c, c - V((0, 0, .08)), .013, .010, "brass", n=5)
        m.limb(c - V((.010, 0, .095)), c - V((-.010, 0, .095)), .036, .036, "brass", n=6)


# ---------------------------------------------------------------- the Beasts
def boar_hide(m):  # a chief's: the hide of a boar over the shoulders, his colours under it
    legs(m)
    beast_torso(m, ["pelt", "hide", "pelt"], bulk=1.30, lean=.04, d=.15)
    skirt(m, "team", 1.53, 1.14, .235, .16, flare=1.34, mud=None, jit=(0, .09, .02, .11, .04, .1, .0, .07))
    for sx in (L, R):
        m.blob((sx * .37, 0, 1.47), (.18, .16, .11), "hide", n=6)
        for k in range(3):  # the bristles of its back stand up on them
            c = V((sx * (.30 + .07 * k), .02, 1.555 - .02 * k))
            m.limb(c, c + V((sx * .05, .03, .12)), .030, 0, "hair", n=4)
    collar(m, "pelt", .18)


def centaur(m):  # what is a horse in him, with his trophies along the flank
    centaur_body(m, "hide", "pelt", ridge=False)  # no bristles through his cloak
    barrel_cloth(m, "team", .78, -.20, k=1.12, steps=5, drops=(.03, .18, .06, .22, .10))
    for k in range(2):
        m.limb((.20, .30 + .24 * k, 1.38), (.35, .30 + .24 * k, 1.06), .012, .012, "leather", n=3)
        m.blob((.37, .30 + .24 * k, 1.04), .045, "bone", n=5)


def beard(m, z):
    m.limb((0, -.125, z - .11), (0, -.150, z - .27), .042, 0, "pelt", n=4)


def bone_glaive(m):  # carried level, as a lance: a long blade of bone lashed to its shaft
    g, d, e = V((-.27, -.32, 1.20)), V((0, -.97, .20)).normalized(), V((0, -.20, -.97)).normalized()
    with m.part(ARM_R, (-.25, 0, 1.40)):
        a, b = g - d * .55, g + d * 1.25
        m.limb(a, b, .027, .023, "wood", n=6)
        m.limb(a, a + d * .10, .036, .024, "bone", n=5)
        m.limb(b - d * .20, b + d * .06, .037, .037, "hide", n=6)
        blade(m, b, d, e, [(-.030, -.02), (.034, -.02), (.085, .08), (.105, .24), (.070, .42), (-.035, .60), (-.022, .36), (-.040, .16)], .026, "bone")
        for k in range(3):
            m.limb(b - d * (.12 + .035 * k), b - d * (.16 + .035 * k) + V((.03 * (k - 1), 0, -.20)), .018, .006, "team", n=4)


def boar_cap(m, z):  # a cap of boar's hide with the ridge of bristles left on
    m.lathe([(.120, .02), (.126, .055), (.095, .120), (0, .150)], 8, "hide", X((0, -.01, z)))
    m.lathe([(.128, .02), (.134, .035), (.128, .055)], 8, "team", X((0, -.01, z)))
    m.plate([(-.115, .07), (-.10, .17), (-.05, .155), (-.01, .23), (.04, .175), (.08, .20), (.12, .10), (.125, .02)], .030, "hair", X((0, 0, z)) @ RZ)


def torn_banner(m):
    pole(m, 2.66)
    cloth(m, [(0, 0), (.68, -.06), (.52, -.34), (.66, -.66), (.30, -.60), (0, -.72)], "team", 2.62)
    for k in range(3):
        m.limb((-.02, .27, 2.60 - .30 * k), (.03, .27, 2.60 - .30 * k), .034, .034, "leather", n=5)
    m.limb((0, .27, 2.64), (0, .27, 2.86), .038, 0, "bone", n=5)


def seer_robe(m):  # a heavy hide robe over hooves, his colours as a mantle
    legs(m, trousers=("pelt", "pelt"), shin=("pelt", "pelt"), stance=.16, fy=(-.10, .10), r=.078)
    beast_torso(m, ["hide", "hide", "pelt"], bulk=1.06, d=.14)
    skirt(m, "pelt", 1.04, .36, .205, .150, flare=1.45, jit=(0, .1, .02, .12, .05, .09, .11, .03))
    skirt(m, "team", 1.52, 1.10, .235, .155, flare=1.30, mud=None, jit=(0, .08, .02, .1, .0, .06, .09, .03))
    for k in range(5):  # flat stones laced along its hem
        a = rad(-150 + 30 * k)
        m.blob((.262 * cos(a), .182 * sin(a), 1.195), (.036, .030, .044), "stone", n=5)
    collar(m, "pelt", .18)


def stone_top(m, b, d):  # a stone that was thrown at him once, held by four roots
    c = b + d * .14
    boulder(m, c, .135)
    m.limb(b - d * .10, b + d * .03, .036, .050, "wood", n=6)
    for k in range(4):
        a = k * pi / 2 + .5
        o = V((cos(a), sin(a), 0))
        m.limb(b - d * .02 + o * .03, c + o * .135 - d * .02, .022, .018, "wood", n=4)
        m.limb(c + o * .135 - d * .02, c + o * .085 + d * .115, .018, .006, "wood", n=4)


def pebble_fillet(m, z):  # a band with river stones, one great one over the brow
    m.lathe([(.116, .015), (.124, .035), (.116, .060)], 8, "team", X((0, -.01, z)))
    for k in range(7):
        a = rad(-90 + (k - 3) * 30)
        m.blob((.122 * cos(a), -.01 + .126 * sin(a), z + .040), (.026, .026, .024) if k != 3 else (.034, .030, .040), "stone" if k % 2 else "grey", n=5)


def slung_stone(m):  # the next one, in a net at his belt
    m.limb((.15, -.14, .98), (.17, -.225, .83), .012, .012, "leather", n=3)
    c = V((.17, -.235, .755))
    boulder(m, c, .075)
    for a in (.3, 1.35, 2.4):
        o = V((cos(a), sin(a), 0)) * .080
        m.limb(c + o + V((0, 0, .0)), c + V((0, 0, .085)), .008, .008, "leather", n=3)
        m.limb(c - o, c + V((0, 0, .085)), .008, .008, "leather", n=3)


def wolf_pelts(m):  # the mother of the pack: a broad beast in a pale wolf's hide
    legs(m, trousers=("pelt", "pelt"), shin=("pelt", "pelt"), stance=.17, fy=(-.11, .11), r=.084)
    beast_torso(m, ["pelt", "hide", "pelt"], bulk=1.20, lean=.04, d=.15)
    skirt(m, "pelt", 1.04, .54, .20, .150, flare=1.34, jit=(0, .09, .02, .12, .05, .1))
    m.box((0, -.200, .78), (.16, .02, .34), "team", rot=(.16, 0, 0))
    skirt(m, "fur_pale", 1.54, 1.10, .245, .165, flare=1.32, mud=None, jit=(0, .1, .03, .14, .06, .12, .0, .08))
    for sx in (L, R):  # its paws hang over her shoulders
        m.blob((sx * .345, 0, 1.47), (.16, .145, .095), "fur_pale", n=6)
        a, b = V((sx * .155, -.185, 1.40)), V((sx * .150, -.235, 1.13))
        m.limb(a, b, .040, .032, "fur_pale", n=5)
        m.blob(b, (.046, .042, .036), "pelt", n=5)
        for k in (-1, 0, 1):
            m.limb(b + V((k * .022, -.030, -.012)), b + V((k * .026, -.052, -.048)), .011, 0, "bone", n=3)
    collar(m, "fur_pale", .18)


def jaw_axe(m):  # the jaw of something large, bound to a haft: it bites with its teeth
    with fist(m, "one") as (g, d, e):
        a, b = g - d * .24, g + d * .66
        m.limb(a, b, .027, .027, "wood", n=6)
        m.limb(g - d * .07, g + d * .07, .033, .033, "leather", n=6)
        m.limb(a - d * .03, a + d * .03, .036, .036, "bone", n=6)
        c = b - d * .12
        blade(m, c, d, e, [(-.05, .055), (.10, .075), (.20, .17), (.265, .19), (.300, .02), (.270, -.17), (.205, -.19), (.12, -.075), (-.05, -.060)], .040, "bone")
        x = d.cross(e).normalized()
        for k in range(6):
            p = c + d * (-.150 + .062 * k) + e * (.272 + .022 * (k in (2, 3)))
            m.limb(p - e * .02, p + e * .062, .019, 0, "horn", n=4)
        blade(m, c, d, e, [(-.04, .035), (-.17, .02), (-.19, -.01), (-.04, -.035)], .032, "bone")  # the hinge of the jaw, behind
        for s in (-1, 1):  # the lashing, crossed over it
            m.limb(c + d * .10 * s + e * .035 + x * .026, c - d * .10 * s - e * .030 + x * .026, .012, .012, "hide", n=4)
            m.limb(c + d * .10 * s + e * .035 - x * .026, c - d * .10 * s - e * .030 - x * .026, .012, .012, "hide", n=4)
        for k in (-.10, .10):
            m.limb(c + d * (k - .025), c + d * (k + .025), .038, .038, "hide", n=6)


def wolf_scalp(m, z):  # a wolf's scalp over her brow, its ears still up; wraps in her colours at the roots of the horns
    m.lathe([(.122, .00), (.130, .045), (.100, .115), (0, .150)], 8, "fur_pale", X((0, .0, z)))
    m.limb((0, -.075, z + .100), (0, -.185, z + .072), .058, .036, "fur_pale", n=5)  # its snout, on hers
    m.blob((0, -.196, z + .074), (.020, .016, .016), "char", n=5)
    for sx in (L, R):
        m.limb((sx * .062, .035, z + .095), (sx * .092, .050, z + .225), .040, 0, "fur_pale", n=4, wide=(1, .5))
        m.blob((sx * .040, -.112, z + .118), (.014, .012, .012), "char", n=5)
        m.limb((sx * .052, -.105, z + .078), (sx * .060, -.145, z + .025), .012, 0, "bone", n=4)
        d = V((sx * m.horns[0], 0, m.horns[1])).normalized()
        r = V((sx * .044, -.02, z + .061))
        m.limb(r + d * .150, r + d * .235, .046, .043, "team", n=6)


def feather_mantle(m):  # a lean beast in feathers, two rows of them round the shoulders
    legs(m, trousers=("fur_pale", "fur_pale"), shin=("fur_pale", "fur_pale"), stance=.17, fy=(-.13, .13), r=.074)
    beast_torso(m, ["fur_pale", "pelt", "fur_pale"], bulk=1.06, lean=.04)
    skirt(m, "pelt", 1.02, .60, .185, .140, flare=1.3, jit=(0, .1, .02, .13, .05, .1))
    m.box((0, -.185, .80), (.14, .02, .36), "team", rot=(.14, 0, 0))
    for row, (z0, k0, l) in enumerate(((1.47, 1.16, .27), (1.54, 1.0, .22))):  # the upper row lies over the lower
        for j in range(16):
            a = j * pi / 8 + row * pi / 16
            c = V((.225 * k0 * cos(a), .135 * k0 * sin(a), z0))
            tip = c + V((.115 * cos(a), .050 * sin(a), -l))
            m.limb(c, tip, .062, .014, ("team", "grey", "fur_pale")[(j + row) % 3], wide=(1, .34), n=4)
    collar(m, "fur_pale", .175)


def antlers(m, z):
    for sx in (L, R):  # tall, rooted in the skull
        a, b, c = V((sx * .045, -.02, z + .06)), V((sx * .22, .02, z + .37)), V((sx * .20, -.06, z + .65))
        m.limb(a, b, .034, .024, "bone", n=5)
        m.limb(b, c, .024, .006, "bone", n=5)
        m.limb(b, b + V((sx * .17, -.04, .12)), .018, .004, "bone", n=4)
        m.limb((b + c) / 2, (b + c) / 2 + V((sx * .13, -.03, .10)), .015, .004, "bone", n=4)


def feather_crest(m, z):  # a band with a fan of feathers between the antlers
    m.lathe([(.112, .015), (.120, .035), (.112, .060)], 8, "team", X((0, -.01, z)))
    m.blob((0, -.132, z + .040), (.024, .016, .024), "bone", n=6)
    for k in range(5):
        a = rad(90 + (k - 2) * 15)
        c = V((.09 * cos(a) * 1.4, .085, z + .045))
        m.limb(c, c + V((.30 * cos(a), .07, .30 * sin(a))), .036, .012, ("grey", "fur_pale", "team")[abs(k - 2)], n=4, wide=(1, .35))


def wind_hoop(m, b, d):  # it hums before the weather turns
    c = b + V((0, 0, .155))
    m.limb(b - d * .05, b + d * .02, .032, .028, "leather", n=6)
    for k in range(8):
        u, v = k * pi / 4, (k + 1) * pi / 4
        m.limb(c + V((.16 * cos(u), 0, .16 * sin(u))), c + V((.16 * cos(v), 0, .16 * sin(v))), .017, .017, "bone", n=5)
    for a in (.35, 1.4, 2.45):
        o = V((cos(a), 0, sin(a))) * .155
        m.limb(c - o, c + o, .006, .006, "leather", n=3)
    m.blob(c, (.026, .016, .026), "team", n=6)
    for k, x in enumerate((-.115, 0, .115)):  # feathers hang under it
        p = c + V((x, -.012, -.155 + .045 * abs(k - 1)))
        m.limb(p, p + V((x * .25, -.035, -.21)), .028, .006, ("grey", "team", "fur_pale")[k], n=4, wide=(1, .35))


def weather_bones(m):  # the bones he throws to read the sky, on a ring at his belt
    c = V((.17, -.225, .84))
    m.limb((.15, -.14, .98), c + V((0, 0, .03)), .011, .011, "leather", n=3)
    m.lathe([(.040, -.008), (.046, 0), (.040, .008)], 8, "leather", X(c, (.3, 0, 0)))
    for k in range(4):
        a = k * pi / 2 + .4
        p = c + V((.040 * cos(a), .030 * sin(a) - .005, 0))
        m.limb(p, p + V((.012 * cos(a), .008 * sin(a), -.13 - .025 * (k % 2))), .012, .010, "bone", n=5)


def hung_feathers(m):  # a beast needs no spurs: the wing feathers of something quicker
    for k in range(3):
        c = at_belt(10 + 14 * k, .035, .955)
        o = at_belt(10 + 14 * k, .095, .955)
        m.limb(at_belt(10 + 14 * k, .0, .985), c, .012, .014, "leather", n=4)
        m.limb(c, V((o.x, o.y, .71 - .03 * (k == 1))), .030, .006, ("grey", "fur_pale", "grey")[k], n=4, wide=(1, .4))


# ---------------------------------------------------------------- the Cult
def long_robe(m, foot, cloth_, front, breast=None):
    """A robe down to the ground, ragged at the foot, with a strip of cloth `front` down it."""
    n = 8
    jit = (0, .10, .03, .16, .05, .12, .0, .08)
    bot = [p + V((0, 0, jit[i])) for i, p in enumerate(ring(0, .02, .0, .34, .29, n))]
    m.loft([bot, ring(0, .02, .18, .29, .24, n), ring(0, 0, .95, .19, .135, n), ring(0, 0, 1.30, .22, .14, n), ring(0, -.01, 1.47, .11, .10, n)], [foot, cloth_, cloth_, breast or cloth_])
    m.box((0, -.178, .72), (.15, .02, .70), front, rot=(.08, 0, 0))


def pyre_plate(m):  # scorched iron over a sallow smock
    legs(m, trousers=("sallow_dark", "sallow"), shin=("char", "leather"), boots=("char", "mud"), stance=.18, fy=(-.12, .12), r=.080)
    torso(m, ["sallow", "steel", "steel"], bulk=1.20, d=.14)
    skirt(m, "sallow", 1.02, .66, .200, .165, flare=1.40, jit=(0, .1, .02, .13, .04, .1, .01, .07))
    m.blob((0, -.115, 1.29), (.20, .070, .17), "char", n=8)
    for k in range(5):  # the fire that burns in the plate: cracks out from its heart
        a = rad(90 + 72 * k)
        m.limb((.045 * cos(a), -.180, 1.29 + .045 * sin(a)), (.115 * cos(a), -.158, 1.29 + .095 * sin(a)), .013, .004, "ember", n=3)
    m.blob((0, -.178, 1.29), (.036, .016, .036), "ember", n=7)
    for sx in (L, R):
        m.blob((sx * .355, 0, 1.47), (.17, .155, .11), "char", n=7)
        m.blob((sx * .375, 0, 1.40), (.145, .135, .07), "steel", n=7)
    collar(m, "steel", .18)


def pyre_axe(m):
    with fist(m, "one") as (g, d, e):
        war_axe(m, g, s=1.25, lean=.575)


def horned_helm(m, z):
    m.lathe([(.130, -.12), (.143, .02), (.120, .12), (0, .175)], 8, "steel", X((0, -.01, z)))
    m.box((0, -.142, z + .022), (.16, .022, .026), "ember")  # the slit
    m.box((0, -.148, z - .045), (.026, .022, .12), "char")
    m.lathe([(.142, .060), (.148, .075), (.140, .095)], 8, "char", X((0, -.01, z)))
    for sx in (L, R):
        a, b, c = V((sx * .105, -.01, z + .095)), V((sx * .235, -.01, z + .225)), V((sx * .235, -.05, z + .400))
        m.limb(a, b, .042, .032, "bone", n=6)
        m.limb(b, c, .032, 0, "bone", n=6)


def sun_shield(m, M):
    cult_shield(m, (0, 0, 0), M=M)


def ash_robe(m):  # ashes on a grey robe, his colours as a mantle
    long_robe(m, "char", "ash", "team")
    skirt(m, "team", 1.49, 1.10, .23, .15, n=8, flare=1.30, mud="char", jit=(0, .09, .02, .12, .05, .1, .0, .07))
    m.limb((0, 0, 1.44), (0, 0, 1.53), .155, .115, "char", n=8)


def coal_ring(m, b, d):  # a coal that never went out, in a ring of what it has burned
    c = b + V((0, 0, .235))
    m.limb(b - d * .06, b + d * .05, .032, .042, "char", n=6)
    for k in range(10):
        u, v = k * pi / 5, (k + 1) * pi / 5
        p = c + V((.20 * cos(u), 0, .20 * sin(u)))
        m.limb(p, c + V((.20 * cos(v), 0, .20 * sin(v))), .022, .022, "ash" if k % 2 else "char", n=5)
        if k % 2:
            m.limb(p, c + V((.275 * cos(u), 0, .275 * sin(u))), .022, 0, "char", n=4)
    m.lathe([(.030, -.20), (.026, -.10), (.085, -.045), (.090, -.02)], 6, "char", X(c))  # the cup it lies in
    m.lathe([(0, -.05), (.066, -.01), (.050, .06), (.024, .12), (0, .18)], 6, "ember", X(c))


def ash_hood(m, z):
    hood(m, "char", z + .02)
    m.lathe([(.134, .010), (.142, .026), (.134, .042)], 8, "ash", X((0, -.01, z + .055)))
    for k in range(3):  # spent candles of bone on the band
        a = rad(-90 + (k - 1) * 34)
        c = V((.140 * cos(a), -.01 + .140 * sin(a), z + .075))
        m.limb(c, c + V((.012 * cos(a), .012 * sin(a), .10 + .035 * (k == 1))), .017, .006, "bone", n=5)


def censer(m):  # it smokes at his belt
    c = V((.17, -.245, .735))
    for sx in (L, R):
        m.limb((.15 + sx * .012, -.14, .98), c + V((sx * .036, 0, .055)), .007, .007, "steel", n=3)
    m.lathe([(.020, -.075), (.052, -.035), (.060, .0)], 7, "char", X(c))
    m.lathe([(.050, .0), (.050, .016)], 7, "ember", X(c))
    m.lathe([(.060, .016), (.040, .055), (.012, .080), (0, .085)], 7, "char", X(c))


def veiled_robe(m):
    long_robe(m, "char", "sallow_dark", "sallow")
    skirt(m, "team", 1.49, 1.10, .23, .15, n=8, flare=1.30, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))
    for k in range(5):  # small bones sewn along its hem
        a = rad(-150 + 30 * k)
        c = V((.262 * cos(a), .176 * sin(a), 1.185))
        m.limb(c, c - V((0, 0, .075)), .013, .010, "bone", n=5)
    m.limb((0, 0, 1.44), (0, 0, 1.53), .155, .115, "sallow_dark", n=8)


def veil(m, z):  # nobody has seen the face under it; the horns of what she calls on her brow
    hood(m, "sallow_dark", z + .02, veiled=True)
    m.loft([[V((x * 1.0, -.145 - .012 * (abs(x) < .06) + y, z + h)) for x in (-.115, -.04, .04, .115)] + [V((x, -.120 + y, z + h)) for x in (.115, .04, -.04, -.115)]
            for h, y in ((-.215, -.022), (-.09, -.012), (.055, .0), (.115, .035))], "team")
    m.lathe([(.134, .0), (.142, .014), (.134, .028)], 8, "brass", X((0, -.01, z + .095)))
    for sx in (L, R):
        m.blob((sx * .040, -.162, z + .020), (.016, .008, .010), "ember", n=5)  # they shine through
        a, b, c = V((sx * .062, -.06, z + .115)), V((sx * .125, -.07, z + .250)), V((sx * .150, -.02, z + .375))
        m.limb(a, b, .032, .024, "bone", n=5)
        m.limb(b, c, .024, 0, "bone", n=5)


def skull_and_embers(m, b, d):  # a skull on the staff, a cage of embers swinging under it
    m.limb(b - d * .06, b + d * .06, .032, .040, "char", n=6)
    c = b + V((0, -.005, .135))
    skull(m, c, 1.9)
    for sx in (L, R):
        a, t = c + V((sx * .060, .01, .075)), c + V((sx * .150, .0, .185))
        m.limb(a, t, .024, .014, "horn", n=5)
        m.limb(t, t + V((-sx * .015, -.02, .110)), .014, 0, "horn", n=5)
    h = b + V((.19, -.02, -.055))
    m.limb(b - d * .10, h, .013, .011, "steel", n=4)
    lantern(m, h + V((0, 0, .012)), .95)


def gaoler_apron(m):  # a smith's apron on a bare chest, chains crossed over it
    legs(m, trousers=("sallow_dark", "sallow_dark"), shin=("char", "char"), boots=("char", "char"), stance=.19, fy=(-.13, .12), r=.086)
    torso(m, ["sallow_dark", "skin", "skin"], bulk=1.26, d=.145)
    skirt(m, "char", 1.02, .66, .205, .170, flare=1.40, jit=(0, .08, .02, .1, .04, .09))
    m.box((0, -.158, 1.13), (.28, .03, .40), "leather", rot=(.03, 0, 0))
    m.box((0, -.212, .80), (.17, .02, .40), "team", rot=(-.17, 0, 0))
    for sx in (L, R):
        m.blob((sx * .365, 0, 1.47), (.17, .155, .11), "char", n=7)
        m.limb((sx * .39, 0, 1.54), (sx * .45, 0, 1.70), .040, 0, "steel", n=5)
        cult_chain(m, (sx * .19, -.172, 1.47), (-sx * .17, -.205, 1.03), n=9, r=.018)  # from the shoulder to the belt,
        cult_chain(m, (sx * .19, -.172, 1.47), (sx * .20, .05, 1.535), n=5, r=.018)  # and over it
    collar(m, "team", .175)


def hook_top(m, b, d):  # it fetches back what runs
    m.limb(b - d * .14, b + d * .10, .036, .032, "steel", n=6)
    p = [b + d * .06, b + V((0, -.12, .21)), b + V((0, -.25, .18)), b + V((0, -.29, .03))]
    for k, (r0, r1) in enumerate(((.029, .025), (.025, .019), (.019, 0))):
        m.limb(p[k], p[k + 1], r0, r1, "steel", n=5)
    m.limb(b + d * .08, b + d * .36, .028, 0, "steel", n=5)
    for k in range(2):
        m.limb(b - d * (.10 - .10 * k), b - d * (.075 - .10 * k), .042, .042, "rust", n=6)


def iron_mask(m, z):
    m.lathe([(.126, -.12), (.142, .01), (.132, .11), (.07, .165), (0, .175)], 8, "steel", X((0, -.01, z)))
    for sx in (L, R):
        m.box((sx * .048, -.143, z + .025), (.050, .022, .022), "ember")
        m.limb((sx * .142, -.01, z + .02), (sx * .156, -.01, z + .02), .030, .026, "rust", n=6)  # the screws that hold it shut
    m.box((0, -.146, z + .062), (.19, .022, .024), "char")
    for k in (-1, 0, 1):
        m.box((k * .035, -.140, z - .060), (.013, .022, .075), "char")


def shackles(m):  # an open collar and its chain, for the next one
    a = V((.17, -.215, .84))
    m.limb((.15, -.14, .98), a, .013, .013, "steel", n=4)
    cult_chain(m, a, a + V((0, -.02, -.14)), sag=0, n=4, r=.015)
    c = a + V((0, -.02, -.215))
    for k in range(6):
        u, v = pi / 2 + k * pi / 3.4, pi / 2 + (k + 1) * pi / 3.4
        m.limb(c + V((.075 * cos(u), 0, .075 * sin(u))), c + V((.075 * cos(v), 0, .075 * sin(v))), .018, .018, "rust", n=5)


# ---------------------------------------------------------------- the Crown
def brass_sun(m, at, r=.095):
    c = V(at)
    m.lathe([(r * .55, 0), (r * .55, .018), (0, .028)], 8, "brass", X(c) @ Matrix.Rotation(pi / 2, 4, "X"))
    for a in range(8):
        t = a * pi / 4
        m.limb(c + V((r * .45 * cos(t), -.004, r * .45 * sin(t))), c + V((r * cos(t), -.002, r * sin(t))), .014, 0, "brass", n=4)


def plumes(m, z, y=.02):
    for k in range(3):
        m.limb((0, y + k * .05, z - k * .02), (0, y + .20 + k * .06, z + .13 - k * .11), .045, .020, "team", n=5, wide=(.6, 1))


def general_plate(m):  # three-quarter armour edged in brass, a white collar
    legs(m, trousers=("cloth_dark", "cloth_dark"), shin=("steel", "steel"), boots=("leather", "leather"), stance=.18, fy=(-.13, .11), r=.082)
    torso(m, ["padded", "steel", "steel"], bulk=1.12, d=.13)
    skirt(m, "team", 1.03, .72, .195, .160, n=8, flare=1.36, mud=None, jit=(0, .03, .01, .04))
    cuirass(m)
    for z in (1.10, 1.425):
        m.limb((0, 0, z - .015), (0, 0, z + .015), .228, .240, "brass", n=8, wide=(1, .73))
    brass_sun(m, (0, -.183, 1.33))
    for sx in (L, R):
        m.blob((sx * .305, 0, 1.45), (.145, .145, .10), "steel", n=8)
        m.lathe([(.148, -.012), (.148, .012)], 8, "brass", X((sx * .305, 0, 1.43)))
    m.limb((0, 0, 1.45), (0, 0, 1.545), .17, .11, "bone", n=9)


def general_sword(m):
    with fist(m, "one") as (g, d, e):
        sword(m, g, d, blade=.95)
        m.limb(g - d * .06, g + d * .07 + e * .075, .010, .010, "brass", n=5)  # the bow over his knuckles


def plumed_morion(m, z):
    morion(m, z + .07, 1.0)
    m.lathe([(.137, .0), (.143, .012), (.137, .028)], 8, "brass", X((0, -.01, z + .075)))
    plumes(m, z + .235, .06)


def baton(m):  # through a loop at his belt
    a, b = V((.135, -.225, .80)), V((.225, -.215, 1.06))
    d = (b - a).normalized()
    m.limb(a, b, .025, .025, "team", n=8)
    for p in (a, b):
        m.limb(p - d * .022, p + d * .022, .032, .032, "brass", n=8)
    m.box((.175, -.185, .95), (.075, .075, .05), "leather", rot=(0, .33, 0))


def scorched_coat(m):  # a long leather coat under a smith's apron
    legs(m, trousers=("cloth_dark", "cloth_dark"), shin=("leather", "steel"), boots=("leather", "steel"), stance=.19, fy=(-.13, .11), r=.086)
    torso(m, ["leather", "leather", "leather"], bulk=1.26, d=.14)
    skirt(m, "leather", 1.05, .64, .210, .175, n=8, flare=1.40)
    m.box((0, -.160, 1.22), (.30, .035, .40), "hide", rot=(.03, 0, 0))  # the apron, bib and lap
    m.box((0, -.225, .81), (.30, .030, .40), "hide", rot=(-.17, 0, 0))
    m.box((0, -.182, 1.13), (.15, .02, .12), "team")
    for sx in (L, R):
        m.blob((sx * .335, 0, 1.46), (.15, .145, .10), "steel", n=8)
        m.blob((sx * .350, 0, 1.40), (.125, .130, .06), "brass", n=8)
        m.limb((sx * .13, -.168, 1.40), (sx * .14, -.04, 1.515), .024, .024, "leather", n=4, wide=(1.3, .7))
    m.limb((0, 0, 1.45), (0, 0, 1.55), .17, .12, "team", n=8)


def sledge(m):
    with fist(m, "great") as (g, d, e):
        m.limb(g - d * .30, g + d * .88, .024, .024, "wood", n=6)
        m.limb(g - d * .24, g + d * .06, .029, .029, "leather", n=6)
        c = g + d * .88
        m.limb(c - e * .18, c + e * .18, .082, .082, "steel", n=8)
        for s in (-1, 1):
            m.limb(c + e * s * .14, c + e * s * .185, .094, .094, "brass", n=8)
        m.limb(c - d * .10, c + d * .11, .036, .036, "rust", n=6)


def goggles(m, z):
    m.lathe([(.130, .055), (.128, .10), (.08, .160), (0, .178)], 9, "leather", X((0, -.01, z)))
    m.lathe([(.128, .035), (.140, .050), (.128, .072)], 9, "hide", X((0, -.01, z)))
    m.lathe([(.120, .010), (.126, .020), (.120, .034)], 9, "leather", X((0, -.01, z)))  # their strap, all the way round
    for sx in (L, R):
        m.limb((sx * .048, -.105, z + .022), (sx * .050, -.165, z + .022), .040, .038, "brass", n=8)
        m.limb((sx * .050, -.163, z + .022), (sx * .050, -.170, z + .022), .028, .028, "lamp", n=8)


def full_beard(m, z):
    m.limb((0, -.095, z - .07), (0, -.150, z - .19), .080, .030, "cloth_dark", n=6)


def tongs(m):  # and a wrench, at his belt
    a = V((.150, -.205, 1.00))
    for sx in (L, R):
        p = V((.155 + sx * .012, -.230, .84))
        m.limb(a + V((sx * .020, 0, 0)), p, .011, .011, "steel", n=4)
        m.limb(p, p + V((-sx * .040, -.004, -.075)), .012, .010, "steel", n=4)
        m.limb(p + V((-sx * .040, -.004, -.075)), p + V((-sx * .010, -.004, -.135)), .010, .008, "steel", n=4)
    m.blob((.155, -.232, .845), (.022, .014, .022), "brass", n=6)
    m.box((.150, -.185, .975), (.085, .070, .035), "leather")


def lancer_plate(m):  # bright from head to heel, his colours below the belt
    legs(m, trousers=("steel", "steel"), shin=("steel", "steel"), boots=("steel", "steel"), stance=.18, fy=(-.13, .12), r=.080)
    torso(m, ["steel", "steel", "steel"], bulk=1.14, d=.13)
    skirt(m, "team", 1.03, .78, .190, .145, flare=1.30, mud=None)
    cuirass(m)
    m.limb((0, 0, 1.41), (0, 0, 1.44), .232, .240, "brass", n=8, wide=(1, .73))
    brass_sun(m, (0, -.183, 1.32), .075)
    for sx in (L, R):
        for k in range(2):
            m.blob((sx * (.305 + .02 * k), 0, 1.465 - .06 * k), (.145 - .01 * k, .145, .085 - .02 * k), "steel" if k == 0 else "brass", n=8)
    m.limb((0, 0, 1.45), (0, 0, 1.56), .165, .125, "steel", n=8)


def charger(m):  # hung in his colours down to the knee, a face plate with the sun
    horse(m, "hide")
    barrel_cloth(m, "team", .98, -.62, k=1.16, steps=8, drops=(.10, .26, .26, .26, .26, .26, .26, .10))
    with neck(m):
        m.limb((0, -1.10, 1.70), (0, -1.55, 1.50), .13, .08, "steel", n=4, wide=(.95, 1.0))
        m.lathe([(.045, 0), (.045, .02), (0, .03)], 8, "brass", X((0, -1.34, 1.690)) @ Matrix.Rotation(.45, 4, "X"))
        m.plate([(-.05, 0), (.05, 0), (.08, .30), (-.03, .42)], .035, "team", X((0, -1.03, 1.90)) @ RZ)
    m.box((0, .08, 1.55), (.36, .54, .10), "leather")


def sun_lance(m):
    g, d = V((-.27, -.32, 1.20)), V((0, -.97, .16)).normalized()
    with m.part(ARM_R, (-.25, 0, 1.40)):
        a, b = g - d * .55, g + d * 2.70
        m.limb(a, b, .034, .021, "wood", n=8)
        for t in (.30, .85, 1.40, 1.95):  # painted bands
            m.limb(g + d * t, g + d * (t + .22), .036 - .0045 * t, .034 - .0045 * t, "team", n=8)
        m.lathe([(.030, -.09), (.095, .04), (.088, .05), (.030, .02)], 8, "steel", X(g + d * .15) @ V((0, 0, -1)).rotation_difference(d).to_matrix().to_4x4())  # the guard before his fist
        m.limb(b - d * .05, b + d * .08, .032, .032, "brass", n=6)
        m.limb(b + d * .08, b + d * .40, .050, 0, "steel", n=4, wide=(1, .35))
        m.plate([(0, .05), (.44, .15), (.30, .03), (.66, -.04), (.40, -.12), (0, -.06)], .018, "team", X(b - d * .05 + V((0, .0, .0))) @ RZ)


def burgonet(m, z):
    m.lathe([(.128, -.13), (.146, .02), (.122, .13), (0, .185)], 8, "steel", X((0, -.01, z)))
    m.box((0, -.146, z + .015), (.17, .02, .026), "char")
    m.box((0, -.160, z + .068), (.21, .11, .018), "steel", rot=(.25, 0, 0))  # its peak
    m.lathe([(.143, .058), (.149, .070), (.140, .088)], 8, "brass", X((0, -.01, z)))
    plumes(m, z + .165, .0)


def shot_coat(m):  # a weathered coat, a shirt front, a bandolier with wooden charges
    legs(m, trousers=("cloth", "cloth"), shin=("leather", "leather"), boots=("leather", "leather"), stance=.17, fy=(-.12, .10), r=.078)
    torso(m, ["cloth_dark", "cloth_dark", "cloth_dark"], bulk=1.08)
    skirt(m, "cloth_dark", 1.03, .62, .195, .160, n=8, flare=1.40)
    m.box((0, -.138, 1.24), (.12, .03, .40), "bone")
    path = [V((-.17, -.108, 1.475)), V((-.02, -.178, 1.27)), V((.19, -.140, 1.04))]
    back = [V((x, -y, z)) for x, y, z in path]
    for a, b in list(zip(path, path[1:])) + list(zip(back, back[1:])) + [(path[0], back[0]), (path[-1], back[-1])]:
        m.limb(a, b, .024, .024, "leather", n=4, wide=(1.4, .6))
    for a, b in zip(path, path[1:]):
        for t in (.3, .6, .9):
            c = a.lerp(b, t)
            m.limb(c + V((0, -.010, .008)), c + V((0, -.018, -.085)), .017, .014, "wood", n=5)
    m.limb((0, 0, 1.44), (0, 0, 1.54), .15, .105, "bone", n=8)


def long_gun(m, sleeves):  # the Crown's best: brass bands, a sighting tube on two feet
    with wield(m, "crossbow", sleeves, sleeves, r=.055) as (g, d, edge):
        butt, d = g + V((0, .22, .03)), V(d).normalized()
        musket(m, butt, d, 1.56)
        up = V((0, 0, 1)) - d * d.z
        for t in (.62, .98, 1.36):
            m.limb(butt + d * t + up * .016, butt + d * (t + .03) + up * .016, .036, .036, "brass", n=6)
        m.limb(butt + d * .36 + up * .086, butt + d * .74 + up * .086, .017, .017, "brass", n=8)
        for t in (.42, .68):
            m.limb(butt + d * t + up * .04, butt + d * t + up * .08, .010, .010, "brass", n=4)
    ramrod(m, g + d * .26, .95)


def long_bow(m, sleeves):
    archer_arms(m, sleeves, sleeves, h=1.75, bulge=.28, r=.05)


# ---------------------------------------------------------------- the Serpent Throne
def gold_collar(m, mat_="gold"):
    m.lathe([(.225, -.045), (.180, .035), (.150, .050)], 10, mat_, X((0, -.005, 1.505), (0, 0, 0), (1, .80, 1)))


def queen_scales(m):  # gold and jade on her own ivory scales
    scaled_torso(m, 1.08, .135)
    loin(m, drop=.46, z=1.03, w=.24)
    for k in range(5):  # a breastplate of gold leaves under the collar
        x = (k - 2) * .062
        m.limb((x * .9, -.150, 1.44), (x, -.185, 1.33 - .035 * (2 - abs(k - 2))), .036, .010, "gold" if k % 2 == 0 else "jade", n=4, wide=(1, .4))
    for sx in (L, R):
        m.lathe([(.125, -.06), (.135, .0), (.096, .075), (0, .10)], 8, ["gold", "jade", "gold"], X((sx * .295, .0, 1.455), (0, sx * .45, 0)))
        for k in range(4):
            m.limb((sx * (.26 + .04 * k), .03, 1.54 - .02 * k), (sx * (.33 + .10 * k), .10, 1.84 - .10 * k), .030, .006, "team", n=4, wide=(.35, 1))
    gold_collar(m)


def queen_blade(m):
    with fist(m, "great") as (g, d, e):
        sharktooth(m, g + d * .10, d, 1.05, .072, e)
        m.limb(g - d * .26, g + d * .10, .021, .021, "gold", n=6)
        m.blob(g - d * .29, .040, "jade", n=7)


def feather_crown(m, z):
    m.lathe([(.122, .010), (.130, .030), (.124, .062)], 9, "gold", X((0, .0, z)))
    m.blob((0, -.128, z + .040), (.022, .016, .026), "jade", n=6)
    for k in range(7):
        a = (k - 3) * .30
        b = V((sin(a) * .10, .055, z + .045))
        m.limb(b, b + V((sin(a) * .34, .10, cos(a) * .44)), .034, .008, "team" if k % 2 else "jade", n=4, wide=(1, .3))


def matron_scales(m):
    scaled_torso(m, 1.02, .130)
    loin(m, z=1.02, w=.17, drop=.22)
    for sx in (L, R):  # the shell of a young spider on each shoulder
        m.blob((sx * .310, 0, 1.465), (.140, .135, .085), "bone", n=7)
        for k in range(3):
            c = V((sx * (.27 + .055 * k), .02, 1.535 - .025 * k))
            m.limb(c, c + V((sx * .05, .02, .10)), .018, 0, "chitin_red", n=4)
    m.lathe([(.205, -.04), (.170, .030)], 10, "gold", X((0, -.005, 1.500), (0, 0, 0), (1, .80, 1)))
    fang_collar(m, 1.455, .185, 11)


def old_spider(m):  # the oldest one, white with age; the coil that holds her on it
    spider(m, shell="bone", hair="chitin_red", mark="team")
    m.box((0, -.10, 1.40), (.54, .54, .050), "team")
    m.loft([ring_xz(y, 1.12, .338, .288, 8) for y in (-.16, -.02)], "gold")
    with m.at(COIL_SEAT):
        coil_seat(m, 1.06, ring_mat="gold")


def fang_spear(m):
    g, d = V((-.27, -.32, 1.20)), V((0, -.97, .26)).normalized()
    e = V((0, -d.z, d.y))
    with m.part(ARM_R, (-.25, 0, 1.40)):
        m.limb(g - d * .60, g + d * 1.60, .024, .021, "bone", n=6)
        m.limb(g - d * .09, g + d * .09, .029, .029, "leather", n=6)
        for s in (1, -1):  # two fangs of a spider for a point
            tube(m, [g + d * 1.54 + e * .02 * s, g + d * 1.72 + e * .085 * s, g + d * 1.96 + e * .045 * s], .030, .004, "obsidian", n=5)
        m.limb(g + d * 1.44, g + d * 1.60, .040, .040, "gold", n=6)
        for k in range(3):
            m.limb(g + d * (1.42 - .04 * k), g + d * (1.30 - .05 * k) + V((.03 * (k - 1), 0, -.18)), .022, .006, "team", n=4, wide=(1, .3))


def web_shield(m, M):  # eight threads of bone from the boss to the rim
    K = M @ Matrix.Rotation(-pi / 2, 4, "X")
    m.lathe([(.275, -.014), (.285, .014), (.270, .045)], 8, ["team", "wood"], K)
    m.lathe([(.283, .0), (.300, .010), (.288, .030)], 8, "gold", K)
    for k in range(8):
        a, b = k * pi / 4, (k + 1) * pi / 4
        m.limb(M @ V((.05 * cos(a), -.020, .05 * sin(a))), M @ V((.262 * cos(a), -.018, .262 * sin(a))), .010, .008, "bone", n=4)
        for r in (.12, .20):
            m.limb(M @ V((r * cos(a), -.020, r * sin(a))), M @ V((r * cos(b), -.020, r * sin(b))), .007, .007, "bone", n=3)
    m.blob(M @ V((0, -.035, 0)), (.055, .040, .055), "gold", n=7)


def bone_plumes(m, z):
    m.lathe([(.120, .012), (.127, .030), (.121, .052)], 9, "leather", X((0, .0, z)))
    for sx in (L, R):
        m.limb((sx * .060, -.105, z + .040), (sx * .075, -.165, z + .105), .016, 0, "bone", n=4)  # two young fangs over the brow
    for k in range(5):
        a = (k - 2) * .34
        b = V((sin(a) * .09, .045, z + .035))
        m.limb(b, b + V((sin(a) * .26, .08, cos(a) * .34)), .030, .007, "team" if k % 2 else "bone", n=4, wide=(1, .3))


def priestess_scales(m):
    scaled_torso(m, 1.02, .130, mat_="scale_dark")
    loin(m, z=1.03, drop=.50, w=.26)
    for row, (z0, l) in enumerate(((1.44, .30), (1.52, .20))):  # long feathers over the shoulders
        for sx in (L, R):
            for k in range(4):
                a = rad(-38 + 26 * k)
                c = V((sx * .235 * cos(a), .125 * sin(a), z0))
                m.limb(c, c + V((sx * .115 * cos(a), .06 * sin(a), -l)), .056, .012, "team" if (k + row) % 3 else "bone", n=4, wide=(1, .3))
    gold_collar(m)
    m.blob((0, -.185, 1.475), (.030, .018, .034), "blood", n=6)


def coiled_god(m, b, d):
    m.limb(b - d * .06, b + d * .10, .030, .026, "gold", n=6)
    pts = [b + d * (-.42 + .040 * k) + V((cos(k * pi / 3) * .050, sin(k * pi / 3) * .050, 0)) for k in range(13)]
    tube(m, pts + [b + d * .19 + V((0, -.085, 0)), b + d * .13 + V((0, -.180, 0))], .017, .026, "jade", n=5)
    h = b + d * .13 + V((0, -.180, 0))
    m.limb(h + V((0, .02, .005)), h + V((0, -.075, -.015)), .034, .016, "jade", n=5)  # its head
    m.blob(b + d * .150, .062, "ember", n=8)


def bone_mask(m, z):
    m.plate([(-.075, .060), (.075, .060), (.062, -.030), (.036, -.085), (-.036, -.085), (-.062, -.030)], .022, "bone", X((0, -.105, z + .082), (1.25, 0, 0)))
    m.lathe([(.122, .008), (.129, .026), (.122, .046)], 9, "gold", X((0, .0, z)))
    for k in range(5):
        a = (k - 2) * .24
        b = V((sin(a) * .09, .065, z + .035))
        m.limb(b, b + V((sin(a) * .20, .12, cos(a) * .30)), .034, .008, "team", n=4, wide=(1, .3))


def offering_knife(m):
    a = V((.17, -.215, .90))
    m.limb((.15, -.14, .98), a, .011, .011, "leather", n=4)
    m.limb(a + V((0, 0, .02)), a - V((0, .004, .085)), .019, .017, "gold", n=6)
    m.limb(a - V((.035, .004, .085)), a - V((-.035, .004, .085)), .011, .011, "gold", n=4)
    m.limb(a - V((0, .004, .085)), a - V((0, .012, .260)), .036, .003, "obsidian", n=4, wide=(1, .4))


def cat_hide(m):  # the hide of a great cat, its paws crossed on the chest
    scaled_torso(m, 1.08, .135)
    loin(m, drop=.46)
    skirt(m, "cat", 1.52, 1.10, .235, .160, flare=1.32, mud=None, jit=(0, .12, .03, .16, .02, .13, .05, .10))
    for sx in (L, R):
        m.blob((sx * .325, 0, 1.465), (.140, .130, .085), "cat", n=6)
        m.limb((sx * .19, -.130, 1.49), (-sx * .060, -.205, 1.25), .044, .034, "cat", n=6)
        c = V((-sx * .070, -.212, 1.235))
        m.blob(c, (.044, .034, .044), "belly", n=6)
        for k in (-1, 0, 1):
            m.limb(c + V((k * .022, -.018, -.022)), c + V((k * .026, -.036, -.058)), .010, 0, "bone", n=3)
    fang_collar(m, 1.545, .150, 9)


def goad(m):  # a hook of obsidian on a long shaft
    with fist(m, "pole") as (g, d, e):
        m.limb(g - d * .50, g + d * 1.10, .024, .022, "wood", n=6)
        m.limb(g + d * .98, g + d * 1.12, .036, .036, "gold", n=6)
        blade(m, g + d * 1.06, d, e, [(-.03, 0), (.03, 0), (.05, .16), (.20, .26), (.30, .16), (.27, .32), (.12, .40), (-.02, .34)], .022, "obsidian")
        for k in range(3):
            a = g + d * (.96 - .04 * k)
            m.limb(a, a - d * .05 + V((.03 * (k - 1), 0, -.20)), .024, .006, "team", n=4, wide=(1, .3))


def cat_scalp(m, z):  # its skull and ears over his own
    m.lathe([(.126, -.005), (.134, .040), (.105, .095), (0, .120)], 8, "cat", X((0, .02, z)))
    m.limb((0, -.070, z + .078), (0, -.175, z + .066), .062, .040, "cat", n=5)
    m.blob((0, -.190, z + .070), (.020, .016, .016), "char", n=5)
    for sx in (L, R):
        m.limb((sx * .078, .035, z + .075), (sx * .105, .045, z + .185), .042, .010, "cat", n=5)
        m.blob((sx * .042, -.112, z + .100), (.015, .012, .013), "venom", n=5)
        m.limb((sx * .056, -.120, z + .062), (sx * .064, -.150, z + .005), .013, 0, "bone", n=4)


def lash(m):  # coiled at the belt
    c = V((.17, -.225, .83))
    m.limb((.15, -.14, .98), c + V((0, 0, .07)), .012, .012, "leather", n=4)
    for j in range(3):
        for k in range(8):
            u, v = k * pi / 4, (k + 1) * pi / 4
            r, y = .075 - .010 * j, -.012 * j
            m.limb(c + V((r * cos(u), y, r * sin(u))), c + V((r * cos(v), y, r * sin(v))), .011, .011, "leather", n=4)
    m.limb(c + V((.02, -.03, .06)), c + V((.05, -.035, -.13)), .016, .014, "bone", n=5)


SNAKE_BODY = dict(legs="none", skeleton="snake")
SKIRTED = dict(hero_hp=bound_arm)
BEAST = dict(hero_hp=bound_arm, army_speed=hung_feathers)
ROBED = dict(hero_hp=bound_arm, army_speed=hung_spurs)  # a robe hides thighs and heels
LOOKS = {  # scale, the height of the head, its own armour, sleeves, weapon with its grip, helmet; also shield, banner, kit (always on him), keep, marks of
    # his own in place of the common ones, bow (the arms with what he shoots; he wears his weapon until a foe is near), skin, face (more on the head), slim (his cloak lies close under
    # what he carries on his back), beast, snake (beast_head or snake_head in place of a man's), scales (their colour), legs ("hoofed", "none"), body (a snake's, from the hips down),
    # skeleton, at (where the upper body begins on his mount)
    "hero": dict(scale=1.08, mount=warhorse, z=1.65, armour=captain_armour, sleeves=("steel", "cloth_dark", "steel"), grip="great", weapon=great_sword, helmet=captain_helm, banner=pennon),
    "marshal": dict(scale=FOOT * 1.06, z=1.62, armour=marshal_armour, sleeves=("steel", "steel", "steel"), grip="one", weapon=marshal_sword, helmet=marshal_helm, shield=heater),
    "castellan": dict(scale=FOOT * 1.07, z=1.65, armour=castellan_armour, sleeves=("steel", "steel", "steel"), grip="one", weapon=war_hammer, helmet=castellan_helm,
                      shield=gate_shield, kit=keys),
    "ranger": dict(scale=FOOT * 1.02, z=1.61, armour=ranger_leathers, sleeves=("cloth_dark", "leather", "leather"), grip="one", weapon=ranger_blade,
                   helmet=lambda m, z: hood(m, "cloth_dark", z), kit=quivers, bow=long_bow),
    "lamp_bearer": dict(scale=FOOT * 1.06, z=1.61, armour=robe, sleeves=("cloth", "steel", "skin"), grip="one", weapon=lambda m: staff(m, yoke_of_lamps),
                        helmet=candle_hood, kit=prayer_book, keep=kept(yoke_of_lamps, lambda m, b, d: great_lamp(m, b, V((0, 0, 1)))), marks=ROBED),
    "cairn_lord": dict(scale=FOOT * 1.10, z=1.64, skin="flesh_dead", armour=cairn_armour, sleeves=("rust", "bone", "steel"), grip="great",
                       weapon=lambda m: great_sword(m, "rust", "rust", 1.20, .05), helmet=cairn_helm),
    "pale_herald": dict(scale=FOOT * 1.06, z=1.61, skin="bone", armour=gown, sleeves=("bone", "bone", "bone"), grip="one", weapon=lambda m: staff(m, crook_and_lantern),
                        helmet=bone_crown, kit=book_of_names, keep=kept(crook_and_lantern), marks=ROBED),
    "grave_warden": dict(scale=FOOT * 1.04, z=1.61, skin="flesh_dead", armour=warden_garb, sleeves=("mail", "rust", "leather"), grip="one", weapon=grave_spade,
                         helmet=lambda m, z: hood(m, "cloth_dark", z + .01), shield=tomb_lid),
    "bone_reeve": dict(scale=FOOT * 1.05, z=1.61, skin="bone", face=ember_eyes, armour=reeve_coat, sleeves=("rot", "bone", "bone"), grip="one", weapon=lambda m: staff(m, rake_head),
                       helmet=broad_hat, kit=pannier, slim=True, marks=ROBED | dict(points=map_cases_left)),
    "brood_chief": dict(scale=1.12, mount=centaur, skeleton="centaur", legs="none", at=(0, -.64, .56), z=1.62, beast=dict(s=1.12, mat_="skin", snout=.11, tusks=True, horns=(.20, .18, .24)), face=beard,
                        armour=boar_hide, sleeves=("pelt", "hide", "horn"), grip="one", weapon=bone_glaive, helmet=boar_cap, banner=torn_banner, marks=BEAST),
    "stone_seer": dict(scale=FOOT * 1.04, legs="hoofed", z=1.61, beast=dict(s=1.05, mat_="hide", snout=.10, horns=(.18, .24, -.16)), face=beard, armour=seer_robe,
                       sleeves=("hide", "hide", "horn"), grip="one", weapon=lambda m: staff(m, stone_top), helmet=pebble_fillet, kit=slung_stone, keep=kept(stone_top), marks=BEAST),
    "howl_mother": dict(scale=FOOT * 1.06, legs="hoofed", z=1.61, beast=dict(s=1.08, mat_="hide", snout=.11, tusks=True, horns=(.30, .10, .10)), armour=wolf_pelts,
                        sleeves=("pelt", "hide", "horn"), grip="one", weapon=jaw_axe, helmet=wolf_scalp, marks=BEAST),
    "sky_reader": dict(scale=FOOT * 1.05, legs="hoofed", z=1.61, beast=dict(s=1.0, mat_="fur_pale", snout=.12, horns=None), face=antlers, armour=feather_mantle,
                       sleeves=("fur_pale", "pelt", "horn"), grip="one", weapon=lambda m: staff(m, wind_hoop), helmet=feather_crest, kit=weather_bones, keep=kept(wind_hoop), marks=BEAST),
    "pyre_marshal": dict(scale=FOOT * 1.10, z=1.62, armour=pyre_plate, sleeves=("sallow", "steel", "leather"), grip="one", weapon=pyre_axe, helmet=horned_helm, shield=sun_shield,
                         marks=SKIRTED),
    "ash_prophet": dict(scale=FOOT * 1.08, z=1.61, armour=ash_robe, sleeves=("ash", "ash", "skin"), grip="one", weapon=lambda m: staff(m, coal_ring), helmet=ash_hood, kit=censer,
                        keep=kept(coal_ring), marks=ROBED),
    "veil_mother": dict(scale=FOOT * 1.04, z=1.61, armour=veiled_robe, sleeves=("sallow_dark", "sallow_dark", "bone"), grip="one", weapon=lambda m: staff(m, skull_and_embers),
                        helmet=veil, keep=kept(skull_and_embers), marks=ROBED),
    "chain_warden": dict(scale=FOOT * 1.10, z=1.62, armour=gaoler_apron, sleeves=("skin", "steel", "leather"), grip="one", weapon=lambda m: staff(m, hook_top), helmet=iron_mask,
                         kit=shackles, marks=SKIRTED),
    "captain_general": dict(scale=FOOT * 1.07, z=1.62, armour=general_plate, sleeves=("steel", "steel", "leather"), grip="one", weapon=general_sword, helmet=plumed_morion, kit=baton,
                            marks=SKIRTED),
    "engine_master": dict(scale=FOOT * 1.08, z=1.62, face=full_beard, armour=scorched_coat, sleeves=("leather", "leather", "leather"), grip="great", weapon=sledge, helmet=goggles,
                          kit=tongs, marks=SKIRTED),
    "grand_lancer": dict(scale=1.08, mount=charger, z=1.62, armour=lancer_plate, sleeves=("steel", "steel", "steel"), grip="one", weapon=sun_lance, helmet=burgonet),
    "coiled_queen": dict(scale=FOOT * 1.12, z=1.735, scales="ivory_", snake=dict(s=1.06, hood_=1.25), armour=queen_scales, sleeves=("scale", "scale", "gold"), grip="great",
                         body=lambda m: naga(m, 1.12, mats=("scale", "scale", "scale_dark", "jade", "scale_dark"), ring_mat="gold"), weapon=queen_blade, helmet=feather_crown,
                         marks=BEAST, **SNAKE_BODY),
    "brood_matron": dict(scale=1.0, z=1.70, mount=old_spider, legs="none", skeleton="spider", at=COIL_SEAT, snake=dict(s=1.0, mat_="scale_dark", hood_=.9), armour=matron_scales,
                         sleeves=("scale_dark", "gold", "leather"), grip="one", weapon=fang_spear, helmet=bone_plumes, shield=web_shield, marks=BEAST),
    "first_priestess": dict(scale=FOOT * 1.12, z=1.735, scales="coral_", snake=dict(s=1.05, mat_="scale_dark", hood_=1.2), armour=priestess_scales,
                            sleeves=("scale_dark", "scale_dark", "gold"), grip="one", body=lambda m: naga(m, 1.02, ring_mat="gold"), weapon=lambda m: staff(m, coiled_god),
                            helmet=bone_mask, kit=offering_knife, keep=kept(coiled_god), marks=BEAST, **SNAKE_BODY),
    "beast_caller": dict(scale=FOOT * 1.09, z=1.72, snake=dict(s=1.03), armour=cat_hide, sleeves=("scale", "cat", "leather"), grip="pole", body=naga, weapon=goad, helmet=cat_scalp,
                         kit=lash, marks=BEAST, **SNAKE_BODY),
    "navigator": dict(scale=FOOT * 1.05, z=1.62, face=full_beard, armour=shot_coat, sleeves=("cloth_dark", "cloth_dark", "leather"), grip="one", weapon=ranger_blade,
                      helmet=lambda m, z: felt_hat(m, z + .075), bow=long_gun, marks=SKIRTED),
}


def in_hand_or_worn(m, fn):
    """A shooter's weapon: in his fist when a foe is near, else hung on him."""
    with m.gear("near"):
        fn(m)
    m.worn = True
    with m.gear("far"):
        fn(m)


def near_arms(m, grip, sleeves):
    with m.gear("near"):
        arms(m, grip, sleeves)


def bow_arms(m, build, sleeves):
    with m.gear("far"):
        build(m, sleeves)


def pieces(key):
    """(name, builder) of every piece of hero `key`."""
    h = LOOKS[key]
    z = h["z"]
    bow = h.get("bow", False)
    if "mount" in h or "body" in h:
        yield "horse", h.get("mount") or h["body"]
    yield "head", lambda m: (beast_head(m, z, -.02, **h["beast"]) if "beast" in h else snake_head(m, z - .085 * h["snake"]["s"], **h["snake"]) if "snake" in h else head(m, z, h.get("skin", "skin")), h.get("face", lambda m, z: None)(m, z), belt(m, "leather", w=WAIST[0], d=WAIST[1]), h.get("kit", lambda m: None)(m))
    for a in ARMOURS:
        sleeves = SLEEVES.get(a, h["sleeves"])
        yield "armour_" + a, BODIES.get(a, h["armour"])
        for grip in dict.fromkeys((h["grip"], *GRIPS.values())):
            yield "arms_%s_%s" % (grip, a), lambda m, g=grip, s=sleeves: (near_arms if bow else arms)(m, g, s)
        if bow:
            yield "arms_bow_" + a, lambda m, s=sleeves: bow_arms(m, bow, s)
    for k, fn in ({"own": h["weapon"]} | WEAPONS).items():
        yield "weapon_" + k, (lambda m, f=fn: in_hand_or_worn(m, f)) if bow else fn
    for k, fn in h.get("keep", {}).items():
        yield "keep_" + k, fn
    for k, fn in ({"own": h["helmet"]} | HELMETS).items():
        yield "helmet_" + k, lambda m, f=fn: f(m, z)
    for k, fn in (({"own": h["shield"]} if "shield" in h else {}) | SHIELDS).items():
        yield "shield_" + k, lambda m, f=fn: on_arm(m, f)
        yield "shieldback_" + k, lambda m, f=fn: on_back(m, f, (.42, 1.0, -.10) if h.get("slim", bool(bow)) else (.47, 1.18, -.27))  # below the arrows
    for slot, table in (("banner", ({"own": h["banner"]} if "banner" in h else {}) | BANNERS), ("trinket", TRINKETS), ("mark", MARKS | h.get("marks", {}))):
        for k, fn in table.items():
            yield "%s_%s" % (slot, k), fn
    for i, fn in enumerate(RANKS):
        yield "rank_%d" % (i + 1), fn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    U._mats.clear()
    for key, h in LOOKS.items():
        if args.only and key not in args.only.split(","):
            continue
        made = []
        tris = 0
        for name, fn in pieces(key):
            m = Model(key, name, "player")
            m.scale, m.slim, m.face_mat = h["scale"], h.get("slim", "bow" in h), h.get("skin", "skin")
            m.rides, m.legs = "mount" in h, h.get("legs", "man")
            b, k = h.get("beast"), h.get("snake", {}).get("s", 0)
            m.muzzle = (.02 + (.07 + b["snout"]) * b["s"], .058 * b["s"], .062) if b else (.29 * k, .056 * k, -.005) if k else None
            m.horns = b and b["horns"]
            if "scales" in h:
                m.skin = h["scales"]
            if m.rides or "body" in h:
                m.skeleton = h.get("skeleton", "horse")  # every piece of him goes with the saddle
            with m.at((0, 0, 0) if not m.rides or name == "horse" else h.get("at", (0, 0, SADDLE)), trunk=h.get("skeleton") == "centaur" and name != "horse"):
                fn(m)
            ob = m.finish(floor=0.0)
            tris += sum(len(p.vertices) - 2 for p in ob.data.polygons)
            ob.name = "raw"
            made.append(single_surface(ob, name, boned=bool(m.skeleton)))
            bpy.data.objects.remove(ob)
        export_surfaces(made, os.path.join(model_dir(key), key + "_look.glb"))
        for ob in made:  # or the next hero's head becomes "head.001"
            bpy.data.meshes.remove(ob.data)
        print("LOOK %s pieces=%d tris=%d" % (key, len(made), tris))


main()
