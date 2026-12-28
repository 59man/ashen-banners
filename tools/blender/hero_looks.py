"""The heroes in pieces (owner note 175): what a hero wears, carries and has lived through can be seen on him.

blender -b -P tools/blender/hero_looks.py -- [--only hero,marshal]
    assets/models/<faction>/<key>_look.glb   one mesh for each piece, named <slot>_<item>; view/hero_look.gd puts them together

Pieces: head; armour_<a> (legs, trunk, shoulders), arms_<grip>_<a>; weapon_, helmet_, shield_, shieldback_, banner_, trinket_<item>, `own` in place of
an item for what he starts with; rank_1 to rank_4; mark_<effect kind of Heroes.EFFECT_KEYS>, mark_wounded. Built with the kit of units.py.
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
    skirt(m, "mail", 1.02, .62, .19, .14, n=10, flare=1.32, mud=None, jit=(0, .03, .01, .04))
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
    """Builds a weapon in the fist of `grip`, without the arms: gives (fist, along the weapon, towards its edge)."""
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
        a, b = g - d * .75, g + d * 1.15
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
def iron_helm(m, z):
    m.lathe([(.122, -.05), (.130, .02), (.112, .11), (.055, .19), (0, .235)], 8, "steel", X((0, -.01, z)))
    m.lathe([(.136, .0), (.140, .02), (.134, .045)], 8, "rust", X((0, -.01, z)))
    m.box((0, -.137, z - .005), (.032, .026, .13), "steel", taper=1.3)  # the nasal
    a, b = (crescent(0, cy, h, rx, ry, .022, rad(-28), rad(208), 7) for h, cy, rx, ry in ((z - .18, .03, .150, .145), (z + .02, .0, .128, .125)))
    m.loft([a, b], "mail")  # mail over the neck and the ears, the face is free


def crowned_helm(m, z):
    m.lathe([(.128, -.13), (.142, .0), (.138, .11), (.085, .175), (0, .195)], 8, "steel", X((0, -.01, z)))
    m.box((0, -.140, z + .03), (.19, .03, .022), "char")  # the slit
    m.box((0, -.146, z - .045), (.024, .024, .13), "brass")
    for sx in (L, R):
        for k in range(3):
            m.box((sx * .055, -.134, z - .035 - .032 * k), (.034, .02, .009), "char")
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
        m.blob((sx * .042, -.128, z + .004), (.027, .022, .023), "char", n=6)  # deep sockets
        m.blob((sx * .066, -.108, z - .036), (.030, .030, .019), "bone", n=5)  # cheekbones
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


def on_back(m, build):
    build(m, X((0, .47, 1.18), (-.27, 0, pi)))  # it leans on the cloak as that falls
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


BANNERS = {"own": pennon, "torn_standard": torn_standard, "blood_banner": blood_banner, "ashen_banner": ashen_banner}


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
def cloak(m, zb, wide, mats, back=0.0, torn=1.0):
    """A cloak open in front, from the shoulders down to zb; mats: (hem, cloth)."""
    zs = [(1.585, .17, .12, .02), (1.53, .29, .20, .05), (1.30, .33, .25, .08), (.95, .36, .29, .12 + back), (.60, .40, .33, .15 + back), (.30, .44, .37, .18 + back), (.10, .46, .39, .20 + back)]
    zs = [q for q in zs if q[0] > zb + .12] + [(zb, *[a for a in min(zs, key=lambda q: abs(q[0] - zb))[1:]])]
    jit = (.06, .0, .10, .03, .13, .02, .08, .05, .11, .02, .06, .0)
    rings = []
    for i, (z, rx, ry, cy) in enumerate(reversed(zs)):
        pts = crescent(0, cy, z, rx * wide, ry * wide, .040, rad(-10), rad(190), 7)
        rings.append([p + V((0, 0, torn * jit[j % 12] * (i == 0))) for j, p in enumerate(pts)])
    m.loft(rings, [mats[0]] + [mats[1]] * (len(rings) - 2))


def hem(m, zb, wide, mat_, cy, rx, ry):
    """A trimmed edge along the foot of the cloak."""
    a = crescent(0, cy, zb, rx * wide * 1.02, ry * wide * 1.02, .060, rad(-10), rad(190), 7)
    m.loft([a, [p + V((0, 0, .055)) for p in a]], mat_)


def k_turn(p):
    return math.atan2(p.y, p.x)


def fur_collar(m, mat_, r=.075):
    pts = [V(((.25 + .03 * (k % 2)) * cos(rad(a)), .03 + (.17 + .03 * (k % 2)) * sin(rad(a)), 1.55 - .03 * (k % 2))) for k, a in enumerate(range(-40, 221, 20))]
    for a in pts:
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
    d = (knee - hip).normalized()
    with m.part(LEG_L, hip):
        c = hip + d * .24
        m.limb(c, c + d * .11, .112, .106, "bone", n=8)
        m.limb(c + d * .035, c + d * .070, .116, .114, "coral_scale_band", n=8)
        m.limb(c + V((.10, -.03, -.02)), c + V((.15, -.06, -.17)), .022, .010, "bone", n=4)


def hero_dmg(m):  # the skull of somebody he beat
    c = at_belt(-66, .06, .885)
    m.limb(c + V((0, .02, .06)), at_belt(-66, .02, .98), .009, .009, "leather", n=4)
    m.blob(c + V((0, 0, .012)), (.046, .056, .046), "bone", n=8, flat=.72)
    m.box(c + V((0, -.046, .018)), (.066, .022, .012), "bone")  # the brow
    m.box(c + V((0, -.030, -.036)), (.050, .045, .038), "bone", taper=1.2)
    for sx in (L, R):
        m.blob(c + V((sx * .019, -.048, .002)), (.013, .012, .012), "char", n=5)
    m.limb(c + V((0, -.052, -.008)), c + V((0, -.054, -.024)), .005, .008, "char", n=3)
    m.box(c + V((0, -.052, -.040)), (.040, .008, .006), "char")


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
            a = V((sx * .185, y, .16))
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


def points(m):  # map cases behind the right shoulder, outside the cloak
    for k, (x, l) in enumerate(((-.25, .56), (-.32, .46))):
        a, b = V((x + .05, .33, 1.10)), V((x + .05, .33, 1.10)) + V((-.10, -.10, l))
        m.limb(a, b, .036, .036, "leather", n=7)
        m.limb(b, b + (b - a).normalized() * .035, .041, .041, "brass", n=7)
        m.limb(a - (b - a).normalized() * .02, a + (b - a).normalized() * .02, .041, .041, "brass", n=7)
    m.limb((-.24, .31, 1.32), (-.20, .06, 1.52), .014, .014, "leather", n=4)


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
        m.box((x, -.15, .78 - (i % 2) * .04), (.085, .02, .26 - (i % 2) * .05), "steel", rot=(.12, 0, 0))
    m.blob((.37, 0, 1.46), (.20, .17, .13), "steel", n=6)  # the huge left pauldron
    m.blob((.37, 0, 1.62), (.05, .05, .16), "rust", n=5, flat=.3)
    m.blob((-.34, 0, 1.46), (.12, .12, .09), "cloth_dark", n=5)
    collar(m, "steel")


def captain_sword(m):
    with fist(m, "great") as (h, d, e):
        g = h - d * .26
        great_blade(m, g + d * .43, d, e, 1.30, .22, .045, "steel")  # first: the wear of a face goes by its number, this one stays bright
        m.limb(g, g + d * .40, .022, .022, "leather", n=4)
        m.blob(g, .045, "rust", n=5)
        m.limb(g + d * .40 - e * .17, g + d * .40 + e * .17, .02, .02, "steel")


def captain_helm(m, z):
    m.lathe([(.135, -.08), (.145, .05), (.12, .13), (0, .19)], 6, "steel", X((0, -.01, z + .01)))  # a battered great bascinet with a crest
    m.box((0, -.136, z - .01), (.15, .02, .03), "mud")
    m.plate([(-.17, 0), (.17, 0), (.19, .20), (.08, .26), (-.04, .19), (-.12, .29), (-.19, .14)], .035, "team", X((0, 0, z + .15)) @ RZ)


LOOKS = {  # scale, the height of the head, its own armour, sleeves, weapon with its grip, helmet, shield (None: none)
    "hero": dict(scale=1.12, z=1.65, armour=captain_armour, sleeves=("steel", "cloth_dark", "steel"), grip="great", weapon=captain_sword, helmet=captain_helm, shield=None),
}


def pieces(key):
    """(name, builder) of every piece of hero `key`."""
    h = LOOKS[key]
    z = h["z"]
    yield "head", lambda m: (head(m, z), belt(m, "leather", w=WAIST[0], d=WAIST[1]))
    for a in ARMOURS:
        yield "armour_" + a, BODIES.get(a, h["armour"])
        for grip in dict.fromkeys((h["grip"], *GRIPS.values())):
            yield "arms_%s_%s" % (grip, a), lambda m, g=grip, s=SLEEVES.get(a, h["sleeves"]): arms(m, g, s)
    for k, fn in ({"own": h["weapon"]} | WEAPONS).items():
        yield "weapon_" + k, fn
    for k, fn in ({"own": h["helmet"]} | HELMETS).items():
        yield "helmet_" + k, lambda m, f=fn: f(m, z)
    for k, fn in (({"own": h["shield"]} if h["shield"] else {}) | SHIELDS).items():
        yield "shield_" + k, lambda m, f=fn: on_arm(m, f)
        yield "shieldback_" + k, lambda m, f=fn: on_back(m, f)
    for slot, table in (("banner", BANNERS), ("trinket", TRINKETS), ("mark", MARKS)):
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
            m.scale = h["scale"]
            fn(m)
            ob = m.finish(floor=0.0)
            tris += sum(len(p.vertices) - 2 for p in ob.data.polygons)
            ob.name = "raw"
            made.append(single_surface(ob, name))
            bpy.data.objects.remove(ob)
        export_surfaces(made, os.path.join(model_dir(key), key + "_look.glb"))
        print("LOOK %s pieces=%d tris=%d" % (key, len(made), tris))


main()
