"""The people of the towns who are no soldiers (owner note 179), built from the same parts as the troops (units.py) so that they look like one world.

blender -b -P tools/blender/townsfolk.py -- [--only townsman,pilgrim]
    assets/models/folk/<key>_ss.glb   (then godot --import, and tools/make_folk.gd draws them walking)
Hands that carry something are `still`: they do not swing with the step.
"""
import os
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units as U  # noqa: E402
from units import *  # noqa: E402,F403
from mathutils import Vector as V  # noqa: E402

OUT = os.path.join(U.ROOT, "assets", "models", "folk")
U.model_dir = lambda key: OUT
U.PALETTE.update({
    "dye_ochre": ("#a8813c", 1.0, 0.0), "dye_green": ("#5d7a3c", 1.0, 0.0), "dye_brown": ("#75502f", 1.0, 0.0), "dye_rust": ("#a5532a", 1.0, 0.0),
    "linen": ("#c9bd9c", 1.0, 0.0), "straw": ("#c2a254", 1.0, 0.0), "sackcloth": ("#a58d5f", 1.0, 0.0), "clay": ("#a8623c", 0.9, 0.0),
})
FOLK = {}


def folk(fn):
    FOLK[fn.__name__] = fn
    return fn


def gown(m, mat_, n=9, hem=.05, waist=.15, wide=.27):
    """A long dress or habit; the feet show under it."""
    jit = (0, .03, .01, .05, .02, .04, .0, .03, .01)
    m.loft([[p + V((0, 0, jit[i % 9])) for i, p in enumerate(ring(0, .02, hem, wide, wide * .86, n))], ring(0, .02, hem + .13, wide * .95, wide * .80, n),
            ring(0, 0, .97, waist, waist * .76, n), ring(0, 0, 1.30, .185, .118, n), ring(0, -.01, 1.47, .10, .09, n)], ["mud", mat_, mat_, mat_])


def sack(m, at, s=1.0):
    """A full sack on the right shoulder, its neck in the fist before it."""
    c = V(at)
    m.blob(c + V((0, .10, 0)), (.18 * s, .21 * s, .21 * s), "sackcloth", n=9)
    m.limb(c + V((0, -.03 * s, .03)), c + V((0, -.24 * s, -.05)), .10, .035, "sackcloth", n=7)
    m.blob(c + V((0, -.26 * s, -.05)), (.05, .04, .05), "sackcloth", n=6)
    return c + V((0, -.22 * s, -.06))


def basket(m, c, r=.17):
    """A basket held before the belly, with loaves in it."""
    m.lathe([(r * .72, -.10), (r, .05), (r * .9, .05), (r * .8, .01)], 9, "straw", X(c))
    for x, y in ((-.05, .02), (.06, -.02), (0, .07)):
        m.blob(V(c) + V((x, y, .055)), (.065, .05, .04), "hide", n=6)


@folk
def townsman(m):
    # a carrier: ochre jerkin, a sack on his shoulder, a floppy cap
    legs(m, trousers=("dye_brown", "dye_brown"), boots=("leather", "leather"), stance=.14, fy=(-.10, .10), r=.068)
    torso(m, ["dye_ochre"] * 3, bulk=1.0)
    skirt(m, "dye_ochre", 1.0, .66, .16, .115, flare=1.25, mud=None)
    belt(m, "leather", w=.32, d=.22)
    head(m, 1.60)
    cap(m, 1.68, "dye_brown", 1.08)
    neck = sack(m, (-.19, .08, 1.56))
    arm(m, R, neck, "dye_ochre", "linen", "skin", r=.05, hint=(-.6, -.2, -1), still=True)
    arm(m, L, (.27, -.08, .90), "dye_ochre", "linen", "skin", r=.05, hint=(0, .2, -1))


@folk
def townswoman(m):
    # to or from the market: green gown, white apron and kerchief, a basket of loaves
    legs(m, trousers=("cloth_dark", "cloth_dark"), boots=("leather", "leather"), stance=.09, fy=(-.05, .05), r=.05)
    gown(m, "dye_green")
    m.box((0, -.165, .70), (.22, .02, .58), "linen", rot=(.13, 0, 0))
    belt(m, "linen", w=.31, d=.23)
    head(m, 1.58, s=.96)
    hood(m, "linen", 1.59)
    c = V((0, -.35, 1.08))
    basket(m, c)
    for sx in (L, R):
        arm(m, sx, c + V((sx * .17, .02, -.02)), "dye_green", "linen", "skin", r=.045, still=True)


@folk
def shroud(m):
    # one of the Dead who does not fight: bones in a grave cloth, bent, the hands before it
    legs(m, trousers=("bone", "bone"), boots=("bone", "bone"), stance=.10, fy=(-.06, .06), r=.04)
    gown(m, "ash", hem=.16)
    head(m, 1.56, "bone")
    m.box((0, -.10, 1.55), (.10, .02, .03), "mud")
    hood(m, "ash", 1.58)
    skirt(m, "rot", 1.50, 1.10, .19, .14, n=8, flare=1.4, mud=None, jit=(0, .12, .02, .15, .04, .1, .0, .07))
    for sx in (L, R):
        arm(m, sx, (sx * .16, -.34, 1.06), "ash", "bone", "bone", r=.04)


@folk
def penitent(m):
    # a barefoot penitent in ash-grey sackcloth, a rope for a belt, a torch before him
    legs(m, trousers=("skin", "skin"), boots=("skin", "skin"), stance=.10, fy=(-.06, .06), r=.055)
    gown(m, "ash", hem=.18)
    m.lathe([(.165, -.02), (.165, .02)], 9, "straw", X((0, 0, .98), (0, 0, 0), (1, .78, 1)))
    m.limb((.06, -.13, .98), (.07, -.17, .62), .014, .010, "straw", n=4)
    head(m, 1.58)
    hood(m, "ash", 1.60)
    hand = arm(m, R, (-.20, -.38, 1.24), "ash", "ash", "skin", r=.047, still=True)
    cult_torch(m, hand, V((0, -.12, 1)), length=.55)
    arm(m, L, (.12, -.30, 1.16), "ash", "ash", "skin", r=.047, still=True)


@folk
def pilgrim(m):
    # come a long way to the fire: rust-red cloak, broad hat, staff and bundle
    legs(m, trousers=("cloth_dark", "cloth_dark"), boots=("leather", "leather"), stance=.13, fy=(-.09, .09), r=.06)
    gown(m, "dye_brown", hem=.26)
    skirt(m, "dye_rust", 1.50, .72, .21, .16, n=9, flare=1.5, mud=None, jit=(0, .05, .02, .08, .0, .06, .03, .07, .01))
    head(m, 1.60)
    m.lathe([(.27, -.012), (.26, .012), (.13, .03), (.11, .14), (0, .16)], 10, "cloth_dark", X((0, -.01, 1.69), (.06, 0, 0)))
    m.blob((.02, .26, 1.24), (.17, .12, .14), "sackcloth", n=7)
    m.limb((-.14, .12, 1.36), (.12, -.13, 1.16), .018, .018, "leather", n=4)
    hand = arm(m, R, (-.29, -.30, 1.12), "dye_rust", "dye_brown", "skin", r=.05)
    with m.carry(hand):
        m.limb((-.29, -.30, .08), (-.29, -.33, 1.66), .020, .024, "wood", n=6)
    arm(m, L, (.27, -.10, .94), "dye_rust", "dye_brown", "skin", r=.05)


@folk
def goatling(m):
    # half grown, carries for the warriors: short horns, bare chest, a hide kilt, a sack
    m.scale = .82
    hoof_legs(m, "pelt", stance=.15, fy=(-.10, .10), r=.075)
    beast_torso(m, ["pelt", "hide", "hide"], bulk=.88, lean=.06)
    skirt(m, "dye_brown", 1.02, .66, .16, .12, flare=1.3, mud=None)
    belt(m, "leather", w=.33, d=.23)
    beast_head(m, 1.60, y=-.09, s=.98, horns=(.06, .12, .04))
    neck = sack(m, (-.22, .10, 1.52), 1.1)
    barm(m, R, neck, r=.055, hint=(-.6, -.2, -1), pid=0)
    barm(m, L, (.30, -.10, .92), r=.055)


def snake_folk(m, dress, band):
    naga(m, .84)
    scaled_torso(m, .90)
    skirt(m, dress, 1.12, .62, .165, .13, n=9, flare=1.22, mud=None, jit=(0, .05, .02, .08, .0, .06, .03, .07, .01))
    m.lathe([(.19, -.03), (.19, .03)], 9, band, X((0, 0, 1.05), (0, 0, 0), (1, .78, 1)))


@folk
def scaled(m):
    # a man of the snake people without a weapon: a jade-green cloth over one shoulder
    snake_folk(m, "scale_dark", "jade")
    m.limb((.17, -.10, 1.44), (-.13, -.13, 1.06), .055, .055, "jade", wide=(1.2, .35))
    snake_head(m, 1.58, .92)
    arm(m, R, (-.27, -.12, .94), "scale", "scale", "scale", r=.046)
    arm(m, L, (.27, -.12, .94), "scale", "scale", "scale", r=.046)


@folk
def scaled_jar(m):
    # she fetches water: a clay jar held before her, ochre cloth
    snake_folk(m, "dye_ochre", "dye_rust")
    snake_head(m, 1.56, .90, mat_="scale_dark")
    c = V((0, -.33, 1.14))
    m.lathe([(.07, -.17), (.15, -.04), (.14, .07), (.07, .14), (.095, .18), (.07, .18), (.05, .12)], 9, "clay", X(c))
    for sx in (L, R):
        arm(m, sx, c + V((sx * .15, .01, -.03)), "scale", "scale", "scale", r=.044, still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else FOLK
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    U._mats.clear()
    for key in only:
        m = U.Model(key, key, "player")
        m.scale = U.FOOT * .97
        FOLK[key](m)
        ob = m.finish()
        ob["key"] = key
        U.export_single_surface(ob)
        print("FOLK", key, round(ob.dimensions.z, 2))


main()
