"""Builds every unit model of Warband Survivors from primitives, exports one .glb each and renders previews.

Run:  blender -b -P tools/blender/units.py -- [--only key1,key2] [--samples N] [--no-render] [--single-surface] [--variants N]

--single-surface writes only <key>_ss.glb (one material, colours baked to a vertex colour with dirt and wear, alpha
0.45 to 1 on the "team" faces (lower where mud stains the cloth), 0 elsewhere) beside the normal files and skips the
normal export and the previews. The wear is only in _ss.glb, so the Cycles previews show clean colours.

--variants N writes the variants 1 to N-1 of every human-sized troop as <key>_v<i>_ss.glb (variant 0 is the plain
<key>_ss.glb and is not rebuilt): the shared builders head, kettle, cap, hood, sword and polearm look at VARIANT and
change a detail (beard, headband, nasal bar, crest, hat brim, feather, blade, spear head). A troop none of them changed
has no variants, nor does the Captain. UnitRenderer draws a unit with variant id % count.

Conventions: metres, Z up, the model faces -Y (-Y in Blender is +Z in Godot), origin on the ground between the feet.
One joined mesh per model, named after the display name. The material called "team" is recoloured per side in game
(default deep blue for the player, dark blood red for enemies).

Part tags (phase 10 Part 2): every vertex carries a part id (BODY, LEG_L ... WHEEL below) and the joint it swings round;
the shader turns a part round its joint per animation clip. Helpers set the part (legs per leg, arm per side, a weapon or
shield takes the arm whose hand holds it, horse legs and neck, engine arms and wheels); builder code that places things by
hand wraps them in `with m.part(ARM_R, shoulder_point):`. The export writes UV0 = (part, 0) and UV1 = (pivot height,
pivot depth), the pivot in Godot axes (Y up, depth along +Z = the way the model faces). A weapon or shield built by hand
(not through an @held helper) in an arm's hand is wrapped in `with m.carry(hand_point):` (the arm whose hand is there).
What a clip can move or hide by itself is built in `with m.loose(STRING):` (the middle of a bowstring) or `with m.loose(LOAD):` (the arrow,
bolt, javelin or stone that leaves at the shot): its part id is 16 x the kind + the part that carries it. What swings about the
fist (`with m.swing(hand):`, a sling, a javelin) keeps its own direction whatever the arm does. An arm built with
`elbow=True` has the elbow for its grip. A weapon in both hands, a spear and a flail are built in `with wield(m, hold, ...)`: weapon
and arms are kinds of their own on the BODY part, and the arms follow the weapon. The grip and the depth of a centaur's trunk go to UV2 and UV3 (x, height; depth, 2 + trunk
depth, -1 for its horse half, 10 + the shoulder's x for an arm with an elbow), written only for the models that have them.
Animals have a skeleton (note 75): a builder sets `m.skeleton` (a key of SKELETONS, joints written to data/skeletons.json by `-- --skeletons`; run that after a
change of a joint, then rebuild its models). `to_bones` cuts the body where it bends and gives every point two bones by its place; legs come from `quad_legs`, a tail
is built in `with m.tail():`, a snake's body in `with m.creep(path):`, who rides in `with m.at(seat):`. The export writes them to UV4 and UV5 (CUSTOM1 in the game).
Flames (`with m.flame(base_z):`, used by cult_flame and the candles) also write UV0.y = 1 + the flame's base height in
metres (0 = not a flame): the shader flickers and lights them whatever part they belong to (they keep their arm).

Adding a troop type: write a short function with the @unit decorator at the bottom and call the shared parts
(legs, torso, arm, head, kettle, shield_heater, polearm, bow, horse ...). Add its key to the game's data table.
"""
import argparse
import json
import math
import os
import re
import sys
import functools
from contextlib import contextmanager
from math import cos, pi, radians as rad, sin, sqrt

import bmesh
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Euler, Matrix, Vector as V

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cycles_gpu import use_gpu  # noqa: E402

try:
    ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
except NameError:
    ROOT = os.getcwd()
OUT_DIR = os.path.join(ROOT, "assets", "models")


def model_dir(key):
    """The folder of a unit's models, assets/models/<faction>: the faction from its block in data/game_data.gd (GameData.model_path)."""
    with open(os.path.join(ROOT, "data", "game_data.gd")) as f:
        block = re.search(r'(?ms)^\t"%s": \{.*?^\t\}' % re.sub(r"_v\d$", "", key), f.read())
    faction = re.search(r'(?m)^\t\tfaction = "(\w+)"', block[0]) if block else None
    if not faction:
        raise SystemExit("units.py: %s needs a block with a faction in GameData.UNITS first" % key)
    out = os.path.join(OUT_DIR, faction[1])
    os.makedirs(out, exist_ok=True)
    return out
PREVIEW_DIR = os.path.join(ROOT, "build", "preview")

# ---------------------------------------------------------------- materials
# name: (sRGB hex, roughness, metallic). Muted and dirty on purpose; "team" and "team_red" are the two side colours.
PALETTE = {
    "team": ("#27365a", 0.9, 0.0),
    "team_red": ("#62191a", 0.9, 0.0),
    "steel": ("#7d8084", 0.5, 0.6),       # dirty plate; the export varies it per face so plates look dented
    "mail": ("#5b5d5e", 0.7, 0.5),        # ring mail: darker and duller than plate
    "rust": ("#7b4524", 0.85, 0.2),
    "leather": ("#5f4129", 0.85, 0.0),
    "cloth_dark": ("#4b443a", 1.0, 0.0),
    "cloth": ("#6e6550", 1.0, 0.0),       # undyed wool
    "padded": ("#8b7e63", 1.0, 0.0),      # quilted linen jack of the poorer troops
    "skin": ("#94705a", 0.9, 0.0),
    "wood": ("#6a4a2d", 1.0, 0.0),
    "bone": ("#cfc6a8", 0.9, 0.0),
    "mud": ("#3d3022", 1.0, 0.0),
    "flesh_dead": ("#7d8a6c", 0.9, 0.0),  # grey-green rotting skin
    "rot": ("#4e563f", 0.95, 0.0),        # darker rotten patches
    "hide": ("#6e4f38", 0.9, 0.0),
    "glow": ("#a8e63a", 0.5, 0.0),
    "brass": ("#a87f35", 0.42, 0.55),     # fittings and the sun of the Crown (note 72); does not glow
    "lamp": ("#e9b04c", 0.5, 0.0),        # warm lantern light of the Humans
    "hair": ("#33291f", 1.0, 0.0),        # dark beard
    "grey": ("#8c8a84", 1.0, 0.0),        # grey beard and feather
}
VARIANT = 0  # which look of a troop is built (0 = the plain model); see the module docstring
_mats = {}
# part ids (the shader's clip table uses the same numbers)
BODY, LEG_L, LEG_R, ARM_L, ARM_R = 0, 1, 2, 3, 4
MOUNT_FL, MOUNT_FR, MOUNT_BL, MOUNT_BR, MOUNT_NECK = 5, 6, 7, 8, 9
ENGINE_ARM, WHEEL = 10, 11
TAIL, SPIDER_A, SPIDER_B = 12, 13, 14  # what creeps by the ground covered, see Model.creep and Model.stride


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name):
    if name in _mats:
        return _mats[name]
    hexc, rough, metal = PALETTE[name]
    rgb = lin(hexc)
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    m.use_nodes = True
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Base Color"].default_value = (*rgb, 1.0)
            n.inputs["Roughness"].default_value = rough
            n.inputs["Metallic"].default_value = metal
            if name in ("glow", "lamp"):
                n.inputs["Emission Color"].default_value = (*rgb, 1.0)
                n.inputs["Emission Strength"].default_value = 3.0
    _mats[name] = m
    return m


# ---------------------------------------------------------------- geometry helpers
def X(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    """Location, Euler rotation (radians) and scale as one 4x4 matrix."""
    return Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))


def ring(cx, cy, z, rx, ry, n, a0=0.0):
    return [V((cx + rx * cos(a0 + 2 * pi * j / n), cy + ry * sin(a0 + 2 * pi * j / n), z)) for j in range(n)]


def ring_xz(y, zc, rx, rz, n=6, k=1.0):
    return [V((k * rx * cos(2 * pi * j / n), y, zc + k * rz * sin(2 * pi * j / n))) for j in range(n)]


def crescent(cx, cy, z, rx, ry, thick, a0, a1, n=5):
    """A thin curved band (outer arc + inner arc), for cloaks that hang only on one side of the body."""
    out = [V((cx + rx * cos(a0 + (a1 - a0) * j / (n - 1)), cy + ry * sin(a0 + (a1 - a0) * j / (n - 1)), z)) for j in range(n)]
    inn = [V((cx + (rx - thick) * cos(a1 + (a0 - a1) * j / (n - 1)), cy + (ry - thick) * sin(a1 + (a0 - a1) * j / (n - 1)), z)) for j in range(n)]
    return out + inn


def ik(sh, hand, l1, l2, hint):
    """Two-bone chain from sh towards hand; returns (middle joint bent towards hint, reachable end point)."""
    sh, hand, hint = V(sh), V(hand), V(hint)
    d = hand - sh
    dist = max(min(d.length, l1 + l2 - 1e-3), 1e-3)
    dn = d.normalized()
    hand = sh + dn * dist
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = sqrt(max(l1 * l1 - a * a, 0.0))
    p = hint - dn * hint.dot(dn)
    p = p.normalized() if p.length > 1e-6 else V((0, 0, 1))
    return sh + dn * a + p * h, hand


STRING, LOAD, FORE, UPPER, POLE, FORE_LEFT, UPPER_LEFT, BALL, SPARE = 1, 2, 3, 4, 5, 6, 7, 8, 9  # Model.loose
FAR, NEAR = -1.0, -2.0  # Model.gear: values of the flame layer (a flame's are over 1), exported as UV.y .25 and .4


def _outward(bm):
    """Turns round any closed part that recalc_face_normals left inside out (thin notched plates: pennons, banners)."""
    seen = set()
    for f in bm.faces:
        if f in seen:
            continue
        st, comp = [f], []
        seen.add(f)
        while st:
            g = st.pop()
            comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h not in seen:
                        seen.add(h)
                        st.append(h)
        o = comp[0].verts[0].co.copy()
        vol = 0.0
        for g in comp:
            vs = [v.co - o for v in g.verts]
            for k in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[k].cross(vs[k + 1]))
        if vol < -1e-9 and all(len(e.link_faces) == 2 for g in comp for e in g.edges):
            bmesh.ops.reverse_faces(bm, faces=comp)


class Model:
    """One model under construction: all parts are written into a single bmesh, material index per face."""

    def __init__(self, key, name, side):
        self.key, self.name, self.side = key, name, side
        self.bm = bmesh.new()
        self.slots = []
        self.off = V((0, 0, 0))
        self.scale = 1.0
        self.varied = False  # a shared builder changed something because VARIANT is not 0
        self.part_id = BODY  # tag for the vertices made now, and the joint (a point, offset included) it swings round
        self.pivot = V((0, 0, 0))
        self.hands = []  # (hand point with offset, part id, pivot) of every arm built: a weapon takes the nearest one
        self.flame_base = None  # a flame being built: its base height (offset included)
        self.gear_tag = 0.0  # see gear()
        self.pl = (self.bm.verts.layers.int.new("part"), self.bm.verts.layers.float.new("piv_y"), self.bm.verts.layers.float.new("piv_z"),
                   self.bm.verts.layers.float.new("flame"))
        self.kind = 0  # see loose()
        self.grip = None  # see swing()
        self.trunk = 0.0  # depth of the axis the upper body turns about (y; a centaur's is in front of the horse)
        self.shoulder = 0.0  # x of the shoulder of an arm with an elbow
        self.gl = tuple(self.bm.verts.layers.float.new("grip_" + c) for c in "xyzts")
        self.skin = ""  # "coral_" or "ivory_": the colours of a snake that is not sand
        self.skeleton = ""  # a SKELETONS key: an animal's body moves by baked bones (note 75)
        self.role = AUTO  # what the points made now belong to: the animal's body, who rides it, its tail
        self.bl = self.bm.verts.layers.int.new("role"), self.bm.verts.layers.float.new("run")
        self.tl = tuple(self.bm.verts.layers.float.new("bone_" + c) for c in "abuw")

    @contextmanager
    def at(self, offset, trunk=False):
        """trunk: what is built inside is an upper body of its own that turns about the vertical through offset (a centaur)."""
        old = self.off, self.trunk, self.role
        self.off = self.off + V(offset)
        if self.off.z > .4:
            self.role = MAN
        if trunk:
            self.trunk = self.off.y
        try:
            yield
        finally:
            self.off, self.trunk, self.role = old

    @contextmanager
    def tail(self):
        """What is built inside is the tail of a four-legged animal: it goes with the tail bones of its skeleton."""
        old, self.role = self.role, TAILS
        try:
            yield
        finally:
            self.role = old

    @contextmanager
    def loose(self, kind):
        """What is built inside goes with the part that carries it, but a clip can move it (STRING) or move and hide it (LOAD).
        FORE and UPPER are the two halves of an arm with an elbow (see arm)."""
        old, self.kind = self.kind, kind
        try:
            yield
        finally:
            self.kind = old

    @contextmanager
    def swing(self, grip):
        """What is built inside hangs in the fist at `grip` and turns about it by the clip's `weapon`, not with the arm."""
        old, self.grip = self.grip, None if grip is None else V(grip) + self.off
        try:
            yield
        finally:
            self.grip = old

    def cord(self, a, b, r, mat_):
        """A cord from a, on the part being built, to b, which a clip pulls (STRING)."""
        self.limb(a, b, r, r, mat_, n=3)
        self.bm.verts.ensure_lookup_table()
        for v in self.bm.verts[-3:]:
            v[self.pl[0]] = self.part_id + 16 * STRING

    @contextmanager
    def part(self, pid, pivot):
        """Everything built inside belongs to part pid and swings round pivot (a point in this model's coordinates)."""
        old = self.part_id, self.pivot
        self.part_id, self.pivot = pid, V(pivot) + self.off
        try:
            yield
        finally:
            self.part_id, self.pivot = old

    @contextmanager
    def creep(self, path):
        """What is built inside is a snake's body along `path` (points from the trunk to the tip): the bones of its skeleton lie along it."""
        n0 = len(self.bm.verts)
        with self.part(TAIL, (0, 0, 0)):
            yield
        pts = [V(p) + self.off for p in path]
        for v in list(self.bm.verts)[n0:]:
            v[self.bl[1]] = run_of(pts, v.co)

    @contextmanager
    def hold(self, grip, reach=.2):
        """A weapon or shield built inside takes the part of the arm whose hand is nearest to grip (within reach);
        held by no hand (a sidearm on the belt, a banner) it stays BODY. Inside an explicit part it does nothing."""
        best = None
        if self.part_id == BODY:
            g = V(grip) + self.off
            for hp, pid, piv in self.hands:
                d = (hp - g).length
                if d <= reach and (best is None or d < best[0]):
                    best = (d, pid, piv)
        if best is None:
            yield
            return
        old = self.part_id, self.pivot
        self.part_id, self.pivot = best[1], best[2]
        try:
            yield
        finally:
            self.part_id, self.pivot = old

    @contextmanager
    def carry(self, hand):
        """What is built inside moves with the arm whose hand is nearest to `hand` (a weapon, banner or staff built by
        hand, at any distance from the fist: the whole pole follows). Inside an explicit part it does nothing."""
        best = None
        if self.part_id == BODY:
            g = V(hand) + self.off
            for hp, pid, piv in self.hands:
                if best is None or (hp - g).length < best[0]:
                    best = ((hp - g).length, pid, piv)
        old = self.part_id, self.pivot
        if best is not None:
            self.part_id, self.pivot = best[1], best[2]
        try:
            yield
        finally:
            self.part_id, self.pivot = old

    @contextmanager
    def flame(self, base_z):
        """Vertices made inside are a flame standing at height base_z: the shader flickers and lights them."""
        old = self.flame_base
        self.flame_base = base_z + self.off.z
        try:
            yield
        finally:
            self.flame_base = old

    @contextmanager
    def gear(self, kind):
        """What is built inside is drawn only while the man shoots ("far": the bow and the arms that draw it) or only while
        he fights hand to hand ("near": the same arms on guard with a short weapon). The shader shows one of the two."""
        old = self.gear_tag
        self.gear_tag = {"far": FAR, "near": NEAR}[kind]
        try:
            yield
        finally:
            self.gear_tag = old

    def _vert(self, p):
        v = self.bm.verts.new(p + self.off)
        v[self.pl[0]], v[self.pl[1]], v[self.pl[2]] = self.part_id + 16 * self.kind, self.pivot.y, self.pivot.z
        v[self.gl[0]], v[self.gl[1]], v[self.gl[2]] = self.grip or (0, 0, 0)
        v[self.gl[3]], v[self.gl[4]] = self.trunk, self.shoulder
        v[self.pl[3]] = self.gear_tag if self.flame_base is None else 1.0 + self.flame_base
        v[self.bl[0]] = self.role
        return v

    def _mi(self, name):
        if name == "team" and self.side == "enemy":
            name = "team_red"
        name = self.skin + name if self.skin and name in ("scale", "scale_dark", "scale_band", "belly") else name
        if name not in self.slots:
            self.slots.append(name)
        return self.slots.index(name)

    def _face(self, verts, name):
        try:
            self.bm.faces.new(verts).material_index = self._mi(name)
        except ValueError:
            pass  # degenerate or duplicate face

    def loft(self, rings, mats):
        """Closed solid through rings (first to last, each a list of points; a one-point ring is an apex)."""
        vr = [[self._vert(p) for p in r] for r in rings]
        n = len(rings) - 1
        mats = list(mats) if isinstance(mats, (list, tuple)) else [mats] * n
        for i in range(n):
            a, b = vr[i], vr[i + 1]
            if len(a) == len(b):
                k = len(a)
                for j in range(k):
                    self._face((a[j], a[(j + 1) % k], b[(j + 1) % k], b[j]), mats[i])
            elif len(b) == 1:
                k = len(a)
                for j in range(k):
                    self._face((a[j], a[(j + 1) % k], b[0]), mats[i])
            else:
                k = len(b)
                for j in range(k):
                    self._face((a[0], b[(j + 1) % k], b[j]), mats[i])
        if len(vr[0]) > 2:
            self._face(vr[0][::-1], mats[0])
        if len(vr[-1]) > 2:
            self._face(vr[-1], mats[-1])

    def lathe(self, profile, n, mats, M=None, start=0.0):
        """Solid of revolution about local Z. profile = [(radius, z), ...]; radius 0 makes an apex.
        With n == 4 the radius is the half side of a square, so lathe(n=4) is a tapered box."""
        M = M if M is not None else Matrix.Identity(4)
        k = 1.0
        if n == 4:
            start, k = start + pi / 4, sqrt(2)
        rings = []
        for r, z in profile:
            if r <= 1e-6:
                rings.append([M @ V((0, 0, z))])
            else:
                rings.append([M @ V((k * r * cos(start + 2 * pi * j / n), k * r * sin(start + 2 * pi * j / n), z)) for j in range(n)])
        self.loft(rings, mats)

    def box(self, c, size, mat_, rot=(0, 0, 0), taper=1.0):
        self.lathe([(.5, -.5), (.5 * taper, .5)], 4, mat_, X(c, rot, size))

    def limb(self, a, b, r0, r1, mat_, n=4, wide=(1, 1)):
        """Tapered prism from point a to point b (arms, legs, shafts, blades). r1 = 0 gives a point."""
        a, b = V(a), V(b)
        d = b - a
        z = d.normalized()
        ref = V((0, -1, 0)) if abs(z.y) < .95 else V((1, 0, 0))
        x = z.cross(ref).normalized()
        y = z.cross(x)
        R = Matrix((x, y, z)).transposed().to_4x4()
        M = Matrix.Translation(a) @ R @ Matrix.Diagonal((wide[0], wide[1], 1, 1))
        self.lathe([(r0, 0), (r1, d.length)], n, mat_, M)

    def blob(self, c, r, mat_, n=6, rot=(0, 0, 0), flat=.5):
        """Low-poly ellipsoid (4n triangles). r is a radius or (rx, ry, rz)."""
        r = r if isinstance(r, (tuple, list)) else (r, r, r)
        self.lathe([(0, -1), (.9, -flat), (.9, flat), (0, 1)], n, mat_, X(c, rot, r))

    def plate(self, pts, t, mats, M=None):
        """Flat extruded polygon in the local XZ plane (u, v), thickness t along Y. mats = name or (front, edge, back)."""
        M = M if M is not None else Matrix.Identity(4)
        fm, em, bm_ = mats if isinstance(mats, (tuple, list)) else (mats,) * 3
        f = [self._vert(M @ V((u, -t / 2, v))) for u, v in pts]
        g = [self._vert(M @ V((u, t / 2, v))) for u, v in pts]
        k = len(pts)
        self._face(f, fm)
        self._face(g[::-1], bm_)
        for i in range(k):
            self._face((f[i], f[(i + 1) % k], g[(i + 1) % k], g[i]), em)

    def finish(self, floor=None):
        """floor: where the ground is, for a piece of a figure that does not reach it (hero_looks.py); else the lowest point."""
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        _outward(bm)
        if self.skeleton:
            to_bones(self)
        if self.scale != 1.0:
            bmesh.ops.scale(bm, vec=(self.scale,) * 3, verts=bm.verts[:], space=Matrix.Identity(4))
        zmin = min(v.co.z for v in bm.verts) if floor is None else floor
        bmesh.ops.translate(bm, vec=(0, 0, -zmin), verts=bm.verts[:])
        for v in bm.verts:  # the pivots follow the same scale and lift
            if v[self.pl[0]] & 15 < TAIL:
                v[self.pl[1]] *= self.scale
                v[self.pl[2]] = v[self.pl[2]] * self.scale - zmin
            for i, (k, lift) in enumerate(zip(self.gl, (0, 0, zmin, 0, 0))):
                if v[self.gl[2]] or i > 2:
                    v[k] = v[k] * self.scale - lift
            if v[self.pl[3]] > 0:
                v[self.pl[3]] = (v[self.pl[3]] - 1.0) * self.scale - zmin + 1.0
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        me.shade_flat()
        for s in self.slots:
            me.materials.append(mat(s))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# ---------------------------------------------------------------- the skeletons of the animals (note 75)
SNAKE_TURN, SPIDER_STEP = 1.7, .40  # GameData.CREEP: snake, a quarter of spider
AUTO, MAN, TAILS = 0, 1, 2  # Model.role
SKELETON_FILE = os.path.join(ROOT, "data", "skeletons.json")  # `units.py -- --skeletons` writes it from SKELETONS; view/unit_bones.gd poses them
SOFT = .05  # metres round a joint in which the skin goes over from one bone to the next


def quad(half, fore, hind, spine, neck, seat, tail, up="back"):
    """A four-legged skeleton; every joint (height, metres forward). fore: hip, knee, fetlock, toe; hind: hip, stifle, hock, fetlock, toe; half: half the
    width between the legs; spine: back, pelvis, chest; neck: neck, crest, head; seat: where the rider (or a centaur's man half) sits, on the bone `up`."""
    bones, at, parent = [], [], []

    def add(name, j, x=0.0, on=""):
        bones.append(name)
        at.append([x, j[0], j[1]])
        parent.append(bones.index(on) if on else -1)
    for name, j, on in zip(("back", "pelvis", "chest", "neck", "crest", "head"), tuple(spine) + tuple(neck), ("", "back", "back", "chest", "neck", "crest")):
        add(name, j, on=on)
    add("seat", seat, on=up)
    for sx, n in ((1, "l"), (-1, "r")):
        for name, js, on in (("f", fore, "chest"), ("h", hind, "pelvis")):
            for k, j in enumerate(js):
                add(name + "abcde"[k] + n, j, sx * half, on if k == 0 else name + "abcde"[k - 1] + n)
    for k, j in enumerate(tail):
        add("tail%d" % k, j, on="pelvis" if k == 0 else "tail%d" % (k - 1))
    return {"kind": "quad", "bones": bones, "at": at, "parent": parent}


def chain(path, n, turn, sway, ease, neck=()):
    """A snake's skeleton: n joints evenly along `path` (points of units.py), a wave of `turn` metres that swings it `sway` metres, all of it after `ease` metres;
    neck: the joints of a raised neck, from its foot up."""
    pts = [V(q) for q in path]
    total = sum((b - a).length for a, b in zip(pts, pts[1:]))
    at = []
    for i in range(n):
        left = total * i / (n - 1)
        for a, b in zip(pts, pts[1:]):
            d = (b - a).length
            if left <= d + 1e-6:
                break
            left -= d
        q = a + (b - a) * min(1.0, left / d)
        at.append([q.x, q.z, -q.y])
    out = {"kind": "chain", "bones": ["s%d" % i for i in range(n)], "at": at, "step": total / (n - 1), "turn": turn, "sway": sway, "ease": ease}
    for k, j in enumerate(neck):
        out["bones"].append("n%d" % k)
        out["at"].append([0.0, j[0], j[1]])
    return out


HORSE = dict(half=.17, fore=((1.02, .45), (.57, .50), (.17, .46), (.01, .53)), hind=((1.10, -.72), (.80, -.58), (.53, -.93), (.17, -.84), (.01, -.78)),
             spine=((1.25, -.10), (1.25, -.42), (1.22, .20)), tail=((1.36, -.95), (1.02, -1.08), (.72, -1.11)))


def skeletons():
    neck_ = ((1.36, .60), (1.66, .84), (1.90, 1.02))
    return {
        "horse": quad(neck=neck_, seat=(1.45, 0.0), **HORSE),
        "centaur": quad(neck=neck_, seat=(1.36, .60), up="chest", **HORSE),
        "hound": quad(.11, ((.56, .36), (.27, .38), (.08, .36), (.01, .43)), ((.56, -.58), (.40, -.47), (.22, -.76), (.07, -.69), (.01, -.61)),
                      ((.72, 0), (.72, -.28), (.72, .20)), ((.80, .42), (.90, .60), (.98, .74)), (.90, 0), ((.74, -.66), (.78, -.88), (.86, -1.05))),
        "cat": quad(.16, ((.68, .40), (.33, .43), (.09, .41), (.02, .51)), ((.58, -.50), (.39, -.36), (.21, -.63), (.07, -.57), (.02, -.46)),
                    ((.76, 0), (.68, -.27), (.80, .22)), ((.90, .46), (1.00, .64), (1.05, .82)), (.98, 0), ((.70, -.66), (.67, -.79), (.60, -.90))),
        "boar": quad(.15, ((.56, .40), (.29, .42), (.10, .39), (0, .43)), ((.52, -.40), (.37, -.32), (.23, -.52), (.09, -.45), (0, -.41)),
                     ((.64, 0), (.60, -.25), (.68, .20)), ((.72, .48), (.70, .62), (.66, .78)), (.95, 0), ((.66, -.54), (.64, -.68))),
        "snake": chain(NAGA, 12, SNAKE_TURN, .22, .5),
        "serpent": chain(SERPENT[3:], 15, 2 * SNAKE_TURN, .46, 1.1, neck=((.36, .20), (.66, .40), (.98, .44), (1.24, .58))),
        "spider": spider_bones(),
    }


def spider_legs():
    """(side, number, group of the two that take turns, hip, knee, shin, foot) of each leg."""
    for sx in (L, R):
        for i, (turn, reach, hy) in enumerate(((-56, 1.42, -.42), (-20, 1.34, -.22), (16, 1.36, -.02), (54, 1.62, .16))):
            out = V((sx * cos(rad(turn)), sin(rad(turn)), 0))
            hip = V((sx * .24, hy, 1.06))
            foot = hip + out * reach
            foot.z = 0
            yield sx, i, (i + (sx == R)) % 2, hip, hip + out * reach * .40 + V((0, 0, .50)), hip + out * reach * .80 + V((0, 0, -.12)), foot


def spider_bones():
    bones, at, group = ["chest", "belly", "jaws", "seat"], [[0, 1.11, 0], [0, 1.12, -.29], [0, 1.05, .56], [0, 1.40, .10]], []
    for sx, i, g, *joints in spider_legs():
        group.append(g)
        for k, q in enumerate(joints[:3]):
            bones.append("leg%d%s%s" % (i, "l" if sx == L else "r", "abc"[k]))
            at.append([q.x, q.z, -q.y])
    feet = [[f.x, f.z, -f.y] for *_, f in spider_legs()]
    return {"kind": "spider", "bones": bones, "at": at, "group": group, "feet": feet, "step": SPIDER_STEP, "lift": .30}


def run_of(pts, q):
    """Metres along the polyline pts to the place nearest to q."""
    best, run = (1e9, 0.0), 0.0
    for a, b in zip(pts, pts[1:]):
        d = b - a
        t = max(0.0, min(1.0, (q - a).dot(d) / d.length_squared))
        best = min(best, ((a + d * t - q).length, run + t * d.length))
        run += d.length
    return best[1]


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def cut(bm, faces, co, no):
    """New edges where the plane goes through `faces`: the skin can only bend where it has points."""
    faces = [f for f in faces if f.is_valid]
    geom = {e for f in faces for e in f.edges} | {v for f in faces for v in f.verts} | set(faces)
    return [g for g in bmesh.ops.bisect_plane(bm, geom=list(geom), dist=1e-4, plane_co=co, plane_no=no)["geom"] if isinstance(g, bmesh.types.BMFace)]


def to_bones(m):
    """Gives every point of an animal its two bones, the share of the second and the share of a blow it takes part in while the legs go on
    (CUSTOM1 of the game: bone a + 64 x bone b, share, that share or minus 1 minus it for who rides, the model's scale)."""
    bm, sk = m.bm, SKELETONS[m.skeleton]
    part, role, run = m.pl[0], m.bl[0], m.bl[1]
    B = {b: i for i, b in enumerate(sk["bones"])}
    J = {b: V((a[0], -a[2], a[1])) for b, a in zip(sk["bones"], sk["at"])}  # Blender's axes
    pid = lambda f: f.verts[0][part] & 15
    rol = lambda f: f.verts[0][role]
    if sk["kind"] == "quad":
        lo, hi = J["pelvis"].y + .25, J["chest"].y - .25
        body = [f for f in bm.faces if pid(f) == BODY and rol(f) == AUTO]
        for k in range(7):
            body = cut(bm, body, (0, lo + (hi - lo) * k / 6, 0), (0, 1, 0))
        ax = (J["head"] - J["neck"]).normalized()
        nk = [f for f in bm.faces if pid(f) == MOUNT_NECK]
        if m.skeleton != "boar":
            for k in range(6):
                nk = cut(bm, nk, J["neck"].lerp(J["head"], k / 5.5), ax)
        tl = [f for f in bm.faces if rol(f) == TAILS]
        tails = [b for b in sk["bones"] if b.startswith("tail")]
        for a, b in zip(tails, tails[1:]):
            for t in (.5, .85, 1.0):
                tl = cut(bm, tl, J[a].lerp(J[b], t), (J[b] - J[a]).normalized())
        for first, joints in ((MOUNT_FL, "bc"), (MOUNT_BL, "bcd")):
            lg = [f for f in bm.faces if pid(f) in (first, first + 1)]
            for j in joints:
                z = J["fh"[first == MOUNT_BL] + j + "l"].z
                for dz in (-SOFT, 0, SOFT):
                    lg = cut(bm, lg, (0, 0, z + dz), (0, 0, 1))
        pel, nek = -J["pelvis"].y, -J["neck"].y
    bm.verts.ensure_lookup_table()

    def between(names, joints, x, soft):
        """The bone names[i] takes over from the one before it at joints[i]."""
        for i in range(len(names) - 1, 0, -1):
            if x > joints[i] - soft:
                return B[names[i - 1]], B[names[i]], smooth(joints[i] - soft, joints[i] + soft, x)
        return B[names[0]], B[names[0]], 0.0

    for v in bm.verts:
        q, p, w, up = v.co, v[part] & 15, None, 0.0
        fwd = -q.y
        if sk["kind"] == "quad":
            up = smooth(pel, nek, fwd)
            if v[role] == MAN:
                w, up = (B["seat"], B["seat"], 0.0), -1.0 - smooth(pel, nek, -J["seat"].y)
            elif MOUNT_FL <= p <= MOUNT_BR:
                hind = p >= MOUNT_BL
                n = "l" if p in (MOUNT_FL, MOUNT_BL) else "r"
                names = [("h" if hind else "f") + c + n for c in ("abcd" if hind else "abc")]
                w = between(names, [0.0] + [-J[b].z for b in names[1:]], -q.z, SOFT if J[names[0]].z > .8 else SOFT * .6)
                up = 0.0 if hind else up * max(0.0, min(1.0, q.z / J[names[0]].z))
            elif v[role] == TAILS:
                run_ = run_of([J[b] for b in tails], q)
                at, joints = 0.0, []
                for a, b in zip(tails, tails[1:]):
                    joints.append(at)
                    at += (J[b] - J[a]).length
                w, up = between(tails, joints + [at], run_, .08), 0.0
            elif p == MOUNT_NECK:
                up = 1.0
                if m.skeleton == "boar":  # one hard lump: skull, jaws and what is lashed to them
                    w = B["neck"], B["neck"], 0.0
                else:
                    h = smooth(-J["head"].y - .22, -J["head"].y - .07, fwd)  # the skull does not bend, whatever hangs on it
                    t = (q - J["neck"]).dot(ax)
                    c = smooth(-.12, .12, t - (J["crest"] - J["neck"]).dot(ax))
                    w = (B["crest"], B["head"], h) if h > 0 and c > .5 or h > .5 else (B["neck"], B["crest"], c)
                    c0 = smooth(-.14, .10, t)
                    if h == 0 and c == 0 and c0 < 1:
                        w = B["chest"], B["neck"], c0
            else:
                w = between(["pelvis", "back", "chest"], [-9.0, -J["pelvis"].y + .10, -J["chest"].y - .05], fwd, .20)
        elif sk["kind"] == "chain":
            if p == TAIL:
                f = max(0.0, min(v[run] / sk["step"], sum(b[0] == "s" for b in sk["bones"]) - 1.001))
                w = int(f), int(f) + 1, f - int(f)
            elif p == MOUNT_NECK:
                names = [b for b in sk["bones"] if b[0] == "n"]
                w = between(["s0"] + names, [-9.0] + [J[b].z for b in names], q.z, .12)
                up = 1.0
        elif v[role] == MAN:
            w, up = (B["seat"], B["seat"], 0.0), -2.0
        elif p in (SPIDER_A, SPIDER_B):
            w = int(v[run]), int(v[run]), 0.0
        else:
            up = 1.0
            w = (B["jaws"], B["jaws"], 0.0) if fwd > .56 and q.z < 1.10 else (B["chest"], B["belly"], smooth(.26, .34, -fwd))
        if w:
            v[m.tl[0]], v[m.tl[1]], v[m.tl[2]], v[m.tl[3]] = w[0] + 64 * w[1], w[2], up, m.scale


# ---------------------------------------------------------------- shared sub-builders: the human body
L, R = 1, -1


def held(fn):
    """A weapon or shield helper (its first argument after m is the grip or centre): what it builds takes the part of the
    arm holding it, see Model.hold."""
    @functools.wraps(fn)
    def wrapped(m, grip, *a, **k):
        with m.hold(grip):
            return fn(m, grip, *a, **k)
    return wrapped


RZ = Matrix.Rotation(pi / 2, 4, "Z")  # turns a plate so its u axis runs along Y


def legs(m, trousers=("cloth_dark", "cloth_dark"), boots=("leather", "leather"), shin=None, stance=.16,
         fy=(-.12, .10), r=.075, boot_h=.30, bone=.46, still=False):
    """Both legs in a battle stance. Per-leg materials are (left, right) pairs so the two legs can differ.
    bone: length of thigh and shin, shorter = straighter knees (under a long robe)."""
    for i, sx in enumerate((L, R)):
        hip = V((sx * .10, 0, .92))
        ank = V((sx * stance, fy[i], .11))
        knee, _ = ik(hip, ank, bone, bone, (0, -1, 0))
        top = ank + V((0, 0, boot_h))
        with m.part(BODY if still else LEG_L if sx == L else LEG_R, hip):
            m.limb(hip, knee, r * 1.15, r * .85, trousers[i])
            m.limb(knee, top, r * .85, r * .72, (shin or trousers)[i])
            m.limb(top, ank, r * .95, r * .88, boots[i])
            m.limb(top - V((0, 0, .035)), top + V((0, 0, .02)), r * 1.12, r * 1.12, boots[i])  # boot cuff
            m.blob(knee + V((0, -r * .55, 0)), (r * .72, r * .45, r * .85), (shin or boots)[i], n=4)  # knee patch or cop
            m.lathe([(.5, 0), (.5, .08), (.45, .13)], 4, ["mud", boots[i]], X((sx * stance, ank.y - .07, 0), (0, 0, -sx * .18), (.12, .30, 1)))


def torso(m, mats, bulk=1.0, d=.125):
    """Pelvis, waist, chest, shoulders: three segments, so mats is a list of three materials."""
    w = .20 * bulk
    zs = [(.90, .85 * w, .90 * d), (1.06, .80 * w, .82 * d), (1.30, 1.0 * w, d), (1.47, 1.07 * w, .92 * d)]
    m.loft([ring(0, 0, z, rx, ry, 6) for z, rx, ry in zs], mats)


def padded_torso(m, mat_="padded", seam="cloth_dark", bulk=1.0, d=.125):
    """Quilted jack: the torso in three padded bands with dark stitched seams between them."""
    w = .20 * bulk
    zs = [(.90, .87, .92), (1.06, .82, .86), (1.09, .80, .82), (1.27, .99, .98), (1.30, 1.0, 1.0), (1.47, 1.08, .94)]
    m.loft([ring(0, 0, z, rx * w, ry * d, 6) for z, rx, ry in zs], [mat_, seam, mat_, seam, mat_])


@held
def hatchet(m, hand, lean=.15):
    """Short wood-axe held upright in the fist, the rusty head pointing forward (-Y)."""
    g = V(hand)
    top = g + V((0, -lean * .5, .48))
    m.limb(g - V((0, -lean * .12, .12)), top, .019, .016, "wood", n=4)
    m.plate([(.0, .05), (-.07, .04), (-.15, .10), (-.17, -.01), (-.13, -.09), (-.06, -.03), (.0, -.03)], .025, "rust",
            X(top - V((0, 0, .06))) @ RZ)


@held
def war_axe(m, hand, s=1.0, lean=.10, iron="char"):
    """A bearded war axe held upright in the fist: a long haft with a butt cap, a wedge-shaped iron head round it, the ground
    edge towards the foe (-Y) and a short spike behind. s is the size, 1 for a man's one-handed axe."""
    g = V(hand)
    d = V((0, -lean, 1)).normalized()
    top = g + d * .60 * s
    m.limb(g - d * .20 * s, top, .020 * s, .017 * s, "wood", n=6)
    m.limb(g - d * .22 * s, g - d * .18 * s, .026 * s, .024 * s, "rust", n=6)  # butt cap
    m.limb(g - d * .06, g + d * .06, .024 * s, .024 * s, "leather", n=6)  # the grip
    M = X(top - d * .11 * s, (math.atan(lean), 0, 0)) @ RZ
    k = lambda pts: [(u * s, v * s) for u, v in pts]
    m.plate(k([(.045, .06), (-.045, .06), (-.045, -.06), (.045, -.06)]), .062 * s, iron, M)  # the socket round the haft
    m.plate(k([(-.03, .05), (-.15, .11), (-.15, -.17), (-.10, -.12), (-.03, -.05)]), .034 * s, iron, M)  # the cheek, drawn down into a beard
    m.plate(k([(-.14, .115), (-.20, .15), (-.235, .06), (-.24, -.06), (-.205, -.21), (-.14, -.18)]), .016 * s, "steel", M)  # the bright edge
    m.limb(M @ V((.03 * s, 0, 0)), M @ V((.15 * s, 0, .01 * s)), .026 * s, 0, iron, n=4)  # the spike behind


@held
def cult_shield(m, c, w=.27, h=.44, yaw=0.0, M=None):
    """A tall iron-bound plank shield, scorched along the foot, a burning sun of the Cult nailed on the band's cloth."""
    M = M or X(c, (0, 0, yaw))
    m.plate([(-w, h * .8), (0, h), (w, h * .8), (w, -h * .55), (0, -h), (-w, -h * .55)], .045, ("team", "wood", "char"), M)
    for sx in (L, R):
        m.plate([(sx * (w + .004), h * .8), (sx * (w - .045), h * .8), (sx * (w - .045), -h * .55), (sx * (w + .004), -h * .55)][::sx], .06, "char", M)
    m.plate([(-w, .035), (w, .035), (w, -.035), (-w, -.035)], .058, "char", M)
    m.plate([(-w * .96, -h * .56), (0, -h * .98), (w * .96, -h * .56), (w * .5, -h * .42), (.02, -h * .60), (-w * .45, -h * .38)][::1], .052, "char", M)
    m.blob(M @ V((0, -.045, 0)), .085, "ember", n=8, flat=.35)
    for a in range(8):
        t = a * pi / 4 + pi / 8
        m.limb(M @ V((.09 * cos(t), -.04, .09 * sin(t))), M @ V((.17 * cos(t), -.034, .17 * sin(t))), .020, 0, "ember", n=3)


def belt(m, mat_="leather", z=.99, w=.34, d=.23):
    m.belt = (w, d, z)  # side_arm hangs from it
    m.box((0, 0, z), (w, d, .07), mat_)
    f = d / 2 + .016  # its face: never in the plane of a tabard's front (.1525), there the two flicker
    f = .160 if abs(f - .1525) < .006 else f
    m.box((.02, -f + .01, z), (.065, .02, .075), "steel")  # buckle
    m.box((-w * .36, -d / 2 - .02, z - .045), (.085, .055, .10), mat_, taper=.8)  # pouch


def skirt(m, mat_, zt, zb, rx, ry, cy=0.0, n=8, flare=1.25, band=.14, mud="mud",
          jit=(0, .09, .03, .12, .05, .10, .02, .07)):
    """Hanging cloth with a ragged hem of unequal drops and a mud band at the bottom."""
    bot = [p + V((0, 0, jit[i % len(jit)])) for i, p in enumerate(ring(0, cy, zb, rx * flare, ry * flare, n))]
    mid = ring(0, cy, zb + band, rx * flare * .96, ry * flare * .96, n)
    top = ring(0, cy, zt, rx, ry, n)
    m.loft([bot, mid, top], [mud or mat_, mat_])


def flying_cloak(m, path, widths, mat_="team", sag=.08, thick=.03, jit=(0, .10, .02, .13, .05)):
    """One sheet of cloth blown back from the shoulders: path = (y, z) from the collar to the hem, widths = half its width there. It
    curves round the back, its folds deepen towards a ragged hem."""
    rings = []
    for i, ((y, z), w) in enumerate(zip(path, widths)):
        a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        t = V((0, b[0] - a[0], b[1] - a[1])).normalized()
        out = V((0, -t.z, t.y))
        f = i / (len(path) - 1)
        mid = [V((w * u, y, z)) - out * (sag * u * u) + out * (.035 * f * (-1) ** k) + t * (jit[k] if f == 1 else 0) for k, u in enumerate((1, .5, 0, -.5, -1))]
        rings.append(mid + [p - out * thick for p in reversed(mid)])
    m.loft(rings[::-1], mat_)


def tabard(m, mat_, zt=1.47, zb=.52, w=.155, y=.14, flip=1.0):
    """Front and back panels hanging over the torso, hems cut in strips of different lengths."""
    for s, jit in ((-1, (0, .10, .03, .13, .06, .09, .02)), (1, (.07, .0, .12, .04, .10, .01, .08))):
        xs = [-w, -w * .66, -w * .33, 0, w * .33, w * .66, w]
        pts = [(-w, zt), (w, zt)] + [(x, zb + jit[i] * flip) for i, x in reversed(list(enumerate(xs)))]
        m.plate(pts, .025, mat_, X((0, s * y, 0)))


def arm(m, sx, hand, sleeve, forearm, glove="leather", hint=(0, .4, -1), r=.052, l=(.30, .28), shoulder_z=1.40, sw=.25, elbow=False, free=False, still=False):
    """An arm to `hand`; elbow: a clip can put its hand anywhere (GameData.ANIM `reach`), else it swings stiff from the shoulder; free: it belongs to the trunk and follows
    the weapon (see wield). Returns the hand."""
    sh = V((sx * sw, 0, shoulder_z))
    el, hand = ik(sh, hand, l[0], l[1], hint if free else (sx * .3, hint[1], hint[2]))
    pid = BODY if free or still else ARM_L if sx == L else ARM_R
    upper, fore = (UPPER_LEFT, FORE_LEFT) if free and sx == L else (UPPER, FORE)
    with m.part(pid, sh):
        m.shoulder = sh.x + m.off.x if elbow else 0.0
        with m.swing(el if elbow else None), m.loose(upper if elbow else 0):
            m.limb(sh, el, r * 1.2, r, sleeve)
        with m.swing(el if elbow else None), m.loose(fore if elbow else 0):
            m.limb(el, hand, r, r * .8, forearm)
            d = (hand - el).normalized()
            m.limb(hand - d * .085, hand - d * .035, r * 1.05, r * 1.15, glove)  # cuff
            m.box(hand, (.078, .09, .085), glove, taper=.82)
            m.limb(hand + V((-sx * .035, -.02, -.01)), hand + V((-sx * .05, -.055, .045)), .02, .015, glove, n=3)  # thumb
    m.shoulder = 0.0
    m.hands.append((V(hand) + m.off, pid, V(sh) + m.off))
    return hand


# How a weapon that leads its arms is held at rest, the same numbers as GameData.ARMS: the right fist, where the shaft points (degrees above
# level, degrees to the left), the left hand's place on the shaft ahead of the fist (None: that arm is the builder's), elbows, arm lengths.
HOLDS = {
    "spear": ((-.29, -.06, 1.04), 38, 3, None, (-.3, 1, -.4), None, (.30, .28)),
    "pole": ((-.20, -.08, 1.03), 42, 20, .42, (-.6, .6, -.6), (.6, 0, -.8), (.30, .28)),
    "great": ((-.08, -.30, 1.14), 68, -8, -.17, (-.6, .3, -.8), (.6, .3, -.8), (.31, .29)),
    "crossbow": ((-.12, -.16, 1.32), 0, 0, .26, (-.8, 0, -.6), (.4, 0, -1), (.30, .28)),
    "flail": ((-.34, -.20, 1.12), 50, -15, None, (-.6, .6, -.4), None, (.30, .28)),
}


@contextmanager
def wield(m, hold, right, left=None, r=.052):
    """A weapon in one or both hands that leads them: whatever a clip does, the fists stay on it (UnitRenderer.wield). Builds the arms;
    right and left are (sleeve, forearm, glove). `with wield(m, "pole", ...) as (fist, d, edge):` build the weapon through fist
    along d, its edge towards `edge` (forward and down: the side a chop lands on)."""
    fist, up, side, apart, elbow_r, elbow_l, l = HOLDS[hold]
    fist, e, a = V(fist), rad(up), rad(side)
    d = V((sin(a) * cos(e), -cos(a) * cos(e), sin(e)))
    arm(m, R, fist, *right, hint=elbow_r, r=r, l=l, elbow=True, free=True)
    if left:
        arm(m, L, fist + d * apart, *left, hint=elbow_l, r=r, l=l, elbow=True, free=True)
    with m.part(BODY, fist), m.swing(fist), m.loose(POLE):
        yield fist, d, V((sin(a) * sin(e), -cos(a) * sin(e), -cos(e)))


def spare(m, hand, length, r=.010, head=.024):
    """The arrow or bolt the hand at `hand` fetches (GameData.ANIM `spare`), pointing ahead; no clip, no arrow."""
    h, d = V(hand), V((0, -1, 0))
    with m.part(BODY, h), m.swing(h), m.loose(SPARE):
        m.limb(h - d * .03, h + d * (length - .10), r, r, "wood", n=3)
        m.limb(h + d * (length - .10), h + d * length, head, 0, "steel", n=4, wide=(1, .4))
        m.limb(h, h + d * .13, r * 3.2, r * 1.8, "bone", n=4, wide=(.45, 1))


def face(m, z, mat_, s=1.0, y=0.0):
    """Eyes, brow, nose and jaw on the front of a head at height z; bone gets hollow sockets and teeth instead."""
    f = -.095 * s + y
    dark = "rot" if mat_ == "flesh_dead" else "hair"
    for sx in (L, R):
        m.box((sx * .036 * s, f, z + .012 * s), ((.034 if mat_ == "bone" else .024) * s, .03, (.034 if mat_ == "bone" else .016) * s), "hair")
    m.box((0, f - .004, z + .037 * s), (.115 * s, .035, .016 * s), mat_ if mat_ == "bone" else dark)  # brow
    if mat_ == "bone":
        m.box((0, f + .004, z - .025 * s), (.018 * s, .03, .026 * s), "hair")
        m.box((0, f + .012, z - .07 * s), (.075 * s, .04, .045 * s), "bone", taper=1.2)
        m.box((0, f + .008, z - .06 * s), (.06 * s, .04, .010 * s), "hair")
        return
    m.limb((0, f + .012 * s, z + .03 * s), (0, f - .028 * s, z - .025 * s), .010 * s, .018 * s, mat_, n=3)  # nose
    m.box((0, f + .016, z - .072 * s), (.08 * s, .05, .05 * s), mat_, taper=1.25)  # jaw
    m.box((0, f - .008 * s, z - .044 * s), (.045 * s, .03, .009 * s), dark)  # mouth


def head(m, z=1.61, mat_="skin", s=1.0):
    m.blob((0, -.01, z), (.088 * s, .10 * s, .11 * s), mat_)
    m.limb((0, -.03 * s, z - .05 * s), (0, -.03 * s, z - .25 * s), .055 * s, .068 * s, mat_, n=6)  # the neck: a low collar left the head in the air
    m.face_mat = mat_
    face(m, z, mat_, s)
    if VARIANT and mat_ == "skin":  # human heads only
        m.varied = True
        if VARIANT == 1:  # dark full beard
            m.blob((0, -.05, z - .075), (.075 * s, .07 * s, .075 * s), "hair", n=5)
        else:  # headband and grey stubble
            m.lathe([(.093 * s, -.015), (.093 * s, .02)], 6, "padded", X((0, -.01, z + .045)))
            m.blob((0, -.06, z - .06), (.06 * s, .05 * s, .05 * s), "grey", n=5)


def kettle(m, z=1.66, s=1.0, mat_="steel", dome="steel"):
    """Wide-brimmed kettle helmet; the brim makes a clear ring from above."""
    m.lathe([(.30 * s, 0), (.17 * s, .05)], 8, mat_, X((0, -.01, z - .02)))
    m.lathe([(.165 * s, .03), (.162 * s, .10), (.12 * s, .17), (0, .21)], 8, dome, X((0, -.01, z - .02), (0, 0, 0), (1, 1, s)))
    if VARIANT:
        m.varied = True
        if VARIANT == 1:  # nasal bar
            m.limb((0, -.115, z + .02), (0, -.125, z - .10), .014, .011, mat_, n=4)
        else:  # ridge crest of rust-red cloth front to back
            top = (0, -.01, z - .02 + .225 * s)  # it follows the dome, a straight bar showed only its two ends
            m.limb((0, -.13 * s, z - .02 + .16 * s), top, .022, .03, "rust", n=4, wide=(.4, 1))
            m.limb(top, (0, .12 * s, z - .02 + .16 * s), .03, .016, "rust", n=4, wide=(.4, 1))


def cap(m, z=1.66, mat_="cloth_dark", s=1.0):
    m.lathe([(.12 * s, -.02), (.125 * s, .03), (.085 * s, .085), (0, .10)], 6, mat_, X((0, -.01, z - .04)))
    if VARIANT:
        m.varied = True
        if VARIANT == 1:  # broad felt brim
            m.lathe([(.22 * s, 0), (.14 * s, .02)], 8, "cloth_dark", X((0, -.01, z - .035)))
        else:  # a grey feather
            m.limb((.09 * s, -.02, z + .02), (.15 * s, .10, z + .12), .02, 0, "grey", n=4, wide=(.3, 1))


def hood(m, mat_="cloth_dark", z=1.61, peak=-1, veiled=False):
    """Pulled-up hood with a drooping point at the back; veiled = no face in the opening, a veil hangs over it."""
    m.lathe([(.125, -.10), (.13, .0), (.105, .09), (0, .15)], 6, mat_, X((0, -.01, z)))
    if not veiled:
        # the opening: a dark oval on the front with the face in its shade
        m.plate([(-.062, .035), (-.03, .075), (.03, .075), (.062, .035), (.055, -.06), (0, -.095), (-.055, -.06)], .02, "hair", X((0, -.122, z)))
        skin = getattr(m, "face_mat", "skin")
        m.blob((0, -.105, z - .012), (.05, .045, .062), skin, n=5)
        face(m, z - .008, skin, .72, y=-.075)
    m.limb((0, .10, z + .06), (0, .22 * -peak, z - .12), .07, 0, mat_, n=4)
    if VARIANT:
        m.varied = True
        if VARIANT == 1:  # a cowl over the shoulders
            m.blob((0, .0, z - .20), (.23, .15, .08), mat_, n=6)
        else:  # a scarf wound round the neck, one end down the chest (a bar across the throat read as a bow tie)
            m.lathe([(.11, -.145), (.142, -.11), (.118, -.075)], 6, "padded", X((0, -.012, z)))
            m.limb((.04, -.135, z - .11), (.085, -.205, z - .34), .036, .026, "padded", n=4, wide=(1, .35))


@held
def shield_heater(m, c, face="team", rim="steel", w=.20, h=.32, yaw=-.20, notch=True, patch=True):
    """Heater shield; w, h are the half width and half height. Face material shows front, wood behind."""
    pts = [(-w, h), (w, h), (w, h * .15), (w * .55, -h * .55), (0, -h), (-w * .55, -h * .55), (-w, h * .15)]
    if notch:  # chunk bitten out of the top rim
        pts = [(-w, h), (-w * .25, h), (-w * .10, h - .06), (w * .12, h - .02), (w * .22, h)] + pts[1:]
    M = X(c, (0, 0, yaw))
    m.plate(pts, .045, (face, "wood", "wood"), M)
    if patch:
        m.plate([(-w * .8, h * .1), (-w * .1, h * .1), (-w * .1, -h * .35), (-w * .8, -h * .2)], .06, ("cloth", "cloth", "cloth"), M @ X((0, -.01, 0)))
    m.blob(M @ V((0, -.05, h * .15)), .06, "steel", n=5, flat=.35)
    for u, v in ((-w * .82, h * .72), (w * .82, h * .72), (-w * .82, h * .2), (w * .82, h * .2), (0, -h * .82)):
        m.blob(M @ V((u, -.028, v)), .018, "steel", n=4)  # rivets
    m.plate([(w * .15, -h * .05), (w * .22, -h * .05), (w * .62, -h * .32), (w * .55, -h * .34)], .052, "wood", M)  # a blade's scar
    m.plate([(-w - .004, h + .004), (w + .004, h + .004), (w + .004, h - .035), (-w - .004, h - .035)], .06, rim, M)  # proud of the board: in one plane they flicker


@held
def shield_round(m, c, r=.20, face="team", yaw=0.0, boss="rust"):
    M = X(c, (0, 0, yaw)) @ Matrix.Rotation(-pi / 2, 4, "X")  # disc axis along Y
    m.lathe([(r, 0), (r, .025), (r * .95, .06)], 8, [face, "wood"], M)
    m.blob(X(c, (0, 0, yaw)) @ V((0, -.04, 0)), .06, boss, n=6, flat=.3)


@held
def polearm(m, hand, d, back=.9, front=1.7, head="spear", r=.022, edge=(1, 0, 0)):
    """Shaft through the hand along direction d, with a head. Returns the tip."""
    d = V(d).normalized()
    a, b = V(hand) - d * back, V(hand) + d * front
    m.limb(a, b, r, r * .85, "wood", n=6)
    if head == "spear":
        m.limb(b - d * .04, b + d * .10, r * 1.7, r * 1.7, "steel")
        m.limb(b + d * .10, b + d * .40, .05, 0, "steel", wide=(1, .3))
        if VARIANT:
            m.varied = True
            if VARIANT == 1:  # a broader blade
                m.limb(b + d * .10, b + d * .36, .075, 0, "steel", wide=(1, .3))
            else:  # a pennon under the head
                m.plate([(0, 0), (.20, -.03), (.02, -.11)], .01, "team", Matrix.Translation(b - d * .06))
        return b + d * .40
    if head == "billhook":
        side = d.cross(V((1, 0, 0))).normalized()
        m.limb(b, b + d * .12, r * 1.5, r * 1.5, "rust")
        m.limb(b + d * .10, b + d * .36, .04, 0, "steel", wide=(1, .3))
        m.limb(b + d * .12 + V((.06, 0, 0)), b + d * .26 + V((.09, 0, .0)) + d * .0, .035, .02, "rust", wide=(1.2, .5))
        m.limb(b + d * .26 + V((.09, 0, 0)), b + d * .22 + V((.02, 0, 0)) - d * .0 + V((.0, 0, -.0)), .02, 0, "steel")
        return b + d * .36
    if head == "halberd":  # spike, axe blade towards edge, beak on the other side
        x = V(edge)
        M = Matrix.Translation(b) @ Matrix((x, d.cross(x).normalized(), d)).transposed().to_4x4()
        m.limb(b - d * .04, b + d * .08, r * 1.7, r * 1.7, "steel")
        m.limb(b + d * .08, b + d * .40, .035, 0, "steel", wide=(1, .3))
        m.plate([(0, .06), (.05, .09), (.20, .07), (.24, -.05), (.21, -.18), (.05, -.13), (0, -.10)], .022, "steel", M)
        m.plate([(0, .0), (-.05, .03), (-.15, -.01), (-.05, -.06)], .02, "rust", M)
        return b + d * .40
    return b


AIM_YAW, AIM_LOW = rad(35), rad(40)


def aimed(x, f, u, depth=0.0, z=1.40):
    """The model point of an archer's aim: x to his left, f in front, u above the shoulders. He aims side on, his trunk turned by
    AIM_YAW, and stands at ease with the bow lowered by AIM_LOW: the shooting clips turn and lift him by just that."""
    x, f = x * cos(AIM_YAW) + f * sin(AIM_YAW), f * cos(AIM_YAW) - x * sin(AIM_YAW)
    return V((x, depth - f * cos(AIM_LOW) - u * sin(AIM_LOW), z + u * cos(AIM_LOW) - f * sin(AIM_LOW)))


@held
def bow(m, grip, h=1.2, bulge=.18, mat_="wood", d=(0, -1, 0), up=(0, 0, 1), arrow=False):
    """Bow held at grip, shooting along d, its limbs bent that way; the string's middle is a part of its own (Model.cord), as is
    the arrow on it. Returns the string's middle."""
    g, d, up = V(grip), V(d), V(up)
    b = .117  # string to grip, the same for every bow: one set of clips draws them all
    nock = g - d * b + up * .05
    m.limb(g - up * .08, g + up * .08, .028, .028, "leather")
    for s in (1, -1):
        mt, tip = g + up * s * h / 4 - d * bulge * .1, g + up * s * h / 2 - d * b
        m.limb(g + up * s * .08, mt, .022, .018, mat_)
        m.limb(mt, tip, .018, .010, mat_)
        m.cord(tip, nock, .009, "bone")
    if arrow:
        with m.loose(LOAD):
            m.limb(nock, nock + d * .74, .010, .010, "wood", n=3)
            m.limb(nock + d * .74, nock + d * .84, .024, 0, "steel", n=4, wide=(1, .4))
            m.limb(nock + d * .03, nock + d * .17, .032, .018, "bone", n=4, wide=(.45, 1))
    return nock


def archer_arms(m, left, right, h, bulge, mat_="wood", r=.048):
    """A shooter's arms with the bow at ease, an arrow on the string and the hand at it. left and right are (sleeve, forearm, glove)."""
    d, up = aimed(0, 1, 0) - aimed(0, 0, 0), aimed(0, 0, 1) - aimed(0, 0, 0)
    g = arm(m, L, aimed(-.10, .56, .10), *left, r=r, hint=(.5, .2, -1))
    a = bow(m, g, h=h, bulge=bulge, mat_=mat_, d=d, up=up, arrow=True)
    h = arm(m, R, a - d * .02, *right, r=r, hint=(-1, .3, 0), l=(.32, .30), elbow=True)
    spare(m, h, .84)


def quiver(m, a, b, r=.055, arrows=3, mat_="leather"):
    a, b = V(a), V(b)
    m.limb(a, b, r * .8, r, mat_, n=6)
    d = (b - a).normalized()
    m.limb(b - d * .05, b + d * .012, r * 1.14, r * 1.14, "cloth_dark" if mat_ == "leather" else "leather", n=6)  # rim
    if a.y > .1 and b.z > 1.3:  # worn on the back: the strap runs over the shoulder and across the chest
        m.limb((-.17 if b.x < 0 else .17, -.02, 1.50), (.14 if b.x < 0 else -.14, -.165, 1.04), .028, .028, mat_, n=4, wide=(1, .4))
    for i in range(arrows):
        s = V(((i - 1) * .025, (i % 2) * .02, 0))
        m.limb(b + s - d * .02, b + s + d * .24, .008, .008, "wood", n=3)
        for w in ((.034, .010), (.010, .034)):  # the feathers stand on top, narrow towards the head down in the quiver (.010: clear of the shaft's faces)
            m.limb(b + s + d * .08, b + s + d * .21, .25, 1, "bone", n=4, wide=w)


@held
def sword(m, grip, d, blade=.75, mat_="steel"):
    """Short sword with the grip at the pommel end; d points along the blade."""
    g, d = V(grip), V(d).normalized()
    m.limb(g, g + d * .10, .02, .02, "leather", n=4)
    m.limb(g + d * .10 - V((.07, 0, 0)), g + d * .10 + V((.07, 0, 0)), .016, .016, "steel", n=4)
    if VARIANT:
        m.varied = True
        blade *= 1.15 if VARIANT == 1 else .85  # a longer or a shorter, rustier blade
        mat_ = mat_ if VARIANT == 1 else "rust"
    m.limb(g + d * .11, g + d * (.11 + blade), 1, .75, mat_, wide=(.032, .010))
    m.limb(g + d * (.11 + blade), g + d * (.11 + blade + .12), .75, 0, mat_, wide=(.032, .010))


def great_blade(m, b, d, edge, length, tip, w, mat_):
    """A two-handed sword's blade from b along d, one edge towards `edge`."""
    M = Matrix.Translation(b) @ Matrix((edge, d.cross(edge).normalized(), d)).transposed().to_4x4()
    m.plate([(-w, 0), (w, 0), (w * .8, length), (0, length + tip), (-w * .8, length)], .016, mat_, M)


def side_arm(m, weapon, sleeve, forearm, glove, r=.05, right=(-.27, -.32, 1.20), left=(.24, -.34, 1.12), hip=True, sw=.25):
    """A shooter's own short weapon: in a loop on his belt (belt() first) while he shoots, in his fist when a foe reaches him (Model.gear), with his
    arms on guard. weapon(m, grip, drawn) builds it."""
    if hip:
        w, d, z = m.belt
        with m.gear("far"):
            m.box((w / 2 + .012, -.05, z), (.055, .075, .10), "leather")  # the loop
            weapon(m, V((w / 2 + .03, -.05, z)), False)
    with m.gear("near"):
        arm(m, L, left, sleeve, forearm, glove, r=r, sw=sw)
        weapon(m, arm(m, R, right, sleeve, forearm, glove, r=r, sw=sw), True)


def short_sword(mat_="steel", blade=.55):
    def build(m, g, drawn):
        if drawn:
            return sword(m, g, V((0, -.5, .87)), blade=blade, mat_=mat_)
        d = V((.05, .42, -.90)).normalized()  # sheathed: the guard just over the belt, the scabbard slants back past the thigh
        g = g - d * .15
        sword(m, g, d, blade=blade * .8, mat_=mat_)
        m.limb(g + d * .115, g + d * (.26 + blade * .8), 1, .7, "leather", n=6, wide=(.042, .022))  # wide the way the blade is
    return build


def short_axe(m, g, drawn):
    hatchet(m, g if drawn else g + V((0, .03, .08 - .48)))  # hung by its head: that rests on the belt loop, the haft hangs down


# ---------------------------------------------------------------- shared sub-builders: horse and rider seat
BARREL = [  # y, centre z, half width, half height; negative y is the chest (the horse faces -Y)
    (-.72, 1.20, .18, .26), (-.40, 1.15, .27, .33), (0.0, 1.13, .27, .32), (.55, 1.16, .27, .31), (.98, 1.19, .22, .27)]

HOUND_BODY = [(-.50, .72, .10, .17), (-.30, .72, .16, .25), (.05, .68, .14, .19), (.30, .68, .13, .16), (.55, .70, .14, .21), (.70, .68, .09, .15)]
HOUND_SPINE = (-.38, -.24, -.10, .04, .18, .32, .46)  # y of the spikes along a hound's back


def hound_back(y):
    """Height of a hound's back at y: its war-coat (over HOUND_BODY[1:5]), before it the bare body; a spike roots .025 below."""
    coat = HOUND_BODY[1][0] <= y <= HOUND_BODY[4][0]
    tops = [(yy, zc + .03 + rz * .95 if coat else zc + rz * .866) for yy, zc, rx, rz in HOUND_BODY]
    for (y0, z0), (y1, z1) in zip(tops, tops[1:]):
        if y0 <= y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return tops[-1][1]


def barrel_at(y):
    for (y0, *a), (y1, *b) in zip(BARREL, BARREL[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return [p + (q - p) * t for p, q in zip(a, b)]
    return list(BARREL[-1][1:] if y > 0 else BARREL[0][1:])


NECK_BASE = (0, -.62, 1.36)


def neck(m):
    """What a horse wears on its head and neck is built inside this: it nods with them (left on the body it floats off)."""
    return m.part(MOUNT_NECK, NECK_BASE)


def quad_legs(m, name, fore, hind, upper, lower, foot, n=6):
    """The four legs of the skeleton `name`, drawn along its bones: radii at the hip, knee and fetlock, and at the hip, stifle, hock and fetlock;
    foot(fetlock, toe, front) draws the hoof or paw."""
    m.skeleton = name
    sk = SKELETONS[name]
    at = {b: V((a[0], -a[2], a[1])) for b, a in zip(sk["bones"], sk["at"])}
    for i in range(4):
        front, side = i < 2, "lr"[i % 2]
        js = [at[("f" if front else "h") + c + side] for c in ("abcd" if front else "abcde")]
        rr = fore if front else hind
        with m.part(MOUNT_FL + i, js[0]):
            for k in range(len(js) - 2):
                m.limb(js[k], js[k + 1], rr[k], rr[k + 1] * (.96 if k else 1.0), lower if k == len(js) - 3 else upper, n=n)
            foot(js[-2], js[-1], front)


def hoof(m, fetlock, toe, mat_):
    m.limb(fetlock, toe + V((0, .02, .07)), .046, .054, mat_, n=6)
    m.limb(toe + V((0, .02, .075)), toe + V((0, 0, -.01)), .056, .070, mat_, n=6)


def paw(m, fetlock, toe, mat_, claw="bone", r=.04):
    m.limb(fetlock, toe + V((0, .02, .02)), r, r * 1.05, mat_, n=5)
    for k in (-1, 0, 1):
        m.limb(toe + V((k * r * .6, .03, .012)), toe + V((k * r * .8, -.05, -.005)), r * .42, 0, claw, n=3)


def horse(m, hide="hide", mane="cloth_dark", poll=(-1.05, 1.88), muzzle=(-1.40, 1.45), barrel_mats=None):
    """Horse body facing -Y, hooves at z = 0."""
    m.loft([ring_xz(y, zc, rx, rz, 6) for y, zc, rx, rz in BARREL], barrel_mats or [hide] * 4)
    nb, nk = V(NECK_BASE), V((0, poll[0] + .05, poll[1] - .08))
    with neck(m):  # neck, head, ears and mane nod together round the base of the neck
        m.limb(nb, nk, .17, .105, hide, n=6, wide=(.78, 1.15))
        hd, mz = V((0, poll[0], poll[1])), V((0, muzzle[0], muzzle[1]))
        m.limb(hd + V((0, .04, .03)), mz, .105, .06, hide, n=4)
        dm = (mz - hd).normalized()
        m.limb(mz - dm * .10, mz + dm * .04, .074, .066, "cloth_dark", n=4)  # muzzle
        for sx in (L, R):
            m.limb(hd + V((sx * .07, .05, .02)), hd + V((sx * .09, .08, .20)), .035, 0, hide, n=3)  # ears
        # ragged mane along the top of the neck
        dn = V((nk.y - nb.y, nk.z - nb.z, 0))
        ln = dn.length
        dn /= ln
        up = V((-dn.y * -1, dn.x * -1, 0))  # perpendicular, pointing up and back
        if up.y < 0:
            up = -up
        def pt(t, h):
            return ((nb.y + dn.x * ln * t + up.x * h), (nb.z + dn.y * ln * t + up.y * h))
        poly = [pt(0, .0), pt(.0, .16), pt(.2, .30), pt(.32, .15), pt(.5, .32), pt(.66, .14), pt(.85, .27), pt(.97, .12), pt(.97, .0)]
        m.plate(poly, .06, mane, RZ)
    quad_legs(m, "horse", (.105, .064, .046), (.150, .100, .056, .046), hide, hide, lambda f, t, front: hoof(m, f, t, "mud"))
    with m.tail():
        m.limb((0, .93, 1.37), (0, 1.09, .92), .05, .09, mane, n=5)
        m.limb((0, 1.09, .92), (.02, 1.14, .45), .09, 0, mane, n=5)
    return 1.47


def barrel_cloth(m, mat_, y0, y1, k=1.12, n=8, drops=(.05, .22, .08, .27, .12, .20), mud="mud", steps=4):
    """Cloth wrapped round the horse's barrel (saddle cloth or barding) with a ragged hem and a mud band."""
    rings = []
    for i in range(steps):
        y = y0 + (y1 - y0) * i / (steps - 1)
        if i in (0, steps - 1):  # its ends lie over the horse's own end faces, not in them
            y += .012 if (i == 0) == (y0 > y1) else -.012
        zc, rx, rz = barrel_at(y)
        pts = ring_xz(y, zc, rx, rz, n, k)
        d = drops[i % len(drops)]
        pts = [p - V((0, 0, d * (1 if p.z < zc - .2 * rz else 0))) for p in pts]
        rings.append(pts)
    m.loft(rings, [mat_] * (steps - 1))


def seat(m, z0=.66, sx_leg=.34, foot_y=-.08, trousers="cloth_dark", boots="leather", r=.075):
    """Mounted legs, relative to a standing figure raised by z0, wrapped round the barrel."""
    for sx in (L, R):
        hip = V((sx * .11, .04, .92))
        knee = V((sx * (sx_leg + .03), -.20, .60))
        ank = V((sx * sx_leg, foot_y, .16))
        with m.part(LEG_L if sx == L else LEG_R, hip):
            m.limb(hip, knee, r * 1.15, r * .85, trousers)
            m.limb(knee, ank + V((0, 0, .26)), r * .85, r * .7, trousers)
            m.limb(ank + V((0, 0, .26)), ank, r * .95, r * .88, boots)
            m.box(ank + V((0, -.07, -.04)), (.12, .30, .10), "mud")
            m.box(ank + V((0, -.07, .02)), (.115, .26, .06), boots)
    m.box((0, .02, .86), (.31, .30, .12), "leather")  # saddle cantle



# ---------------------------------------------------------------- new parts (phase 7): crossbow, lantern, censer, ram
@held
def crossbow(m, butt, d, stock=.78, span=.34):
    """Crossbow with the butt at `butt`, aimed along d: wooden tiller, steel prod across the front, string, a bolt."""
    g, d = V(butt), V(d).normalized()
    f = g + d * stock
    side = d.cross(V((0, 0, 1))).normalized()
    m.limb(g, g + d * .20, .05, .04, "wood", n=4)
    m.limb(g + d * .18, f + d * .06, .032, .026, "wood", n=4, wide=(1, 1.5))
    for s in (1, -1):
        m.limb(f, f + side * s * span - d * .07, .024, .014, "steel", n=4)
    nut = g + d * .26 + V((0, 0, .04))
    for s in (1, -1):
        m.cord(f + side * s * span - d * .07, nut, .009, "bone")  # the string, spanned: a clip lets it go and pulls it back
    m.box(f + d * .06, (.07, .05, .06), "steel")  # stirrup
    with m.loose(LOAD):
        m.limb(nut, f + d * .14 + V((0, 0, .04)), .012, .012, "wood", n=3)  # bolt
        m.limb(f + d * .14 + V((0, 0, .04)), f + d * .22 + V((0, 0, .04)), .022, 0, "steel", n=4)


def lantern(m, top, s=1.0):
    """Lantern hanging on a short chain from `top`: roof, lit glass, base and four posts."""
    t = V(top)
    c = t - V((0, 0, .21 * s))
    m.limb(t, c + V((0, 0, .11 * s)), .006 * s, .006 * s, "steel", n=3)
    m.lathe([(.095 * s, 0), (.07 * s, .05 * s), (0, .10 * s)], 6, "steel", X(c + V((0, 0, .11 * s))))
    m.lathe([(.06 * s, 0), (.078 * s, .03 * s)], 6, "steel", X(c - V((0, 0, .125 * s))))
    m.blob(c, .066 * s, "lamp", n=6)
    for a in (.4, 1.97, 3.54, 5.11):
        p = V((.075 * s * cos(a), .075 * s * sin(a), 0))
        m.limb(c + p - V((0, 0, .11 * s)), c + p + V((0, 0, .115 * s)), .008 * s, .008 * s, "steel", n=3)


@held
def lantern_pole(m, hand, d, back=.9, front=1.25):
    """Pole through the hand with a crook at the top and a lantern hanging from it. Returns the lantern's top."""
    d = V(d).normalized()
    a, b = V(hand) - d * back, V(hand) + d * front
    m.limb(a, b, .024, .018, "wood", n=6)
    c = b + V((0, -.20, .03))
    m.limb(b, c, .017, .014, "wood", n=4)
    lantern(m, c, 1.0)
    return c


def censer(m, top, drop=.52, s=1.0):
    """Censer swinging on three chains from `top`: a steel bowl and a lid with a lit band of openwork."""
    t = V(top)
    c = t - V((0, 0, drop))
    for a in (0, 2.1, 4.2):
        m.limb(t, c + V((.06 * s * cos(a), .06 * s * sin(a), .07 * s)), .005, .005, "steel", n=3)
    m.lathe([(.035 * s, -.09 * s), (.08 * s, -.05 * s), (.09 * s, -.012 * s)], 8, "steel", X(c))
    m.lathe([(.092 * s, -.012 * s), (.092 * s, .016 * s)], 8, "lamp", X(c))
    m.lathe([(.09 * s, .016 * s), (.07 * s, .05 * s), (.03 * s, .085 * s), (0, .10 * s)], 8, "steel", X(c))


def wheel(m, c, r=.46, t=.12):
    """Cartwheel centred on c, axle along X: wood disc, steel tyre, hub and three crossing spokes on each face."""
    with m.part(WHEEL, c):  # turns round its axle (axle along X: the pivot is the wheel centre)
        M = X(c) @ Matrix.Rotation(pi / 2, 4, "Y")
        m.lathe([(r, -t / 2), (r, t / 2)], 10, "wood", M)
        m.lathe([(r * 1.05, -t * .3), (r * 1.05, t * .3)], 10, "steel", M)
        m.lathe([(r * .2, -t * .8), (r * .2, t * .8)], 6, "rust", M)
        for s in (1, -1):
            for ang in (0, 1.05, 2.1):
                m.box(V(c) + V((s * (t / 2 + .008), 0, 0)), (.022, .06, r * 1.8), "cloth_dark", rot=(ang, 0, 0))


# ---------------------------------------------------------------- the model registry
UNITS = {}


def unit(key, name, side):
    def deco(fn):
        UNITS[key] = (name, side, fn)
        return fn
    return deco


def build(key):
    name, side, fn = UNITS[key]
    m = Model(key, name, side)
    fn(m)
    return m.finish()


# ================================================================ the ten units
FOOT = 1.04  # foot troops: about 1.78 m to the top of the head, a grown man of the age


@unit("recruit", "Recruit", "player")
def recruit(m):
    m.scale = FOOT
    # a levy in a quilted linen jack with a wood-axe and no shield: the poorest troop on the field
    legs(m, trousers=("cloth", "cloth_dark"), boots=("leather", "cloth_dark"), stance=.15, fy=(-.10, .10), r=.068)
    padded_torso(m, bulk=.98)
    belt(m, "leather", w=.31, d=.21)
    skirt(m, "padded", .98, .60, .15, .11, flare=1.25)
    skirt(m, "team", 1.53, 1.27, .17, .12, flare=1.55, mud=None, jit=(0, .06, .02, .09, .0, .05, .08, .03))  # rag mantle
    head(m, 1.60)
    cap(m, 1.69, "padded")  # quilted arming cap
    # right fist holds the axe up, forearm bandaged; the left hand hangs empty by the knife on the belt
    hand = arm(m, R, (-.28, -.18, 1.12), "padded", "bone", "skin", r=.05)
    hatchet(m, hand)
    arm(m, L, (.27, -.06, .88), "padded", "cloth_dark", "skin", r=.05, hint=(0, .2, -1))
    m.limb((.16, -.15, .97), (.20, -.17, .76), .025, .012, "rust", wide=(1, .4))  # knife


@unit("spearman", "Spearman", "player")
def spearman(m):
    m.scale = FOOT
    legs(m, trousers=("cloth_dark", "cloth_dark"), shin=("steel", "cloth_dark"), boots=("leather", "leather"), stance=.17, fy=(-.12, .11))
    torso(m, ["mail", "mail", "mail"], bulk=1.05)
    skirt(m, "mail", 1.03, .72, .17, .125, n=6, flare=1.22, jit=(0, .05, .02, .07, .0, .06))
    tabard(m, "team", zt=1.46, zb=.56, w=.155)
    m.blob((0, -.15, 1.33), (.16, .04, .12), "steel", n=6)  # battered breastplate showing at the neck of the tabard
    belt(m, "leather", w=.35, d=.24)
    m.limb((0, 0, 1.47), (0, 0, 1.56), .15, .12, "mail")  # mail collar
    head(m, 1.62)
    kettle(m, 1.67, 1.08)
    m.blob((.31, .0, 1.47), (.15, .13, .09), "steel", n=6)  # one big pauldron, left only
    with wield(m, "spear", ("mail", "cloth_dark", "leather"), r=.054) as (g, d, edge):
        polearm(m, g, d, back=.75, front=2.0, head="spear")
    arm(m, L, (.25, -.24, 1.06), "mail", "steel", "leather", r=.054)
    shield_heater(m, (.29, -.33, 1.02), w=.25, h=.40)  # big kite-like heater, covers him from knee to chin


@unit("hunter", "Hunter", "player")
def hunter(m):
    m.scale = FOOT
    legs(m, trousers=("cloth_dark", "cloth_dark"), boots=("leather", "mud"), stance=.15, fy=(-.10, .12), r=.066)
    torso(m, ["leather", "leather", "leather"], bulk=.92)
    belt(m, "cloth_dark", w=.30, d=.20)
    skirt(m, "leather", 1.0, .66, .14, .10, flare=1.25, jit=(0, .08, .02, .06, .1, .01, .05, .09))
    skirt(m, "team", 1.52, 1.22, .17, .12, flare=1.6, mud=None, jit=(0, .1, .03, .12, .05, .09, .02, .07))  # mantle
    head(m, 1.60)
    hood(m, "cloth_dark", 1.62)
    quiver(m, (.12, .18, .78), (-.12, .19, 1.40), r=.055, arrows=4)
    with m.gear("far"):
        archer_arms(m, ("leather", "cloth_dark", "leather"), ("leather", "bone", "skin"), h=1.25, bulge=.20)
    m.blob((.14, -.13, .98), (.05, .045, .06), "bone", n=5)  # trophy skull on the belt
    side_arm(m, short_axe, "leather", "cloth_dark", "leather", r=.048)


@unit("archer", "Archer", "player")
def archer(m):
    m.scale = FOOT
    legs(m, trousers=("cloth_dark", "cloth"), shin=("cloth_dark", "leather"), boots=("leather", "leather"), stance=.17, fy=(-.11, .11))
    padded_torso(m, bulk=1.0)
    skirt(m, "padded", 1.04, .66, .17, .125, n=6, flare=1.22, mud="mud", jit=(0, .05, .1, .02, .07, .0))
    tabard(m, "team", zt=1.46, zb=.62, w=.15)
    belt(m, "leather", w=.34, d=.23)
    m.limb((0, 0, 1.44), (0, 0, 1.58), .17, .125, "mail", n=6)  # mail coif and collar
    head(m, 1.62)
    kettle(m, 1.71, .78)
    quiver(m, (.12, .18, .78), (-.12, .19, 1.40), r=.06, arrows=4)  # on the back, arrows over the right shoulder
    # longbow in the left hand, right hand drawing
    with m.gear("far"):
        archer_arms(m, ("padded", "leather", "leather"), ("padded", "leather", "skin"), h=1.70, bulge=.26, r=.05)
    m.blob((.30, -.02, 1.46), (.12, .11, .07), "steel", n=6)  # one pauldron
    side_arm(m, short_sword(), "padded", "leather", "leather")


@unit("hero", "Captain", "player")
def hero(m):
    m.scale = 1.08
    horse(m, "hide")  # on a warhorse since owner note 192; its look in pieces: hero_looks.py warhorse
    barrel_cloth(m, "team", .92, -.62, k=1.15, steps=8, drops=(.06, .24, .10, .28, .14, .26, .10, .18))
    with neck(m):
        m.limb((0, -1.10, 1.70), (0, -1.55, 1.50), .128, .078, "steel", n=4, wide=(.95, 1.0))
    m.box((0, .08, 1.55), (.36, .54, .10), "leather")
    with m.at((0, 0, .70)):
        seat(m, sx_leg=.40, foot_y=-.06, trousers="cloth_dark", boots="steel", r=.085)
        torso(m, ["mail", "steel", "steel"], bulk=1.22, d=.14)
        m.blob((0, -.12, 1.30), (.20, .06, .17), "steel", n=6)  # breastplate boss
        belt(m, "leather", w=.44, d=.28, z=.99)
        for i, x in enumerate((-.14, -.045, .045, .14)):  # tassets, uneven
            m.box((x, -.17, .87 - (i % 2) * .02), (.085, .02, .20 - (i % 2) * .04), "steel", rot=(-.35, 0, 0))
        m.blob((.37, 0, 1.46), (.20, .17, .13), "steel", n=6)          # huge left pauldron
        m.blob((.37, 0, 1.62), (.05, .05, .16), "rust", n=5, flat=.3)  # spike
        m.blob((-.34, 0, 1.46), (.12, .12, .09), "cloth_dark", n=5)   # right shoulder only mail and rag
        m.limb((0, 0, 1.47), (0, 0, 1.60), .20, .15, "steel", n=6)      # gorget
        head(m, 1.65)
        # battered great bascinet with a team-colour crest
        m.lathe([(.135, -.08), (.145, .05), (.12, .13), (0, .19)], 6, "steel", X((0, -.01, 1.66)))
        m.box((0, -.136, 1.64), (.15, .02, .03), "mud")
        m.plate([(-.17, 0), (.17, 0), (.19, .20), (.08, .26), (-.04, .19), (-.12, .29), (-.19, .14)], .035, "team", X((0, 0, 1.80)) @ RZ)
        m.blob((.05, -.11, 1.70), (.03, .03, .03), "rust", n=4)
        # heavy cloak over the back, hem in strips of unequal length
        zs = [(1.52, .30, .20, .05, 0), (1.10, .36, .29, .13, .03), (.97, .36, .32, .18, .08), (.90, .375, .39, .25, .15), (.86, .38, .42, .28, .20)]
        rings = []
        jit = (.12, .0, .2, .06, .26, .03, .15, .1, .22, .05)
        for z, rx, ry, cy, fall in reversed(zs):
            pts = crescent(0, cy, z, rx, ry, .045, rad(-12), rad(192), 5)
            pts = [p + V((0, 0, (jit[i % len(jit)] * .4 if z < .88 else 0) - fall * min(1.0, abs(p.x) / rx) ** 2)) for i, p in enumerate(pts)]  # its sides fall down the flanks
            rings.append(pts)
        m.loft(rings, ["mud"] + ["team"] * (len(rings) - 2))
        # the banner pole on his back and the banner itself
        m.limb((0, .30, .92), (0, .30, 3.55), .03, .026, "wood", n=6)
        m.limb((-.50, .30, 3.34), (.50, .30, 3.34), .018, .018, "wood", n=4)
        m.plate([(-.46, 3.31), (.46, 3.31), (.46, 2.30), (.31, 2.12), (.17, 2.33), (.0, 2.02), (-.13, 2.30), (-.30, 2.10), (-.46, 2.36)], .025, "team", X((0, .30, 0)))
        m.plate([(-.12, 2.9), (.12, 2.9), (.12, 2.65), (0, 2.55), (-.12, 2.65)], .03, "bone", X((0, .275, 0)))  # bone-white sigil
        m.blob((0, .30, 3.66), (.09, .08, .10), "bone", n=6)  # skull finial
        m.limb((0, .30, 3.55), (-.09, .27, 3.82), .02, 0, "bone", n=3)
        m.limb((0, .30, 3.55), (.10, .30, 3.78), .02, 0, "bone", n=3)
        m.box((0, -.01, 1.22), (.50, .36, .05), "leather", rot=(0, 0, .0))  # baldric strap
        # two-handed greatsword held upright before him
        with wield(m, "great", ("steel", "steel", "steel"), ("steel", "cloth_dark", "steel"), r=.06) as (h, d, edge):
            g = h - d * .26
            m.limb(g, g + d * .40, .022, .022, "leather", n=4)
            m.blob(g, .045, "rust", n=5)
            m.limb(g + d * .40 - edge * .17, g + d * .40 + edge * .17, .02, .02, "steel")
            b0 = g + d * .43
            great_blade(m, b0, d, edge, 1.30, .22, .045, "steel")
        # trophy skull on the belt
        m.blob((.23, -.16, .93), (.055, .05, .06), "bone", n=5)
        m.box((.23, -.175, .88), (.05, .03, .03), "bone")


def rider_upper(m, z0, mats, bulk=1.0):
    """Torso, head and shoulders raised by z0 onto the saddle."""
    torso(m, mats, bulk=bulk)
    head(m, 1.62)


@unit("squire", "Squire", "player")
def squire(m):
    saddle = horse(m, "hide")
    barrel_cloth(m, "team", .35, -.30, k=1.10, steps=4, drops=(.02, .16, .04, .12))
    m.box((0, .06, 1.52), (.30, .50, .08), "leather")  # saddle
    # reins to the bit
    with m.at((0, 0, .66)):
        seat(m, sx_leg=.34, foot_y=-.06)
        padded_torso(m, bulk=.96)
        skirt(m, "cloth_dark", 1.0, .78, .15, .11, flare=1.2, jit=(0, .05, .02, .07))
        belt(m, "leather", w=.31, d=.21)
        skirt(m, "team", 1.53, 1.26, .17, .12, flare=1.6, mud=None)
        head(m, 1.60)
        cap(m, 1.69, "leather")
        arm(m, L, (.12, -.50, 1.14), "padded", "cloth_dark", "leather", r=.048, hint=(0, .2, -1))
        hand = arm(m, R, (-.26, -.20, 1.16), "padded", "bone", "leather", r=.048)
        polearm(m, hand, V((0, -.94, .32)), back=.9, front=2.4, head="spear")
        m.blob((-.31, 0.0, 1.46), (.1, .1, .07), "leather", n=5)


@unit("rider", "Rider", "player")
def rider(m):
    horse(m, "hide")
    barrel_cloth(m, "team", .90, -.62, k=1.14, steps=7, drops=(.05, .22, .08, .27, .12, .20, .06))
    with neck(m):
        m.limb((0, -1.10, 1.70), (0, -1.55, 1.50), .125, .075, "steel", n=4, wide=(.95, 1.0))  # chanfron
        m.box((0, -.80, 1.76), (.20, .28, .10), "steel", rot=(-.5, 0, 0))                        # crinet plate
        m.plate([(-.04, 0), (.04, 0), (.06, .22), (-.02, .30)], .03, "team", X((0, -1.03, 1.90)) @ RZ)  # plume
    m.box((0, .08, 1.55), (.36, .52, .10), "leather")
    with m.at((0, 0, .70)):
        seat(m, sx_leg=.39, foot_y=-.06, trousers="cloth_dark", boots="steel")
        torso(m, ["mail", "steel", "steel"], bulk=1.12, d=.13)
        skirt(m, "team", 1.04, .72, .18, .13, flare=1.30)
        tabard(m, "team", zt=1.46, zb=.78, w=.17)
        belt(m, "leather", w=.36, d=.25)
        m.limb((0, 0, 1.47), (0, 0, 1.58), .17, .13, "steel", n=6)
        head(m, 1.62)
        # closed great helm with a visor slit and a dented crown
        m.lathe([(.14, -.10), (.15, .08), (.125, .15), (0, .19)], 6, "steel", X((0, -.01, 1.64)))
        m.box((0, -.15, 1.64), (.16, .02, .028), "mud")
        m.box((0, -.15, 1.58), (.03, .02, .12), "steel")
        m.blob((.35, 0, 1.47), (.17, .15, .11), "steel", n=6)  # one big pauldron
        arm(m, L, (.30, -.28, 1.20), "steel", "steel", "leather", r=.056)
        shield_heater(m, (.34, -.37, 1.14), w=.21, h=.32, yaw=-.35)
        hand = arm(m, R, (-.27, -.28, 1.20), "steel", "steel", "steel", r=.056)
        tip = polearm(m, hand, V((0, -.97, .10)), back=.8, front=2.9, head="spear")
        with m.carry(hand):
            m.plate([(0, .05), (.30, .14), (.20, .04), (.52, -.04), (.30, -.10), (0, -.05)], .02, "team", X(tip + V((0, .12, 0))) @ RZ)  # pennant


# ---------------------------------------------------------------- enemies
@unit("swarm", "Ghoul", "enemy")
def ghoul(m):
    # hunched and long-armed: weight on bent legs, torso pitched forward under a bony hump, head pushed out in front
    for sx, fy in ((L, -.14), (R, .08)):
        hip, ank = V((sx * .09, .12, .66)), V((sx * .13, fy, .06))
        kn, _ = ik(hip, ank, .36, .36, (0, -1, 0))
        with m.part(LEG_L if sx == L else LEG_R, hip):
            m.limb(hip, kn, .07, .05, "flesh_dead")
            m.limb(kn, ank, .05, .035, "flesh_dead")
            m.limb(ank, ank + V((sx * .02, -.14, -.05)), .045, 0, "bone", n=3)  # clawed foot
    m.loft([ring(0, .14, .64, .11, .09, 6), ring(0, .04, .84, .12, .09, 6), ring(0, -.12, 1.04, .18, .11, 6), ring(0, -.26, 1.10, .15, .09, 6)],
           ["rot", "bone", "flesh_dead"])
    m.blob((0, -.08, 1.09), (.17, .16, .13), "rot", n=6)                 # hump, grown into the shoulders
    m.blob((0, -.35, 1.01), (.085, .105, .09), "flesh_dead", n=5)    # head, low between the shoulders
    m.lathe([(.04, 0), (.03, .07)], 4, "bone", X((0, -.44, .95), (-.3, 0, 0), (1, 1.6, 1)))  # jaw
    skirt(m, "team", .78, .50, .11, .09, cy=.10, n=6, flare=1.3, mud=None, jit=(0, .12, .03, .09, .05, .1))  # rag loincloth
    m.limb((.15, -.22, 1.12), (-.12, .03, .74), .035, .035, "team", wide=(1, .4))  # rag sash across the chest
    for sx, hx in ((L, .27), (R, -.31)):
        sh = V((sx * .18, -.20, 1.05))
        el, hand = ik(sh, V((hx * 1.1, -.50, .52)), .32, .34, (sx * .9, .5, -.6))
        with m.part(ARM_L if sx == L else ARM_R, sh):
            m.limb(sh, el, .065, .045, "flesh_dead")
            m.limb(el, hand, .045, .032, "rot" if sx == L else "bone")
            m.box(hand, (.07, .09, .07), "flesh_dead")
            if sx == R:  # an axe held forward in a closed fist, the claws round its haft
                war_axe(m, hand, s=.82, lean=.9, iron="rust")
                d = V((0, -.9, 1)).normalized()
                n = V((0, -1, -.9)).normalized()
                for k in (-1, 0, 1):
                    p = hand + d * (k * .032)
                    m.limb(p + n * .05 + V((.045, 0, 0)), p + n * .055 - V((.02, 0, 0)), .017, .015, "bone", n=3)
                    m.limb(p + n * .055 - V((.02, 0, 0)), p - n * .02 - V((.055, 0, 0)), .015, 0, "bone", n=3)
                continue
            for k in (-1, 0, 1):
                m.limb(hand + V((k * .025, -.03, 0)), hand + V((k * .05 + sx * .01, -.17, -.07)), .02, 0, "bone", n=3)


@unit("charger", "Charger", "enemy")
def charger(m):
    # a dead warhorse run wild: lowered head, bone ribs, horns and tusks reaching forward, a skeleton still riding it
    horse(m, "flesh_dead", mane="cloth_dark", poll=(-1.12, 1.62), muzzle=(-1.62, 1.30),
          barrel_mats=["flesh_dead", "bone", "flesh_dead", "bone"])
    barrel_cloth(m, "team", .75, -.05, k=1.10, steps=5, drops=(.08, .30, .12, .36, .1))
    hb = V((0, -1.18, 1.52))
    with neck(m):
        for sx in (L, R):
            m.limb(hb + V((sx * .09, 0, .10)), hb + V((sx * .26, -.28, .20)), .065, .048, "bone")
            m.limb(hb + V((sx * .26, -.28, .20)), hb + V((sx * .16, -.95, .26)), .048, 0, "bone")
            m.limb(hb + V((sx * .07, -.40, -.12)), hb + V((sx * .10, -.82, -.34)), .04, 0, "bone", n=3)  # tusk
    for i, y in enumerate((-.35, .05, .45, .85)):  # spine spikes
        m.limb((0, y, 1.40), (0, y + .06, 1.62 + (i % 2) * .12), .05, 0, "bone", n=3)
    with m.at((0, -.20, .70)):  # the dead rider, hunched forward over the neck
        m.loft([ring(0, .05, 1.0, .15, .10, 6), ring(0, -.08, 1.25, .17, .11, 6), ring(0, -.22, 1.40, .14, .09, 6)], ["bone", "cloth_dark"])
        m.limb((0, -.20, 1.37), (0, -.34, 1.44), .055, .04, "bone", n=5)  # his neck
        m.blob((0, -.36, 1.44), (.08, .09, .10), "bone", n=6)
        m.box((0, -.43, 1.38), (.07, .05, .05), "bone")
        for sx in (L, R):
            m.limb((sx * .17, -.18, 1.36), (sx * .12, -.52, 1.10), .042, .034, "bone")
            m.limb((sx * .11, .0, .92), (sx * .22, -.18, .70), .05, .04, "bone")
        m.limb((-.10, -.52, 1.12), (-.10, -1.55, 1.22), .02, .018, "wood", n=6)
        m.limb((-.10, -1.55, 1.22), (-.10, -1.95, 1.25), .04, 0, "rust", wide=(1, .4))
        m.plate([(0, 0), (-.05, .05), (-.40, -.12), (-.22, 0), (-.44, -.24), (-.08, -.10)], .02, "team", X((-.10, -1.30, 1.21)) @ RZ)
        skirt(m, "team", 1.05, .55, .16, .11, cy=.12, n=6, flare=1.5, jit=(0, .12, .03, .2, .06, .15))  # tattered cape


@unit("shooter", "Hexer", "enemy")
def hexer(m):
    robe = "cloth_dark"
    # stooped robe: hem ring (ragged), waist, shoulders pitched forward
    n = 8
    jit = (0, .10, .03, .16, .05, .12, .0, .08)
    bot = [p + V((0, 0, jit[i])) for i, p in enumerate(ring(0, .02, .0, .30, .26, n))]
    mid = ring(0, .02, .14, .27, .23, n)
    top = ring(0, .0, .85, .17, .13, n)
    sh = ring(0, -.12, 1.28, .21, .13, n)
    nk = ring(0, -.22, 1.40, .09, .08, n)
    m.loft([bot, mid, top, sh, nk], ["mud", robe, robe, robe])
    m.box((0, -.16, 1.0), (.14, .02, .85), "team", rot=(.1, 0, 0))   # sash panel hanging down the front
    m.limb((-.14, -.16, 1.40), (.18, -.15, .96), .04, .04, "team", wide=(1, .4))
    skirt(m, "team", 1.41, 1.08, .20, .14, cy=-.12, n=8, flare=1.5, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))  # mantle
    # hood, deep and pointed, face a black hollow with a bone beak mask
    m.lathe([(.14, -.12), (.14, 0), (.10, .12), (0, .27)], 6, robe, X((0, -.30, 1.50), (-.45, 0, 0)))
    m.blob((0, -.37, 1.47), (.075, .06, .09), "mud", n=5)
    m.limb((0, -.40, 1.47), (0, -.57, 1.38), .04, 0, "bone", n=4)
    # staff in the right hand with a claw cage round the sickly glowing focus
    with m.part(ARM_R, V((-.20, -.15, 1.34))):
        hand = V((-.30, -.40, 1.0))
        el, hand = ik(V((-.20, -.15, 1.34)), hand, .30, .30, (-.5, .4, -1))
        m.limb(V((-.20, -.15, 1.34)), el, .05, .04, robe)
        m.limb(el, hand, .04, .035, "bone")
        m.box(hand, (.07, .07, .07), "bone")
        top = V((-.30, -.48, 2.45))
        m.limb((-.30, -.40, 0.0), top, .028, .022, "wood", n=6)
        for a in (0, 2.1, 4.2):
            m.limb(top, top + V((.10 * cos(a), .10 * sin(a), .22)), .025, 0, "bone", n=3)
        m.blob(top + V((0, 0, .11)), .10, "glow", n=6)
    # other hand open, a trophy skull hanging at the belt
    with m.part(ARM_L, V((.20, -.15, 1.34))):
        arm_sh = V((.20, -.15, 1.34))
        el2, h2 = ik(arm_sh, V((.30, -.52, 1.12)), .30, .30, (.5, .4, -1))
        m.limb(arm_sh, el2, .05, .04, robe)
        m.limb(el2, h2, .04, .03, "bone")
        m.limb(h2 - V((0, 0, .06)), h2 + V((0, 0, .10)), .018, .015, "wood", n=4)
        m.plate([(0, .10), (-.10, .14), (-.20, .08), (-.22, -.02), (-.16, .05), (-.08, .08)], .02, "rust", X(h2) @ RZ)  # sickle
    m.blob((.15, -.15, .88), (.05, .045, .055), "bone", n=5)


# ================================================================ the Humans' new types (phase 7)
@unit("swordsman", "Swordsman", "player")
def swordsman(m):
    m.scale = FOOT
    # sword and round shield: steel greaves, mail with a plate over the chest, the shield carries the team colour
    legs(m, trousers=("cloth_dark", "cloth_dark"), shin=("steel", "steel"), boots=("leather", "leather"), stance=.18, fy=(-.13, .11))
    torso(m, ["mail", "mail", "mail"], bulk=1.08)
    skirt(m, "mail", 1.03, .74, .17, .125, n=6, flare=1.22, jit=(0, .06, .02, .08, .01, .05))
    tabard(m, "team", zt=1.46, zb=.64, w=.15)
    m.blob((0, -.15, 1.32), (.15, .04, .12), "steel", n=6)  # breastplate showing at the neck of the tabard
    belt(m, "leather", w=.36, d=.24)
    m.limb((0, 0, 1.47), (0, 0, 1.56), .15, .12, "mail")
    head(m, 1.62)
    kettle(m, 1.67, 1.0)
    m.blob((-.31, 0, 1.47), (.13, .12, .08), "steel", n=6)  # right pauldron only (the left arm has the shield)
    hand = arm(m, R, (-.27, -.30, 1.20), "mail", "steel", "leather", r=.054)
    sword(m, hand, V((0, -.45, .90)), blade=.78)
    arm(m, L, (.28, -.30, 1.08), "mail", "leather", "leather", r=.054)
    shield_round(m, (.30, -.40, 1.08), r=.29, face="team", yaw=-.15, boss="steel")


@unit("halberdier", "Halberdier", "player")
def halberdier(m):
    m.scale = FOOT
    # the heavy foot: full steel over the chest, both pauldrons, a long hanging tabard and a halberd held in two hands
    legs(m, trousers=("cloth_dark", "cloth_dark"), shin=("steel", "steel"), boots=("steel", "leather"), stance=.18, fy=(-.13, .11), r=.08)
    torso(m, ["mail", "steel", "steel"], bulk=1.14, d=.13)
    skirt(m, "mail", 1.03, .72, .18, .13, n=6, flare=1.22, jit=(0, .05, .02, .07, .0, .06))
    tabard(m, "team", zt=1.47, zb=.50, w=.17)
    skirt(m, "team", 1.50, 1.30, .20, .14, n=8, flare=1.25, mud=None, jit=(0, .05, .02, .06, .0, .04, .03, .05))  # short mantle under the pauldrons
    belt(m, "leather", w=.38, d=.25)
    m.limb((0, 0, 1.47), (0, 0, 1.58), .17, .13, "steel", n=6)  # gorget
    head(m, 1.62)
    kettle(m, 1.68, 1.12)
    m.plate([(-.04, 0), (.04, 0), (.06, .20), (-.02, .27)], .03, "team", X((0, -.01, 1.87)) @ RZ)  # plume on the kettle
    for sx in (L, R):
        m.blob((sx * .32, 0, 1.47), (.15, .13, .09), "steel", n=6)
    with wield(m, "pole", ("mail", "steel", "steel"), ("mail", "steel", "steel"), r=.056) as (g, d, edge):
        polearm(m, g, d, back=.55, front=1.75, head="halberd", edge=edge)


@unit("crossbowman", "Crossbowman", "player")
def crossbowman(m):
    m.scale = FOOT
    # padded and mailed against return fire; a crossbow at the shoulder, bolts in a case on the hip
    legs(m, trousers=("cloth_dark", "cloth_dark"), shin=("leather", "leather"), boots=("leather", "leather"), stance=.17, fy=(-.11, .11))
    torso(m, ["leather", "mail", "mail"], bulk=1.06)
    skirt(m, "leather", 1.04, .68, .17, .125, n=6, flare=1.22, jit=(0, .05, .1, .02, .07, .0))
    tabard(m, "team", zt=1.46, zb=.66, w=.15)
    m.blob((0, -.15, 1.32), (.14, .04, .11), "steel", n=6)
    skirt(m, "team", 1.50, 1.28, .19, .13, n=8, flare=1.45, mud=None, jit=(0, .06, .02, .08, .0, .05, .03, .06))  # short shoulder cape
    belt(m, "leather", w=.35, d=.24)
    m.limb((0, 0, 1.44), (0, 0, 1.58), .17, .125, "mail", n=6)
    head(m, 1.62)
    kettle(m, 1.69, .86)
    quiver(m, (.20, .14, .78), (.14, .10, 1.10), r=.065, arrows=3)  # bolt case on the hip
    m.blob((.30, -.02, 1.46), (.12, .11, .07), "steel", n=6)
    with m.gear("far"):
        with wield(m, "crossbow", ("leather", "leather", "leather"), ("leather", "cloth_dark", "leather"), r=.05) as (g, d, edge):
            crossbow(m, g + V((0, .22, .05)), d)
        spare(m, g + d * .26, .42, r=.012)
    side_arm(m, short_axe, "leather", "cloth_dark", "leather")


@unit("longbowman", "Longbowman", "player")
def longbowman(m):
    m.scale = FOOT
    # a yeoman: leather jerkin, bare cap with a feather, a team mantle, a bow taller than he is, a sheaf of arrows
    legs(m, trousers=("cloth_dark", "cloth"), boots=("leather", "leather"), stance=.16, fy=(-.10, .12), r=.068)
    torso(m, ["leather", "leather", "leather"], bulk=.98)
    belt(m, "cloth_dark", w=.32, d=.22)
    skirt(m, "leather", 1.0, .64, .15, .11, flare=1.25, jit=(0, .08, .02, .06, .1, .01, .05, .09))
    skirt(m, "team", 1.53, 1.20, .18, .13, flare=1.65, mud=None, jit=(0, .1, .03, .12, .05, .09, .02, .07))  # mantle
    head(m, 1.61)
    cap(m, 1.70, "leather")
    m.limb((.06, -.01, 1.72), (.12, .10, 1.97), .016, 0, "bone", n=3)  # feather
    quiver(m, (.12, .18, .78), (-.12, .19, 1.40), r=.06, arrows=6)
    m.limb((.20, -.10, .93), (.22, -.14, .66), .03, .02, "leather")  # arrows sheaf on the hip
    with m.gear("far"):
        archer_arms(m, ("leather", "cloth_dark", "leather"), ("leather", "bone", "skin"), h=1.95, bulge=.30)
    side_arm(m, short_sword(), "leather", "cloth_dark", "leather", r=.048)


@unit("outrider", "Outrider", "player")
def outrider(m):
    # a light rider, hooded, a sabre up and a buckler on the rein arm, a team cloak streaming behind
    horse(m, "hide", poll=(-1.10, 1.80), muzzle=(-1.50, 1.38))
    barrel_cloth(m, "team", .55, -.45, k=1.09, steps=4, drops=(.02, .14, .04, .10))
    m.box((0, .06, 1.52), (.28, .46, .08), "leather")
    with m.at((0, 0, .66)):
        seat(m, sx_leg=.34, foot_y=-.06)
        torso(m, ["leather", "leather", "leather"], bulk=.92)
        skirt(m, "cloth_dark", 1.0, .78, .15, .11, flare=1.2, jit=(0, .05, .02, .07))
        belt(m, "leather", w=.30, d=.21)
        head(m, 1.60)
        hood(m, "cloth_dark", 1.62)
        flying_cloak(m, [(.02, 1.53), (.15, 1.40), (.27, 1.20), (.47, 1.05), (.74, .99), (.98, .90)], (.15, .21, .25, .28, .31, .32))
        hl = arm(m, L, (.14, -.52, 1.14), "leather", "cloth_dark", "leather", r=.046, hint=(0, .2, -1))
        shield_round(m, hl + V((.03, -.11, 0)), r=.15, face="team", yaw=-.3, boss="steel")  # the fist grips behind it, face outward
        hand = arm(m, R, (-.26, -.30, 1.30), "leather", "bone", "leather", r=.046)
        sword(m, hand, V((-.05, -.50, .75)), blade=.80)


@unit("knight", "Knight", "player")
def knight(m):
    m.scale = 1.05
    # a heavy lancer on an armoured horse: steel on the chest and face of the horse, team trapper behind, a tall plume
    horse(m, "hide")
    barrel_cloth(m, "team", .98, -.15, k=1.17, steps=6, drops=(.05, .24, .08, .28, .12, .22))
    barrel_cloth(m, "steel", -.20, -.66, k=1.17, steps=4, drops=(.0,))
    with neck(m):
        m.limb((0, -1.10, 1.70), (0, -1.55, 1.50), .13, .08, "steel", n=4, wide=(.95, 1.0))  # chanfron
        m.box((0, -.80, 1.78), (.22, .30, .12), "steel", rot=(-.5, 0, 0))  # crinet
        m.plate([(-.05, 0), (.05, 0), (.08, .30), (-.03, .42)], .035, "team", X((0, -1.03, 1.90)) @ RZ)  # horse plume
    m.box((0, .08, 1.55), (.36, .54, .10), "leather")
    with m.at((0, 0, .70)):
        seat(m, sx_leg=.40, foot_y=-.06, trousers="steel", boots="steel")
        torso(m, ["steel", "steel", "steel"], bulk=1.18, d=.135)
        skirt(m, "team", 1.04, .70, .19, .14, flare=1.30)
        tabard(m, "team", zt=1.46, zb=.76, w=.17)
        belt(m, "leather", w=.38, d=.26)
        m.limb((0, 0, 1.47), (0, 0, 1.58), .18, .14, "steel", n=6)
        head(m, 1.62)
        m.lathe([(.145, -.10), (.155, .08), (.13, .15), (0, .20)], 6, "steel", X((0, -.01, 1.64)))  # closed great helm
        m.box((0, -.155, 1.64), (.17, .02, .028), "mud")
        m.box((0, -.155, 1.58), (.03, .02, .12), "steel")
        m.plate([(-.05, 0), (.05, 0), (.07, .34), (-.02, .50), (-.09, .36)], .04, "team", X((0, -.01, 1.83)) @ RZ)  # tall plume
        for sx in (L, R):
            m.blob((sx * .37, 0, 1.47), (.17, .15, .11), "steel", n=6)
        arm(m, L, (.30, -.28, 1.20), "steel", "steel", "steel", r=.058)
        shield_heater(m, (.35, -.38, 1.12), w=.24, h=.38, yaw=-.35)
        hand = arm(m, R, (-.27, -.28, 1.20), "steel", "steel", "steel", r=.058)
        tip = polearm(m, hand, V((0, -.97, .10)), back=.8, front=3.2, head="spear")
        with m.carry(hand):
            m.plate([(0, .05), (.34, .15), (.22, .04), (.58, -.04), (.34, -.11), (0, -.06)], .02, "team", X(tip + V((0, .12, 0))) @ RZ)


@unit("lamp_sister", "Lamp Sister", "player")
def lamp_sister(m):
    m.scale = FOOT * .97
    # a sister of the lamp in a plain wool robe, her veil and mantle in the band's colour, a lantern on a pole
    jit = (0, .10, .03, .16, .05, .12, .0, .08)
    n = 8
    bot = [p + V((0, 0, jit[i])) for i, p in enumerate(ring(0, .02, .0, .30, .25, n))]
    m.loft([bot, ring(0, .02, .14, .27, .22, n), ring(0, 0, .95, .15, .11, n), ring(0, 0, 1.30, .19, .12, n), ring(0, -.01, 1.47, .10, .09, n)],
           ["mud", "cloth", "cloth", "cloth"])
    m.box((0, -.145, .80), (.15, .02, .70), "team", rot=(.05, 0, 0))  # front panel
    m.box((0, 0, 1.0), (.30, .22, .06), "leather")  # belt
    skirt(m, "team", 1.49, 1.12, .20, .14, n=8, flare=1.45, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))  # mantle
    head(m, 1.60)
    hood(m, "team", 1.62)
    d = V((0, -.06, 1)).normalized()
    hand = arm(m, R, (-.27, -.32, 1.12), "cloth", "cloth", "skin", r=.046)
    lantern_pole(m, hand, d, back=.95, front=1.30)
    arm(m, L, (.24, -.42, 1.24), "cloth", "cloth", "skin", r=.046, hint=(0, .3, -1))  # open hand
    m.box((.14, -.16, .96), (.12, .04, .16), "leather")  # prayer book at the belt
    m.limb((-.14, -.135, 1.04), (-.10, -.145, .86), .02, .015, "bone", n=3)  # beads


@unit("chaplain", "Lantern Chaplain", "player")
def chaplain(m):
    m.scale = FOOT * 1.02
    # a chaplain: dark cassock, mail and a steel cap, a long team surcoat, a censer swung on chains, a book
    legs(m, trousers=("cloth_dark", "cloth_dark"), boots=("leather", "leather"), stance=.13, fy=(-.078, .078), bone=.412)
    torso(m, ["cloth_dark", "mail", "mail"], bulk=1.10)
    skirt(m, "cloth_dark", 1.02, .12, .17, .13, n=8, flare=1.5, jit=(0, .08, .02, .1, .04, .09, .0, .06))
    tabard(m, "team", zt=1.47, zb=.34, w=.17)
    belt(m, "leather", w=.36, d=.25)
    skirt(m, "team", 1.50, 1.24, .20, .14, n=8, flare=1.4, mud=None, jit=(0, .06, .02, .08, .0, .05, .03, .06))  # pilgrim cape
    m.limb((0, 0, 1.47), (0, 0, 1.60), .17, .13, "mail", n=6)  # coif
    head(m, 1.62)
    m.lathe([(.125, -.04), (.13, .03), (.09, .10), (0, .13)], 6, "steel", X((0, -.01, 1.65)))  # skullcap
    m.blob((.30, 0, 1.46), (.13, .12, .08), "steel", n=6)
    hand = arm(m, R, (-.30, -.36, 1.12), "cloth_dark", "mail", "leather", r=.054)
    with m.carry(hand):
        censer(m, hand + V((0, -.02, .10)), drop=.56)
    arm(m, L, (.10, -.28, 1.16), "cloth_dark", "mail", "leather", r=.054, hint=(0, .3, -1))
    with m.carry(V((.10, -.28, 1.16))):
        m.box((.10, -.34, 1.18), (.17, .05, .22), "leather", rot=(.2, 0, 0))  # book held to the chest
        m.box((.10, -.37, 1.18), (.03, .02, .20), "steel")


def ram_crew(m, off):
    """One of the crew: a foot soldier in a padded jack and cap, leaning on the push bar behind the ram."""
    with m.at(off):
        legs(m, trousers=("cloth_dark", "cloth"), boots=("leather", "leather"), stance=.17, fy=(-.16, .08), r=.068)
        padded_torso(m, bulk=1.0)
        skirt(m, "padded", .98, .62, .16, .12, flare=1.25)
        tabard(m, "team", zt=1.46, zb=.70, w=.15)
        head(m, 1.60)
        cap(m, 1.69, "padded")
        arm(m, R, (-.26, -.40, 1.06), "padded", "cloth_dark", "leather", r=.05)
        arm(m, L, (.26, -.40, 1.06), "padded", "cloth_dark", "leather", r=.05)


@unit("ram", "Ram", "player")
def ram(m):
    # a battering ram under a roofed shed on four wheels: the roof wears the band's colour, a crew of two pushes it
    for sx in (L, R):
        m.box((sx * .80, .10, .70), (.16, 4.3, .18), "wood")                # skids
        for y in (-1.3, 1.2):
            wheel(m, (sx * 1.02, y, .46))
            m.box((sx * .84, y, .55), (.18, .5, .12), "wood")                # axle beds
        for y in (-1.5, -.2, 1.0):
            m.box((sx * .86, y, 1.37), (.10, .10, 1.34), "wood")             # posts
            m.box((sx * .90, y, 1.05), (.04, 1.1, .46), "cloth_dark")        # plank screens low on the sides
    for y in (-1.3, 1.2):
        m.limb((-1.02, y, .46), (1.02, y, .46), .05, .05, "rust", n=6)       # axles
    for y in (-1.8, -.6, .6, 1.8):
        m.box((0, y, .70), (1.7, .14, .12), "wood")                          # floor beams
    m.box((0, 2.15, 1.06), (1.7, .10, .10), "wood")                          # push bar
    for sx in (L, R):
        m.box((sx * .80, 2.15, .90), (.12, .12, .42), "wood")                # its uprights, on the ends of the skids
        m.limb((sx * .80, 2.12, 1.02), (sx * .80, 1.72, .74), .04, .04, "wood", n=4)  # and a brace
    # gabled roof: team-coloured hide on the slopes, ribs of wood over it
    rise, run = .55, 1.15
    ang = math.atan2(rise, run)
    ln = sqrt(run * run + rise * rise)
    for sx in (L, R):
        c = (sx * run / 2, -.10, 1.83 + rise / 2 + .03)
        m.box(c, (ln, 3.5, .07), "team", rot=(0, sx * ang, 0))
        for y in (-1.7, -.9, -.1, .7, 1.5):
            m.box((c[0], y, c[2] + .05), (ln, .07, .06), "wood", rot=(0, sx * ang, 0))
    m.limb((0, -1.87, 2.40), (0, 1.67, 2.40), .06, .06, "wood", n=4)         # ridge
    for y in (-1.85, 1.65):
        m.plate([(-run, 1.83), (run, 1.83), (0, 2.38)], .05, "wood", X((0, y, 0)))
    # the beam on chains, an iron-shod ram's head and bands of rust
    with m.part(ENGINE_ARM, (0, -.2, 2.30)):  # the beam hangs on its chains and swings forward about their hangers
        for y in (-.9, .5):
            for sx in (L, R):
                m.limb((sx * .06, y, 2.38), (sx * .10, y, 1.50), .012, .012, "steel", n=3)
        m.limb((0, 1.30, 1.38), (0, -2.35, 1.38), .17, .16, "wood", n=6)
        for y in (-1.9, -.6, .6):
            m.limb((0, y + .06, 1.38), (0, y - .06, 1.38), .185, .185, "rust", n=6)
        m.limb((0, -2.30, 1.38), (0, -2.52, 1.38), .20, .20, "steel", n=6)
        m.limb((0, -2.50, 1.38), (0, -2.84, 1.38), .18, .09, "steel", n=6)
        for sx in (L, R):  # curling horns
            m.limb((sx * .14, -2.52, 1.50), (sx * .30, -2.64, 1.58), .045, .035, "steel", n=4)
            m.limb((sx * .30, -2.64, 1.58), (sx * .31, -2.82, 1.38), .035, 0, "steel", n=4)
    ram_crew(m, (-.42, 2.55, 0))
    ram_crew(m, (.42, 2.55, 0))


# ================================================================ export and preview
def without_near(ob):
    """Takes the hand to hand gear out of a model that no unit shader draws (<key>.glb: portraits, previews)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    tag = bm.verts.layers.float["flame"]
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[tag] == NEAR], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def export_glb(ob, side):
    """Exports one object; the side's team material is called 'team' for the file."""
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    swap = side == "enemy" and "team_red" in _mats
    if swap:
        if "team" in _mats:  # absent when only enemy units are built (--only swarm)
            _mats["team"].name = "team_player"
        _mats["team_red"].name = "team"
    path = os.path.join(model_dir(ob.get("key")), ob.get("key") + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True)
    if swap:
        _mats["team_red"].name = "team_red"
        if "team" in _mats:
            _mats["team"].name = "team"
    return path


METALS = ("steel", "mail", "rust")
DIRT_TOP = .65  # metres: mud splashes rise this high


def _hash(i, k):
    """Deterministic 0..1 noise per face, so the same script gives the same models."""
    x = math.sin(i * 12.9898 + k * 78.233) * 43758.5453
    return x - math.floor(x)


def weathered(me, mats):
    """Per-corner colour with wear: faces of one part differ a little (stains; on metal dents catching the light and
    rust spots), undersides are darker, and mud rises from the ground. Team faces carry the dirt in rgb with alpha
    below 1, so the game's mix(rgb, side colour, alpha) shows a stained, mud-hemmed tabard in any side colour."""
    dirt_c, rust_c = lin(PALETTE["mud"][0]), lin(PALETTE["rust"][0])
    out = []
    for p in me.polygons:
        name = mats[p.material_index].name
        team = name in ("team", "team_red")
        base = list(mats[p.material_index].diffuse_color[:3])
        metal = name in METALS
        f = 1 + (.36 if metal else .18) * (_hash(p.index, 1) - .5)
        if metal and name != "rust" and _hash(p.index, 2) < .16:
            base = [b + (r - b) * .55 for b, r in zip(base, rust_c)]
        if p.normal.z < -.5:
            f *= .72
        elif p.normal.z > .6:  # sun-bleached and rubbed on top, so shoulders and helmets read from above
            f *= 1.12
        corners = []
        for vi in p.vertices:
            z = me.vertices[vi].co.z
            d = max(0.0, min(1.0, (DIRT_TOP - z) / DIRT_TOP)) ** 1.3 * .6
            if team:
                corners.append((*dirt_c, max(.45, 1 - .6 * d - .14 * _hash(p.index, 3))))
            else:
                corners.append((*[(b * f) * (1 - d) + dc * d for b, dc in zip(base, dirt_c)], 0.0))
        out.append(corners)
    return out


def single_surface(ob, name, boned=False):
    """The object `name`: ob as one surface, material colours baked to vertex colour with wear (see weathered); alpha
    is 0 on every face that is not team/team_red and between .45 and 1 on those that are. boned: a piece of a figure with a
    skeleton carries the layer of the bones even if none moves it, for the shader reads a missing one as "bone 0 moves this"."""
    me = ob.data.copy()
    cols = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    for p, corners in zip(me.polygons, weathered(me, ob.data.materials)):
        for li, c in zip(p.loop_indices, corners):
            cols.data[li].color = c
    # part tags (see the docstring): UV0 = (part id, 0), UV1 = (pivot height, pivot depth) in Godot axes (Y up, +Z forward = -Y here);
    # the glTF exporter writes v as 1 - v, so v is written flipped to come out as asked
    at = me.attributes
    uv0, uv1 = me.uv_layers.new(name="part"), me.uv_layers.new(name="pivot")
    for p in me.polygons:
        for li, vi in zip(p.loop_indices, p.vertices):
            fl = at["flame"].data[vi].value
            uv0.data[li].uv = (at["part"].data[vi].value, 1.0 - {FAR: .25, NEAR: .4}.get(fl, fl))
            uv1.data[li].uv = (at["piv_z"].data[vi].value, 1.0 + at["piv_y"].data[vi].value)
    grip = [[d.value for d in at["grip_" + c].data] for c in "xyzts"]
    bones = [[d.value for d in at["bone_" + c].data] for c in "abuw"]
    boned = boned or any(bones[3])
    if any(any(g) for g in grip) or boned:  # only the few models with a sling, a javelin, a centaur's trunk or bones carry these two layers
        uv2, uv3 = me.uv_layers.new(name="grip"), me.uv_layers.new(name="trunk")
        half = any(grip[3])  # a centaur: what is not of the man's half must not turn with it
        for q in me.polygons:
            for li, vi in zip(q.loop_indices, q.vertices):
                x, y, z, t, sh = (g[vi] for g in grip)
                uv2.data[li].uv = (x, 1.0 - z)
                uv3.data[li].uv = (-y, 1.0 - (10.0 + sh if sh else 2.0 - t if t or not half else -1.0))
    if boned:  # an animal: CUSTOM1 of the game, see to_bones
        uv4, uv5 = me.uv_layers.new(name="bones"), me.uv_layers.new(name="shares")
        for q in me.polygons:
            for li, vi in zip(q.loop_indices, q.vertices):
                a, b, u, w = (g[vi] for g in bones)
                uv4.data[li].uv = (a, 1.0 - b)
                uv5.data[li].uv = (u, 1.0 - w)
    me.materials.clear()
    flat = bpy.data.materials.new("surface")
    me.materials.append(flat)
    for q in me.polygons:
        q.material_index = 0
    ss = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ss)
    return ss


def export_surfaces(objects, path):
    """Exports what single_surface made, as one file."""
    bpy.ops.object.select_all(action="DESELECT")
    for ss in objects:
        ss.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_vertex_color="ACTIVE", export_active_vertex_color_when_no_material=True)
    return path


def export_single_surface(ob):
    name = ob.get("key") + "_ss"
    return export_surfaces([single_surface(ob, name)], os.path.join(model_dir(ob.get("key")), name + ".glb"))


def setup_scene(samples, res):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    use_gpu(scene)
    scene.cycles.samples = samples
    scene.render.resolution_x, scene.render.resolution_y = res
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    ground = bpy.context.active_object
    g = bpy.data.materials.new("ground")
    g.diffuse_color = (*lin("#3a2f23"), 1)
    g.use_nodes = True
    for n in g.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Base Color"].default_value = (*lin("#3a2f23"), 1)
            n.inputs["Roughness"].default_value = 1.0
    ground.data.materials.append(g)
    bpy.ops.object.light_add(type="SUN", location=(4, -6, 10), rotation=(rad(50), 0, rad(35)))
    bpy.context.active_object.data.energy = 5.0
    world = bpy.data.worlds.new("overcast")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.32, 0.35, 0.40, 1.0)
    bg.inputs[1].default_value = 1.4
    return ground


def shoot(path, loc, target, lens):
    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.active_object
    cam.data.lens = lens
    cam.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print("RENDERED", path)


def previews(objs, args):
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    scene = bpy.context.scene
    ground = setup_scene(args.samples, (1100, 800))
    # one close three-quarter picture per model
    for key, ob in objs.items():
        for o in objs.values():
            o.hide_render = o is not ob
        # frame the body, not the long weapon: ignore the outer few percent of vertices on every axis
        vs = [ob.matrix_world @ v.co for v in ob.data.vertices]

        def span(i):
            a = sorted(v[i] for v in vs)
            return a[int(len(a) * .04)], a[int(len(a) * .96)]
        (x0, x1), (y0, y1), (z0, z1) = span(0), span(1), span(2)
        c = V(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        dist = max(x1 - x0, y1 - y0, z1 - z0) * 2.4 + .4
        scene.render.resolution_x, scene.render.resolution_y = 1100, 800
        shoot(os.path.join(PREVIEW_DIR, key + "_close.png"), c + V((.6, -.8, .30)).normalized() * dist, c, 50)
        if args.extra_views:
            shoot(os.path.join(PREVIEW_DIR, key + "_side.png"), c + V((1, 0, .12)).normalized() * dist, c, 50)
            shoot(os.path.join(PREVIEW_DIR, key + "_top.png"), c + V((0, -.45, 1)).normalized() * dist, c, 50)
    # the roster as the game camera sees it: pitched 55 degrees down, all ten side by side plus two blocks of nine
    for o in objs.values():
        o.hide_render = False
    order = [k for k in UNITS if k in objs]
    x = 0.0
    spots = []
    for k in order:
        w = 1.9 if k not in ("squire", "rider", "charger", "outrider", "knight") else 2.8
        w = 6.0 if k in ("ram", "mangonel") else w
        spots.append((k, x + w / 2))
        x += w
    mid = x / 2
    yaw = rad(32)
    for k, px in spots:
        objs[k].location = (px - mid, 2.2, 0)
        objs[k].rotation_euler.z = yaw
    if "spearman" in objs and "swarm" in objs:
        for name, bx in (("spearman", -mid * .45), ("swarm", mid * .40)):
            for r in range(3):
                for c in range(3):
                    d = objs[name].copy()
                    sp = 1.15 if name == "spearman" else .85
                    d.location = (bx + (c - 1) * sp, -3.2 + r * sp, 0)
                    d.rotation_euler.z = yaw
                    scene.collection.objects.link(d)
    scene.render.resolution_x, scene.render.resolution_y = 1900, 760
    pitch = rad(55)
    loc = V((0, -cos(pitch), sin(pitch))) * (mid * 2 * 1.02 + 2)
    shoot(os.path.join(PREVIEW_DIR, "roster_above.png"), loc, V((0, 0, 0)), 38)
    for o in scene.objects:  # the same field seen from behind, as the player's own army is in the game
        if o.type == "MESH" and o is not ground:
            o.rotation_euler.z += pi
            o.location.x, o.location.y = -o.location.x, -o.location.y
    shoot(os.path.join(PREVIEW_DIR, "roster_above_back.png"), loc, V((0, 0, 0)), 38)


# ================================================================ the Dead's new units (phase 7)
def candle(m, base, h=.5, r=.04, flame=True):
    """A tallow candle standing at base, wax drips down its side and a sickly flame on the wick."""
    b = V(base)
    m.limb(b, b + V((0, 0, h)), r, r * .9, "bone", n=6)
    for a, f in ((0, .55), (2.4, .8), (4.4, .4)):
        p = b + V((r * .85 * cos(a), r * .85 * sin(a), h * f))
        m.limb(p, p - V((0, 0, .07)), .014, .006, "bone", n=3)
    if flame:
        with m.flame(b.z + h):
            m.blob(b + V((0, 0, h + .07)), (r * 1.1, r * 1.1, .085), "glow", n=5)


def rot_censer(m, c, r=.085):
    """A rusted censer ball (two halves with a band between) hanging at c."""
    c = V(c)
    m.blob(c, r, "rust", n=6, flat=.6)
    m.limb(c - V((r * 1.05, 0, 0)), c + V((r * 1.05, 0, 0)), .02, .02, "mud", n=4)
    m.limb(c + V((0, 0, r * .8)), c + V((0, 0, r * 1.3)), .03, .015, "rust", n=4)


@held
def shovel(m, hand, d, back=.5, front=1.1):
    """A grave-digger's spade: wood haft with a T grip, a flat rusted blade at the front end. Returns the blade tip."""
    d = V(d).normalized()
    a, b = V(hand) - d * back, V(hand) + d * front
    m.limb(a, b, .022, .02, "wood", n=6)
    m.limb(a - V((.09, 0, 0)), a + V((.09, 0, 0)), .02, .02, "wood", n=4)  # T grip
    m.limb(b - d * .06, b + d * .24, .095, .08, "rust", wide=(1, .16))
    m.limb(b + d * .24, b + d * .31, .08, 0, "rust", wide=(1, .16))
    return b + d * .31


@unit("ossuary_guard", "Ossuary Guard", "enemy")
def ossuary_guard(m):
    m.scale = FOOT
    # a dead sentinel in rusted mail with the ribs showing through, a skull under a pitted kettle, a bone-boss shield
    legs(m, trousers=("rot", "rot"), shin=("bone", "rust"), boots=("rust", "mud"), stance=.17, fy=(-.12, .11))
    torso(m, ["mail", "rust", "mail"], bulk=1.04)
    for i, z in enumerate((1.06, 1.15, 1.24)):  # ribs through a tear in the mail
        m.box((.03 - i * .01, -.125, z), (.20 - i * .02, .03, .035), "bone")
    skirt(m, "rust", 1.03, .70, .17, .125, n=6, flare=1.22, jit=(0, .09, .03, .12, .0, .08))
    tabard(m, "team", zt=1.46, zb=.58, w=.15)
    belt(m, "leather", w=.35, d=.24)
    m.limb((0, 0, 1.47), (0, 0, 1.56), .15, .12, "mail")
    head(m, 1.62, "bone")
    m.box((0, -.095, 1.59), (.10, .02, .03), "mud")  # eye sockets
    kettle(m, 1.67, 1.0, "rust", "rust")
    m.blob((.31, .0, 1.47), (.15, .13, .09), "rust", n=6)  # pauldron
    hand = arm(m, R, (-.27, -.20, 1.12), "mail", "bone", "rust", r=.054)
    sword(m, hand + V((0, .02, -.06)), V((0, -.45, .88)), blade=.78, mat_="rust")
    arm(m, L, (.25, -.26, 1.06), "mail", "rot", "bone", r=.054)
    shield_heater(m, (.29, -.34, 1.02), w=.28, h=.44, rim="rust")
    with m.carry(V((.25, -.26, 1.06))):
        m.blob((.29, -.40, 1.10), (.055, .04, .065), "bone", n=5)  # a skull nailed to the shield face


@unit("gravebow", "Gravebow", "enemy")
def gravebow(m):
    m.scale = FOOT
    # a long-dead archer: a rag-wrapped skeleton in a mail coif with a tall bone-limbed bow and a quiver of grave-feathered arrows
    legs(m, trousers=("cloth_dark", "rot"), shin=("bone", "cloth_dark"), boots=("mud", "leather"), stance=.16, fy=(-.11, .11), r=.066)
    torso(m, ["leather", "mail", "rot"], bulk=.95)
    skirt(m, "cloth_dark", 1.02, .66, .15, .11, n=6, flare=1.25, jit=(0, .1, .02, .14, .05, .0))
    skirt(m, "team", 1.52, 1.22, .17, .12, flare=1.6, mud=None, jit=(0, .1, .03, .12, .05, .09, .02, .07))  # mantle
    belt(m, "cloth_dark", w=.31, d=.21)
    m.limb((0, 0, 1.44), (0, 0, 1.58), .16, .12, "mail", n=6)  # coif
    head(m, 1.62, "bone")
    m.box((0, -.095, 1.59), (.10, .02, .03), "mud")
    cap(m, 1.69, "mail", .95)
    quiver(m, (.12, .18, .78), (-.12, .19, 1.40), r=.06, arrows=5)
    with m.gear("far"):
        archer_arms(m, ("leather", "bone", "bone"), ("leather", "bone", "bone"), h=1.80, bulge=.28, mat_="bone", r=.046)
    m.blob((.14, -.15, .98), (.05, .045, .06), "bone", n=5)  # trophy skull on the belt
    side_arm(m, short_sword("rust"), "leather", "bone", "bone", r=.046)


@unit("barrow_rider", "Barrow Rider", "enemy")
def barrow_rider(m):
    # a dead knight on a rotting warhorse: rust plate and ragged barding, a bone-antlered great helm, a pennoned lance
    horse(m, "flesh_dead", mane="cloth_dark", barrel_mats=["flesh_dead", "bone", "flesh_dead", "bone"])
    barrel_cloth(m, "team", .90, -.62, k=1.14, steps=7, drops=(.05, .22, .08, .27, .12, .20, .06))
    with neck(m):
        m.limb((0, -1.10, 1.70), (0, -1.55, 1.50), .125, .075, "rust", n=4, wide=(.95, 1.0))  # chanfron
        m.box((0, -.80, 1.76), (.20, .28, .10), "rust", rot=(-.5, 0, 0))                       # crinet plate
        for sx in (L, R):  # horse horns
            m.limb((sx * .07, -1.08, 1.90), (sx * .18, -1.12, 2.12), .035, 0, "bone", n=3)
    m.box((0, .08, 1.55), (.36, .52, .10), "leather")
    with m.at((0, 0, .70)):
        seat(m, sx_leg=.39, foot_y=-.06, trousers="rot", boots="rust")
        torso(m, ["mail", "rust", "rust"], bulk=1.12, d=.13)
        for i, z in enumerate((1.12, 1.20)):  # ribs through the plate
            m.box((0, -.135, z), (.18, .03, .035), "bone")
        skirt(m, "rust", 1.04, .74, .18, .13, flare=1.30)
        tabard(m, "team", zt=1.46, zb=.78, w=.17)
        belt(m, "leather", w=.36, d=.25)
        m.limb((0, 0, 1.47), (0, 0, 1.58), .17, .13, "rust", n=6)
        head(m, 1.62, "bone")
        m.lathe([(.14, -.10), (.15, .08), (.125, .15), (0, .19)], 6, "rust", X((0, -.01, 1.64)))  # great helm
        m.box((0, -.15, 1.64), (.16, .02, .028), "mud")
        m.box((0, -.15, 1.58), (.03, .02, .12), "rust")
        for sx in (L, R):  # antler crest
            m.limb((sx * .08, 0, 1.80), (sx * .22, -.02, 2.02), .03, .018, "bone", n=3)
            m.limb((sx * .15, -.01, 1.92), (sx * .27, -.04, 1.98), .02, 0, "bone", n=3)
        m.blob((.35, 0, 1.47), (.17, .15, .11), "rust", n=6)
        arm(m, L, (.30, -.28, 1.20), "rust", "rust", "bone", r=.056)
        shield_heater(m, (.34, -.37, 1.14), w=.21, h=.32, yaw=-.35, rim="rust")
        hand = arm(m, R, (-.27, -.28, 1.20), "rust", "rust", "bone", r=.056)
        tip = polearm(m, hand, V((0, -.97, .10)), back=.8, front=2.9, head="spear")
        with m.carry(hand):
            m.plate([(0, .05), (.30, .14), (.20, .04), (.52, -.04), (.30, -.10), (0, -.05)], .02, "team", X(tip + V((0, .12, 0))) @ RZ)


@unit("corpse_candle", "Corpse-Candle", "enemy")
def corpse_candle(m):
    m.scale = FOOT * .97
    # a gaunt shrouded corpse crowned with guttering candles, raising a tall pole that carries a brazier of grave-fire
    n = 8
    jit = (0, .10, .03, .16, .05, .12, .0, .08)
    bot = [p + V((0, 0, jit[i])) for i, p in enumerate(ring(0, .02, .0, .30, .26, n))]
    mid = ring(0, .02, .14, .27, .23, n)
    top = ring(0, .0, .85, .15, .11, n)
    sh = ring(0, -.04, 1.28, .19, .12, n)
    nk = ring(0, -.10, 1.44, .08, .07, n)
    m.loft([bot, mid, top, sh, nk], ["mud", "padded", "padded", "padded"])
    m.box((0, -.13, .95), (.13, .02, .80), "team", rot=(.08, 0, 0))  # sash panel
    m.limb((-.15, -.13, 1.40), (.17, -.12, .98), .04, .04, "team", wide=(1, .4))
    skirt(m, "team", 1.42, 1.12, .19, .13, cy=-.04, n=8, flare=1.5, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))
    head(m, 1.62, "bone")
    m.box((0, -.105, 1.60), (.11, .02, .035), "mud")
    m.limb((0, -.10, 1.54), (0, -.10, 1.50), .05, .04, "bone", n=4)  # jaw
    for a in range(5):  # a crown of candles
        ca = a * 2 * pi / 5 + .3
        candle(m, (.10 * cos(ca), -.01 + .10 * sin(ca), 1.68), h=.15 + (a % 2) * .05, r=.022)
    # right hand low on the pole, left raised high; the brazier burns above
    hr, hl = V((-.18, -.36, 1.10)), V((.20, -.40, 1.46))
    arm(m, R, hr, "padded", "bone", "bone", r=.045, hint=(-.5, .4, -1))
    arm(m, L, hl, "padded", "bone", "bone", r=.045, hint=(.5, .4, -1))
    with m.carry(hr):
        pt = V((-.18, -.38, 2.35))
        m.limb(V((-.18, -.34, 0.0)), pt, .028, .024, "wood", n=6)
        m.lathe([(.06, 0), (.15, .08), (.17, .14), (.14, .15)], 8, "rust", X(pt - V((0, 0, .06))))  # bowl
        with m.flame(pt.z):
            m.blob(pt + V((0, 0, .16)), (.10, .10, .17), "glow", n=6)
        for a in (0, 2.1, 4.2):
            m.limb(pt + V((.09 * cos(a), .09 * sin(a), .10)), pt + V((.15 * cos(a), .15 * sin(a), .28)), .02, 0, "rust", n=3)
    m.blob((.13, -.11, .90), (.05, .045, .055), "bone", n=5)  # skull on the belt


@unit("rot_cantor", "Rot Cantor", "enemy")
def rot_cantor(m):
    m.scale = FOOT
    # a stooped chanting corpse-priest: a tall bone mitre, a swinging censer of rot, a bound book of curses
    n = 8
    jit = (0, .10, .03, .16, .05, .12, .0, .08)
    bot = [p + V((0, 0, jit[i])) for i, p in enumerate(ring(0, .02, .0, .31, .27, n))]
    mid = ring(0, .02, .14, .28, .24, n)
    top = ring(0, .0, .85, .18, .14, n)
    sh = ring(0, -.10, 1.28, .22, .14, n)
    nk = ring(0, -.18, 1.40, .09, .08, n)
    m.loft([bot, mid, top, sh, nk], ["mud", "cloth", "rot", "cloth"])
    m.box((0, -.15, .98), (.15, .02, .82), "team", rot=(.1, 0, 0))
    skirt(m, "team", 1.41, 1.04, .21, .15, cy=-.10, n=8, flare=1.55, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))
    head(m, 1.58, "bone")
    m.box((0, -.118, 1.56), (.11, .02, .035), "mud")
    m.blob((0, -.112, 1.505), (.05, .015, .03), "mud", n=4)  # open mouth, chanting
    m.lathe([(.13, 0), (.12, .10), (.075, .30), (.03, .46), (0, .50)], 6, "bone", X((0, -.14, 1.66), (-.2, 0, 0)))  # tall mitre
    m.box((0, -.205, 1.76), (.07, .02, .16), "team", rot=(-.2, 0, 0))
    # right arm swings the censer on its chain, a green reek rising from it
    hr = V((-.30, -.40, 1.28))
    arm(m, R, hr, "cloth", "bone", "bone", r=.05, hint=(-.5, .4, -1))
    cc = V((-.34, -.46, .66))
    with m.carry(hr):
        m.limb(hr, cc + V((0, 0, .10)), .008, .008, "mud", n=3)
        rot_censer(m, cc)
        for i, (dx, dz, rr) in enumerate(((0, .18, .06), (.03, .30, .07), (-.02, .43, .08))):
            m.blob(cc + V((dx, 0, dz)), rr, "rot", n=5)
    # left hand holds the book
    hl = V((.24, -.38, 1.12))
    arm(m, L, hl, "cloth", "rot", "bone", r=.05, hint=(.5, .4, -1))
    with m.carry(hl):
        m.box(hl + V((0, -.06, .08)), (.22, .05, .28), "leather", rot=(.25, 0, 0))
        m.box(hl + V((0, -.087, .08)), (.19, .015, .25), "bone", rot=(.25, 0, 0))
        m.box(hl + V((0, -.095, .08)), (.07, .012, .07), "glow", rot=(.25, 0, 0))


@unit("gravedigger", "Gravedigger", "enemy")
def gravedigger(m):
    m.scale = FOOT * .93
    # a bent labourer risen from his own work: filthy smock, a sack of bones on the back, a rusted spade in both fists
    legs(m, trousers=("cloth_dark", "mud"), shin=("cloth_dark", "rot"), boots=("mud", "leather"), stance=.15, fy=(-.10, .10), r=.068)
    torso(m, ["cloth", "cloth", "team"], bulk=.98)  # a rag-team yoke over a dirty smock
    belt(m, "leather", w=.31, d=.21)
    skirt(m, "team", 1.00, .56, .15, .11, flare=1.25, jit=(0, .08, .02, .06, .1, .01, .05, .09))  # apron
    head(m, 1.60, "flesh_dead")
    m.lathe([(.15, -.02), (.12, .06), (.08, .10)], 6, "cloth_dark", X((0, -.04, 1.64), (-.25, 0, 0)))  # floppy cap
    m.limb((0, -.02, 1.69), (0, -.14, 1.66), .05, 0, "cloth_dark", n=4)
    m.blob((0, .20, 1.14), (.17, .13, .20), "cloth", n=6)  # sack of bones
    m.limb((.0, .20, 1.34), (.0, .21, 1.40), .06, .03, "mud", n=4)
    m.limb((-.1, .16, 1.28), (.1, -.1, 1.2), .012, .012, "leather", n=3)
    m.limb((0, .20, 1.30), (.07, .24, 1.42), .02, 0, "bone", n=3)
    with wield(m, "pole", ("cloth_dark", "flesh_dead", "flesh_dead"), ("cloth_dark", "bone", "flesh_dead"), r=.05) as (g, d, edge):
        shovel(m, g, d, back=.30, front=.85)


# ---------------- The Dead's tier 3 troops, second choices and the bone catapult (phase 8 Part 2 Task 3)
@unit("bone_spear", "Bone Spear", "enemy")
def bone_spear(m):
    m.scale = FOOT
    # the Dead's braced foot: rag-wrapped bones, a rusted kettle, a long bone-tipped spear and a small bone shield
    legs(m, trousers=("rot", "cloth_dark"), shin=("bone", "rot"), boots=("mud", "leather"), stance=.17, fy=(-.12, .11), r=.07)
    torso(m, ["rot", "leather", "rot"], bulk=1.0)
    for i, z in enumerate((1.08, 1.18, 1.28)):  # ribs through the rags
        m.box((0, -.12, z), (.20 - i * .02, .03, .035), "bone")
    skirt(m, "cloth_dark", 1.02, .66, .16, .12, n=6, flare=1.22, jit=(0, .09, .03, .12, .0, .08))
    tabard(m, "team", zt=1.46, zb=.60, w=.15)
    belt(m, "leather", w=.33, d=.23)
    m.limb((0, 0, 1.47), (0, 0, 1.56), .15, .12, "rot")
    head(m, 1.62, "bone")
    m.box((0, -.095, 1.59), (.10, .02, .03), "mud")
    kettle(m, 1.67, .95, "rot", "rust")
    m.blob((-.31, 0, 1.47), (.13, .12, .08), "rust", n=6)  # right pauldron only (the left hand has the shield)
    with wield(m, "spear", ("rot", "bone", "rust"), r=.054) as (g, d, edge):
        polearm(m, g, d, back=.75, front=2.05, head="spear")
    arm(m, L, (.25, -.26, 1.06), "rot", "bone", "bone", r=.054)
    shield_heater(m, (.29, -.34, 1.02), w=.22, h=.34, rim="rust")


@unit("deathless_guard", "Deathless Guard", "enemy")
def deathless_guard(m):
    m.scale = FOOT * 1.04
    # the Dead's heavy foot: rusted plate over bone, a bone spike a pauldron, a heavy helm and a great notched blade
    legs(m, trousers=("rot", "rot"), shin=("rust", "rust"), boots=("rust", "mud"), stance=.18, fy=(-.13, .11), r=.08)
    torso(m, ["rust", "rust", "steel"], bulk=1.16, d=.135)
    for i, z in enumerate((1.08, 1.16, 1.24)):  # ribs showing through the breastplate
        m.limb((-.12, -.14, z), (.12, -.14, z), .014, .014, "bone", n=3)
    skirt(m, "rust", 1.03, .68, .18, .13, n=6, flare=1.22, jit=(0, .06, .02, .08, .0, .05))
    tabard(m, "team", zt=1.47, zb=.54, w=.17)
    belt(m, "leather", w=.40, d=.26)
    m.limb((0, 0, 1.47), (0, 0, 1.58), .18, .14, "rust", n=6)
    head(m, 1.62, "bone")
    m.box((0, -.095, 1.59), (.10, .02, .03), "mud")
    m.lathe([(.15, -.08), (.16, .05), (.13, .13), (0, .18)], 6, "rust", X((0, -.01, 1.64)))  # heavy helm
    m.box((0, -.147, 1.62), (.14, .02, .03), "glow")  # a slit of grave light
    for sx in (L, R):
        m.blob((sx * .34, 0, 1.47), (.16, .14, .10), "rust", n=6)
        m.limb((sx * .38, 0, 1.54), (sx * .44, 0, 1.76), .045, 0, "bone", n=4)  # a bone spike each side
    hand = arm(m, R, (-.27, -.24, 1.16), "rust", "rust", "bone", r=.058)
    sword(m, hand + V((0, .02, -.05)), V((0, -.5, .86)), blade=.82, mat_="rust")
    arm(m, L, (.26, -.30, 1.08), "rust", "bone", "bone", r=.058)
    shield_heater(m, (.32, -.40, 1.06), w=.30, h=.46, rim="rust")
    with m.carry(V((.26, -.30, 1.08))):
        m.blob((.32, -.46, 1.14), (.06, .045, .07), "bone", n=5)  # a skull nailed to the shield face


@unit("bone_crossbow", "Bone Crossbow", "enemy")
def bone_crossbow(m):
    m.scale = FOOT
    # the Dead's flat shooter: a shrouded skeleton, a bolt case on the hip, a bone-stocked crossbow at the shoulder
    legs(m, trousers=("cloth_dark", "rot"), shin=("bone", "cloth_dark"), boots=("mud", "leather"), stance=.16, fy=(-.11, .11), r=.066)
    torso(m, ["leather", "mail", "rot"], bulk=.96)
    skirt(m, "cloth_dark", 1.02, .66, .15, .11, n=6, flare=1.25, jit=(0, .1, .02, .14, .05, .0))
    skirt(m, "team", 1.52, 1.24, .17, .12, flare=1.5, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))  # mantle
    belt(m, "cloth_dark", w=.31, d=.21)
    m.limb((0, 0, 1.44), (0, 0, 1.58), .16, .12, "mail", n=6)  # coif
    head(m, 1.62, "bone")
    m.box((0, -.095, 1.59), (.10, .02, .03), "mud")
    cap(m, 1.69, "rot", .95)
    quiver(m, (.20, .14, .78), (.14, .10, 1.12), r=.065, arrows=3, mat_="bone")  # bolt case on the hip
    with m.gear("far"):
        with wield(m, "crossbow", ("rot", "bone", "bone"), ("rot", "bone", "bone"), r=.05) as (g, d, edge):
            crossbow(m, g + V((0, .22, .05)), d)
        spare(m, g + d * .26, .42, r=.012)
    m.blob((.14, -.15, .98), (.05, .045, .06), "bone", n=5)  # trophy skull on the belt
    side_arm(m, short_axe, "rot", "bone", "bone")


@unit("wight_archer", "Wight Archer", "enemy")
def wight_archer(m):
    m.scale = FOOT * 1.03
    # the Dead's master archer: a tall wight in a hooded coif, a bone longbow and a full quiver of grave arrows
    legs(m, trousers=("cloth_dark", "rot"), shin=("rust", "cloth_dark"), boots=("rust", "leather"), stance=.17, fy=(-.12, .11), r=.07)
    torso(m, ["rust", "mail", "rot"], bulk=1.0)
    skirt(m, "cloth_dark", 1.02, .64, .16, .12, n=6, flare=1.25, jit=(0, .1, .02, .14, .05, .0))
    skirt(m, "team", 1.54, 1.20, .18, .13, flare=1.6, mud=None, jit=(0, .1, .03, .12, .05, .09, .02, .07))  # mantle
    belt(m, "cloth_dark", w=.33, d=.22)
    m.limb((0, 0, 1.44), (0, 0, 1.58), .17, .13, "mail", n=6)
    head(m, 1.62, "bone")
    m.box((0, -.095, 1.59), (.10, .02, .03), "mud")
    hood(m, "cloth_dark", 1.62)
    quiver(m, (.12, .20, .78), (-.12, .21, 1.40), r=.065, arrows=6)
    with m.gear("far"):
        archer_arms(m, ("leather", "bone", "bone"), ("leather", "bone", "bone"), h=1.9, bulge=.30, mat_="bone")
    m.blob((.14, -.15, .98), (.05, .045, .06), "bone", n=5)
    side_arm(m, short_sword("rust", .62), "leather", "bone", "bone", r=.048)


@unit("ghoul_hound", "Ghoul Hound", "enemy")
def ghoul_hound(m):
    # the Dead's fast hound: a gaunt dog, bone showing through rotting hide, a bone-ribbed spine and bared teeth
    B = HOUND_BODY
    m.loft([ring_xz(y, zc, rx, rz, 6) for y, zc, rx, rz in B], ["flesh_dead", "bone", "flesh_dead", "rot", "flesh_dead"])
    rings = [ring_xz(y, zc + .03, rx * 1.16, rz * .95, 8) for y, zc, rx, rz in B[1:5]]
    m.loft(rings, ["team"] * 3)  # the war-coat, over the back and flanks
    with m.part(MOUNT_NECK, (0, -.42, .80)):
        m.limb((0, -.42, .80), (0, -.74, .98), .13, .09, "flesh_dead", n=6, wide=(.9, 1.1))  # neck
        m.blob((0, -.78, .99), (.085, .11, .09), "bone", n=6)  # skull
        m.limb((0, -.82, .98), (0, -1.06, .90), .06, .042, "bone", n=4)  # snout
        m.limb((0, -.86, .90), (0, -1.04, .84), .04, .03, "rot", n=4, wide=(1, .8))  # lower jaw, hanging open
        for sx in (L, R):
            m.limb((sx * .035, -1.00, .91), (sx * .035, -1.02, .86), .012, 0, "bone", n=3)  # fangs
            m.limb((sx * .07, -.76, 1.04), (sx * .12, -.72, 1.19), .035, 0, "flesh_dead", n=3)  # ears
    for i, y in enumerate(HOUND_SPINE):  # a bone-ribbed spine
        z = hound_back(y)
        m.limb((0, y, z - .03), (0, y + .06, z + .11 + (i % 2) * .06), .03, 0, "bone", n=3)
    quad_legs(m, "hound", (.068, .042, .030), (.088, .062, .034, .030), "flesh_dead", "rot", lambda f, t, front: paw(m, f, t, "rot"), n=5)
    with m.tail():
        m.limb((0, .66, .74), (0, .92, .79), .04, .028, "bone", n=4)
        m.limb((0, .92, .79), (0, 1.18, .98), .028, 0, "bone", n=4)


@unit("doom_rider", "Doom Rider", "enemy")
def doom_rider(m):
    # the Dead's heavy horse: a barrow lord on a horned warhorse, rust plate, ragged barding and a pennoned lance
    horse(m, "flesh_dead", mane="cloth_dark", barrel_mats=["flesh_dead", "bone", "flesh_dead", "bone"])
    barrel_cloth(m, "team", .92, -.66, k=1.16, steps=7, drops=(.05, .22, .08, .27, .12, .20, .06))
    with neck(m):
        m.limb((0, -1.10, 1.72), (0, -1.58, 1.50), .13, .08, "rust", n=4, wide=(.95, 1.0))  # chanfron
        m.box((0, -.80, 1.78), (.21, .28, .11), "rust", rot=(-.5, 0, 0))                      # crinet plate
        for sx in (L, R):  # long bone horns
            m.limb((sx * .07, -1.08, 1.92), (sx * .24, -1.14, 2.20), .045, .03, "bone", n=3)
            m.limb((sx * .24, -1.14, 2.20), (sx * .20, -1.26, 2.40), .03, 0, "bone", n=3)
    m.box((0, .08, 1.55), (.39, .52, .10), "leather")
    with m.at((0, 0, .70)):
        seat(m, sx_leg=.40, foot_y=-.06, trousers="rot", boots="rust")
        torso(m, ["rust", "rust", "steel"], bulk=1.2, d=.14)
        for i, z in enumerate((1.10, 1.18, 1.26)):  # ribs through the plate
            m.limb((-.12, -.14, z), (.12, -.14, z), .014, .014, "bone", n=3)
        skirt(m, "rust", 1.05, .72, .19, .14, flare=1.30)
        tabard(m, "team", zt=1.47, zb=.76, w=.18)
        belt(m, "leather", w=.40, d=.27)
        m.limb((0, 0, 1.47), (0, 0, 1.60), .19, .15, "rust", n=6)
        head(m, 1.62, "bone")
        m.lathe([(.15, -.08), (.16, .06), (.13, .15), (0, .20)], 6, "rust", X((0, -.01, 1.65)))  # great helm
        m.box((0, -.147, 1.65), (.16, .02, .03), "glow")
        for sx in (L, R):  # antler crest
            m.limb((sx * .09, 0, 1.82), (sx * .26, -.02, 2.06), .035, .022, "bone", n=3)
            m.limb((sx * .18, -.01, 1.96), (sx * .32, -.05, 2.02), .022, 0, "bone", n=3)
        for sx in (L, R):
            m.blob((sx * .36, 0, 1.47), (.18, .16, .12), "rust", n=6)
        arm(m, L, (.30, -.28, 1.20), "rust", "rust", "bone", r=.058)
        shield_heater(m, (.34, -.37, 1.14), w=.22, h=.34, yaw=-.35, rim="rust")
        hand = arm(m, R, (-.27, -.28, 1.20), "rust", "rust", "bone", r=.058)
        tip = polearm(m, hand, V((0, -.97, .10)), back=.8, front=3.0, head="spear")
        with m.carry(hand):
            m.plate([(0, .05), (.32, .15), (.22, .04), (.56, -.05), (.32, -.11), (0, -.05)], .02, "team", X(tip + V((0, .12, 0))) @ RZ)


@unit("bone_catapult", "Bone Catapult", "enemy")
def bone_catapult(m):
    # the Dead's stone-thrower: a bone-braced frame on four wheels, an arm laid back with a skull in its cup, a crew of two
    for sx in (L, R):
        m.box((sx * .78, .30, .66), (.20, 3.8, .22), "bone")                 # side beams
        for y in (-1.2, 1.5):
            wheel(m, (sx * 1.00, y, .46))
            m.limb((0, y, .46), (sx * 1.00, y, .46), .05, .05, "wood", n=5)  # its half of the axle
        m.limb((sx * .78, -.75, .70), (sx * .52, -.55, 2.15), .09, .08, "bone", n=4)  # uprights
        m.limb((sx * .78, .45, .70), (sx * .60, -.45, 1.85), .07, .06, "bone", n=4)   # braces
        m.box((sx * .78, .85, .95), (.26, .34, .40), "wood")                 # skein housings
    for y in (-1.2, 1.5):
        m.limb((-1.0, y, .46), (1.0, y, .46), .05, .05, "rust", n=6)         # axles
    for y in (-1.6, -.4, .85, 2.05):
        m.box((0, y, .70), (1.5, .16, .14), "bone")                          # cross beams
    m.box((0, -.55, 2.18), (1.25, .22, .22), "bone")                          # stop beam ...
    m.box((0, -.42, 2.12), (1.0, .14, .30), "team")                           # ... and its padding
    m.limb((-.66, .85, .95), (.66, .85, .95), .16, .16, "leather", n=6)       # the twisted rope skein
    for x in (-.4, 0.0, .4):
        m.limb((x, .79, .95), (x, .91, .95), .175, .175, "rust", n=6)         # iron bands on it
    with m.part(ENGINE_ARM, (0, .85, .95)):                                   # the arm swings round the skein
        m.limb((0, .85, .95), (0, 2.55, 1.30), .10, .07, "bone", n=5)         # the arm, laid back
        m.blob((0, 2.70, 1.38), (.26, .26, .12), "leather", n=6)              # the cup ...
        with m.loose(LOAD):
            m.blob((0, 2.70, 1.52), .19, "bone", n=6)                         # ... and a skull for its stone
            m.blob((0, 2.66, 1.55), (.05, .05, .05), "mud", n=5)
    m.limb((-.78, 2.05, .95), (.78, 2.05, .95), .09, .09, "bone", n=6)        # windlass
    for sx in (L, R):
        m.box((sx * .86, 2.05, .95), (.06, .06, .55), "bone")                 # its handles
    m.limb((0, 2.05, .95), (0, 2.55, 1.28), .015, .015, "cloth", n=3)         # the pull rope
    for sx in (L, R):  # a handspike through the windlass, in both of a man's hands
        m.limb((sx * .78, 2.05, .95), (sx * 1.44, 2.05, 1.07), .03, .025, "bone", n=4)
    ram_crew(m, (-1.12, 2.45, 0))
    ram_crew(m, (1.12, 2.45, 0))


# ---------------- The Cult (phase 7 Task 13c)
# Sallow robes, ash and fire, penitent chains. Everything lives in this block: the palette entries, the emissive
# hook for "ember", the helpers (all named cult_*) and the 14 models. The Cult is drawn as "enemy" art like the Dead.
PALETTE.update({
    "sallow": ("#a39650", 1.0, 0.0),       # sickly yellow-ochre wool, the Covenant's robe
    "sallow_dark": ("#6b6235", 1.0, 0.0),  # the same, soot-stained
    "ash": ("#9b9791", 1.0, 0.0),          # grey ash, plate rubbed with it
    "char": ("#2b2623", 0.9, 0.1),         # burnt black cloth and iron
    "ember": ("#ff6a1c", 0.5, 0.0),        # fire (emissive in the previews)
    "ember_hot": ("#ffc23a", 0.5, 0.0),    # the white-yellow heart of a flame
    "demon": ("#7a3022", 0.9, 0.0),        # scorched red-brown demon hide
    "horror": ("#6a5362", 0.9, 0.0),       # bruise-purple hide of the Bound Horror
})
_mat_plain = mat


def mat(name):
    fresh = name not in _mats
    m = _mat_plain(name)
    if fresh and name in ("ember", "ember_hot"):
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Emission Color"].default_value = (*lin(PALETTE[name][0]), 1.0)
                n.inputs["Emission Strength"].default_value = 3.0
    return m


def cult_flame(m, c, h=.30, r=.07):
    """A small flame standing at c: an orange cone with a yellow heart."""
    c = V(c)
    with m.flame(c.z):
        m.lathe([(0, -.02), (r, 0), (r * .8, h * .35), (r * .4, h * .7), (0, h)], 5, "ember", X(c))
        m.lathe([(r * .5, 0), (r * .35, h * .3), (0, h * .62)], 5, "ember_hot", X(c + V((0, 0, .01))))


def cult_chain(m, a, b, sag=.10, n=7, r=.012, mat_="steel"):
    """A chain hanging between a and b: short links along a sagging curve."""
    a, b = V(a), V(b)
    pts = [a + (b - a) * (i / n) - V((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    for i, (p, q) in enumerate(zip(pts, pts[1:])):  # flat links turned in turn, or it reads as a rod
        m.limb(p, q, r * 1.5, r * 1.5, mat_, n=4, wide=(1, .4) if i % 2 else (.4, 1))


def cult_robe(m, robe="sallow", hem=.30, waist=.15, sh=.20, stoop=0.0, hemmat="ash", n=8, top=1.42):
    """A long robe with a ragged hem and an ash-stained band, shoulders pitched forward by `stoop`."""
    jit = (0, .10, .03, .16, .05, .12, .0, .08)
    bot = [p + V((0, 0, jit[i % len(jit)])) for i, p in enumerate(ring(0, .02, 0, hem, hem * .86, n))]
    mid = ring(0, .02, .16, hem * .9, hem * .78, n)
    m.loft([bot, mid, ring(0, -stoop * .2, .85, waist, waist * .75, n), ring(0, -stoop * .6, 1.28, sh, sh * .62, n),
            ring(0, -stoop, top, .09, .08, n)], [hemmat, robe, robe, robe])


def cult_staff(m, base, top, mat_="wood", r=.026):
    m.limb(base, top, r, r * .8, mat_, n=6)


def cult_brazier(m, top, s=1.0):
    """An iron fire-bowl on three claws, burning, with its centre at `top`."""
    t = V(top)
    m.lathe([(.05 * s, -.12 * s), (.15 * s, -.04 * s), (.19 * s, .03 * s), (.16 * s, .04 * s)], 8, "rust", X(t))
    for a in (0, 2.1, 4.2):
        p = V((.17 * s * cos(a), .17 * s * sin(a), 0))
        m.limb(t + p * .8 + V((0, 0, .02 * s)), t + p * 1.25 + V((0, 0, .22 * s)), .022 * s, .01 * s, "rust", n=3)
    cult_flame(m, t + V((0, 0, .03 * s)), h=.46 * s, r=.15 * s)
    cult_flame(m, t + V((.08 * s, .04 * s, .03 * s)), h=.30 * s, r=.08 * s)


@held
def cult_torch(m, hand, d, length=.55):
    """A torch held in the fist along d: wood, a pitch-black wrapped head and a flame."""
    g, d = V(hand), V(d).normalized()
    m.limb(g - d * .12, g + d * length, .022, .02, "wood", n=5)
    top = g + d * length
    m.limb(top - d * .04, top + d * .13, .045, .06, "char", n=5)
    cult_flame(m, top + d * .12, h=.34, r=.075)


def cult_spikeball(m, c, r=.085):
    c = V(c)
    m.blob(c, r, "steel", n=6, flat=.8)
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        m.limb(c + V(d) * r * .8, c + V(d) * r * 1.9, .028, 0, "rust", n=3)


def cult_horns(m, c, sx_out=.12, up=.30, r=.035, mat_="bone"):
    """A pair of horns curving up and out from c."""
    c = V(c)
    for sx in (L, R):
        a = c + V((sx * .05, 0, 0))
        b = c + V((sx * sx_out, .0, up * .5))
        t = c + V((sx * sx_out * 1.4, -.03, up))
        m.limb(a, b, r, r * .7, mat_, n=4)
        m.limb(b, t, r * .7, 0, mat_, n=4)


def cult_ring(m, r=.55, bars=6, mat_="char"):
    """A summoning circle on the ground: a low iron ring with lit rune bars, seen from above like a coin."""
    seg = 16
    for i in range(seg):  # boxes along the circle (a lathe would close the middle with a disc)
        a = (i + .5) * 2 * pi / seg
        m.box(V(((r - .035) * cos(a), (r - .035) * sin(a), .011)), (2 * pi * r / seg * 1.05, .07, .022), mat_, rot=(0, 0, a + pi / 2))
    for i in range(bars):
        a = i * 2 * pi / bars
        c = V(((r - .035) * cos(a), (r - .035) * sin(a), .024))
        m.box(c, (.035, .06, .012), "ember", rot=(0, 0, a + pi / 2))


# ---------------------------------------------------------------- the foot
@unit("zealot", "Zealot", "enemy")
def zealot(m):
    m.scale = FOOT
    # a frenzied levy in a sallow smock to the shin, a burlap hood, a war axe and a torch, a team sash across the chest
    legs(m, trousers=("sallow_dark", "sallow"), boots=("cloth_dark", "mud"), stance=.16, fy=(-.11, .11), r=.066)
    torso(m, ["sallow", "sallow", "sallow"], bulk=.98)
    skirt(m, "sallow", 1.02, .46, .16, .12, flare=1.3, jit=(0, .09, .02, .13, .04, .10, .01, .07))
    belt(m, "leather", w=.31, d=.21)
    m.limb((.17, -.12, 1.43), (-.14, -.13, .99), .045, .045, "team", wide=(1.2, .35))
    skirt(m, "team", 1.52, 1.28, .17, .12, flare=1.55, mud=None, jit=(0, .06, .02, .09, .0, .05, .08, .03))
    head(m, 1.60)
    hood(m, "sallow_dark", 1.61)
    m.box((0, -.105, 1.60), (.13, .02, .03), "mud")  # eye slit
    hand = arm(m, R, (-.28, -.20, 1.14), "sallow", "bone", "skin", r=.05)
    war_axe(m, hand)
    hl = arm(m, L, (.27, -.32, 1.34), "sallow", "bone", "skin", r=.05, hint=(.5, .2, -1))
    with m.carry(hl):
        cult_torch(m, hl, V((0, -.10, 1)), length=.50)


@unit("flagellant", "Flagellant", "enemy")
def flagellant(m):
    m.scale = FOOT
    # half naked and scarred, chains wound round the chest, a spiked flail on a chain; a team rag round the hips and head
    legs(m, trousers=("sallow_dark", "sallow_dark"), boots=("mud", "cloth_dark"), stance=.17, fy=(-.12, .11), r=.07)
    torso(m, ["sallow_dark", "skin", "skin"], bulk=1.02)
    for z, a in ((1.18, .2), (1.30, -.2), (1.40, .15)):  # scars
        m.box((0, -.125, z), (.24, .02, .02), "demon", rot=(0, a, 0))
    cult_chain(m, (.18, -.128, 1.44), (-.16, -.14, 1.04), sag=.0, n=5, r=.016)
    cult_chain(m, (-.18, -.128, 1.44), (.16, -.14, 1.04), sag=.0, n=5, r=.016)
    belt(m, "steel", w=.34, d=.23)
    skirt(m, "team", 1.00, .52, .16, .12, flare=1.35, jit=(0, .10, .03, .15, .05, .12, .0, .08))  # loincloth
    skirt(m, "team", 1.54, 1.34, .16, .11, flare=1.5, mud=None, jit=(0, .05, .02, .08, .0, .04, .06, .02))
    head(m, 1.60)
    m.lathe([(.12, -.03), (.125, .03), (.08, .09), (0, .11)], 6, "team", X((0, -.01, 1.65)))  # headcloth
    m.limb((0, .10, 1.68), (0, .26, 1.45), .05, 0, "team", n=4)
    m.limb((0, -.01, 1.62), (0, -.01, 1.72), .12, .10, "steel", n=6)  # spiked iron band
    for a in range(5):
        m.limb((.11 * cos(a * 1.26), -.01 + .11 * sin(a * 1.26), 1.70), (.15 * cos(a * 1.26), -.01 + .15 * sin(a * 1.26), 1.80), .015, 0, "rust", n=3)
    with wield(m, "flail", ("skin", "skin", "steel")) as (g, d, edge):
        m.limb(g - d * .10, g + d * .32, .022, .020, "wood", n=5)
        m.limb(g + d * .29, g + d * .34, .028, .028, "rust", n=5)
        tip = g + d * .33
        m.shoulder = g.x  # the ball knows its fist by the pivot and this
        with m.loose(BALL), m.swing(tip):  # hangs from the end of the handle, swings about it
            cult_chain(m, tip, tip - V((0, 0, .34)), sag=.0, n=5, r=.012)
            cult_spikeball(m, tip - V((0, 0, .40)))
        m.shoulder = 0.0
    arm(m, L, (.30, -.22, 1.12), "skin", "steel", "steel", r=.052, hint=(.5, .2, -1))
    with m.carry(V((.30, -.22, 1.12))):
        cult_chain(m, (.30, -.23, 1.11), (.34, -.14, .55), sag=.0, n=7, r=.012)  # a loose chain from the left fist


@unit("ashguard", "Ashguard", "enemy")
def ashguard(m):
    m.scale = FOOT
    # plate rubbed with ash under a sallow tabard, a closed bucket helm with bone horns, a tall team shield with a lit sigil
    legs(m, trousers=("sallow_dark", "sallow_dark"), shin=("ash", "ash"), boots=("char", "char"), stance=.18, fy=(-.13, .11))
    torso(m, ["ash", "ash", "ash"], bulk=1.10, d=.13)
    skirt(m, "sallow_dark", 1.03, .66, .18, .13, n=6, flare=1.22, jit=(0, .06, .02, .08, .01, .05))
    tabard(m, "sallow", zt=1.46, zb=.58, w=.16)
    skirt(m, "team", 1.52, 1.30, .20, .14, n=8, flare=1.45, mud=None, jit=(0, .06, .02, .08, .0, .05, .03, .06))
    belt(m, "leather", w=.37, d=.25)
    m.limb((0, 0, 1.47), (0, 0, 1.58), .17, .13, "ash", n=6)
    head(m, 1.62)
    m.lathe([(.15, -.10), (.155, .05), (.13, .13), (.07, .19), (0, .20)], 6, "char", X((0, -.01, 1.65)))  # bucket helm
    m.box((0, -.155, 1.66), (.15, .02, .03), "mud")
    cult_horns(m, (0, -.01, 1.80), sx_out=.14, up=.22, r=.03)
    m.blob((-.32, 0, 1.47), (.14, .12, .09), "ash", n=6)
    hand = arm(m, R, (-.27, -.30, 1.20), "ash", "char", "char", r=.056)
    sword(m, hand, V((0, -.45, .90)), blade=.74, mat_="char")
    arm(m, L, (.28, -.30, 1.08), "ash", "char", "char", r=.056)
    shield_heater(m, (.31, -.38, 1.04), w=.26, h=.42, rim="char")
    with m.carry(V((.28, -.30, 1.08))):
        m.plate([(0, .20), (.07, .0), (0, -.20), (-.07, .0)], .02, "ember", X((.31, -.43, 1.06)))  # the sigil


@unit("pyre_warden", "Pyre Warden", "enemy")
def pyre_warden(m):
    m.scale = FOOT * 1.07
    # the Covenant's champion: burnt black plate, spiked pauldrons, a flaming crest, a pyre-hook with a burning cage
    legs(m, trousers=("char", "char"), shin=("char", "char"), boots=("char", "rust"), stance=.19, fy=(-.13, .12), r=.084)
    torso(m, ["char", "char", "char"], bulk=1.18, d=.135)
    cult_chain(m, (.20, -.14, 1.44), (-.18, -.15, 1.06), sag=.0, n=5, r=.02)
    skirt(m, "char", 1.03, .58, .19, .14, n=6, flare=1.25, jit=(0, .05, .02, .07, .0, .06))
    tabard(m, "sallow_dark", zt=1.47, zb=.44, w=.17)
    skirt(m, "team", 1.50, 1.18, .22, .15, n=8, flare=1.6, mud=None, jit=(0, .06, .02, .08, .0, .05, .03, .06))
    belt(m, "leather", w=.40, d=.26)
    m.limb((0, 0, 1.47), (0, 0, 1.60), .18, .14, "char", n=6)
    head(m, 1.63)
    m.lathe([(.15, -.10), (.16, .04), (.13, .13), (0, .20)], 6, "char", X((0, -.01, 1.65)))
    m.box((0, -.155, 1.66), (.16, .02, .03), "ember")
    cult_flame(m, (0, -.01, 1.84), h=.34, r=.08)  # the crest burns
    for sx in (L, R):
        m.blob((sx * .34, 0, 1.47), (.16, .14, .10), "char", n=6)
        m.limb((sx * .36, 0, 1.52), (sx * .44, -.02, 1.76), .045, 0, "rust", n=4)
    with wield(m, "pole", ("char", "char", "steel"), ("char", "char", "steel"), r=.058) as (g, d, edge):
        cult_staff(m, g - d * .60, g + d * 1.45, "wood", .03)
        cult_brazier(m, g + d * 1.55, s=.85)


@unit("slinger", "Ash Slinger", "enemy")
def slinger(m):
    m.scale = FOOT * .97
    # a ragged skirmisher with a team hood, a sling in his fist, a bag of ash-pots on the hip
    legs(m, trousers=("sallow", "sallow_dark"), boots=("leather", "cloth_dark"), stance=.15, fy=(-.10, .12), r=.064)
    torso(m, ["sallow", "sallow", "sallow"], bulk=.92)
    belt(m, "cloth_dark", w=.30, d=.20)
    skirt(m, "sallow", 1.0, .62, .14, .10, flare=1.25, jit=(0, .08, .02, .06, .1, .01, .05, .09))
    skirt(m, "team", 1.52, 1.24, .17, .12, flare=1.6, mud=None, jit=(0, .1, .03, .12, .05, .09, .02, .07))
    head(m, 1.60)
    hood(m, "team", 1.62)
    m.blob((.20, -.12, .86), (.09, .07, .10), "leather", n=5)  # pouch of ash-pots
    for k in range(3):
        m.blob((.20 + (k - 1) * .04, -.14, .98 + (k % 2) * .02), .03, "char", n=4)
    with m.gear("far"):
        hand = arm(m, R, (-.28, -.22, 1.02), "sallow", "bone", "skin", r=.046, hint=(-.5, .6, -.2), elbow=True)
        pouch = hand - V((0, 0, .62))
        with m.carry(hand), m.swing(hand):  # it hangs from the fist with the stone in it; the clip whirls it round his head
            for sx in (L, R):
                m.limb(hand, pouch + V((sx * .035, 0, .05)), .009, .009, "leather", n=3)
            m.blob(pouch, (.055, .055, .045), "leather", n=5)
            with m.loose(LOAD):
                m.blob(pouch + V((0, 0, .035)), .042, "char", n=5)
        arm(m, L, (.22, -.24, .98), "sallow", "cloth_dark", "skin", r=.046, hint=(.5, .6, -.2))
    side_arm(m, short_axe, "sallow", "bone", "skin", r=.046)


@unit("penitent_xbow", "Penitent Crossbow", "enemy")
def penitent_xbow(m):
    m.scale = FOOT
    # a penitent: the tall pointed hood with eye slits in the band's colour, chains hung over a padded sallow coat
    legs(m, trousers=("sallow_dark", "sallow_dark"), shin=("leather", "leather"), boots=("leather", "leather"), stance=.17, fy=(-.11, .11))
    torso(m, ["padded", "sallow", "sallow"], bulk=1.06)
    skirt(m, "sallow", 1.04, .54, .17, .125, n=6, flare=1.24, jit=(0, .05, .1, .02, .07, .0))
    cult_chain(m, (.17, -.12, 1.43), (.06, -.13, 1.0), sag=.04, n=4, r=.016)
    cult_chain(m, (-.17, -.12, 1.43), (-.06, -.13, 1.0), sag=.04, n=4, r=.016)
    cult_chain(m, (-.18, -.13, 1.30), (.18, -.13, 1.30), sag=.08, n=6, r=.016)
    skirt(m, "team", 1.50, 1.24, .20, .13, n=8, flare=1.5, mud=None, jit=(0, .06, .02, .08, .0, .05, .03, .06))
    belt(m, "leather", w=.35, d=.24)
    head(m, 1.62)
    m.lathe([(.125, -.06), (.13, .02), (.09, .14), (.04, .34), (0, .50)], 6, "team", X((0, -.01, 1.64)))  # the tall hood
    m.box((0, -.115, 1.63), (.13, .02, .03), "mud")
    m.limb((0, -.01, 1.43), (0, -.01, 1.60), .15, .12, "team", n=6)
    quiver(m, (.20, .14, .78), (.14, .10, 1.10), r=.065, arrows=3)
    with m.gear("far"):
        with wield(m, "crossbow", ("sallow", "padded", "leather"), ("sallow", "padded", "leather"), r=.05) as (g, d, edge):
            crossbow(m, g + V((0, .22, .05)), d)
        spare(m, g + d * .26, .42, r=.012)
    side_arm(m, short_axe, "sallow", "padded", "leather")


# ---------------------------------------------------------------- the priests
@unit("pyre_priest", "Pyre Priest", "enemy")
def pyre_priest(m):
    m.scale = FOOT * 1.03
    # a tall robed priest: a charred hem, a team mantle, a staff with a roaring brazier held high, a flame in the free palm
    cult_robe(m, "sallow", .31, .16, .21, stoop=.04, hemmat="char")
    m.box((0, -.150, .74), (.16, .02, .64), "team", rot=(.06, 0, 0))
    skirt(m, "team", 1.43, 1.04, .22, .15, cy=-.05, n=8, flare=1.6, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))
    with m.at((0, -.04, 0)):
        head(m, 1.60)
        hood(m, "char", 1.61)
    m.box((0, -.145, 1.60), (.10, .02, .03), "ember")
    hand = V((-.27, -.34, 1.18))
    arm(m, R, hand, "sallow", "ash", "skin", r=.05, hint=(-.5, .4, -1))
    with m.carry(hand):
        cult_staff(m, (-.27, -.30, 0), (-.27, -.38, 2.30))
        cult_brazier(m, (-.27, -.38, 2.36), s=1.15)
    hl = V((.26, -.44, 1.34))
    arm(m, L, hl, "sallow", "ash", "skin", r=.05, hint=(.5, .4, -1))
    with m.carry(hl):
        cult_flame(m, hl + V((0, -.01, .045)), h=.26, r=.06)
    m.blob((.14, -.115, .90), (.05, .045, .055), "bone", n=5)


@unit("veiled_seer", "Veiled Seer", "enemy")
def veiled_seer(m):
    m.scale = FOOT
    # a seer in a dark robe, the face lost behind a long veil in the band's colour; a short staff with a staring eye
    cult_robe(m, "sallow_dark", .30, .15, .20, stoop=.02, hemmat="char")
    m.box((0, -.145, .78), (.12, .02, .68), "sallow", rot=(.05, 0, 0))
    skirt(m, "sallow", 1.44, 1.08, .21, .14, n=8, flare=1.5, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))
    head(m, 1.60)
    hood(m, "sallow_dark", 1.61, veiled=True)
    m.plate([(-.13, .14), (.13, .14), (.18, -.30), (.09, -.34), (0, -.26), (-.09, -.35), (-.18, -.28)], .02, "team", X((0, -.135, 1.57)))  # veil
    m.plate([(-.20, .0), (.20, .0), (.26, -.42), (0, -.34), (-.26, -.40)], .02, "team", X((0, .08, 1.50)))  # veil behind
    hand = V((-.28, -.30, 1.10))
    arm(m, R, hand, "sallow_dark", "bone", "bone", r=.05, hint=(-.5, .4, -1))
    with m.carry(hand):
        cult_staff(m, (-.28, -.26, .42), (-.28, -.32, 1.78))
        eye = V((-.28, -.32, 1.88))
        m.blob(eye, .10, "bone", n=6)
        m.blob(eye + V((0, -.085, 0)), (.045, .02, .045), "char", n=5)
        for a in (0, 2.1, 4.2):
            m.limb(eye - V((0, 0, .06)), eye + V((.10 * cos(a), .10 * sin(a), -.16)), .02, 0, "rust", n=3)
    hl = V((.24, -.48, 1.32))
    arm(m, L, hl, "sallow_dark", "bone", "bone", r=.05, hint=(.5, .4, -1))
    with m.carry(hl):
        for k in (-1, 0, 1):  # an open hand, fingers spread to curse
            m.limb(hl, hl + V((k * .04, -.10, .08)), .012, 0, "bone", n=3)


@unit("ember_mother", "Ember Mother", "enemy")
def ember_mother(m):
    m.scale = FOOT * .96
    # a bent old woman in a huge team shawl, grey hair loose, cradling a bowl of embers in both hands, charms on a cord
    cult_robe(m, "sallow", .33, .17, .22, stoop=.12, hemmat="ash")
    skirt(m, "team", 1.44, .84, .26, .18, cy=-.10, n=8, flare=1.55, mud=None, jit=(0, .10, .02, .14, .05, .12, .0, .09))
    with m.at((0, -.12, 0)):
        head(m, 1.56, "skin")
        m.lathe([(.12, -.05), (.125, .02), (.09, .09), (0, .12)], 6, "ash", X((0, -.01, 1.60)))  # grey hair
        m.plate([(-.10, .0), (.10, .0), (.09, -.42), (0, -.34), (-.09, -.44)], .02, "ash", X((0, .09, 1.58)))
    hl, hr = V((.15, -.44, 1.08)), V((-.15, -.44, 1.08))
    arm(m, L, hl, "team", "skin", "skin", r=.048, hint=(.5, .4, -1), sw=.18)  # the shawl covers the upper arms
    arm(m, R, hr, "team", "skin", "skin", r=.048, hint=(-.5, .4, -1), sw=.18)
    with m.carry(hl):
        m.lathe([(.04, -.07), (.12, -.03), (.15, .03), (.13, .05)], 8, "rust", X((0, -.46, 1.10)))
        m.blob((0, -.46, 1.14), (.12, .12, .06), "ember", n=6)
        cult_flame(m, (0, -.46, 1.14), h=.24, r=.07)
    cult_chain(m, (.14, -.19, 1.40), (-.14, -.19, 1.40), sag=.14, n=6, r=.012, mat_="bone")
    for k in range(3):
        m.blob((-.07 + k * .07, -.20, 1.24 + (k % 2) * .03), .03, "bone", n=4)


@unit("fiend_caller", "Fiend-Caller", "enemy")
def fiend_caller(m):
    m.scale = FOOT
    # a summoner on a lit circle: black robe with sallow trim, a horned skull mask, one hand up with a hooked bone staff
    cult_ring(m, r=.62)
    cult_robe(m, "char", .30, .15, .20, stoop=.03, hemmat="sallow_dark")
    m.box((0, -.145, .78), (.13, .02, .66), "sallow", rot=(.05, 0, 0))
    skirt(m, "team", 1.43, 1.10, .22, .15, cy=-.03, n=8, flare=1.55, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))
    head(m, 1.60, "bone")
    m.lathe([(.125, -.08), (.13, 0), (.10, .10), (0, .15)], 6, "char", X((0, 0, 1.60)))  # hood behind the mask
    m.box((0, -.105, 1.60), (.10, .02, .035), "ember")
    cult_horns(m, (0, -.03, 1.70), sx_out=.20, up=.40, r=.035)
    hand = V((-.28, -.36, 1.50))
    arm(m, R, hand, "char", "sallow_dark", "bone", r=.05, hint=(-.5, .4, -1))
    with m.carry(hand):
        cult_staff(m, (-.28, -.32, .30), (-.28, -.40, 2.15), "bone")
        m.limb((-.28, -.40, 2.15), (-.16, -.46, 2.34), .03, 0, "bone", n=3)
        m.limb((-.28, -.40, 2.15), (-.40, -.46, 2.34), .03, 0, "bone", n=3)
        m.blob((-.28, -.40, 2.12), .06, "ember", n=5)
    hl = V((.34, -.36, 1.22))
    arm(m, L, hl, "char", "sallow_dark", "bone", r=.05, hint=(.5, .4, -1))
    with m.carry(hl):
        cult_chain(m, hl, (.46, -.55, .03), sag=.10, n=6, r=.012)  # a leash trailing to the circle
        m.blob((.46, -.55, .05), (.05, .05, .04), "rust", n=4)


@unit("horror_binder", "Horror-Binder", "enemy")
def horror_binder(m):
    m.scale = FOOT * 1.08
    # a heavy bound-iron summoner: a spiked crown, chains in both fists running taut to stakes in a wide lit circle
    cult_ring(m, r=.95, bars=8)
    cult_robe(m, "char", .34, .18, .24, stoop=.04, hemmat="sallow_dark")
    m.box((0, -.165, .78), (.16, .02, .66), "sallow", rot=(.05, 0, 0))
    skirt(m, "team", 1.44, 1.02, .25, .17, cy=-.04, n=8, flare=1.6, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))
    cult_chain(m, (-.20, -.15, 1.38), (.20, -.15, 1.0), sag=.0, n=5, r=.02)
    for sx in (L, R):
        m.blob((sx * .34, 0, 1.46), (.16, .14, .10), "rust", n=6)
        m.limb((sx * .36, 0, 1.52), (sx * .42, -.02, 1.72), .04, 0, "rust", n=4)
    head(m, 1.60, "skin")
    m.lathe([(.14, -.10), (.15, .02), (.12, .12), (.06, .17), (0, .18)], 6, "char", X((0, -.01, 1.62)))
    m.box((0, -.15, 1.62), (.13, .02, .03), "ember")
    for a in range(7):  # the iron crown
        ca = a * 2 * pi / 7
        m.limb((.11 * cos(ca), -.01 + .11 * sin(ca), 1.74), (.16 * cos(ca), -.01 + .16 * sin(ca), 1.98), .03, 0, "rust", n=3)
    sx_hands = ((R, (-.46, -.48, 1.12)), (L, (.46, -.48, 1.12)))
    for sx, h in sx_hands:
        arm(m, sx, h, "char", "rust", "rust", r=.058, hint=(sx * .5, .4, -1))
        stake = V((sx * .86, -.50, .02))
        cult_chain(m, h, stake + V((0, 0, .1)), sag=.04, n=7, r=.016)
        m.limb(stake, stake + V((0, 0, .34)), .04, .025, "rust", n=4)
        m.blob(stake + V((0, 0, .34)), .05, "ember", n=5)
    m.box((0, -.27, .98), (.18, .05, .22), "leather", rot=(.2, 0, 0))  # a chained tome at the belt
    m.box((0, -.30, .98), (.04, .02, .20), "steel")


# ---------------------------------------------------------------- the demons and the engine
@unit("ash_fiend", "Ash Fiend", "enemy")
def ash_fiend(m):
    # a small burning clawed demon: hunched on bent legs, long arms, horns, a mane of fire along the spine, a team sash
    for sx, fy in ((L, -.12), (R, .08)):
        hip, ank = V((sx * .10, .10, .62)), V((sx * .14, fy, .05))
        kn, _ = ik(hip, ank, .34, .34, (0, -1, 0))
        with m.part(LEG_L if sx == L else LEG_R, hip):
            m.limb(hip, kn, .075, .055, "demon")
            m.limb(kn, ank, .055, .035, "char")
            for k in (-1, 0, 1):
                m.limb(ank, ank + V((sx * .02 + k * .035, -.15, -.04)), .025, 0, "bone", n=3)  # clawed toes
    m.loft([ring(0, .12, .62, .12, .10, 6), ring(0, .02, .84, .13, .10, 6), ring(0, -.10, 1.02, .19, .12, 6), ring(0, -.20, 1.08, .15, .10, 6)],
           ["demon", "demon", "char"])
    m.blob((0, .02, 1.10), (.15, .13, .10), "char", n=5)  # hump
    for i, (y, z) in enumerate(((.10, 1.18), (.0, 1.20), (.16, 1.00))):  # the flame mane
        cult_flame(m, (0, y, z), h=.30 - i * .04, r=.07)
    m.blob((0, -.32, .98), (.10, .12, .10), "demon", n=6)  # head
    m.blob((0, -.38, .94), (.07, .07, .045), "ember", n=5)   # the burning maw
    m.blob((.05, -.42, 1.02), .02, "ember_hot", n=4)
    m.blob((-.05, -.42, 1.02), .02, "ember_hot", n=4)
    cult_horns(m, (0, -.30, 1.04), sx_out=.12, up=.26, r=.03, mat_="char")
    skirt(m, "team", .80, .50, .12, .10, cy=.10, n=6, flare=1.3, mud=None, jit=(0, .12, .03, .09, .05, .1))  # rag loincloth
    m.limb((.15, -.20, 1.08), (-.12, .0, .74), .04, .04, "team", wide=(1, .4))  # sash across the chest
    m.limb((-.16, .0, .76), (-.30, .20, .30), .03, 0, "demon", n=4)  # tail
    for sx in (L, R):
        sh = V((sx * .21, -.14, 1.00))
        el, hand = ik(sh, V((sx * .22, -.50, .50)), .30, .32, (sx * .8, .4, -.5))
        with m.part(ARM_L if sx == L else ARM_R, sh):
            m.limb(sh, el, .06, .045, "demon")
            m.limb(el, hand, .045, .035, "char")
            m.limb(el - V((0, 0, .0)) + V((sx * .02, 0, 0)), el + V((sx * .02, 0, 0)), .052, .052, "team", n=4)  # cloth wrap on the arm
            for k in (-1, 0, 1):
                m.limb(hand, hand + V((k * .035, -.17, -.06)), .022, 0, "bone", n=3)  # claws


@unit("bound_horror", "Bound Horror", "enemy")
def bound_horror(m):
    # a huge bruise-hided demon in iron: a horned skull, burning eyes and chest, arms to the knees in shackles trailing
    # chains, a team-coloured harness across the chest and cloth wrapped round the arms; about 3.7 m at the horns
    for sx, fy in ((L, -.25), (R, .10)):
        hip, ank = V((sx * .42, .10, 1.50)), V((sx * .50, fy, .16))
        kn, _ = ik(hip, ank, .85, .85, (0, -1, 0))
        with m.part(LEG_L if sx == L else LEG_R, hip):
            m.limb(hip, kn, .30, .22, "horror")
            m.limb(kn, ank, .22, .17, "horror")
            m.box(ank + V((0, -.12, -.06)), (.42, .60, .20), "char")
            for k in (-1, 0, 1):
                m.limb(ank + V((k * .12, -.30, -.04)), ank + V((k * .14, -.52, -.10)), .05, 0, "bone", n=3)
    m.loft([ring(0, .10, 1.45, .46, .34, 8), ring(0, .0, 1.95, .55, .38, 8), ring(0, -.14, 2.55, .80, .46, 8), ring(0, -.30, 2.95, .62, .40, 8)],
           ["horror", "horror", "horror"])
    m.blob((0, .22, 2.70), (.60, .42, .40), "horror", n=6)  # hunched back
    for k, (x, z) in enumerate(((-.3, 3.04), (0, 3.18), (.3, 3.04))):
        m.limb((x, .28, z - .35), (x, .34, z + .35), .10, 0, "char", n=4)  # spines
    m.blob((0, -.50, 2.62), (.34, .08, .30), "ember", n=6)  # burning chest
    # head: horned skull, jaw, burning eyes
    m.blob((0, -.58, 3.05), (.26, .30, .26), "bone", n=6)
    m.limb((0, -.74, 2.92), (0, -.92, 2.68), .15, .09, "bone", n=5)
    for sx in (L, R):
        m.blob((sx * .11, -.82, 3.10), .05, "ember", n=4)
        m.limb((sx * .18, -.52, 3.20), (sx * .52, -.56, 3.50), .09, .05, "bone", n=4)
        m.limb((sx * .52, -.56, 3.50), (sx * .38, -.74, 3.88), .05, 0, "bone", n=4)
    m.limb((0, -.45, 2.95), (0, -.62, 2.72), .30, .2, "rust", n=8)  # iron collar
    cult_chain(m, (.0, -.62, 2.68), (.0, -.68, 1.60), sag=.12, n=6, r=.04)
    # team harness and loincloth
    m.limb((.62, -.30, 2.85), (-.34, -.42, 1.70), .08, .08, "team", wide=(1, .4))
    m.limb((-.62, -.30, 2.85), (.34, -.42, 1.70), .08, .08, "team", wide=(1, .4))
    skirt(m, "team", 1.70, .90, .46, .34, cy=-.04, n=8, flare=1.4, mud=None, jit=(0, .2, .06, .26, .1, .22, .02, .16))
    skirt(m, "team", 3.00, 2.30, .62, .42, cy=-.06, n=8, flare=1.55, mud=None, jit=(0, .12, .04, .16, .06, .14, .02, .1))  # a ragged mantle over the shoulders: team colour from above
    for sx in (L, R):
        sh = V((sx * .98, -.10, 2.72))
        el, hand = ik(sh, V((sx * 1.05, -.62, .70)), 1.05, 1.05, (sx * .9, .5, -.3))
        with m.part(ARM_L if sx == L else ARM_R, sh):
            m.blob(sh, (.30, .28, .26), "horror", n=6)
            m.limb(sh, el, .26, .19, "horror")
            m.limb(el, hand, .19, .15, "horror")
            m.limb(sh + (el - sh) * .35, sh + (el - sh) * .55, .30, .30, "team", n=6)  # cloth wrap round the upper arm
            wr = hand + (el - hand).normalized() * .20
            m.limb(wr, hand + (hand - wr).normalized() * .02, .21, .19, "rust", n=6)  # shackle
            cult_chain(m, wr, wr + V((sx * .30, .20, -wr.z + .02)), sag=.0, n=4, r=.03)
            m.box(hand, (.26, .26, .22), "horror")
            for k in (-1, 0, 1):
                m.limb(hand + V((k * .08, -.08, -.04)), hand + V((k * .10, -.46, -.18)), .05, 0, "bone", n=3)  # claws


@unit("martyr_ram", "Martyr Ram", "enemy")
def martyr_ram(m):
    # the Humans' ram in shape and size, but burning: a charred shed with a team hide roof scorched in patches and
    # fire along the ridge, a beam ending in a horned iron skull that burns, a crew of two hooded zealots behind
    for sx in (L, R):
        m.box((sx * .80, .10, .70), (.16, 4.3, .18), "wood")
        for y in (-1.3, 1.2):
            wheel(m, (sx * 1.02, y, .46))
            m.box((sx * .84, y, .55), (.18, .5, .12), "wood")
        for y in (-1.5, -.2, 1.0):
            m.box((sx * .86, y, 1.37), (.10, .10, 1.34), "char")
            m.box((sx * .90, y, 1.05), (.04, 1.1, .46), "char")
    for y in (-1.3, 1.2):
        m.limb((-1.02, y, .46), (1.02, y, .46), .05, .05, "rust", n=6)
    for y in (-1.8, -.6, .6, 1.8):
        m.box((0, y, .70), (1.7, .14, .12), "wood")
    m.box((0, 2.15, 1.06), (1.7, .10, .10), "wood")                          # push bar
    for sx in (L, R):
        m.box((sx * .80, 2.15, .90), (.12, .12, .42), "wood")                # its uprights, on the ends of the skids
        m.limb((sx * .80, 2.12, 1.02), (sx * .80, 1.72, .74), .04, .04, "wood", n=4)  # and a brace
    rise, run = .55, 1.15
    ang = math.atan2(rise, run)
    ln = sqrt(run * run + rise * rise)
    for sx in (L, R):
        c = (sx * run / 2, -.10, 1.83 + rise / 2 + .03)
        m.box(c, (ln, 3.5, .07), "team", rot=(0, sx * ang, 0))
        for y in (-1.7, -.9, -.1, .7, 1.5):
            m.box((c[0], y, c[2] + .05), (ln, .07, .06), "char", rot=(0, sx * ang, 0))
        for y, w in ((-1.2, .7), (.3, .9), (1.3, .5)):  # scorch patches on the hide
            m.box((c[0] + sx * .1, y, c[2] + .045), (ln * .5, w, .03), "char", rot=(0, sx * ang, 0))
    m.limb((0, -1.87, 2.40), (0, 1.67, 2.40), .06, .06, "char", n=4)
    for y in (-1.85, 1.65):
        m.plate([(-run, 1.83), (run, 1.83), (0, 2.38)], .05, "char", X((0, y, 0)))
    for y, s in ((-1.2, .9), (-.3, 1.15), (.5, .8), (1.3, 1.0)):  # fire along the ridge
        cult_flame(m, (0, y, 2.42), h=.55 * s, r=.18 * s)
    with m.part(ENGINE_ARM, (0, -.2, 2.30)):  # the beam on its chains swings forward about their hangers (ENGINE_ARM)
        for y in (-.9, .5):
            for sx in (L, R):
                m.limb((sx * .06, y, 2.38), (sx * .10, y, 1.50), .012, .012, "steel", n=3)
        m.limb((0, 1.30, 1.38), (0, -2.35, 1.38), .17, .16, "char", n=6)
        for y in (-1.9, -.6, .6):
            m.limb((0, y + .06, 1.38), (0, y - .06, 1.38), .185, .185, "rust", n=6)
        m.limb((0, -2.30, 1.38), (0, -2.52, 1.38), .20, .20, "steel", n=6)
        m.limb((0, -2.50, 1.38), (0, -2.84, 1.38), .20, .11, "steel", n=6)
        m.blob((0, -2.86, 1.38), (.17, .12, .15), "bone", n=6)  # a skull on the iron head
        cult_horns(m, (0, -2.72, 1.50), sx_out=.20, up=.42, r=.05, mat_="rust")
        cult_flame(m, (0, -2.70, 1.60), h=.5, r=.14)
    for x in (-.42, .42):  # the crew: hooded zealots in sallow, a team sash each
        with m.at((x, 2.55, 0)):
            legs(m, trousers=("sallow_dark", "sallow"), boots=("cloth_dark", "mud"), stance=.17, fy=(-.16, .08), r=.068)
            torso(m, ["sallow", "sallow", "sallow"], bulk=1.0)
            skirt(m, "sallow", .98, .50, .16, .12, flare=1.25)
            m.limb((.17, -.12, 1.43), (-.14, -.13, .99), .045, .045, "team", wide=(1.2, .35))
            skirt(m, "team", 1.52, 1.28, .17, .12, flare=1.55, mud=None)
            head(m, 1.60)
            hood(m, "sallow_dark", 1.61)
            arm(m, R, (-.26, -.40, 1.06), "sallow", "bone", "skin", r=.05)
            arm(m, L, (.26, -.40, 1.06), "sallow", "bone", "skin", r=.05)


NO_VARIANTS = ("tusk_ram", "well_thing", "ember_censer", "mortar", "boiler_wagon", "lamp_wagon", "bone_giant", "captain_general", "engine_master", "grand_lancer", "navigator", "great_cannon", "hero", "marshal", "ranger", "cairn_lord", "pale_herald", "grave_warden", "brood_chief", "stone_seer", "howl_mother", "ash_prophet", "pyre_marshal", "veil_mother", "castellan", "lamp_bearer", "bone_reeve", "sky_reader", "chain_warden", "ram", "martyr_ram", "mangonel", "bone_catapult", "rock_thrower", "ribauldequin", "centaur_bow")  # one look only: the Captain, the heroes, engines (their crew are tiny), a horned half-man


def write_variants(keys, n):
    """Builds variants 1..n-1 of every key and writes <key>_v<i>_ss.glb for those a shared builder changed."""
    global VARIANT
    for k in keys:
        if k in NO_VARIANTS:
            continue
        for i in range(1, n):
            VARIANT = i
            ob = build_variant(k)
            if ob is None:
                print("VARIANT %-14s v%d none" % (k, i))
                break
            export_single_surface(ob)
            print("VARIANT %-14s v%d tris=%d" % (k, i, sum(len(p.vertices) - 2 for p in ob.data.polygons)))
    VARIANT = 0


def build_variant(k):
    name, side, fn = UNITS[k]
    m = Model(k, name, side)
    fn(m)
    if not m.varied:
        m.bm.free()
        return None
    ob = m.finish()
    ob["key"] = "%s_v%d" % (k, VARIANT)
    return ob


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--single-surface", action="store_true")
    ap.add_argument("--variants", type=int, default=1, help="also write variants 1..N-1 as <key>_v<i>_ss.glb (see the docstring)")
    ap.add_argument("--extra-views", action="store_true", help="also render _side and _top pictures per model")
    ap.add_argument("--skeletons", action="store_true", help="write data/skeletons.json from SKELETONS and stop")
    args = ap.parse_args(argv)
    if args.skeletons:
        with open(SKELETON_FILE, "w") as f:
            f.write("{\n" + ",\n".join('"%s": %s' % (k, json.dumps(json.loads(json.dumps(v), parse_float=lambda x: round(float(x), 4)))) for k, v in SKELETONS.items()) + "\n}\n")
        return
    keys = [k for k in UNITS if not args.only or k in args.only.split(",")]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    os.makedirs(OUT_DIR, exist_ok=True)
    objs = {}
    if args.variants > 1:
        write_variants(keys, args.variants)
        return
    for k in keys:
        ob = build(k)
        ob["key"] = k
        objs[k] = ob
        if args.single_surface:
            export_single_surface(ob)
            continue
        without_near(ob)
        export_glb(ob, UNITS[k][1])
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        print("MODEL %-9s tris=%4d materials=%d height=%.2f m" % (k, tris, len(ob.data.materials), ob.dimensions.z))
    if not args.no_render and not args.single_surface:
        previews(objs, args)


# ---------------- The Beasts (phase 7 Task 13b)
# The Briarhorn Kin: hide, fur, bone and horn. Hooved digitigrade legs, horned heads, thorn and bone armour; the centaurs
# are one horse body with the horned man-half growing out of the chest. Everything here is new; the helpers above are reused.
PALETTE.update({
    "pelt": ("#7d6347", 1.0, 0.0),      # shaggy brown fur
    "fur_pale": ("#9a8764", 1.0, 0.0),  # dun belly and patches
    "horn": ("#a99b78", 0.8, 0.0),      # old yellowed horn and hoof, a shade darker than bone
    "briar": ("#55662f", 1.0, 0.0),     # thorned bark of the Bramblehide
    "stone": ("#726b60", 1.0, 0.0),     # grey rough rock of the Beasts' boulders (phase 8 Part 3 Task 4)
})


def horn(m, base, sx, out=.16, up=.18, fwd=.22, r=.04, mat_="horn", drop=0.0):
    """One curved horn: out and up from base, then bending forward (-Y); drop tilts the tip down (ram curl). Returns the tip."""
    b = V(base)
    p1 = b + V((sx * out, 0, up))
    p2 = p1 + V((sx * out * .35, -fwd * .55, up * .55 - drop))
    p3 = p2 + V((-sx * out * .45, -fwd * .55, up * .25 - drop))
    m.limb(b, p1, r, r * .75, mat_, n=5)
    m.limb(p1, p2, r * .75, r * .5, mat_, n=5)
    m.limb(p2, p3, r * .5, 0, mat_, n=5)
    return p3


def beast_head(m, z=1.61, y=-.01, s=1.0, mat_="hide", snout=.12, tusks=False, horns=(.16, .18, .22), ear=True, mouth="mud"):
    """A horned beast head with a blunt muzzle, ears and optional tusks; horns = (out, up, fwd) or None."""
    m.blob((0, y, z), (.095 * s, .11 * s, .115 * s), mat_, n=6)
    my = y - .07 * s
    m.limb((0, my, z - .02 * s), (0, my - snout * s, z - .06 * s), .062 * s, .05 * s, mat_, n=4)
    m.box((0, my - snout * s, z - .075 * s), (.07 * s, .03 * s, .04 * s), mouth)
    for sx in (L, R):
        if ear:
            m.limb((sx * .08 * s, y + .03 * s, z + .01 * s), (sx * .17 * s, y + .06 * s, z + .05 * s), .035 * s, 0, mat_, n=3)
        if tusks:
            m.limb((sx * .035 * s, my - snout * s * .6, z - .09 * s), (sx * .06 * s, my - snout * s * .9, z + .03 * s), .022 * s, 0, "bone", n=4)
        if horns:
            o, u, f = horns
            horn(m, (sx * .04 * s, y, z + .055 * s), sx, o * s, u * s, f * s, .038 * s)  # rooted in the skull: it is six-sided, narrower than its radii


def beast_torso(m, mats, bulk=1.0, lean=0.0, d=.14):
    """Pelvis, waist, chest, shoulders like torso(), but broader, with the chest pitched forward by lean metres."""
    w = .20 * bulk
    zs = [(.90, .85 * w, .92 * d, 0), (1.06, .85 * w, .86 * d, -.25 * lean), (1.30, 1.05 * w, 1.05 * d, -.7 * lean),
          (1.50, 1.15 * w, .95 * d, -lean)]
    m.loft([ring(0, cy, z, rx, ry, 6) for z, rx, ry, cy in zs], mats)


def hoof_legs(m, mat_="pelt", hoof="horn", stance=.17, fy=(-.12, .10), r=.085, hip_z=.95, shank=None):
    """Digitigrade legs: the hock bends backward, a cloven hoof wedge at the bottom."""
    for i, sx in enumerate((L, R)):
        hip, ank = V((sx * .10, 0, hip_z)), V((sx * stance, fy[i], .20))
        knee, _ = ik(hip, ank, .44, .44, (0, 1, 0))
        with m.part(LEG_L if sx == L else LEG_R, hip):
            m.limb(hip, knee, r * 1.2, r * .8, mat_)
            m.limb(knee, ank, r * .8, r * .55, shank or mat_)
            m.limb(ank, ank + V((0, -.09, -.20)), r * .6, r * .78, hoof, n=4)


def barm(m, sx, hand, lean=0.0, r=.07, sleeve="pelt", forearm="hide", glove="horn", hint=(0, .4, -1), l=(.31, .30), sz=1.42, sw=.28, pid=None):
    """A thick arm from a shoulder pitched forward by lean; returns the hand."""
    sh = V((sx * sw, -lean, sz))
    el, hand = ik(sh, hand, l[0], l[1], (sx * .3, hint[1], hint[2]))
    pid = pid or (ARM_L if sx == L else ARM_R)
    with m.part(pid, sh):
        m.limb(sh, el, r * 1.25, r, sleeve)
        m.limb(el, hand, r, r * .8, forearm)
        m.box(hand, (r * 1.8, r * 2, r * 1.8), glove)
    m.hands.append((V(hand) + m.off, pid, V(sh) + m.off))
    return hand


def thorns(m, pts, d, length=.12, r=.022, mat_="horn"):
    """Short spikes from each point along direction d (a thorn or bone spike per point)."""
    d = V(d).normalized()
    for p in pts:
        m.limb(V(p) - d * .035, V(p) + d * length, r * 1.2, 0, mat_, n=3)  # rooted a little under the skin


def back_thorns(m, xs, zs, d, length=.16, r=.022):
    """Rows of spikes down the back, at the heights zs. Each grows out of the back at its own spot, whatever covers it there (hide, hump or
    cape): call it after them, and keep a row clear of a cape's hem (owner note 79: rows at one depth hung under the hem or in the air)."""
    back = BVHTree.FromBMesh(m.bm)
    at = [back.ray_cast(V((x, 3, z)) + m.off, V((0, -1, 0)))[0] for z in zs for x in xs]
    thorns(m, [p - m.off for p in at], d, length, r)


@held
def bone_spear(m, hand, d, back=.9, front=1.8, head=.32, pennant=False):
    """Wood shaft with a hide binding and a bone leaf blade (the Beasts forge no steel). Returns the tip."""
    d = V(d).normalized()
    a, b = V(hand) - d * back, V(hand) + d * front
    m.limb(a, b, .026, .021, "wood", n=5)
    m.limb(b - d * .10, b + d * .05, .036, .036, "hide", n=5)
    m.limb(b, b + d * head, .05, 0, "bone", wide=(1, .45))
    tip = b + d * head
    if pennant:
        m.plate([(0, .05), (.28, .13), (.20, .03), (.46, -.04), (.28, -.10), (0, -.05)], .02, "team", X(b - d * .14 + V((0, .04, 0))) @ RZ)
    return tip


@held
def spiked_club(m, hand, d, length=.8, head_r=.12):
    """A gnarled wood club with a knobbed head set with bone spikes. Returns the head centre."""
    d = V(d).normalized()
    a, b = V(hand) - d * .22, V(hand) + d * length
    m.limb(a, b, .034, .07, "wood", n=5)
    c = b + d * head_r * .6
    m.blob(c, head_r, "wood", n=6, flat=.7)
    side = d.cross(V((1, 0, 0))).normalized()
    for k in range(6):
        v = (side * cos(k * pi / 3) + d.cross(side) * sin(k * pi / 3)).normalized()
        m.limb(c + v * head_r * .8, c + v * (head_r + .13), .028, 0, "bone", n=3)
    m.limb(c + d * head_r * .8, c + d * (head_r + .14), .03, 0, "bone", n=3)
    return c


def centaur_body(m, hide="hide", tail="pelt", barrel_mats=None, ridge=True):
    """Horse body facing -Y without neck or head; a chest blob where the horned man-half grows out (use m.at((0, -.64, .56)))."""
    m.loft([ring_xz(y, zc, rx, rz, 6) for y, zc, rx, rz in BARREL], barrel_mats or [hide] * 4)
    m.blob((0, -.68, 1.25), (.25, .25, .30), hide, n=6)
    quad_legs(m, "centaur", (.105, .064, .046), (.150, .100, .056, .046), hide, hide, lambda f, t, front: hoof(m, f, t, "horn"))
    with m.tail():
        m.limb((0, .93, 1.37), (0, 1.10, .93), .05, .09, tail, n=5)
        m.limb((0, 1.10, .93), (.02, 1.18, .42), .09, 0, tail, n=5)
    if ridge:  # ragged dorsal ridge of the fur along the back
        m.plate([(-.50, 1.38), (-.42, 1.52), (-.25, 1.44), (-.05, 1.57), (.15, 1.45), (.35, 1.55), (.55, 1.44), (.75, 1.52), (.92, 1.38)],
                .05, tail, RZ)


# ---------------------------------------------------------------- the infantry
@unit("brute", "Tusk Brute", "enemy")
def brute(m):
    m.scale = FOOT * 1.04
    # a hulking tusked boar-man: pitched forward, fur kilt, a team-dyed hide mantle, a thorn-studded club
    hoof_legs(m, "pelt", stance=.19, fy=(-.12, .10), r=.095)
    beast_torso(m, ["pelt", "pelt", "hide"], bulk=1.25, lean=.10)
    skirt(m, "pelt", 1.02, .54, .17, .13, flare=1.38, jit=(0, .08, .02, .12, .05, .1))
    belt(m, "leather", w=.40, d=.27)
    m.blob((0, -.04, 1.50), (.27, .17, .14), "pelt", n=6)  # shoulder hump
    skirt(m, "team", 1.60, 1.08, .26, .18, cy=-.06, flare=1.5, mud=None, jit=(0, .08, .02, .09, .0, .06, .1, .03))  # mantle
    m.limb((.20, -.16, 1.44), (-.14, -.12, .98), .05, .05, "team", wide=(1, .4))  # sash across the chest
    beast_head(m, 1.62, y=-.14, s=1.1, mat_="hide", tusks=True, horns=(.10, .08, .10))
    hand = barm(m, R, (-.32, -.30, 1.22), lean=.1, r=.075)
    spiked_club(m, hand, V((.05, -.45, 1)), length=.8, head_r=.13)
    barm(m, L, (.34, -.22, .98), lean=.1, r=.075, hint=(0, .3, -1))


def bone_great_axe(m, g, d, edge):
    """The Gorehorn's two-handed axe, no iron in it: a thick haft bound in hide, a broad blade ground from a shoulder bone and lashed
    into a horn cheek, a hooked horn behind, a bone point on top."""
    m.limb(g - d * .34, g + d * .98, .030, .026, "wood", n=6)
    m.limb(g - d * .42, g - d * .32, .022, .042, "horn", n=5)  # butt
    m.limb(g + d * .96, g + d * 1.14, .034, 0, "bone", n=4)
    for a, b in ((-.07, .07), (.50, .58), (.66, .70), (.92, .96)):
        m.limb(g + d * a, g + d * b, .036, .036, "hide", n=6)
    M = Matrix.Translation(g + d * .81) @ Matrix((edge, d.cross(edge).normalized(), d)).transposed().to_4x4()
    m.plate([(-.05, .10), (.05, .10), (.05, -.10), (-.05, -.10)], .080, "leather", M)  # the lashing round the haft
    m.plate([(.03, .08), (.19, .16), (.19, -.19), (.03, -.08)], .050, "horn", M)
    m.plate([(.16, .17), (.23, .27), (.30, .14), (.32, .05), (.295, .02), (.325, -.03), (.30, -.17), (.21, -.32), (.16, -.20)], .022, "bone", M)
    m.limb(M @ V((-.03, 0, 0)), M @ V((-.16, 0, .05)), .036, .026, "horn", n=5)
    m.limb(M @ V((-.16, 0, .05)), M @ V((-.27, 0, -.04)), .026, 0, "horn", n=5)


@unit("gorehorn", "Gorehorn", "enemy")
def gorehorn(m):
    m.scale = FOOT * 1.06
    # a charging bull-man: head down between great spreading horns, humped shoulders, a horn-edged axe
    hoof_legs(m, "pelt", stance=.21, fy=(-.24, .08), r=.10)
    beast_torso(m, ["pelt", "hide", "pelt"], bulk=1.32, lean=.26)
    skirt(m, "pelt", 1.0, .56, .17, .13, cy=-.04, flare=1.35, jit=(0, .08, .02, .12, .05, .1))
    belt(m, "leather", w=.40, d=.27)
    m.blob((0, -.12, 1.58), (.29, .19, .16), "pelt", n=6)  # hump
    skirt(m, "team", 1.62, 1.18, .24, .17, cy=-.04, flare=1.5, mud=None, jit=(0, .1, .02, .12, .0, .08, .1, .03))  # team back cape
    beast_head(m, 1.50, y=-.34, s=1.3, mat_="pelt", snout=.15, tusks=False, horns=(.36, .14, .50))
    for sx in (L, R):  # team wraps round the horns, a hand's width out of the skull
        a, b = V((sx * .052, -.34, 1.5715)), V((sx * .520, -.34, 1.7535))
        m.limb(a.lerp(b, .22), a.lerp(b, .48), .060, .054, "team", n=5)
    with m.at((0, -.26, .02)), wield(m, "pole", ("pelt", "hide", "horn"), ("pelt", "hide", "horn"), r=.08) as (g, d, edge):
        bone_great_axe(m, g, d, edge)


@unit("bramblehide", "Bramblehide", "enemy")
def bramblehide(m):
    m.scale = FOOT * 1.06
    # braced behind a big thorn-rimmed shield with a team face, a long bone-tipped spear, bark armour studded with thorns
    hoof_legs(m, "briar", stance=.24, fy=(-.20, .14), r=.098)
    beast_torso(m, ["briar", "briar", "hide"], bulk=1.30, lean=.06)
    skirt(m, "briar", 1.02, .54, .17, .13, flare=1.4, jit=(0, .1, .03, .13, .06, .11))
    belt(m, "leather", w=.40, d=.27)
    for sx in (L, R):  # shoulder pads of bark
        m.blob((sx * .30, -.02, 1.50), (.15, .14, .10), "briar", n=5)
    thorns(m, [(sx * .30 + dx, .0 + dy, 1.58) for sx in (L, R) for dx, dy in ((0, 0), (.06 * sx, .06), (-.05 * sx, -.05))], (0, 0, 1), .16)
    skirt(m, "team", 1.58, 1.30, .22, .15, cy=-.02, flare=1.5, mud=None, jit=(0, .08, .02, .09, .0, .06, .1, .03))  # mantle
    back_thorns(m, (-.18, 0, .18), (1.12, 1.40, 1.51), (0, 1, .5))  # a hedge of thorns down the back
    beast_head(m, 1.62, y=-.06, s=1.1, mat_="hide", horns=(.14, .16, .12), tusks=True)
    with m.at((0, -.06, .02)), wield(m, "spear", ("briar", "hide", "horn"), r=.078) as (g, d, edge):
        bone_spear(m, g, d, back=.75, front=2.1, pennant=True)
    barm(m, L, (.30, -.40, 1.12), lean=.06, r=.078, sleeve="briar", hint=(0, .3, -1))
    shield_round(m, (.38, -.46, 1.12), r=.36, face="team", yaw=-.35, boss="horn")
    for k in range(8):  # thorn rim
        a = k * pi / 4
        c = V((.38 + .36 * cos(a) * .94, -.46 - .36 * cos(a) * .34, 1.12 + .36 * sin(a)))
        m.limb(c, c + V((cos(a) * .10, -.05, sin(a) * .10)), .026, 0, "horn", n=3)


@unit("colossus", "Horned Colossus", "enemy")
def colossus(m):
    m.scale = 2.4
    # one huge horned creature about three men tall: hunched, long-armed, a bone-spiked tree trunk for a club
    hoof_legs(m, "pelt", stance=.22, fy=(-.16, .12), r=.12)
    beast_torso(m, ["pelt", "fur_pale", "pelt"], bulk=1.55, lean=.20, d=.17)
    skirt(m, "team", 1.04, .50, .21, .17, flare=1.4, jit=(0, .08, .02, .12, .05, .1))  # team loin hide
    belt(m, "leather", w=.52, d=.33)
    m.blob((0, .08, 1.52), (.34, .20, .15), "fur_pale", n=6)  # hump
    skirt(m, "team", 1.70, 1.10, .36, .24, cy=-.04, flare=1.45, mud=None, jit=(0, .1, .02, .12, .0, .08, .1, .03))  # great team cloak
    beast_head(m, 1.58, y=-.28, s=1.35, mat_="hide", snout=.14, tusks=True, horns=(.40, .20, .42))
    back_thorns(m, (-.24, 0, .24), (1.26, 1.46), (0, 1, .6), .16, .03)  # bone spurs on the back
    hand = barm(m, R, (-.46, -.55, 1.30), lean=.2, r=.095, l=(.40, .38), sw=.38)
    spiked_club(m, hand, V((.02, -.55, 1)), length=1.0, head_r=.20)
    barm(m, L, (.52, -.34, .86), lean=.2, r=.095, l=(.40, .38), sw=.38, hint=(0, .3, -1))
    for x in (-.12, .06, .22):  # trophy skulls on the belt
        m.blob((x, -.225 + abs(x - .05) * .25, .98), (.055, .05, .06), "bone", n=5)


# ---------------------------------------------------------------- the horn-caller
@unit("horn_caller", "Horn-Caller", "enemy")
def horn_caller(m):
    m.scale = FOOT
    # a goat-horned beast-priest with a thorned club, his great war-horn at his hip, a long team tabard over fur and hide
    hoof_legs(m, "pelt", stance=.15, fy=(-.10, .10), r=.078)
    torso(m, ["hide", "hide", "pelt"], bulk=1.02)
    tabard(m, "team", zt=1.46, zb=.40, w=.17, y=.14)
    skirt(m, "pelt", 1.60, 1.46, .20, .14, flare=1.3, mud=None, jit=(0, .03, .01, .04))  # fur collar
    skirt(m, "team", 1.54, 1.12, .22, .15, flare=1.6, mud=None, jit=(0, .08, .02, .1, .0, .06, .09, .03))  # team shoulder cloth
    belt(m, "leather", w=.33, d=.23)
    beast_head(m, 1.62, y=-.02, s=1.0, mat_="hide", snout=.10, horns=(.16, .22, -.18))  # horns sweep back
    m.limb((0, -.11, 1.50), (0, -.13, 1.34), .04, 0, "pelt", n=4)  # goat beard
    # the horn hangs from the belt at his left hip by two thongs, behind his hand: mouthpiece up at the back, bone bell down
    mp, mid, bell = V((.26, .34, 1.10)), V((.36, .24, .86)), V((.38, .02, .68))
    m.limb(mp, mid, .020, .050, "horn", n=6)
    m.limb(mid, bell, .050, .080, "horn", n=6)
    m.limb(bell, bell + V((.01, -.16, -.03)), .080, .14, "bone", n=6)  # flared bell
    for c, hook in ((mid + (mp - mid) * .45, V((.15, .10, 1.06))), (bell + (mid - bell) * .35, V((.17, -.03, 1.06)))):
        m.limb(c - V((0, .02, 0)), c + V((0, .02, 0)), .075, .075, "leather", n=6)  # a band round the horn
        m.limb(c, hook, .018, .018, "leather", n=4)  # and its thong up to the belt
    hand = barm(m, R, (-.32, -.30, 1.16), r=.055, sleeve="pelt", sw=.24, sz=1.40)
    spiked_club(m, hand, V((.05, -.45, 1)), length=.62, head_r=.105)
    barm(m, L, (.36, -.28, 1.06), r=.055, sleeve="pelt", hint=(0, .3, -1), sw=.24, sz=1.40)


# ---------------------------------------------------------------- the centaurs
@unit("centaur", "Centaur Skirmisher", "enemy")
def centaur(m):
    # light and fast: a lean horse body, a bare-chested horned man-half with a javelin cocked, a quiver of spare javelins on each flank
    centaur_body(m, "hide", "pelt")
    barrel_cloth(m, "team", .62, -.20, k=1.09, steps=4, drops=(.02, .14, .04, .10))
    for sx in (L, R):  # a leather javelin quiver on each flank, the points up out of it (owner 2026-12-22)
        a, b = V((sx * .37, .62, .96)), V((sx * .43, .12, 1.52))
        d = (b - a).normalized()
        m.limb(a, b, .075, .105, "leather", n=6)
        m.limb(b - d * .05, b + d * .02, .118, .118, "cloth_dark", n=6)  # rim
        m.limb(a + d * .22, a + d * .27, .098, .1, "cloth_dark", n=6)  # strap band
        m.limb((sx * .40, .36, 1.28), (0, .30, 1.56), .03, .03, "leather", n=4)  # the strap over the back
        for x, y in ((-.045, -.03), (.045, -.02), (0, .045), (.01, -.05)):
            s = V((x, y, abs(x)))
            m.limb(b + s * .8 - d * .10, b + s + d * .48, .014, .014, "wood", n=3)
            m.limb(b + s + d * .46, b + s + d * .66, .034, 0, "bone", wide=(1, .4))
    with m.at((0, -.64, .56), trunk=True):
        torso(m, ["skin", "skin", "pelt"], bulk=1.12)
        m.limb((.20, -.10, 1.44), (-.14, -.06, .98), .05, .05, "team", wide=(1, .4))  # sash
        skirt(m, "team", 1.52, 1.30, .17, .12, flare=1.5, mud=None, jit=(0, .06, .02, .09))
        beast_head(m, 1.62, s=1.12, mat_="skin", snout=.10, horns=(.10, .16, .20))
        with m.gear("far"):
            arm(m, L, (.28, -.46, 1.30), "skin", "hide", "horn", r=.055, hint=(0, .3, -1), sw=.28)
            hand = arm(m, R, (-.24, .06, 1.66), "skin", "hide", "horn", r=.055, hint=(.4, .6, -.2), sw=.28, elbow=True)
            with m.carry(hand), m.swing(hand), m.loose(LOAD):  # it leaves his hand, and points at the foe whatever the arm does
                bone_spear(m, hand, V((0, -1, .10)), back=.55, front=1.15, head=.26)
        side_arm(m, short_axe, "skin", "hide", "horn", r=.055, right=(-.28, -.30, 1.30), left=(.28, -.40, 1.24), hip=False, sw=.28)


@unit("centaur_lancer", "Centaur Lancer", "enemy")
def centaur_lancer(m):
    m.scale = 1.10
    # a heavy charger: bone-banded barding and a team caparison, a bull-skull helm with great horns, a couched lance
    centaur_body(m, "pelt", "pelt", barrel_mats=["pelt", "horn", "pelt", "horn"])
    barrel_cloth(m, "team", .95, -.18, k=1.15, steps=6, drops=(.05, .22, .08, .27, .12, .20))
    m.blob((0, -.70, 1.34), (.34, .30, .34), "horn", n=6)  # bone chest plate
    with m.at((0, -.64, .56), trunk=True):
        beast_torso(m, ["horn", "bone", "pelt"], bulk=1.38)
        skirt(m, "team", 1.54, 1.22, .22, .15, flare=1.5, mud=None)
        for sx in (L, R):
            m.blob((sx * .36, 0, 1.46), (.17, .15, .11), "bone", n=6)  # bone pauldrons
        m.blob((0, -.02, 1.62), (.14, .15, .16), "bone", n=6)  # skull helm
        m.limb((0, -.10, 1.60), (0, -.28, 1.55), .08, .06, "bone", n=4)
        for sx in (L, R):
            horn(m, (sx * .09, -.02, 1.70), sx, .30, .14, .42, .05)
        arm(m, L, (.34, -.34, 1.28), "pelt", "horn", "horn", r=.07, hint=(0, .3, -1), sw=.32)
        shield_round(m, (.36, -.44, 1.26), r=.25, face="team", yaw=-.3, boss="horn")
        hand = arm(m, R, (-.32, -.34, 1.30), "pelt", "horn", "horn", r=.07, sw=.32)
        bone_spear(m, hand, V((0, -.97, -.08)), back=.9, front=2.5, head=.40, pennant=True)


@unit("centaur_bow", "Centaur Bowman", "enemy")
def centaur_bow(m):
    # lean and tall, swept-back horns, a hooded team mantle, a great horn bow drawn from the stride
    centaur_body(m, "hide", "pelt")
    barrel_cloth(m, "team", .55, -.20, k=1.08, steps=4, drops=(.02, .14, .04, .10))
    with m.at((0, -.64, .56), trunk=True):
        torso(m, ["skin", "pelt", "pelt"], bulk=1.05)
        beast_head(m, 1.62, s=1.1, mat_="skin", snout=.10, horns=(.12, .26, -.22))
        hood(m, "pelt", 1.60)
        skirt(m, "team", 1.54, 1.26, .18, .12, flare=1.3, mud=None, jit=(0, .07, .02, .09, .0, .06, .03, .08))  # a short mantle: the quiver hangs over it
        quiver(m, (.12, .18, .82), (-.12, .19, 1.40), r=.06, arrows=6)
        with m.gear("far"):
            archer_arms(m, ("skin", "hide", "horn"), ("skin", "hide", "horn"), h=1.55, bulge=.30)
        side_arm(m, short_axe, "skin", "hide", "horn", r=.048, right=(-.28, -.30, 1.30), left=(.28, -.40, 1.24), hip=False)


@unit("stampede_lord", "Stampede Lord", "enemy")
def stampede_lord(m):
    m.scale = 1.16
    # the herd's war-chief: a mountain of fur and bone barding, a crown of antlers, a tall team war-banner, a spiked maul
    centaur_body(m, "pelt", "pelt", barrel_mats=["pelt", "horn", "pelt", "horn"])
    barrel_cloth(m, "team", 1.0, -.22, k=1.16, steps=6, drops=(.05, .24, .08, .28, .12, .22))
    m.blob((0, -.70, 1.36), (.37, .32, .38), "horn", n=6)
    spine = []  # spine spikes, rooted .04 into the cloth (its top is an 8-sided ring of k=1.16: apex at x=0, shoulder at .707)
    for x, ys in ((0, (.05, .27, .49, .71, .90)), (.13, (.16, .60)), (-.13, (.38, .82))):
        for y in ys:
            zc, rx, rz = barrel_at(y)
            spine.append((x, y, zc + 1.16 * rz * (1 - .293 * abs(x) / (1.16 * rx * .707)) - .04))
    thorns(m, spine, (0, .25, 1), .18, .035, "bone")
    with m.at((0, -.64, .56), trunk=True):
        beast_torso(m, ["pelt", "fur_pale", "pelt"], bulk=1.6, lean=.08, d=.17)
        skirt(m, "pelt", 1.62, 1.14, .28, .19, flare=1.5, mud=None, jit=(0, .1, .02, .12, .0, .08, .1, .03))  # shaggy mantle
        skirt(m, "team", 1.66, 1.34, .30, .21, cy=.04, flare=1.35, mud=None)
        for sx in (L, R):
            m.blob((sx * .40, -.04, 1.52), (.19, .16, .12), "bone", n=6)
        beast_head(m, 1.62, y=-.07, s=1.2, mat_="pelt", snout=.12, tusks=True, horns=None)
        for sx in (L, R):  # antler crown: two big horns and two tines each
            tip = horn(m, (sx * .05, -.07, 1.69), sx, .36, .26, .44, .06)
            horn(m, (sx * .06, -.05, 1.67), sx, .20, .34, .12, .04, drop=-.05)
        # the war-banner on its pole behind the shoulders
        m.limb((.12, .26, 1.0), (.12, .26, 3.00), .03, .022, "wood", n=5)
        m.plate([(0, 0), (.80, -.05), (.60, -.40), (.80, -.80), (0, -.85)], .02, "team", X((.12, .26, 2.98)) @ RZ)
        m.blob((.12, .26, 3.05), (.07, .07, .09), "bone", n=5)
        arm(m, L, (.40, -.38, 1.28), "pelt", "horn", "horn", r=.08, hint=(0, .3, -1), sw=.36)
        hand = arm(m, R, (-.38, -.40, 1.40), "pelt", "horn", "horn", r=.08, sw=.36)
        iron_mace(m, hand, V((.02, -.55, 1)))


@held
def iron_mace(m, hand, d, reach=1.0):
    """A big flanged mace: a long wooden haft with a leather grip wrap, a steel pommel, a heavy head of eight flanges round an
    iron core with rusted collars and a top spike, all on the haft line from the hand. Returns the head centre."""
    d = V(d).normalized()
    c = V(hand) + d * reach
    m.limb(V(hand) - d * .32, c, .03, .036, "wood", n=5)
    m.limb(V(hand) - d * .12, V(hand) + d * .26, .043, .043, "leather", n=5)  # grip wrap
    m.blob(V(hand) - d * .34, .055, "steel", n=5)  # pommel
    m.limb(c - d * .30, c - d * .12, .04, .10, "steel", n=6)  # socket
    m.blob(c, (.13, .13, .16), "steel", n=6)  # core
    for z in (-.15, .15):  # rusted collars
        m.limb(c + d * z, c + d * (z + .04 * (1 if z > 0 else -1)), .12, .12, "rust", n=8)
    ref = V((1, 0, 0)) if abs(d.x) < .9 else V((0, 1, 0))
    side = d.cross(ref).normalized()
    for k in range(8):  # flanges
        a = k * pi / 4
        v = (side * cos(a) + d.cross(side) * sin(a)).normalized()
        M = Matrix.Translation(c) @ Matrix((v, d.cross(v), d)).transposed().to_4x4()
        m.plate([(.07, -.14), (.21, -.09), (.27, 0), (.21, .09), (.07, .14)], .035, "steel" if k % 2 else "rust", M)
    m.limb(c + d * .15, c + d * .42, .06, 0, "steel", n=6)  # top spike
    return c


# ---------------------------------------------------------------- the hound
@unit("war_hound", "War-Hound", "enemy")
def war_hound(m):
    # a lean, deep-chested war-dog at the bound: bristled spine, a team war-coat on its back, bared teeth
    B = HOUND_BODY
    m.loft([ring_xz(y, zc, rx, rz, 6) for y, zc, rx, rz in B], ["pelt", "fur_pale", "fur_pale", "pelt", "pelt"])
    rings = [ring_xz(y, zc + .03, rx * 1.16, rz * .95, 8) for y, zc, rx, rz in B[1:5]]
    m.loft(rings, ["team"] * 3)  # the coat, over the back and flanks
    with m.part(MOUNT_NECK, (0, -.42, .80)):
        m.limb((0, -.42, .80), (0, -.74, .98), .13, .09, "pelt", n=6, wide=(.9, 1.1))  # neck
        m.blob((0, -.78, .99), (.085, .11, .09), "pelt", n=6)  # skull
        m.limb((0, -.82, .98), (0, -1.06, .90), .06, .042, "fur_pale", n=4)  # snout
        m.limb((0, -.86, .90), (0, -1.04, .84), .04, .03, "mud", n=4, wide=(1, .8))  # lower jaw, hanging open
        for sx in (L, R):
            m.limb((sx * .035, -1.00, .91), (sx * .035, -1.02, .86), .012, 0, "bone", n=3)  # fangs
            m.limb((sx * .07, -.76, 1.04), (sx * .12, -.72, 1.19), .035, 0, "pelt", n=3)  # ears
    thorns(m, [(0, y, hound_back(y) - .025) for y in HOUND_SPINE], (0, .35, 1), .13, .026, "pelt")  # bristles, rooted in the coat, leaning back
    quad_legs(m, "hound", (.068, .042, .030), (.088, .062, .034, .030), "pelt", "pelt", lambda f, t, front: paw(m, f, t, "pelt"), n=5)
    with m.tail():
        m.limb((0, .66, .74), (0, .92, .79), .04, .028, "pelt", n=4)
        m.limb((0, .92, .79), (0, 1.18, .98), .028, 0, "pelt", n=4)


# ---------------------------------------------------------------- the mangonel (phase 7 Task 14)
@unit("mangonel", "Mangonel", "player")
def mangonel(m):
    # a torsion stone-thrower on four wheels, cocked: the arm laid back with a stone in its cup, a padded stop beam in the
    # band's colour up front, a twisted rope skein at the pivot, a windlass at the rear and a crew of two
    for sx in (L, R):
        m.box((sx * .78, .30, .66), (.20, 3.8, .22), "wood")                 # side beams
        for y in (-1.2, 1.5):
            wheel(m, (sx * 1.00, y, .46))
            m.limb((0, y, .46), (sx * 1.00, y, .46), .05, .05, "wood", n=5)  # its half of the axle
        m.limb((sx * .78, -.75, .70), (sx * .52, -.55, 2.15), .09, .08, "wood", n=4)  # uprights
        m.limb((sx * .78, .45, .70), (sx * .60, -.45, 1.85), .07, .06, "wood", n=4)   # braces
        m.box((sx * .78, .85, .95), (.26, .34, .40), "wood")                 # skein housings
    for y in (-1.2, 1.5):
        m.limb((-1.0, y, .46), (1.0, y, .46), .05, .05, "rust", n=6)         # axles
    for y in (-1.6, -.4, .85, 2.05):
        m.box((0, y, .70), (1.5, .16, .14), "wood")                          # cross beams
    m.box((0, -.55, 2.18), (1.25, .22, .22), "wood")                          # stop beam ...
    m.box((0, -.42, 2.12), (1.0, .14, .30), "team")                          # ... and its padding
    m.limb((-.66, .85, .95), (.66, .85, .95), .16, .16, "leather", n=6)      # the twisted rope skein
    for x in (-.4, 0.0, .4):
        m.limb((x, .79, .95), (x, .91, .95), .175, .175, "rust", n=6)        # iron bands on it
    with m.part(ENGINE_ARM, (0, .85, .95)):                                  # the arm swings round the skein
        m.limb((0, .85, .95), (0, 2.55, 1.30), .10, .07, "wood", n=5)        # the arm, laid back
        m.blob((0, 2.70, 1.38), (.26, .26, .12), "leather", n=6)             # the cup ...
        with m.loose(LOAD):
            m.blob((0, 2.70, 1.52), .19, "mail", n=6)                        # ... and its stone
    m.limb((-.78, 2.05, .95), (.78, 2.05, .95), .09, .09, "wood", n=6)       # windlass
    for sx in (L, R):
        m.box((sx * .86, 2.05, .95), (.06, .06, .55), "wood")                # its handles
    m.limb((0, 2.05, .95), (0, 2.55, 1.28), .015, .015, "cloth", n=3)        # the pull rope
    for sx in (L, R):  # a handspike through the windlass, in both of a man's hands
        m.limb((sx * .78, 2.05, .95), (sx * 1.44, 2.05, 1.07), .03, .025, "wood", n=4)
    ram_crew(m, (-1.12, 2.45, 0))
    ram_crew(m, (1.12, 2.45, 0))



# ---------------- Hero types (phase D Part 2 Task 6)
# Five foot leaders from the kit's parts, each with its own helmet, cloak and weapon. They are drawn bigger than a
# trooper (UnitRenderer.HERO_SCALE) and carry a team-colour cloak so they read as the faction's.
@unit("marshal", "Marshal", "player")
def marshal(m):
    m.scale = FOOT * 1.06
    # an old field marshal: full plate, a wide plumed kettle helm, a team cloak, a heater shield and a raised arming sword
    legs(m, trousers=("cloth_dark", "cloth_dark"), shin=("steel", "steel"), boots=("steel", "steel"), stance=.18, fy=(-.12, .10), r=.08)
    torso(m, ["steel", "steel", "steel"], bulk=1.18, d=.135)
    belt(m, "leather", w=.40, d=.26)
    tabard(m, "team", zt=1.47, zb=.55, w=.17)
    skirt(m, "team", 1.50, .30, .20, .15, cy=.12, n=8, flare=1.45, mud=None, jit=(0, .1, .03, .16, .05, .12, .02, .08))  # long cloak
    m.limb((0, 0, 1.47), (0, 0, 1.58), .17, .13, "steel", n=6)
    head(m, 1.62)
    kettle(m, 1.68, 1.35)
    m.plate([(-.04, 0), (.04, 0), (.07, .30), (-.03, .40), (-.08, .26)], .03, "team", X((0, -.01, 1.88)) @ RZ)  # tall plume
    for sx in (L, R):
        m.blob((sx * .34, 0, 1.47), (.17, .15, .10), "steel", n=6)
    arm(m, L, (.30, -.30, 1.15), "steel", "steel", "steel", r=.058)
    shield_heater(m, (.34, -.38, 1.10), w=.24, h=.36, yaw=-.30)
    hand = arm(m, R, (-.26, -.34, 1.36), "steel", "steel", "steel", r=.058, hint=(-.4, .5, -1))
    sword(m, hand, V((0, -.2, 1)), blade=.85)


@unit("ranger", "Ranger", "player")
def ranger(m):
    m.scale = FOOT * 1.02
    # a woodland captain: green-brown leathers, a deep hood, a long cloak, a tall bow and a full quiver
    legs(m, trousers=("leather", "leather"), boots=("leather", "mud"), stance=.17, fy=(-.12, .10))
    torso(m, ["leather", "padded", "leather"], bulk=1.02)
    belt(m, "leather", w=.34, d=.23)
    skirt(m, "team", 1.48, .45, .19, .14, cy=.10, n=8, flare=1.40, mud=None, jit=(0, .12, .04, .18, .06, .14, .0, .1))  # cloak
    head(m, 1.61)
    hood(m, "cloth_dark", 1.61)
    m.limb((0, -.015, 1.43), (0, -.02, 1.53), .125, .095, "cloth_dark", n=8)  # a scarf wound close round the neck
    quiver(m, (.12, .20, 1.10), (.10, .22, 1.52), arrows=3)
    quiver(m, (-.12, .20, 1.10), (-.10, .22, 1.50), arrows=3, mat_="rust")
    with m.gear("far"):
        archer_arms(m, ("cloth_dark", "leather", "leather"), ("cloth_dark", "leather", "leather"), h=1.75, bulge=.28, r=.05)
    side_arm(m, short_sword(blade=.75), "cloth_dark", "leather", "leather")


@unit("ash_prophet", "Ash Prophet", "enemy")
def ash_prophet(m):
    m.scale = FOOT * 1.08
    # a gaunt old prophet in an ash-grey robe and a team mantle, a staff crowned with a ring of ash round a living coal, a skull-charm on a cord
    cult_robe(m, "ash", .33, .16, .22, stoop=.06, hemmat="char")
    skirt(m, "team", 1.44, 1.00, .24, .16, cy=-.04, n=8, flare=1.6, mud=None, jit=(0, .09, .02, .12, .04, .1, .0, .07))
    with m.at((0, -.05, 0)):
        head(m, 1.60, "skin")
        hood(m, "char", 1.62)
    m.box((0, -.15, 1.60), (.10, .02, .03), "ember")
    hand = V((-.27, -.34, 1.18))
    arm(m, R, hand, "ash", "ash", "skin", r=.05, hint=(-.5, .4, -1))
    with m.carry(hand):
        cult_staff(m, (-.27, -.30, 0), (-.27, -.38, 2.40))
        m.limb(V((-.27, -.38, 2.40)) + V((-.20, 0, 0)), V((-.27, -.38, 2.40)) + V((.20, 0, 0)), .02, .02, "char", n=4)  # the ring of ash (a bar seen end-on reads as a ring from above)
        for a in range(8):
            t = a * pi / 4
            m.blob(V((-.27 + .20 * cos(t), -.38, 2.40 + .20 * sin(t))), .035, "ash", n=4)
            u = t + pi / 4
            m.limb((-.27 + .20 * cos(t), -.38, 2.40 + .20 * sin(t)), (-.27 + .20 * cos(u), -.38, 2.40 + .20 * sin(u)), .014, .014, "char", n=4)
        cult_flame(m, (-.27, -.38, 2.34), h=.30, r=.07)
    hl = V((.26, -.44, 1.30))
    arm(m, L, hl, "ash", "ash", "skin", r=.05, hint=(.5, .4, -1))
    cult_chain(m, (.14, -.19, 1.40), (-.14, -.19, 1.40), sag=.12, n=6, r=.012, mat_="bone")
    m.blob((0, -.20, 1.24), .035, "bone", n=4)


@unit("pyre_marshal", "Pyre Marshal", "enemy")
def pyre_marshal(m):
    m.scale = FOOT * 1.10
    # the zealots' warleader: a sallow smock under scorched iron plate, a horned iron helm, a tall shield with the burning sun and a heavy war axe
    legs(m, trousers=("sallow_dark", "sallow"), boots=("char", "mud"), stance=.18, fy=(-.12, .12), r=.075)
    torso(m, ["steel", "steel", "sallow"], bulk=1.18, d=.14)
    skirt(m, "sallow", 1.00, .44, .19, .14, flare=1.35, jit=(0, .1, .02, .13, .04, .1, .01, .07))
    belt(m, "leather", w=.38, d=.25)
    for sx in (L, R):
        m.blob((sx * .35, 0, 1.46), (.17, .15, .11), "char", n=6)
    head(m, 1.62)
    m.lathe([(.14, -.07), (.15, .05), (.12, .13), (0, .17)], 6, "steel", X((0, -.01, 1.64)))
    m.box((0, -.14, 1.62), (.13, .02, .03), "ember")
    cult_horns(m, (0, 0, 1.76), sx_out=.16, up=.30)
    hr, hl = V((-.30, -.30, 1.18)), V((.28, -.34, 1.22))
    arm(m, R, hr, "sallow", "steel", "skin", r=.06, hint=(-.4, .5, -1))
    arm(m, L, hl, "sallow", "steel", "skin", r=.06, hint=(.4, .5, -1))
    war_axe(m, hr, s=1.35)
    cult_shield(m, hl + V((.03, -.09, .02)), yaw=.18)


@unit("veil_mother", "Veil Mother", "enemy")
def veil_mother(m):
    m.scale = FOOT * 1.04
    # a tall veiled matriarch: a dark robe, a team veil falling from a gold-pinned hood, a staff hung with a lamp and called imps' horns on her brow
    cult_robe(m, "sallow_dark", .34, .16, .22, stoop=.03, hemmat="char")
    m.box((0, -.150, .76), (.13, .02, .66), "sallow", rot=(.05, 0, 0))
    skirt(m, "team", 1.44, 1.02, .24, .16, n=8, flare=1.55, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))
    head(m, 1.62)
    hood(m, "sallow_dark", 1.63, veiled=True)
    m.plate([(-.14, .14), (.14, .14), (.20, -.34), (.10, -.38), (0, -.30), (-.10, -.39), (-.20, -.32)], .02, "team", X((0, -.14, 1.59)))
    m.plate([(-.22, .0), (.22, .0), (.30, -.50), (0, -.40), (-.30, -.48)], .02, "team", X((0, .09, 1.52)))
    cult_horns(m, (0, 0, 1.73), sx_out=.12, up=.25, mat_="bone")
    hand = V((-.28, -.32, 1.12))
    arm(m, R, hand, "sallow_dark", "bone", "bone", r=.05, hint=(-.5, .4, -1))
    with m.carry(hand):
        cult_staff(m, (-.28, -.28, .30), (-.28, -.34, 2.05))
        m.blob(V((-.28, -.36, 2.12)), .09, "bone", n=6)
        m.blob(V((-.28, -.445, 2.12)), (.04, .02, .04), "char", n=5)
        m.limb(V((-.28, -.34, 1.90)), V((-.28, -.40, 1.72)), .01, .01, "steel", n=3)
        m.blob(V((-.28, -.40, 1.64)), .07, "ember", n=5)  # a hanging lamp of embers
    hl = V((.24, -.48, 1.32))
    arm(m, L, hl, "sallow_dark", "bone", "bone", r=.05, hint=(.5, .4, -1))
    with m.carry(hl):
        for k in (-1, 0, 1):
            m.limb(hl, hl + V((k * .04, -.10, .08)), .012, 0, "bone", n=3)


@unit("cairn_lord", "Cairn Lord", "enemy")
def cairn_lord(m):
    m.scale = FOOT * 1.10
    # a barrow king: rusted plate over bone, a horned crown-helm, a long tattered cloak and a notched greatsword
    legs(m, trousers=("cloth_dark", "mud"), shin=("rust", "rust"), boots=("rust", "mud"), stance=.19, fy=(-.13, .12), r=.08)
    torso(m, ["rust", "rust", "steel"], bulk=1.24, d=.14)
    for i, y in enumerate((-.13, -.14, -.13)):  # ribs showing through the breastplate
        m.limb((-.12, y, 1.18 + i * .07), (.12, y, 1.18 + i * .07), .014, .014, "bone", n=3)
    belt(m, "leather", w=.42, d=.27)
    skirt(m, "team", 1.50, .26, .20, .15, cy=.12, n=8, flare=1.55, mud=None, jit=(0, .14, .03, .2, .06, .16, .0, .11))
    for sx in (L, R):
        m.blob((sx * .37, 0, 1.47), (.19, .16, .12), "rust", n=6)
        m.limb((sx * .40, 0, 1.55), (sx * .46, 0, 1.78), .05, 0, "bone", n=4)  # a spike of bone on each pauldron
    m.limb((0, 0, 1.47), (0, 0, 1.58), .18, .14, "rust", n=6)
    head(m, 1.63, "flesh_dead")
    m.lathe([(.14, -.08), (.15, .05), (.12, .13), (0, .17)], 6, "rust", X((0, -.01, 1.66)))
    m.box((0, -.140, 1.64), (.15, .02, .03), "glow")  # a green slit of light
    for sx in (L, R):  # two great horns
        m.limb((sx * .13, 0, 1.76), (sx * .26, -.04, 1.88), .04, .03, "bone", n=4)
        m.limb((sx * .26, -.04, 1.88), (sx * .24, -.14, 2.06), .03, 0, "bone", n=4)
    with wield(m, "great", ("rust", "rust", "steel"), ("rust", "bone", "steel"), r=.06) as (h, d, edge):
        g = h - d * .26
        m.limb(g, g + d * .40, .022, .022, "leather", n=4)
        m.limb(g + d * .40 - edge * .15, g + d * .40 + edge * .15, .02, .02, "rust")
        great_blade(m, g + d * .43, d, edge, 1.20, .22, .05, "rust")
    m.blob((.23, -.16, .93), (.055, .05, .06), "bone", n=5)


def bone_crown(m, z):
    """A band of rusted iron with a fan of long bones standing in it, the tallest over the brow."""
    m.lathe([(.108, -.03), (.128, -.02), (.136, .025), (.125, .055), (.09, .10), (0, .125)], 9, ["rust", "rust", "rust", "bone", "bone"], X((0, -.01, z + .05)))
    for k in range(-3, 4):
        a = rad(-90 + 27 * k)
        f = V((.128 * cos(a), -.01 + .128 * sin(a), z + .06))
        t = f + V((.055 * k, -.02 + .02 * abs(k), .44 - .075 * abs(k)))
        m.limb(f, t, .019, .015, "bone", n=5)
        for q in (-1, 1):  # the two knuckles of the end
            m.blob(t + V((q * .013, 0, .006)), (.019, .019, .020), "bone", n=5)
    m.blob((0, -.150, z + .075), (.030, .018, .030), "team", n=6)


@unit("pale_herald", "Pale Herald", "enemy")
def pale_herald(m):
    m.scale = FOOT * 1.06
    # a gaunt herald of the grave: a long pale gown, a crown of upright bones, a lantern pole held high that calls the dead
    n = 8
    jit = (0, .12, .04, .18, .06, .14, .0, .09)
    bot = [p + V((0, 0, jit[i])) for i, p in enumerate(ring(0, .02, .0, .36, .32, n))]
    mid = ring(0, .02, .18, .30, .26, n)
    top = ring(0, .0, .90, .17, .13, n)
    sh = ring(0, -.08, 1.30, .23, .14, n)
    nk = ring(0, -.16, 1.42, .09, .08, n)
    m.loft([bot, mid, top, sh, nk], ["mud", "bone", "cloth", "bone"])
    m.box((0, -.16, 1.0), (.14, .02, .90), "team", rot=(.08, 0, 0))
    skirt(m, "team", 1.46, 1.10, .22, .16, cy=-.06, n=8, flare=1.6, mud=None, jit=(0, .09, .02, .12, .05, .1, .0, .07))  # mantle
    head(m, 1.60, "bone")
    m.box((0, -.118, 1.58), (.11, .02, .035), "mud")
    bone_crown(m, 1.60)
    hr = arm(m, R, (-.28, -.36, 1.42), "bone", "bone", "bone", r=.048, hint=(-.5, .4, -1))
    lantern_pole(m, hr, V((0, -.05, 1)), back=1.0, front=1.05)
    arm(m, L, (.22, -.34, 1.18), "bone", "bone", "bone", r=.048, hint=(.5, .4, -1))
    m.box((.22, -.40, 1.22), (.15, .04, .20), "leather", rot=(.2, 0, 0))  # a book of names


@unit("grave_warden", "Grave Warden", "enemy")
def grave_warden(m):
    m.scale = FOOT * 1.04
    # a hulking tomb-keeper: a ragged hood and mantle, a sack-cloth apron, a round iron shield and a great spade-axe
    legs(m, trousers=("cloth_dark", "mud"), shin=("mail", "rot"), boots=("mud", "leather"), stance=.18, fy=(-.12, .11), r=.082)
    torso(m, ["mail", "cloth", "mail"], bulk=1.28, d=.14)
    belt(m, "leather", w=.44, d=.28)
    skirt(m, "cloth", 1.00, .40, .18, .14, n=7, flare=1.3, jit=(0, .1, .02, .08, .12, .01, .06))  # apron
    skirt(m, "team", 1.52, 1.12, .24, .17, n=8, flare=1.35, mud=None, jit=(0, .08, .02, .1, .04, .09, .0, .06))  # mantle
    head(m, 1.61, "flesh_dead")
    hood(m, "cloth_dark", 1.62)
    for sx in (L, R):
        m.blob((sx * .35, 0, 1.47), (.17, .15, .10), "mail", n=6)
    m.limb((0, 0, 1.47), (0, 0, 1.58), .18, .14, "mail", n=6)
    arm(m, L, (.30, -.32, 1.12), "mail", "rust", "leather", r=.06)
    shield_round(m, (.36, -.40, 1.10), r=.30, face="team", yaw=-.25, boss="steel")
    hr = arm(m, R, (-.22, -.30, 1.10), "mail", "mail", "leather", r=.06, hint=(-.4, .5, -1))
    polearm(m, hr, V((.05, -.35, .93)), back=.8, front=1.5, head="halberd")


# ---------------- The Beasts' heroes and siege engine (phase 8 Part 3 Task 4)
def boulder(m, c, r=.16):
    """A rough grey rock at centre c: a chipped blob with a couple of flinty facets and grit. Returns c."""
    m.blob(V(c), (r, r * .92, r * .88), "stone", n=6)
    for k in range(3):
        a = k * 2.1
        p = V(c) + V((cos(a) * r * .7, sin(a) * r * .55, r * .45))
        m.limb(p, p + V((cos(a) * r * .5, sin(a) * r * .35, r * .3)), r * .3, 0, "grey", n=4)
    return c


# ---------------------------------------------------------------- The Sun-Forged Crown (note 72)
@unit("musketeer", "Musketeer", "player")
def musketeer(m):
    m.scale = FOOT
    # the Crown's gun line, 17th century: buff coat over breeches, sash in the band's colour, wide felt hat with a plume, a bandolier of
    # wooden charges over the left shoulder, a matchlock with a long barrel
    legs(m, trousers=("cloth_dark", "cloth"), boots=("leather", "leather"), stance=.17, fy=(-.11, .11))
    torso(m, ["padded", "padded", "padded"], bulk=1.02)
    skirt(m, "padded", 1.00, .66, .175, .13, n=8, flare=1.3)
    belt(m, "leather", w=.35, d=.24)
    for sy in (-1, 1):  # sash from the left shoulder to the right hip, on the chest and on the back: three points, or the chest swallows it
        path = [(.17, sy * .085, 1.475), (.02, sy * .142, 1.27), (-.17, sy * .112, 1.03)]
        for a, b in zip(path, path[1:]):
            m.limb(a, b, .034, .034, "team", n=4, wide=(1.5, .7))
    for sy in (-1, 1):  # bandolier over the other shoulder, across the sash, chest and back
        path = [V((-.17, sy * .090, 1.475)), V((-.02, sy * .158, 1.27)), V((.17, sy * .125, 1.04))]
        for a, b in zip(path, path[1:]):
            m.limb(a, b, .022, .022, "leather", n=4, wide=(1.4, .6))
    for x in (-.17, .17):  # both straps go over the shoulder
        m.limb((x, -.095, 1.475), (x, .095, 1.475), .028, .028, "leather" if x < 0 else "team", n=4, wide=(1.3, .7))
    path = [V((-.17, -.090, 1.475)), V((-.02, -.158, 1.27)), V((.17, -.125, 1.04))]
    for a, b in zip(path, path[1:]):
        for t in (.3, .6, .9):  # the charges hang from it
            c = a.lerp(b, t)
            m.limb(c + V((0, -.008, .008)), c + V((0, -.016, -.085)), .017, .014, "wood", n=5)
    m.limb((0, 0, 1.44), (0, 0, 1.53), .15, .10, "cloth", n=8)                                     # falling collar
    head(m, 1.62)
    felt_hat(m, 1.70)
    with m.gear("far"):
        with wield(m, "crossbow", ("padded", "padded", "leather"), ("padded", "padded", "leather"), r=.052) as (g, d, edge):
            musket(m, g + V((0, .22, .03)), d)
        ramrod(m, g + d * .26, .80)
    side_arm(m, short_sword(), "padded", "padded", "leather")


def ramrod(m, hand, length):
    """The plain rod the free hand rams with (GameData.ANIM `spare`): wood with a blunt brass end, no arrow. It lies under the barrel at rest."""
    h, d = V(hand), V((0, -1, 0))
    with m.part(BODY, h), m.swing(h), m.loose(SPARE):
        m.limb(h - d * .03, h + d * (length - .05), .010, .010, "wood", n=5)
        m.limb(h + d * (length - .05), h + d * length, .014, .014, "brass", n=6)


def felt_hat(m, z, s=1.0, plume="team"):
    """Wide-brimmed felt hat, one side of the brim turned up, a plume in the band's colour lying back over it."""
    m.lathe([(.25 * s, .010), (.12 * s, .0), (.115 * s, .035)], 10, "cloth_dark", X((0, -.01, z)))
    m.lathe([(.118 * s, .0), (.105 * s, .09), (.075 * s, .125), (0, .13)], 8, "cloth_dark", X((0, -.01, z)))
    m.limb((0, -.01, z + .01), (0, -.01, z + .035), .124 * s, .120 * s, "leather", n=8)            # hat band
    m.limb((.11 * s, -.06, z + .04), (.15 * s, .10, z + .11), .022, .040, plume, n=5, wide=(.5, 1))
    m.limb((.15 * s, .10, z + .11), (.12 * s, .27, z + .05), .040, .012, plume, n=5, wide=(.5, 1))


def musket(m, butt, d, length=1.36):
    """Matchlock with the butt at `butt`, aimed along d: walnut stock under a long barrel, lock and match, ramrod in its groove."""
    g, d = V(butt), V(d).normalized()
    up = V((0, 0, 1)) - d * d.z
    m.limb(g, g + d * .20, .060, .034, "wood", n=4, wide=(.6, 1.2))              # butt
    m.limb(g + d * .18, g + d * (length - .10), .030, .022, "wood", n=4, wide=(.9, 1.2))  # fore stock
    m.limb(g + d * .26 + up * .034, g + d * length + up * .034, .021, .017, "steel", n=6)  # barrel
    m.limb(g + d * (length - .04) + up * .034, g + d * length + up * .034, .024, .024, "steel", n=6)
    m.box(g + d * .30 + up * .02 + V((-.032, 0, 0)), (.02, .13, .05), "steel")   # lock plate ...
    m.limb(g + d * .33 + up * .04 + V((-.045, 0, 0)), g + d * .27 + up * .09 + V((-.045, 0, 0)), .009, .009, "rust", n=4)  # ... and the cock
    m.blob(g + d * .27 + up * .095 + V((-.045, 0, 0)), .013, "lamp", n=4)        # burning match in it


def morion(m, z, s=1.0, plume="team"):
    """The Crown's infantry helmet: a high comb over a brim that rises to a point before and behind."""
    m.lathe([(.135 * s, .0), (.13 * s, .07), (.09 * s, .15), (0, .18)], 8, "steel", X((0, -.01, z)))
    m.plate([(-.15 * s, .06), (.15 * s, .06), (.10 * s, .22), (0, .27), (-.10 * s, .22)], .018, "steel", X((0, -.01, z)) @ RZ)  # comb
    for sy in (-1, 1):
        m.limb((0, -.01 + sy * .08, z + .005), (0, -.01 + sy * .27 * s, z + .055), .17 * s, .02, "steel", n=6, wide=(.14, 1))  # brim
    m.limb((.06, .10, z + .06), (.09, .26, z + .13), .030, .012, plume, n=5, wide=(.5, 1))


def cuirass(m, z=1.27):
    """Breast and back plate with a ridge in front, tassets over the thighs."""
    m.limb((0, 0, z - .20), (0, 0, z + .16), .20, .235, "steel", n=8, wide=(1, .72))
    m.limb((0, -.155, z - .19), (0, -.185, z + .10), .030, .020, "steel", n=4)
    for sx in (L, R):
        m.box((sx * .12, -.13, z - .33), (.19, .035, .24), "steel", rot=(.14, 0, 0))


@held
def pistol(m, grip, d, length=.42):
    """Wheel-lock pistol: a drooping butt with a round pommel in the fist, the barrel along d."""
    g, d = V(grip), V(d).normalized()
    up = V((0, 0, 1)) - d * d.z
    m.limb(g + d * .06 + up * .03, g - d * .07 - up * .07, .024, .022, "wood", n=5)
    m.blob(g - d * .08 - up * .08, (.032, .032, .032), "brass", n=5)
    m.limb(g + d * .04 + up * .035, g + d * (length - .06) + up * .035, .024, .018, "wood", n=4)
    m.limb(g + d * .06 + up * .058, g + d * length + up * .058, .017, .015, "steel", n=6)
    m.limb(g + d * .10 + up * .045 + V((-.03, 0, 0)), g + d * .10 + up * .045 + V((-.012, 0, 0)), .034, .034, "steel", n=8)  # the wheel


@unit("pikeman", "Pikeman", "player")
def pikeman(m):
    m.scale = FOOT
    # the wall before the guns: morion, breastplate and tassets over a buff coat, a pike of five metres in both hands
    legs(m, trousers=("cloth_dark", "cloth"), boots=("leather", "leather"), stance=.18, fy=(-.13, .11), r=.075)
    torso(m, ["padded", "padded", "padded"], bulk=1.04)
    skirt(m, "team", 1.02, .70, .175, .13, n=8, flare=1.32)
    cuirass(m)
    belt(m, "leather", w=.36, d=.25)
    m.limb((0, 0, 1.44), (0, 0, 1.54), .15, .10, "cloth", n=8)
    head(m, 1.62)
    morion(m, 1.70)
    with wield(m, "pole", ("padded", "padded", "leather"), ("padded", "padded", "leather"), r=.054) as (g, d, edge):
        polearm(m, g, d, back=1.15, front=3.45, head="spear", r=.024)


@unit("swordbearer", "Swordbearer", "player")
def swordbearer(m):
    m.scale = FOOT
    # sword and target: goes under the pikes; morion, cuirass, a steel-rimmed round shield in the band's colour
    legs(m, trousers=("cloth", "cloth_dark"), boots=("leather", "leather"), stance=.18, fy=(-.13, .11), r=.075)
    torso(m, ["padded", "padded", "padded"], bulk=1.06)
    skirt(m, "cloth_dark", 1.02, .70, .175, .13, n=8, flare=1.32)
    cuirass(m)
    belt(m, "team", w=.37, d=.26)
    m.limb((0, 0, 1.44), (0, 0, 1.54), .15, .10, "cloth", n=8)
    head(m, 1.62)
    morion(m, 1.70, 1.04)
    hand = arm(m, R, (-.27, -.30, 1.20), "padded", "padded", "leather", r=.054)
    sword(m, hand, V((0, -.45, .90)), blade=.92)
    arm(m, L, (.28, -.30, 1.10), "padded", "padded", "leather", r=.054)
    shield_round(m, (.30, -.40, 1.10), r=.33, face="team", yaw=-.15, boss="brass")


@unit("grenadier", "Grenadier", "player")
def grenadier(m):
    m.scale = FOOT * 1.04
    # a big man with a tall cap instead of a hat, which would be in the way of his arm; a satchel of iron grenades, a burning match on his chest
    legs(m, trousers=("cloth_dark", "cloth_dark"), boots=("leather", "leather"), stance=.18, fy=(-.12, .11), r=.078)
    torso(m, ["padded", "padded", "padded"], bulk=1.10)
    skirt(m, "team", 1.03, .62, .18, .135, n=8, flare=1.3)
    belt(m, "leather", w=.37, d=.26)
    for sy in (-1, 1):  # the satchel's strap, chest and back, over the right shoulder
        path = [(-.17, sy * .095, 1.475), (.0, sy * .160, 1.27), (.19, sy * .125, 1.02)]
        for a, b in zip(path, path[1:]):
            m.limb(a, b, .026, .026, "leather", n=4, wide=(1.4, .6))
    m.limb((-.17, -.10, 1.475), (-.17, .10, 1.475), .028, .028, "leather", n=4, wide=(1.3, .7))
    m.box((.25, .03, .90), (.12, .26, .22), "leather")
    m.box((.255, .03, 1.00), (.14, .28, .05), "leather")
    m.limb((0, 0, 1.44), (0, 0, 1.54), .15, .10, "cloth", n=8)
    head(m, 1.62)
    m.lathe([(.135, .0), (.13, .08), (.08, .24), (0, .36)], 8, "team", X((0, -.01, 1.70)))  # tall cap ...
    m.lathe([(.145, -.01), (.145, .06), (.125, .065)], 8, "hide", X((0, -.01, 1.70)))       # ... with a fur band
    with m.gear("far"):
        hand = arm(m, R, (-.29, -.20, 1.08), "padded", "padded", "leather", r=.056)
        with m.carry(hand), m.loose(LOAD):
            grenade(m, hand + V((0, -.02, -.07)))
        arm(m, L, (.25, -.24, 1.04), "padded", "padded", "leather", r=.056)
    side_arm(m, short_sword(), "padded", "padded", "leather", r=.056)


def grenade(m, c):
    m.blob(c, (.078, .078, .078), "char", n=8)
    m.limb(c + V((0, 0, .065)), c + V((0, 0, .115)), .022, .018, "wood", n=5)
    m.blob(c + V((0, 0, .125)), .020, "lamp", n=4)


@unit("pistoleer", "Pistoleer", "player")
def pistoleer(m):
    # light horse of the Crown: rides up, fires, turns away and loads; buff coat, wide hat, a pair of holsters before the saddle
    horse(m, "hide", poll=(-1.10, 1.80), muzzle=(-1.50, 1.38))
    barrel_cloth(m, "team", .55, -.45, k=1.09, steps=4, drops=(.02, .10, .02, .10))
    m.box((0, .06, 1.52), (.28, .46, .08), "leather")
    for sx in (L, R):
        m.limb((sx * .20, -.30, 1.56), (sx * .32, -.24, 1.24), .055, .035, "leather", n=5)  # holster
    with m.at((0, 0, .66)):
        seat(m, sx_leg=.34, foot_y=-.06)
        torso(m, ["padded", "padded", "padded"], bulk=.98)
        skirt(m, "padded", 1.0, .80, .16, .12, flare=1.25)
        belt(m, "team", w=.33, d=.23)
        m.limb((0, 0, 1.44), (0, 0, 1.53), .145, .10, "cloth", n=8)
        head(m, 1.62)
        felt_hat(m, 1.70, .92)
        with m.gear("far"):
            arm(m, L, (.14, -.42, 1.10), "padded", "padded", "leather", r=.048, hint=(0, .2, -1))
            hand = arm(m, R, (-.24, -.50, 1.36), "padded", "padded", "leather", r=.048)
            pistol(m, hand, V((0, -1, .02)))
        side_arm(m, short_sword(blade=.75), "padded", "padded", "leather", r=.048, right=(-.28, -.30, 1.30), left=(.16, -.42, 1.10), hip=False)


@unit("cuirassier", "Cuirassier", "player")
def cuirassier(m):
    m.scale = 1.04
    # heavy horse of the Crown: three-quarter armour, closed burgonet, a long straight sword; the horse bare but for a cloth
    horse(m, "hide")
    barrel_cloth(m, "team", .80, -.55, k=1.13, steps=6, drops=(.05, .16, .16, .16, .16, .05))
    m.box((0, .08, 1.55), (.36, .54, .10), "leather")
    with m.at((0, 0, .70)):
        seat(m, sx_leg=.39, foot_y=-.06, trousers="steel", boots="leather")
        torso(m, ["steel", "steel", "steel"], bulk=1.12, d=.13)
        skirt(m, "cloth_dark", 1.03, .78, .18, .13, flare=1.28)
        cuirass(m)
        for sy in (-1, 1):  # sash over the armour, chest and back
            path = [(.18, sy * .115, 1.475), (.0, sy * .205, 1.27), (-.19, sy * .165, 1.04)]
            for a, b in zip(path, path[1:]):
                m.limb(a, b, .036, .036, "team", n=4, wide=(1.5, .7))
        m.limb((.18, -.12, 1.475), (.18, .12, 1.475), .036, .036, "team", n=4, wide=(1.3, .7))
        belt(m, "leather", w=.38, d=.27)
        m.limb((0, 0, 1.45), (0, 0, 1.56), .16, .12, "steel", n=8)
        head(m, 1.62)
        m.lathe([(.14, -.09), (.15, .06), (.12, .15), (0, .20)], 8, "steel", X((0, -.01, 1.64)))
        m.box((0, -.15, 1.64), (.17, .02, .026), "mud")
        m.box((0, -.16, 1.70), (.20, .10, .018), "steel", rot=(.25, 0, 0))  # peak
        m.limb((0, .10, 1.82), (0, .32, 1.76), .05, .02, "team", n=5, wide=(.5, 1))
        for sx in (L, R):
            m.blob((sx * .285, 0, 1.42), (.115, .13, .095), "steel", n=8)
        arm(m, L, (.16, -.44, 1.12), "steel", "steel", "leather", r=.054, hint=(0, .2, -1))
        hand = arm(m, R, (-.27, -.30, 1.30), "steel", "steel", "leather", r=.054)
        sword(m, hand, V((-.03, -.50, .75)), blade=1.0)


@unit("engineer", "Engineer", "player")
def engineer(m):
    m.scale = FOOT
    # the man who keeps the machines alive: rolled sleeves, leather apron, goggles up on a flat cap, a long wrench in the fist, a tool bag
    legs(m, trousers=("cloth_dark", "cloth"), boots=("leather", "leather"), stance=.15, fy=(-.09, .09))
    torso(m, ["cloth", "cloth", "cloth"], bulk=1.02)
    skirt(m, "leather", 1.05, .52, .165, .13, n=8, flare=1.22)
    m.box((0, -.150, 1.24), (.27, .035, .38), "leather")  # bib of the apron ...
    for sx in (L, R):                                      # ... its straps go over the shoulders and meet at the back
        path = [(sx * .11, -.155, 1.42), (sx * .13, 0, 1.485), (sx * .10, .135, 1.36), (0, .145, 1.06)]
        for a, b in zip(path, path[1:]):
            m.limb(a, b, .020, .020, "leather", n=4, wide=(1.3, .7))
    belt(m, "team", w=.36, d=.27)
    m.limb((0, 0, 1.44), (0, 0, 1.53), .145, .10, "team", n=8)  # neckerchief in the band's colour
    m.box((.25, .02, .90), (.12, .24, .18), "leather")          # tool bag, a hammer and tongs look out
    m.limb((.25, -.04, .92), (.25, -.04, 1.10), .012, .012, "wood", n=5)
    m.box((.25, -.04, 1.11), (.05, .12, .045), "steel")
    m.limb((.25, .07, .92), (.25, .07, 1.08), .013, .010, "steel", n=5)
    head(m, 1.62)
    m.lathe([(.145, .0), (.15, .04), (.10, .085), (0, .095)], 9, "cloth_dark", X((0, -.01, 1.70)))  # flat cap
    m.box((0, -.17, 1.715), (.18, .10, .018), "cloth_dark", rot=(.15, 0, 0))                         # its peak
    for sx in (L, R):
        m.limb((sx * .05, -.135, 1.765), (sx * .05, -.175, 1.77), .036, .036, "brass", n=8)            # goggles
    hand = arm(m, R, (-.29, -.30, 1.06), "cloth", "skin", "leather", r=.052)
    wrench(m, hand, V((0, -.55, .83)))
    arm(m, L, (.26, -.28, 1.04), "cloth", "skin", "leather", r=.052)


@held
def wrench(m, grip, d, length=.62):
    """A long iron wrench: the bar through the fist, an open jaw at its head."""
    g, d = V(grip), V(d).normalized()
    side = d.cross(V((1, 0, 0))).normalized()
    m.limb(g - d * .10, g + d * length, .018, .020, "steel", n=6)
    m.limb(g + d * (length - .02), g + d * (length + .07), .050, .055, "steel", n=6, wide=(.45, 1))
    for s in (-1, 1):
        m.limb(g + d * (length + .05) + side * s * .038, g + d * (length + .16) + side * s * .045, .022, .016, "steel", n=4)


@unit("powder_master", "Powder Master", "player")
def powder_master(m):
    m.scale = FOOT * 1.03
    # master of the guns: long coat, wide hat, a linstock taller than himself with a burning match, a powder keg on his back
    legs(m, trousers=("cloth_dark", "cloth_dark"), boots=("leather", "leather"), stance=.14, fy=(-.08, .08))
    torso(m, ["cloth_dark", "cloth_dark", "cloth_dark"], bulk=1.12)
    skirt(m, "cloth_dark", 1.03, .40, .185, .14, n=8, flare=1.35)
    m.box((0, -.155, 1.24), (.09, .03, .42), "team")  # the coat's facing in the band's colour
    belt(m, "leather", w=.39, d=.28)
    m.limb((0, 0, 1.45), (0, 0, 1.54), .15, .105, "cloth", n=8)
    for sx in (L, R):  # the keg hangs on two straps over the shoulders
        path = [(sx * .13, -.115, 1.14), (sx * .14, -.150, 1.36), (sx * .14, 0, 1.495), (sx * .11, .19, 1.38)]
        for a, b in zip(path, path[1:]):
            m.limb(a, b, .022, .022, "leather", n=4, wide=(1.3, .7))
    m.limb((-.19, .27, 1.27), (.19, .27, 1.27), .135, .135, "wood", n=10)
    for x in (-.15, 0, .15):
        m.limb((x - .012, .27, 1.27), (x + .012, .27, 1.27), .142, .142, "steel", n=10)
    head(m, 1.62)
    felt_hat(m, 1.70, 1.06)
    hand = arm(m, R, (-.30, -.34, 1.14), "cloth_dark", "cloth_dark", "leather", r=.054)
    with m.carry(hand):  # linstock: a staff with a two-armed fork, the match wound round it and burning at one end
        foot, top = hand - V((0, 0, 1.12)), hand + V((0, 0, .92))
        m.limb(foot, top, .020, .018, "wood", n=6)
        m.limb(top - V((0, 0, .02)), top + V((0, 0, .20)), .026, 0, "steel", n=5)
        for sx in (L, R):
            m.limb(top + V((0, 0, .02)), top + V((sx * .11, 0, .11)), .014, .010, "steel", n=5)
        m.limb(top + V((-.11, 0, .11)), top + V((-.13, 0, .17)), .010, .010, "bone", n=5)
        m.blob(top + V((-.13, 0, .19)), .022, "lamp", n=5)
        m.limb(top - V((0, 0, .32)), top - V((0, 0, .12)), .027, .027, "bone", n=6)
    hand = arm(m, L, (.25, -.36, 1.14), "cloth_dark", "cloth_dark", "leather", r=.054)
    pistol(m, hand, V((-.12, -1, .06)), length=.46)  # a loaded pistol in the other hand (owner note 130)


@unit("great_cannon", "Great Cannon", "player")
def great_cannon(m):
    # a bronze siege gun on a two-wheeled carriage: two heavy cheeks run back to a trail on the ground, the barrel lies on its trunnions
    # between them with a wedge under the breech, a sun in the band's colour over the vent; powder keg, balls and a crew of two
    for sx in (L, R):
        wheel(m, (sx * .82, -.55, .72), r=.72, t=.16)
        m.limb((sx * .42, -1.05, 1.02), (sx * .42, .55, .92), .21, .21, "wood", n=4, wide=(1.1, .42))  # cheek, level part ...
        m.limb((sx * .42, .45, .92), (sx * .20, 2.55, .22), .19, .13, "wood", n=4, wide=(.42, 1.1))    # ... and down to the trail
        for y, z in ((-.95, 1.03), (.35, .95)):
            m.box((sx * .42, y, z), (.21, .09, .46), "rust")                                            # iron bands
        m.box((sx * .42, -.55, 1.24), (.22, .34, .10), "rust")                                          # trunnion caps
    m.limb((-.86, -.55, .72), (.86, -.55, .72), .075, .075, "rust", n=8)                                # axle
    m.box((0, -.55, .82), (.92, .26, .20), "wood")                                                      # axle bed, up to the cheeks
    for y, z, w in ((.30, .92, .80), (1.20, .68, .66), (2.05, .40, .46)):
        m.box((0, y, z), (w, .16, .16), "wood")                                                         # cross pieces
    m.box((0, 2.56, .16), (.52, .30, .24), "rust")                                                      # shoe of the trail
    m.box((0, .34, 1.06), (.34, .40, .16), "wood")                                                      # wedge under the breech
    with m.part(ENGINE_ARM, (0, -.55, 1.24)):                                                           # rocks on its trunnions when it fires
        m.limb((-.52, -.55, 1.24), (.52, -.55, 1.24), .075, .075, "brass", n=8)
        m.limb((0, .62, 1.27), (0, -.60, 1.31), .275, .245, "brass", n=12)                              # breech ...
        m.limb((0, -.58, 1.31), (0, -2.30, 1.37), .225, .165, "brass", n=12)                            # ... and chase
        for y, r in ((.58, .305), (.05, .285), (-.58, .270), (-1.35, .222)):
            z = 1.27 + (.62 - y) * .034
            m.limb((0, y + .04, z), (0, y - .04, z), r, r, "brass", n=12)                               # rings
        m.limb((0, -2.24, 1.368), (0, -2.42, 1.374), .205, .225, "brass", n=12)                         # muzzle swell ...
        m.limb((0, -2.405, 1.374), (0, -2.43, 1.375), .115, .115, "mud", n=10)                          # ... and the bore
        m.limb((0, .60, 1.27), (0, .84, 1.262), .07, .05, "brass", n=8)
        m.blob((0, .88, 1.26), (.095, .095, .095), "brass", n=8)                                        # the knob
        m.box((0, .24, 1.565), (.34, .34, .05), "team")                                                 # cloth over the vent ...
        m.lathe([(.085, 0), (.085, .03), (0, .04)], 10, "brass", X((0, .24, 1.585)))                    # ... with the sun
        for a in range(8):
            t = a * pi / 4
            m.limb((.08 * cos(t), .24 + .08 * sin(t), 1.595), (.155 * cos(t), .24 + .155 * sin(t), 1.59), .02, 0, "brass", n=4)
    m.box((0, 1.62, .53), (.56, .30, .14), "wood")
    m.limb((-.21, 1.62, .76), (.21, 1.62, .76), .17, .17, "wood", n=10)                                 # powder keg strapped on the trail: nothing stands on the ground
    for x in (-.14, .14):
        m.limb((x - .02, 1.62, .76), (x + .02, 1.62, .76), .182, .182, "rust", n=10)
    for x, z in ((-.11, .575), (.11, .575), (0, .74)):
        m.blob((x, 2.05, z), (.115, .115, .115), "char", n=8)                                           # balls behind it
    crown_gunner(m, (1.30, .05, 0))
    with m.at((-1.10, 1.55, 0)):
        crown_crew(m, (0, 0, 0))
        hand = arm(m, R, (-.24, -.36, 1.10), "padded", "padded", "leather", r=.05)
        with m.carry(hand):  # sponge and rammer on one long pole
            m.limb(hand + V((0, .25, -.95)), hand + V((0, -.22, .95)), .020, .020, "wood", n=5)
            m.limb(hand + V((0, -.20, .86)), hand + V((0, -.27, 1.14)), .075, .075, "hide", n=8)
        arm(m, L, (.20, -.36, 1.18), "padded", "padded", "leather", r=.05)


def hero_sash(m, front=.150, back=.150):
    """A broad sash from the left shoulder to the right hip, chest and back, a knot at the hip."""
    for sy, d in ((-1, front), (1, back)):
        path = [(.18, sy * d * .62, 1.475), (.0, sy * (d + .035), 1.27), (-.19, sy * d * .85, 1.03)]
        for a, b in zip(path, path[1:]):
            m.limb(a, b, .042, .042, "team", n=4, wide=(1.6, .6))
    m.limb((.18, -front * .62, 1.475), (.18, back * .62, 1.475), .042, .042, "team", n=4, wide=(1.4, .6))
    m.blob((-.215, -.02, 1.02), (.05, .07, .05), "team", n=6)
    m.limb((-.225, -.02, 1.02), (-.25, .0, .74), .035, .050, "team", n=4, wide=(.5, 1))


@unit("captain_general", "Captain-General", "player")
def captain_general(m):
    m.scale = FOOT * 1.07
    # the commander of the Crown's foot: blackened three-quarter armour edged in brass, a morion with a great plume, a cloak, a drawn sword and a baton
    legs(m, trousers=("cloth_dark", "cloth_dark"), boots=("leather", "leather"), stance=.18, fy=(-.13, .11), r=.082)
    torso(m, ["padded", "steel", "steel"], bulk=1.12, d=.13)
    skirt(m, "cloth_dark", 1.03, .66, .185, .14, n=8, flare=1.32)
    skirt(m, "team", 1.48, .45, .20, .14, cy=.11, n=8, flare=1.42, mud=None, jit=(0, .10, .04, .14, .06, .12, .0, .08))  # cloak
    cuirass(m)
    for z in (1.10, 1.425):
        m.limb((0, 0, z - .015), (0, 0, z + .015), .228, .240, "brass", n=8, wide=(1, .73))  # brass edges of the plate
    belt(m, "leather", w=.39, d=.28)
    m.lathe([(.05, 0), (.05, .02), (0, .03)], 8, "brass", X((0, -.185, 1.33)) @ Matrix.Rotation(pi / 2, 4, "X"))  # the sun on his chest
    for a in range(8):
        t = a * pi / 4
        m.limb((.045 * cos(t), -.188, 1.33 + .045 * sin(t)), (.095 * cos(t), -.186, 1.33 + .095 * sin(t)), .014, 0, "brass", n=4)
    for sx in (L, R):
        m.blob((sx * .295, 0, 1.43), (.13, .14, .10), "steel", n=8)
    m.limb((0, 0, 1.45), (0, 0, 1.545), .17, .11, "bone", n=9)  # white collar
    head(m, 1.62)
    morion(m, 1.70, 1.08)
    for k in range(3):
        m.limb((0, .10 + k * .05, 1.86 - k * .02), (0, .33 + k * .05, 1.96 - k * .11), .045, .020, "team", n=5, wide=(.6, 1))  # the plume
    hand = arm(m, R, (-.27, -.32, 1.22), "steel", "steel", "leather", r=.058)
    sword(m, hand, V((-.02, -.45, .90)), blade=.95)
    hl = arm(m, L, (.27, -.32, 1.10), "steel", "steel", "leather", r=.058)
    with m.carry(hl):
        m.limb(V(hl) + V((-.03, .08, -.10)), V(hl) + V((.04, -.16, .24)), .026, .026, "wood", n=8)  # baton with brass caps
        m.limb(V(hl) + V((.036, -.145, .22)), V(hl) + V((.045, -.175, .262)), .034, .034, "brass", n=8)


@unit("engine_master", "Master of Engines", "player")
def engine_master(m):
    m.scale = FOOT * 1.08
    # broad and scorched: a long leather coat, a heavy apron, goggles over his eyes, a two-handed sledge, a coil of brass pipe and tools on the back
    legs(m, trousers=("cloth_dark", "cloth_dark"), boots=("leather", "steel"), stance=.19, fy=(-.13, .11), r=.086)
    torso(m, ["leather", "leather", "leather"], bulk=1.26, d=.14)
    skirt(m, "leather", 1.05, .42, .205, .155, n=8, flare=1.32)
    m.box((0, -.180, 1.22), (.30, .035, .40), "hide")           # apron, bib and lap
    m.box((0, -.215, .80), (.32, .035, .46), "hide", rot=(.10, 0, 0))
    m.box((0, -.200, 1.30), (.13, .02, .13), "team")            # the band's cloth sewn on it
    belt(m, "team", w=.43, d=.31)
    for sx in (L, R):
        m.blob((sx * .33, 0, 1.45), (.14, .14, .10), "steel", n=8)
        path = [(sx * .13, -.175, 1.41), (sx * .14, 0, 1.50), (sx * .12, .185, 1.38)]
        for a, b in zip(path, path[1:]):
            m.limb(a, b, .024, .024, "leather", n=4, wide=(1.3, .7))
    for z, r in ((1.12, .15), (1.17, .15), (1.22, .15), (1.27, .15)):  # a coil of pipe on his back
        m.lathe([(r, -.022), (r + .022, 0), (r, .022), (r - .022, 0), (r, -.022)], 10, "brass", X((0, .30, z)))
    m.box((0, .19, 1.20), (.30, .06, .34), "wood")               # the board it hangs on
    m.limb((0, 0, 1.45), (0, 0, 1.55), .17, .12, "team", n=8)
    head(m, 1.62)
    m.lathe([(.135, .02), (.13, .08), (.08, .14), (0, .155)], 9, "leather", X((0, -.01, 1.655)))  # leather cap
    m.limb((0, -.01, 1.665), (0, -.01, 1.695), .145, .145, "leather", n=9)
    for sx in (L, R):
        m.limb((sx * .052, -.125, 1.665), (sx * .052, -.180, 1.667), .040, .040, "brass", n=8)
        m.limb((sx * .052, -.178, 1.667), (sx * .052, -.186, 1.667), .028, .028, "mud", n=8)
    m.limb((0, -.10, 1.55), (0, -.13, 1.43), .085, .035, "cloth_dark", n=6)  # beard
    with wield(m, "great", ("leather", "leather", "leather"), ("leather", "leather", "leather"), r=.062) as (g, d, edge):
        side = d.cross(V(edge)).normalized()
        m.limb(g - d * .30, g + d * .92, .024, .024, "wood", n=6)
        c = g + d * .92
        m.limb(c - V(edge) * .19, c + V(edge) * .19, .085, .085, "steel", n=8)
        for s in (-1, 1):
            m.limb(c + V(edge) * s * .15, c + V(edge) * s * .19, .097, .097, "brass", n=8)
        m.limb(c - d * .10, c + d * .12, .036, .036, "rust", n=6)


@unit("grand_lancer", "Grand Lancer", "player")
def grand_lancer(m):
    m.scale = 1.08
    # leader of the Crown's horse: bright armour, a burgonet with a crest of plumes, a long lance with a sun pennon, a caparisoned charger
    horse(m, "hide")
    barrel_cloth(m, "team", .98, -.62, k=1.16, steps=8, drops=(.10, .26, .26, .26, .26, .26, .26, .10))
    with neck(m):
        m.limb((0, -1.10, 1.70), (0, -1.55, 1.50), .13, .08, "steel", n=4, wide=(.95, 1.0))
        m.lathe([(.045, 0), (.045, .02), (0, .03)], 8, "brass", X((0, -1.34, 1.690)) @ Matrix.Rotation(.45, 4, "X"))
        m.plate([(-.05, 0), (.05, 0), (.08, .30), (-.03, .42)], .035, "team", X((0, -1.03, 1.90)) @ RZ)
    m.box((0, .08, 1.55), (.36, .54, .10), "leather")
    with m.at((0, 0, .70)):
        seat(m, sx_leg=.40, foot_y=-.06, trousers="steel", boots="steel")
        torso(m, ["steel", "steel", "steel"], bulk=1.14, d=.13)
        skirt(m, "team", 1.03, .76, .185, .135, flare=1.30)
        cuirass(m)
        hero_sash(m, .165, .165)
        belt(m, "leather", w=.39, d=.28)
        m.limb((0, 0, 1.45), (0, 0, 1.56), .165, .125, "steel", n=8)
        head(m, 1.62)
        m.lathe([(.145, -.09), (.155, .06), (.125, .15), (0, .20)], 8, "steel", X((0, -.01, 1.64)))
        m.box((0, -.155, 1.64), (.17, .02, .026), "mud")
        m.box((0, -.165, 1.70), (.21, .11, .018), "steel", rot=(.25, 0, 0))
        for k in range(3):
            m.limb((0, .02 + k * .05, 1.82 - k * .01), (0, .20 + k * .08, 2.00 - k * .10), .045, .025, "team", n=5, wide=(.6, 1))
        for sx in (L, R):
            m.blob((sx * .295, 0, 1.43), (.13, .14, .10), "steel", n=8)
        arm(m, L, (.16, -.44, 1.12), "steel", "steel", "leather", r=.056, hint=(0, .2, -1))
        hand = arm(m, R, (-.27, -.28, 1.20), "steel", "steel", "steel", r=.056)
        tip = polearm(m, hand, V((0, -.97, .10)), back=.8, front=3.2, head="spear", r=.026)
        with m.carry(hand):
            m.plate([(0, .05), (.44, .17), (.30, .04), (.70, -.04), (.42, -.13), (0, -.06)], .02, "team", X(tip + V((0, .12, 0))) @ RZ)


@unit("navigator", "Sharpshooter", "player")
def navigator(m):
    m.scale = FOOT * 1.05
    # the Crown's best shot (the Navigator until note 187): a long weathered coat, a half cloak, a wide hat with one side turned up, a long
    # musket with a brass-bound stock and a brass sighting tube on the barrel, wooden charges on a bandolier, a hanger for who comes too near
    legs(m, trousers=("cloth", "cloth"), boots=("leather", "leather"), stance=.17, fy=(-.12, .10))
    torso(m, ["cloth_dark", "cloth_dark", "cloth_dark"], bulk=1.06)
    skirt(m, "cloth_dark", 1.03, .46, .18, .135, n=8, flare=1.36)
    skirt(m, "team", 1.48, .62, .19, .135, cy=.10, n=8, flare=1.42, mud=None, jit=(0, .12, .04, .18, .06, .14, .0, .1))  # half cloak
    m.box((0, -.150, 1.24), (.12, .03, .40), "bone")      # shirt front between the lapels
    belt(m, "leather", w=.38, d=.27)
    path = [V((-.17, -.100, 1.475)), V((-.02, -.176, 1.27)), V((.18, -.135, 1.04))]  # bandolier: the chest, over the shoulder, the back
    back = [V((x, -y, z)) for x, y, z in path]
    for a, b in list(zip(path, path[1:])) + list(zip(back, back[1:])) + [(path[0], back[0]), (path[-1], back[-1])]:
        m.limb(a, b, .024, .024, "leather", n=4, wide=(1.4, .6))
    for a, b in zip(path, path[1:]):
        for t in (.3, .6, .9):  # the charges hang from it
            c = a.lerp(b, t)
            m.limb(c + V((0, -.010, .008)), c + V((0, -.018, -.085)), .017, .014, "wood", n=5)
    m.limb((0, 0, 1.44), (0, 0, 1.54), .15, .105, "bone", n=8)
    head(m, 1.62)
    m.limb((0, -.10, 1.55), (0, -.125, 1.46), .07, .025, "cloth_dark", n=6)  # short beard
    felt_hat(m, 1.70, 1.10)
    with m.gear("far"):
        with wield(m, "crossbow", ("cloth_dark", "cloth_dark", "leather"), ("cloth_dark", "cloth_dark", "leather"), r=.052) as (g, d, edge):
            butt, d = g + V((0, .22, .03)), V(d).normalized()
            musket(m, butt, d, 1.56)
            up = V((0, 0, 1)) - d * d.z
            for t in (.62, .98, 1.36):  # brass bands hold barrel and stock together
                m.limb(butt + d * t + up * .016, butt + d * (t + .03) + up * .016, .036, .036, "brass", n=6)
            m.limb(butt + d * .36 + up * .086, butt + d * .74 + up * .086, .017, .017, "brass", n=8)  # the sighting tube ...
            for t in (.42, .68):  # ... on its two feet on the barrel
                m.limb(butt + d * t + up * .04, butt + d * t + up * .08, .010, .010, "brass", n=4)
        ramrod(m, g + d * .26, .95)
    side_arm(m, short_sword(blade=.75), "cloth_dark", "cloth_dark", "leather")


@unit("ribauldequin", "Ribauldequin", "player")
def ribauldequin(m):
    # a steam cart: two long beams on four wheels carry all of it. At the front fourteen barrels in two rows lie in an iron
    # cradle that rocks on trunnions between two posts; behind it the boiler lies in saddles, its firebox at the rear, its
    # chimney riveted to the top; a cylinder on each side drives a crank on the rear wheel. The gunner walks at the left with a
    # match on a pole, the stoker stands on the footboard at the rear, shovel in the coal box
    for sx in (L, R):
        m.box((sx * .62, .20, .78), (.18, 4.0, .20), "wood")                     # the beams
        for y, r in ((-1.15, .50), (1.25, .60)):
            wheel(m, (sx * .92, y, r), r=r, t=.14)
            m.box((sx * .62, y, (r + .70) / 2), (.20, .34, .72 - r + .16), "wood")  # axle beds under the beams
    m.limb((-.92, -1.15, .50), (.92, -1.15, .50), .055, .055, "rust", n=6)      # axles
    m.limb((-.92, 1.25, .60), (.92, 1.25, .60), .055, .055, "rust", n=6)
    for y in (-1.70, -.70, .10, 1.0, 1.95):
        m.box((0, y, .78), (1.10, .16, .16), "wood")                             # cross beams
    # the barrels: posts, trunnions, cradle, two rows of seven, a sun plate in the band's colour
    for sx in (L, R):
        m.box((sx * .62, -1.20, 1.12), (.16, .30, .52), "wood")                  # posts on the beams
        m.box((sx * .62, -1.20, 1.40), (.18, .22, .10), "rust")                  # iron caps the trunnions turn in
        m.limb((sx * .62, -.88, .88), (sx * .62, -1.12, 1.30), .05, .045, "wood", n=4)  # braces
    with m.part(ENGINE_ARM, (0, -1.20, 1.40)):                                   # rocks on the trunnions when it fires
        m.limb((-.72, -1.20, 1.40), (.72, -1.20, 1.40), .055, .055, "steel", n=8)
        for y in (-1.62, -1.20, -.78):
            m.box((0, y, 1.40), (1.02, .09, .38), "rust")                        # iron bands round all the barrels
        for z in (1.31, 1.49):
            for k in range(7):
                x = (k - 3) * .145
                m.limb((x, -.62, z), (x, -2.12, z), .062, .050, "steel", n=8)    # a barrel ...
                m.limb((x, -2.05, z), (x, -2.14, z), .064, .064, "rust", n=8)    # ... its muzzle ring
                m.limb((x, -2.135, z), (x, -2.145, z), .032, .032, "mud", n=6)   # ... and its bore
        m.box((0, -.60, 1.40), (1.06, .10, .42), "wood")                         # breech board
        m.box((0, -1.20, 1.605), (.84, .60, .05), "team")                        # cloth over the cradle
        m.lathe([(.15, 0), (.15, .035), (0, .05)], 10, "brass", X((0, -1.20, 1.625)))  # the sun: a brass disc ...
        for a in range(8):
            t = a * pi / 4
            m.limb((.14 * cos(t), -1.20 + .14 * sin(t), 1.64), (.27 * cos(t), -1.20 + .27 * sin(t), 1.635), .035, 0, "brass", n=4)  # ... with its rays
    # the boiler in its saddles
    for y in (-.15, .85):
        m.box((0, y, .98), (.90, .14, .28), "rust")                              # saddles on the cross beams' height
        m.box((0, y, .87), (1.30, .16, .08), "wood")
    m.lathe([(0, -.84), (.30, -.82), (.44, -.74), (.44, .80), (.40, .88), (0, .92)], 12, "rust", X((0, .35, 1.42)) @ Matrix.Rotation(-pi / 2, 4, "X"))
    for y in (-.38, .10, .60, 1.05):
        m.limb((0, y - .035, 1.42), (0, y + .035, 1.42), .465, .465, "steel", n=12)  # hoops
    m.box((0, 1.42, 1.28), (.92, .56, .84), "steel")                             # firebox on the beams, joined to the boiler
    m.box((0, 1.715, 1.18), (.44, .04, .34), "rust")                             # its door ...
    m.box((0, 1.74, 1.10), (.30, .02, .06), "lamp")                              # ... with the glow in the slit
    m.limb((0, -.20, 1.80), (0, -.20, 2.75), .15, .13, "rust", n=10)             # chimney out of the boiler's top
    m.limb((0, -.20, 1.80), (0, -.20, 1.92), .20, .18, "steel", n=10)            # its collar
    m.lathe([(.13, 0), (.22, .16), (.20, .20), (.12, .20)], 10, "steel", X((0, -.20, 2.70)))  # its crown
    m.limb((0, .60, 1.84), (0, .60, 2.02), .11, .09, "brass", n=8)               # brass steam dome
    m.blob((0, .60, 2.03), (.10, .10, .07), "brass", n=8)
    # a cylinder on each beam, its rod into the gear case on the rear axle, inside the wheel (a crank on the wheel's face
    # would stand still while the wheel turns)
    for sx in (L, R):
        m.box((sx * .74, .02, .98), (.20, .16, .24), "rust")                     # bracket on the beam
        m.limb((sx * .84, -.26, 1.02), (sx * .84, .34, 1.02), .12, .12, "steel", n=8)
        m.limb((sx * .82, .30, 1.02), (sx * .775, 1.05, .84), .035, .035, "steel", n=5)  # the rod
        m.limb((sx * .70, 1.25, .60), (sx * .84, 1.25, .60), .27, .27, "rust", n=10)     # the gear case round the axle
        m.limb((sx * .72, 1.02, .82), (sx * .83, 1.02, .82), .09, .09, "rust", n=8)      # its neck, where the rod goes in
        m.limb((sx * .84, -.10, 1.10), (sx * .40, -.10, 1.42), .035, .035, "brass", n=5)  # steam pipe into the boiler
    # the footboard with its coal box
    m.box((0, 2.05, .91), (1.40, .62, .06), "wood")
    m.box((-.44, 2.10, 1.14), (.48, .44, .40), "wood")
    for x, y, r in ((-.54, 2.04, .10), (-.36, 2.16, .11), (-.42, 2.00, .09), (-.55, 2.20, .09)):
        m.blob((x, y, 1.35), (r, r, .07), "mud", n=5)                            # coal
    crown_gunner(m, (1.42, -.60, 0))
    crown_stoker(m, (.30, 2.12, .94))


def crown_crew(m, off, still=False):
    """A crew man of the Crown: breeches, a padded jack, a kettle hat; still: he rides, his legs never walk."""
    legs(m, trousers=("cloth_dark", "cloth"), boots=("leather", "leather"), stance=.15, fy=(-.10, .08), r=.068, still=still)
    padded_torso(m, bulk=1.0)
    belt(m, "leather", w=.34, d=.24)
    head(m, 1.60)
    kettle(m, 1.67, 1.05)


def crown_gunner(m, off):
    with m.at(off):
        crown_crew(m, off)
        hand = arm(m, R, (-.28, -.42, 1.12), "padded", "cloth_dark", "leather", r=.05)
        with m.carry(hand):
            m.limb((-.28, -.42, .30), (-.28, -.42, 2.0), .022, .018, "wood", n=5)  # the linstock, upright through his fist
            m.limb((-.28, -.42, 1.92), (-.28, -.56, 2.04), .016, .014, "rust", n=4)
            m.blob((-.28, -.57, 2.05), .03, "lamp", n=4)                          # the burning match
        arm(m, L, (.24, -.14, .92), "padded", "cloth_dark", "leather", r=.05)


def crown_stoker(m, off):
    with m.at(off), m.part(BODY, (0, 0, 0)):
        crown_crew(m, off, still=True)
        hr = arm(m, R, (-.24, -.34, 1.04), "padded", "cloth_dark", "leather", r=.05, still=True)
        hl = arm(m, L, (.10, -.40, .84), "padded", "cloth_dark", "leather", r=.05, still=True)
        d = (V(hl) - V(hr)).normalized()
        m.limb(V(hr) - d * .18, V(hl) + d * .22, .02, .02, "wood", n=5)           # the shovel through both fists
        m.box(V(hl) + d * .30, (.18, .20, .03), "steel", rot=(.6, 0, 0))



@unit("rock_thrower", "Rock Thrower", "enemy")
def rock_thrower(m):
    m.scale = FOOT * 1.16
    # a hulking horned brute that hurls boulders: a stone held overhead and a spare in the sling at its hip, hide harness,
    # bone spurs down the back (design D: it breaks walls and the burst hurts the men near where the rock lands)
    hoof_legs(m, "pelt", stance=.26, fy=(-.18, .14), r=.11)
    beast_torso(m, ["hide", "pelt", "hide"], bulk=1.42, lean=.16, d=.16)
    skirt(m, "pelt", 1.02, .52, .19, .14, flare=1.4, jit=(0, .09, .02, .13, .06, .11))
    belt(m, "leather", w=.44, d=.29)
    m.blob((0, .06, 1.54), (.30, .19, .15), "pelt", n=6)  # shoulder hump
    skirt(m, "team", 1.66, 1.14, .28, .20, cy=-.04, flare=1.45, mud=None, jit=(0, .1, .02, .12, .0, .08, .1, .03))
    beast_head(m, 1.60, y=-.22, s=1.25, mat_="hide", snout=.12, tusks=True, horns=(.03, .09, -.40))  # swept straight back: the stone passes beside them
    back_thorns(m, (-.20, 0, .20), (1.28, 1.48), (0, 1, .5), .17, .03)  # bone spurs down the back
    m.blob((.32, -.10, .92), (.13, .11, .10), "leather", n=5)  # the sling of spare stones
    for k in range(3):
        boulder(m, (.33 + .02 * k, -.12 + .02 * (k % 2), .93), .05)
    hand = barm(m, R, (-.30, -.34, 1.74), lean=.16, r=.085, l=(.36, .34), sw=.34, pid=ENGINE_ARM)  # the throwing arm is the engine's
    with m.part(ENGINE_ARM, m.hands[-1][2] - m.off), m.loose(LOAD):
        boulder(m, V(hand) + V((0, -.02, .13)), .17)
    hl = barm(m, L, (.34, .16, 1.54), lean=.16, r=.085, l=(.36, .34), sw=.34, hint=(0, .5, .2))
    boulder(m, V(hl), .13)


@unit("brood_chief", "Brood Chief", "enemy")
def brood_chief(m):
    m.scale = 1.12
    # the warband's chief: a scarred centaur with a boar-hide over the shoulders, a bone-bladed glaive and a torn team banner
    centaur_body(m, "hide", "pelt")
    barrel_cloth(m, "team", .78, -.20, k=1.12, steps=5, drops=(.03, .18, .06, .22, .10))
    for k in range(2):  # war-trophies strung along the flank
        m.limb((.20, .30 + .24 * k, 1.38), (.35, .30 + .24 * k, 1.06), .012, .012, "leather", n=3)
        m.blob((.37, .30 + .24 * k, 1.04), .045, "bone", n=5)
    with m.at((0, -.64, .56), trunk=True):
        beast_torso(m, ["pelt", "hide", "pelt"], bulk=1.34, lean=.06, d=.16)
        skirt(m, "team", 1.56, 1.18, .24, .17, flare=1.5, mud=None, jit=(0, .09, .02, .11, .04, .1, .0, .07))
        for sx in (L, R):
            m.blob((sx * .40, -.04, 1.50), (.18, .16, .12), "hide", n=6)
        beast_head(m, 1.62, y=-.05, s=1.15, mat_="skin", snout=.11, tusks=True, horns=(.20, .18, .24))
        m.limb((0, -.13, 1.48), (0, -.15, 1.30), .04, 0, "pelt", n=4)  # beard
        arm(m, L, (.34, -.36, 1.30), "pelt", "hide", "horn", r=.062, hint=(0, .3, -1), sw=.30)
        hand = arm(m, R, (-.34, -.32, 1.26), "pelt", "hide", "horn", r=.062, sw=.30)
        bone_spear(m, hand, V((0, -.97, .12)), back=1.0, front=2.0, head=.36, pennant=False)  # a bone-bladed glaive
        m.limb((.16, .28, .40), (.16, .28, 2.70), .028, .02, "wood", n=5)  # the torn team war-banner
        m.plate([(0, 0), (.70, -.06), (.52, -.36), (.68, -.70), (0, -.74)], .02, "team", X((.16, .28, 2.68)) @ RZ)


@unit("stone_seer", "Stone Seer", "enemy")
def stone_seer(m):
    m.scale = FOOT
    # a brooding beast-shaman: a heavy hide robe, a horned head, a staff crowned with a hurled stone and a second stone at
    # the belt (design D: it lends the rock throwers their reach)
    hoof_legs(m, "pelt", stance=.16, fy=(-.10, .10), r=.078)
    torso(m, ["hide", "hide", "pelt"], bulk=1.06)
    skirt(m, "pelt", 1.04, .34, .19, .15, flare=1.5, jit=(0, .1, .02, .12, .05, .09, .11, .03))
    skirt(m, "team", 1.56, 1.10, .23, .16, flare=1.55, mud=None, jit=(0, .08, .02, .1, .0, .06, .09, .03))
    belt(m, "leather", w=.34, d=.24)
    beast_head(m, 1.62, y=-.02, s=1.05, mat_="hide", snout=.10, horns=(.18, .24, -.16))
    m.limb((0, -.11, 1.50), (0, -.13, 1.32), .04, 0, "pelt", n=4)  # beard
    barm(m, L, (.30, -.36, 1.12), r=.05, sleeve="hide", hint=(0, .3, -1), sw=.26, sz=1.40)
    hand = barm(m, R, (-.28, -.40, 1.34), r=.05, sleeve="hide", sw=.26, sz=1.40)
    d = V((0, -.30, 1)).normalized()
    with m.carry(hand):
        m.limb(V(hand) - d * 1.0, V(hand) + d * .95, .026, .022, "wood", n=5)  # the staff
        boulder(m, V(hand) + d * 1.06, .14)
    m.limb((.17, -.10, 1.00), (.27, -.13, .82), .01, .01, "leather", n=3)  # it hangs down the hip
    boulder(m, (.28, -.13, .77), .07)


@unit("howl_mother", "Howl Mother", "enemy")
def howl_mother(m):
    m.scale = FOOT * 1.02
    # the pack's matriarch: a heavy pelted beast with a great curling horn, a pale wolf-hide cloak and a bone cleaver
    hoof_legs(m, "pelt", stance=.17, fy=(-.11, .11), r=.082)
    beast_torso(m, ["pelt", "fur_pale", "pelt"], bulk=1.18, lean=.08)
    skirt(m, "pelt", 1.04, .50, .18, .14, flare=1.38, jit=(0, .09, .02, .12, .05, .1))
    belt(m, "leather", w=.40, d=.27)
    skirt(m, "fur_pale", 1.60, 1.06, .26, .19, cy=.02, flare=1.5, mud=None, jit=(0, .1, .03, .14, .06, .12, .0, .08))  # wolf cloak
    beast_head(m, 1.60, y=-.04, s=1.1, mat_="hide", snout=.11, tusks=True, horns=(.30, .10, .10))
    for sx in (L, R):  # team wraps on the horn roots
        m.limb((sx * .10, -.06, 1.68), (sx * .16, -.06, 1.74), .04, .034, "team", n=5)
    hand = barm(m, R, (-.30, -.34, 1.26), lean=.08, r=.078)
    d = V((0, -.3, 1)).normalized()
    with m.carry(hand):
        m.limb(V(hand) - d * .26, V(hand) + d * .70, .028, .028, "wood", n=5)  # a heavy bone cleaver
        m.plate([(0, .10), (.05, .28), (.32, .34), (.40, .06), (.34, -.24), (.05, -.20), (0, -.08)], .03, "bone",
                X(V(hand) + d * .60) @ Matrix.Rotation(rad(-10), 4, "X"))
    barm(m, L, (.32, -.28, 1.02), lean=.08, r=.078, hint=(0, .3, -1))


# ---------------- The fourth hero of each faction (phase 9 Part 3 Task 3)
@unit("castellan", "Castellan", "player")
def castellan(m):
    m.scale = FOOT * 1.07
    # the keeper of a border keep: full plate, a great helm crowned with battlements, a tall gate shield, a war hammer, a ring of keys
    legs(m, trousers=("mail", "mail"), shin=("steel", "steel"), boots=("steel", "steel"), stance=.19, fy=(-.13, .11), r=.084)
    torso(m, ["mail", "steel", "steel"], bulk=1.24, d=.14)
    belt(m, "leather", w=.42, d=.27)
    tabard(m, "team", zt=1.47, zb=.50, w=.18)
    for sx in (L, R):
        m.blob((sx * .36, 0, 1.47), (.18, .16, .11), "steel", n=6)
    m.limb((0, 0, 1.47), (0, 0, 1.58), .18, .14, "steel", n=6)
    m.lathe([(.125, -.13), (.140, .0), (.138, .13), (.10, .17), (0, .18)], 8, "steel", X((0, -.01, 1.65)))  # great helm
    m.box((0, -.143, 1.68), (.17, .02, .025), "cloth_dark")  # its slit
    m.box((0, -.145, 1.61), (.022, .02, .12), "rust")
    m.lathe([(.125, 0), (.150, .02), (.150, .07), (.125, .08)], 8, "rust", X((0, -.01, 1.80)))
    for k in range(8):  # the battlements of the crown
        a = k * pi / 4 + pi / 8
        m.box((.135 * cos(a), -.01 + .135 * sin(a), 1.905), (.055, .03, .06), "rust", rot=(0, 0, a + pi / 2))
    arm(m, L, (.28, -.30, 1.10), "steel", "steel", "steel", r=.06)
    with m.carry(V((.28, -.30, 1.10))):  # a gate shield, chest to shin
        m.box((.34, -.40, .98), (.44, .05, .98), "wood", rot=(0, 0, -.22))
        m.box((.345, -.430, 1.00), (.32, .025, .80), "team", rot=(0, 0, -.22))
        for z in (.60, 1.36):
            m.box((.345, -.435, z), (.46, .03, .05), "steel", rot=(0, 0, -.22))
        m.blob((.35, -.455, .98), (.07, .04, .07), "steel", n=6)
    hr = arm(m, R, (-.26, -.34, 1.22), "steel", "steel", "steel", r=.06, hint=(-.4, .5, -1))
    d = V((0, -.22, 1)).normalized()
    with m.carry(hr):  # a war hammer
        m.limb(V(hr) - d * .30, V(hr) + d * .62, .022, .022, "wood", n=6)
        c = V(hr) + d * .60
        m.box(c, (.09, .26, .11), "steel", rot=(.22, 0, 0))
        m.limb(c + V((0, .12, .02)), c + V((0, .28, .05)), .045, 0, "steel", n=4)
        m.limb(c, c + d * .20, .03, 0, "steel", n=4)
    ring_c = V((-.20, -.17, .90))
    for k in range(6):  # the ring of keys at his belt
        a, b = k * pi / 3, (k + 1) * pi / 3
        m.limb(ring_c + V((.06 * cos(a), 0, .06 * sin(a))), ring_c + V((.06 * cos(b), 0, .06 * sin(b))), .009, .009, "steel", n=3)
    for k in (-1, 0, 1):
        m.limb(ring_c + V((k * .03, 0, -.052)), ring_c + V((k * .05, -.01, -.19)), .010, .010, "steel", n=3)
        m.box(ring_c + V((k * .05 + .014, -.01, -.18)), (.035, .012, .03), "steel")


@unit("lamp_bearer", "Lamp Bearer", "player")
def lamp_bearer(m):
    m.scale = FOOT * 1.06
    # the holds' own caster: a long wool robe under a steel gorget, a crown of candles on the hood, a great lamp standing on a staff and two small ones on its yoke
    n = 8
    jit = (0, .08, .03, .12, .05, .10, .0, .07)
    bot = [p + V((0, 0, jit[i])) for i, p in enumerate(ring(0, .02, .0, .34, .29, n))]
    m.loft([bot, ring(0, .02, .16, .29, .24, n), ring(0, 0, .95, .17, .13, n), ring(0, 0, 1.30, .22, .14, n), ring(0, -.01, 1.47, .11, .10, n)],
           ["mud", "cloth", "cloth", "cloth"])
    m.box((0, -.165, .78), (.17, .02, .72), "team", rot=(.07, 0, 0))  # the stole down the front
    belt(m, "leather", w=.37, d=.29)
    skirt(m, "team", 1.49, 1.06, .23, .16, n=8, flare=1.5, mud=None, jit=(0, .09, .02, .12, .04, .1, .0, .07))  # mantle
    m.lathe([(.23, -.05), (.19, .02), (.12, .07)], 8, "steel", X((0, -.01, 1.47)))  # gorget over the mantle
    head(m, 1.61)
    hood(m, "cloth_dark", 1.63)
    m.lathe([(.132, -.015), (.140, .0), (.132, .015)], 10, "brass", X((0, -.01, 1.70)))  # the circlet that carries the candles
    for k in range(6):
        a = k * pi / 3 + pi / 6
        c = V((.128 * cos(a), -.01 + .128 * sin(a), 1.70))
        m.limb(c, c + V((0, 0, .11)), .018, .016, "bone", n=5)
        m.limb(c + V((0, 0, .105)), c + V((0, 0, .165)), .014, 0, "lamp", n=4)
    hand = arm(m, R, (-.30, -.34, 1.18), "cloth", "steel", "skin", r=.050)
    d = V((0, -.05, 1)).normalized()
    with m.carry(hand):
        a, b = V(hand) - d * 1.02, V(hand) + d * 1.02
        m.limb(a, b, .026, .024, "wood", n=6)
        lantern(m, b + d * .52, 1.65)  # its foot stands on the end of the staff
        m.limb(b, b + d * .19, .05, .045, "bone", n=6)  # the thick candle its light stands on
        m.lathe([(.03, -.10), (.055, -.02), (.10, .0), (.10, .02)], 6, "steel", X(b))  # the socket under it
        y = V(hand) + d * .84
        m.limb(y - V((.25, 0, 0)), y + V((.25, 0, 0)), .016, .016, "steel", n=5)  # the yoke
        for sx in (L, R):
            m.limb(y + V((sx * .15, 0, 0)), V(hand) + d * .98, .010, .010, "steel", n=3)
            lantern(m, y + V((sx * .24, 0, 0)), .85)
    arm(m, L, (.24, -.42, 1.26), "cloth", "steel", "skin", r=.050, hint=(0, .3, -1))  # open hand
    m.limb((.15, -.13, .98), (.17, -.17, .90), .012, .012, "leather", n=3)  # the strap of the prayer book
    m.box((.17, -.185, .82), (.13, .05, .17), "leather")
    m.box((.17, -.212, .82), (.03, .012, .15), "brass")


@unit("bone_reeve", "Bone Reeve", "enemy")
def bone_reeve(m):
    m.scale = FOOT * 1.05
    # the tally-keeper of the dead: a stooped skeleton in a long mould-green coat and a broad hat, a pannier of bones on his back, a bone rake
    n = 8
    jit = (0, .10, .03, .15, .05, .12, .0, .08)
    bot = [p + V((0, 0, jit[i])) for i, p in enumerate(ring(0, .02, .02, .33, .29, n))]
    m.loft([bot, ring(0, .02, .20, .28, .24, n), ring(0, .0, .90, .17, .13, n), ring(0, -.06, 1.30, .22, .14, n), ring(0, -.12, 1.44, .09, .08, n)],
           ["mud", "rot", "rot", "cloth_dark"])
    m.box((0, -.155, .78), (.12, .02, .66), "bone", rot=(.05, 0, 0))  # the ribs and shins show where the coat hangs open
    for k in range(4):
        m.limb((-.12, -.17, 1.08 + k * .07), (.12, -.17, 1.08 + k * .07), .014, .014, "bone", n=3)
    skirt(m, "team", 1.47, 1.12, .23, .16, cy=-.05, n=8, flare=1.5, mud=None, jit=(0, .08, .02, .11, .04, .09, .0, .06))
    with m.at((0, -.10, 0)):
        head(m, 1.60, "bone")
        for sx in (L, R):
            m.blob((sx * .045, -.115, 1.63), (.028, .02, .028), "glow", n=5)
        m.lathe([(.30, -.02), (.31, .0), (.13, .04), (.12, .16), (.07, .21), (0, .22)], 8, "cloth_dark", X((0, 0, 1.70), (-.10, 0, 0)))
        m.lathe([(.128, .045), (.130, .085)], 8, "team", X((0, 0, 1.70), (-.10, 0, 0)))
    m.lathe([(.13, 0), (.19, .40), (.205, .42), (.19, .42)], 7, "leather", X((0, .24, .98)))  # the pannier
    m.limb((-.14, -.10, 1.44), (-.12, .16, 1.30), .022, .022, "leather", n=4)
    m.limb((.14, -.10, 1.44), (.12, .16, 1.30), .022, .022, "leather", n=4)
    for k, (x, y, lean) in enumerate(((-.08, .22, -.10), (.02, .30, .03), (.10, .22, .12), (.0, .18, -.03))):
        a, b = V((x, y, 1.14)), V((x + lean, y + .04, 1.66 + .05 * (k % 2)))
        m.limb(a, b, .022, .020, "bone", n=5)
        m.blob(b, (.038, .028, .028), "bone", n=5)
    m.blob((.06, .25, 1.45), (.075, .085, .08), "bone", n=6)  # a skull on the heap
    hr = V((-.28, -.38, 1.16))
    arm(m, R, hr, "rot", "bone", "bone", r=.046, hint=(-.5, .4, -1))
    with m.carry(hr):  # the bone rake
        a, b = V((-.28, -.34, .10)), V((-.28, -.42, 2.12))
        m.limb(a, b, .022, .020, "wood", n=6)
        m.limb(b + V((-.24, 0, 0)), b + V((.24, 0, 0)), .024, .024, "bone", n=5)
        for k in range(5):
            x = -.22 + k * .11
            m.limb(b + V((x, 0, 0)), b + V((x, -.17, -.10)), .018, 0, "bone", n=4)
    hl = V((.24, -.40, 1.20))
    arm(m, L, hl, "rot", "bone", "bone", r=.046, hint=(.5, .4, -1))
    with m.carry(hl):
        m.box((.24, -.45, 1.25), (.19, .04, .25), "leather", rot=(.35, 0, 0))  # the ledger of the fallen
        m.box((.24, -.475, 1.255), (.16, .02, .22), "bone", rot=(.35, 0, 0))


@unit("sky_reader", "Sky Reader", "enemy")
def sky_reader(m):
    m.scale = FOOT * 1.03
    # a lean antlered beast in a cloak of feathers, a wind staff with streamers and a hoop in the raised hand
    hoof_legs(m, "fur_pale", stance=.17, fy=(-.13, .13), r=.074)
    beast_torso(m, ["fur_pale", "pelt", "fur_pale"], bulk=1.0, lean=.08)
    skirt(m, "pelt", 1.02, .56, .16, .12, flare=1.3, jit=(0, .1, .02, .13, .05, .1))
    belt(m, "leather", w=.35, d=.24)
    for row, (z0, r0) in enumerate(((1.56, .18), (1.36, .21), (1.14, .24))):  # three rows of feathers over the shoulders and back
        for k in range(7):
            a = -.35 + k * (pi + .70) / 6
            c = V((r0 * cos(a), .02 + r0 * .74 * sin(a) + row * .007, z0))  # each row a little behind the one above
            out = V((cos(a), sin(a), 0))
            tip = c + out * .09 + V((0, 0, -.36))
            m.limb(c, tip, .070, .012, "team" if (k + row) % 3 == 0 else ("grey" if row % 2 else "fur_pale"), wide=(1, .32), n=4)
    beast_head(m, 1.60, y=-.04, s=1.0, mat_="fur_pale", snout=.12, tusks=False, horns=None)
    for sx in (L, R):  # tall antlers, rooted in the skull
        a, b, c = V((sx * .045, -.04, 1.67)), V((sx * .22, .02, 1.98)), V((sx * .20, -.06, 2.26))
        m.limb(a, b, .034, .024, "bone", n=5)
        m.limb(b, c, .024, .006, "bone", n=5)
        m.limb(b, b + V((sx * .17, -.04, .12)), .018, .004, "bone", n=4)
        m.limb((b + c) / 2, (b + c) / 2 + V((sx * .13, -.03, .10)), .015, .004, "bone", n=4)
    hr = barm(m, R, (-.30, -.32, 1.34), lean=.08, r=.062)
    with m.carry(hr):
        a, b = V(hr) + V((0, .06, -1.16)), V(hr) + V((0, -.06, 1.00))
        m.limb(a, b, .024, .020, "wood", n=6)
        c = b + V((0, 0, .15))
        for k in range(8):  # the wind hoop
            u, v = k * pi / 4, (k + 1) * pi / 4
            m.limb(c + V((.16 * cos(u), 0, .16 * sin(u))), c + V((.16 * cos(v), 0, .16 * sin(v))), .015, .015, "bone", n=4)
        for k in (-1, 1):
            m.limb(c + V((-.15 * k, 0, -.05)), c + V((.15 * k, 0, .05)), .006, .006, "leather", n=3)
        for k, z in enumerate((-.10, -.18, -.26)):  # streamers blown back
            m.plate([(0, 0), (.36 - k * .06, .05), (.42 - k * .06, .0), (.34 - k * .06, -.03), (0, -.05)], .012, "team",
                    X(b + V((0, 0, z))) @ Matrix.Rotation(pi / 2, 4, "Z") @ Matrix.Rotation(pi / 2, 4, "X"))
    barm(m, L, (.34, -.30, 1.20), lean=.08, r=.062, hint=(0, .3, -1))


@unit("chain_warden", "Chain Warden", "enemy")
def chain_warden(m):
    m.scale = FOOT * 1.10
    # the gaoler of the called and the converted: a scorched apron over a broad bare chest, an iron mask, chains crossed on him, a hook-pole
    legs(m, trousers=("sallow_dark", "sallow_dark"), shin=("char", "char"), boots=("char", "char"), stance=.19, fy=(-.13, .12), r=.086)
    torso(m, ["sallow_dark", "skin", "skin"], bulk=1.30, d=.15)
    skirt(m, "char", 1.02, .42, .20, .15, flare=1.28, jit=(0, .08, .02, .1, .04, .09))
    belt(m, "leather", w=.45, d=.29)
    m.box((0, -.168, 1.12), (.26, .03, .42), "leather", rot=(.03, 0, 0))  # the smith's bib of the apron
    m.box((0, -.200, .74), (.17, .02, .50), "team", rot=(.05, 0, 0))
    for sx in (L, R):
        m.blob((sx * .38, 0, 1.47), (.18, .16, .12), "char", n=6)
        m.limb((sx * .40, 0, 1.54), (sx * .47, 0, 1.70), .04, 0, "steel", n=4)
    m.limb((0, 0, 1.45), (0, 0, 1.58), .17, .14, "team", n=6)
    head(m, 1.62)
    m.lathe([(.130, -.12), (.142, .0), (.132, .12), (.07, .18), (0, .19)], 7, "steel", X((0, -.01, 1.65)))  # a full iron mask
    for sx in (L, R):
        m.box((sx * .05, -.140, 1.68), (.05, .02, .022), "ember")
    for k in (-1, 0, 1):
        m.box((k * .035, -.142, 1.585), (.012, .02, .07), "char")
    cult_chain(m, (.25, -.17, 1.46), (-.20, -.225, 1.02), sag=.0, n=9, r=.019)
    cult_chain(m, (-.25, -.17, 1.46), (.20, -.225, 1.02), sag=.0, n=9, r=.019)
    hr = V((-.30, -.36, 1.18))
    arm(m, R, hr, "skin", "steel", "leather", r=.066, hint=(-.4, .5, -1))
    with m.carry(hr):  # the hook-pole
        a, b = V((-.30, -.32, .06)), V((-.30, -.42, 2.16))
        m.limb(a, b, .026, .024, "wood", n=6)
        m.limb(b - V((0, 0, .10)), b + V((0, 0, .10)), .038, .034, "steel", n=6)
        pts = [b + V((0, 0, .08)), b + V((0, -.10, .22)), b + V((0, -.24, .20)), b + V((0, -.28, .06))]
        for k in range(3):
            m.limb(pts[k], pts[k + 1], .028 - k * .007, .021 - k * .007 if k < 2 else 0, "steel", n=4)
        m.limb(b + V((0, 0, .08)), b + V((0, 0, .36)), .026, 0, "steel", n=4)
    hl = V((.32, -.38, 1.12))
    arm(m, L, hl, "skin", "steel", "leather", r=.066, hint=(.4, .5, -1))
    with m.carry(hl):  # a hanging chain with an open collar
        cult_chain(m, hl, hl + V((.03, -.05, -.52)), sag=.0, n=8, r=.018)
        c = hl + V((.03, -.05, -.60))
        for k in range(6):
            u, v = pi / 2 + k * pi / 3.4, pi / 2 + (k + 1) * pi / 3.4
            m.limb(c + V((.09 * cos(u), 0, .09 * sin(u))), c + V((.09 * cos(v), 0, .09 * sin(v))), .020, .020, "rust", n=4)


# ---------------------------------------------------------------- owner note 69: five new troops for the Kin and the Covenant, six for the
# Crown, one each for the Lantern Holds and the Hollow Host
PALETTE.update({
    "drowned": ("#56695f", 0.75, 0.0),      # wet grey-green hide of what came out of the well
    "drowned_pale": ("#a3a78c", 0.8, 0.0),  # its belly and suckers
    "boar": ("#4a3a2c", 1.0, 0.0),          # a boar's dark bristles
})


def tube(m, pts, r0, r1, mat_, n=6, wide=(1, 1)):
    """A tapering bent limb through pts, r0 thick at the first point, r1 at the last."""
    k = len(pts) - 1
    for i in range(k):
        m.limb(pts[i], pts[i + 1], r0 + (r1 - r0) * i / k, r0 + (r1 - r0) * (i + 1) / k, mat_, n=n, wide=wide)


def antler(m, base, sx, s=1.0):
    """One stag's antler from the skull: the beam goes out and back, then up, three tines grow forward out of it."""
    b = V(base)
    p = [b, b + V((sx * .13, .05, .13)) * s, b + V((sx * .25, .06, .32)) * s, b + V((sx * .24, .0, .52)) * s, b + V((sx * .16, -.05, .68)) * s]
    tube(m, p, .034 * s, .012 * s, "bone", n=5)
    for i, l in ((1, .17), (2, .20), (3, .14)):
        m.limb(p[i], p[i] + V((sx * .05, -l, l * .55)) * s, .020 * s, 0, "bone", n=4)


# ---------------- the Briarhorn Kin
@unit("antler_warden", "Antler Warden", "enemy")
def antler_warden(m):
    m.scale = FOOT * 1.05
    # a lean stag-man, tall antlers on his skull, a mantle of the band's cloth; the long spear in both hands ends in a bone blade with two
    # antler tines under it that stop a horse running up the shaft
    hoof_legs(m, "fur_pale", stance=.21, fy=(-.22, .12), r=.085)
    beast_torso(m, ["fur_pale", "hide", "pelt"], bulk=1.14, lean=.08)
    skirt(m, "hide", 1.02, .58, .17, .13, flare=1.35, jit=(0, .1, .03, .12, .05, .09))
    belt(m, "leather", w=.37, d=.25)
    skirt(m, "pelt", 1.62, 1.46, .21, .15, cy=-.04, flare=1.3, mud=None, jit=(0, .03, .01, .04))  # fur collar
    skirt(m, "team", 1.56, 1.18, .22, .15, cy=-.03, flare=1.5, mud=None, jit=(0, .09, .02, .11, .03, .07, .1, .0))
    beast_head(m, 1.64, y=-.10, s=1.08, mat_="fur_pale", snout=.15, horns=None)
    m.limb((0, -.18, 1.54), (0, -.17, 1.38), .045, 0, "pelt", n=4)  # beard
    for sx in (L, R):
        antler(m, (sx * .045, -.09, 1.715), sx, 1.0)
    with m.at((0, -.08, .02)), wield(m, "pole", ("fur_pale", "hide", "horn"), ("fur_pale", "hide", "horn"), r=.066) as (g, d, edge):
        a, b = g - d * .85, g + d * 2.45
        m.limb(a, b, .025, .021, "wood", n=6)
        for k in (.0, .42, 2.0):
            m.limb(g + d * (k - .06), g + d * (k + .06), .033, .033, "hide", n=6)
        m.limb(b - d * .06, b + d * .05, .038, .036, "leather", n=6)
        m.limb(b, b + d * .42, .056, 0, "bone", wide=(1, .4))
        side = d.cross(V(edge)).normalized()
        for s in (-1, 1):
            c = b - d * .02 + side * s * .10 + d * .05
            m.limb(b - d * .04, c, .020, .017, "bone", n=5)
            m.limb(c, c + side * s * .07 + d * .20, .017, 0, "bone", n=5)


@unit("axe_lord", "Horned Axe-lord", "enemy")
def axe_lord(m):
    m.scale = FOOT * 1.11
    # the eldest of the Gorehorns: bone plates on chest and shoulders, great horns ringed with the band's cloth, a two-bladed axe whose
    # lower beard hooks a shield away
    hoof_legs(m, "pelt", stance=.23, fy=(-.24, .10), r=.108)
    beast_torso(m, ["pelt", "pelt", "pelt"], bulk=1.42, lean=.20, d=.15)
    skirt(m, "pelt", 1.0, .50, .18, .14, cy=-.04, flare=1.35, jit=(0, .08, .02, .12, .05, .1))
    m.box((0, -.20, .80), (.20, .03, .44), "team", rot=(-.12, 0, 0))  # loin cloth over the fur
    belt(m, "leather", w=.45, d=.32)
    m.blob((0, -.02, 1.58), (.32, .20, .16), "pelt", n=6)  # hump
    skirt(m, "team", 1.62, .96, .27, .18, cy=.0, flare=1.4, mud=None, jit=(0, .1, .02, .14, .0, .08, .12, .03))  # long cape
    for k in range(3):  # chest plates: the ribs of some great beast, laced one over the other
        m.limb((-.17, -.285 - .012 * k, 1.40 - k * .10), (.17, -.285 - .012 * k, 1.40 - k * .10), .046, .046, "bone", n=5, wide=(1.1, .6))
    for sx in (L, R):
        m.blob((sx * .37, -.16, 1.55), (.17, .16, .11), "bone", n=6)
        thorns(m, [(sx * .37, -.16, 1.63), (sx * .46, -.14, 1.59)], (sx * .5, 0, 1), .15, .03, "horn")
    beast_head(m, 1.60, y=-.30, s=1.32, mat_="pelt", snout=.15, tusks=True, horns=(.27, .26, .34))
    for sx in (L, R):
        a, b = V((sx * .053, -.30, 1.672)), V((sx * .409, -.30, 2.016))
        m.limb(a.lerp(b, .40), a.lerp(b, .58), .054, .050, "team", n=5)
        m.limb(a.lerp(b, .66), a.lerp(b, .72), .050, .048, "brass", n=5)
    with m.at((0, -.20, .02)), wield(m, "pole", ("pelt", "hide", "horn"), ("pelt", "hide", "horn"), r=.086) as (g, d, edge):
        bone_great_axe(m, g, d, edge)
        M = Matrix.Translation(g + d * .81) @ Matrix((-V(edge), -d.cross(V(edge)).normalized(), d)).transposed().to_4x4()
        m.plate([(.03, .08), (.17, .15), (.17, -.17), (.03, -.08)], .052, "horn", M)  # the second blade, where the Gorehorn's axe has a spike
        m.plate([(.14, .16), (.20, .24), (.27, .10), (.27, -.10), (.20, -.24), (.14, -.18)], .024, "bone", M)


@unit("thorn_thrower", "Thorn Thrower", "enemy")
def thorn_thrower(m):
    m.scale = FOOT
    # a goat-horned hunter with a sheaf of thorn javelins on his back, their butts over the right shoulder where the hand finds them
    hoof_legs(m, "briar", stance=.20, fy=(-.20, .12), r=.082)
    beast_torso(m, ["hide", "hide", "hide"], bulk=1.10, lean=.04)
    skirt(m, "briar", 1.02, .60, .165, .125, flare=1.35, jit=(0, .1, .03, .12, .05, .09))
    belt(m, "leather", w=.36, d=.25)
    skirt(m, "team", 1.56, 1.28, .20, .14, cy=-.02, flare=1.45, mud=None, jit=(0, .08, .02, .1, .03, .07, .09, .0))
    for sy in (-1, 1):  # the sheaf's strap, chest and back
        path = [(-.18, sy * .11 - .04, 1.50), (.0, sy * .172 - .02, 1.27), (.17, sy * .135, 1.04)]
        tube(m, path, .024, .024, "leather", n=4, wide=(1.4, .7))
    beast_head(m, 1.62, y=-.08, s=1.05, mat_="hide", snout=.12, horns=None)
    for sx in (L, R):  # a ram's horns, curled down beside the cheeks
        b = V((sx * .045, -.06, 1.70))
        tube(m, [b, b + V((sx * .11, .07, .05)), b + V((sx * .18, .08, -.06)), b + V((sx * .18, -.02, -.15)), b + V((sx * .14, -.12, -.12))], .040, .010, "horn", n=5)
    lo, hi = V((.04, .20, .92)), V((-.17, .22, 1.46))
    d = (hi - lo).normalized()
    m.limb(lo, hi, .070, .092, "leather", n=7)
    m.limb(hi - d * .05, hi + d * .015, .102, .102, "cloth_dark", n=7)
    m.limb(lo + d * .10, lo + d * .16, .084, .086, "cloth_dark", n=7)
    for x, y in ((-.045, -.02), (.035, -.035), (.0, .045), (.045, .03)):
        s = V((x, y, 0))
        m.limb(hi + s * .7 - d * .12, hi + s + d * .40, .014, .014, "wood", n=4)
        m.limb(hi + s + d * .28, hi + s + d * .34, .020, .020, "hide", n=4)
    with m.gear("far"):
        arm(m, L, (.30, -.34, 1.22), "hide", "hide", "horn", r=.055, hint=(0, .3, -1), sw=.27)
        hand = arm(m, R, (-.24, .06, 1.66), "hide", "hide", "horn", r=.055, hint=(.4, .6, -.2), sw=.28, elbow=True)
        with m.carry(hand), m.swing(hand), m.loose(LOAD):
            bone_spear(m, hand, V((0, -1, .10)), back=.55, front=.95, head=.24)
            h = hand + V((0, -1, .10)).normalized() * .98
            thorns(m, [h + V((x, .0, z)) for x, z in ((.015, .012), (-.015, .012), (0, -.018))], (0, .75, .0), .10, .012, "briar")  # barbs
    side_arm(m, short_axe, "hide", "hide", "horn", r=.055, right=(-.28, -.30, 1.24), left=(.28, -.36, 1.14), sw=.27)


BOAR_BODY = [(-.62, .66, .13, .20), (-.40, .72, .25, .34), (-.05, .66, .26, .31), (.32, .60, .23, .27), (.56, .58, .15, .20), (.68, .575, .06, .09)]


def boar(m, neck_y=-.52):
    """A wild boar facing -Y, 1 m at the shoulder: a high humped front, a low rump, a long head carried low. The head nods (MOUNT_NECK)."""
    m.loft([ring_xz(y, zc, rx, rz, 8) for y, zc, rx, rz in BOAR_BODY], ["boar", "boar", "boar", "pelt", "pelt"])
    for y, zc, rx, rz in (BOAR_BODY[1], BOAR_BODY[3]):  # bristles before and behind the cloth, rooted under the hide
        thorns(m, [(x, y + dy, zc + rz * .90) for x, dy in ((0, -.08), (.03, .04), (-.03, .12))], (0, .45, 1), .17 * rz / .31, .030, "boar")
    with m.part(MOUNT_NECK, (0, neck_y, .70)):
        m.limb((0, -.50, .74), (0, -.82, .66), .24, .165, "boar", n=8, wide=(.9, 1.1))      # neck and skull
        m.limb((0, -.80, .665), (0, -1.12, .47), .150, .088, "pelt", n=7, wide=(.9, 1.05))  # the long muzzle
        m.limb((0, -1.11, .475), (0, -1.16, .445), .095, .088, "hide", n=8)                 # the disc of the snout ...
        for sx in (L, R):
            m.limb((sx * .032, -1.155, .452), (sx * .032, -1.166, .445), .020, .018, "mud", n=5)  # ... with its nostrils
        m.limb((0, -.82, .54), (0, -1.05, .405), .090, .050, "pelt", n=6, wide=(.9, .7))    # the lower jaw
        for sx in (L, R):
            tube(m, [V((sx * .055, -1.00, .44)), V((sx * .125, -1.05, .47)), V((sx * .150, -1.08, .56)), V((sx * .125, -1.10, .65))], .026, .004, "bone", n=5)  # tusks, out of the lower jaw
            m.blob((sx * .108, -.885, .700), (.018, .026, .020), "ember", n=5)
            m.limb((sx * .088, -.86, .735), (sx * .118, -.93, .715), .022, .016, "boar", n=4)  # brow
            m.limb((sx * .10, -.70, .82), (sx * .19, -.64, .98), .058, 0, "boar", n=4, wide=(.5, 1))  # ear
        thorns(m, [(0, y, z) for y, z in ((-.56, .97), (-.66, .92), (-.76, .85))], (0, .5, 1), .16, .028, "boar")
    quad_legs(m, "boar", (.115, .060, .040), (.130, .085, .048, .040), "boar", "pelt", lambda f, t, front: hoof(m, f, t, "horn"))
    with m.tail():
        tube(m, [V((0, .54, .66)), V((0, .68, .64)), V((.02, .74, .48))], .022, .012, "pelt", n=4)


@unit("boar_pack", "Boar Pack", "enemy")
def boar_pack(m):
    m.scale = 1.12
    # a war boar without a rider: a strap harness and a flank cloth in the band's colour, bone spikes on the chest strap
    boar(m)
    rings = [ring_xz(y, zc + .02, rx * 1.09, rz * 1.04, 8) for y, zc, rx, rz in ((-.20, .69, .258, .328), (.05, .645, .252, .300), (.28, .607, .235, .275))]
    m.loft(rings, ["team", "team"])
    for y, zc, rx, rz in ((-.36, .715, .252, .338), (.32, .60, .231, .271)):
        m.loft([ring_xz(y + dy, zc, rx * 1.07, rz * 1.06, 8) for dy in (-.035, .035)], ["leather"])
    thorns(m, [(sx * .262, -.36, z) for sx in (L,) for z in (.62, .78)], (1, -.2, 0), .12, .028, "bone")
    thorns(m, [(sx * .262, -.36, z) for sx in (R,) for z in (.62, .78)], (-1, -.2, 0), .12, .028, "bone")


@unit("tusk_ram", "Tusk Ram", "enemy")
def tusk_ram(m):
    m.scale = 2.35
    # a boar as high as two men; a tree trunk with a horned bone head lies under its jaw, lashed to the tusks and slung from a yoke over the
    # neck, so it goes with the head
    boar(m)
    for y0, y1 in ((-.26, .02), (.08, .34)):  # hides over the back in the band's colour
        r = [ring_xz(y, z + .015, rx * 1.07, rz * 1.04, 8) for y, z, rx, rz in ((y0, .69 - (y0 + .26) * .16, .262, .322), (y1, .66 - (y1 - .02) * .16, .258, .305 - (y1 - .02) * .10))]
        m.loft(r, ["team"])
    for y, zc, rx, rz in ((-.36, .715, .252, .338), (.05, .645, .258, .303)):
        m.loft([ring_xz(y + dy, zc, rx * 1.08, rz * 1.06, 8) for dy in (-.028, .028)], ["leather"])
    with m.part(MOUNT_NECK, (0, -.52, .70)):
        a, b = V((0, -.62, .335)), V((0, -1.62, .375))
        m.limb(a, b, .088, .100, "wood", n=8)
        for t in (.14, .40, .66):
            c = a.lerp(b, t)
            m.limb(c, c + (b - a) * .05, .104, .104, "leather" if t < .6 else "rust", n=8)
        for sx in (L, R):
            m.limb((sx * .075, -1.03, .40), (sx * .132, -1.055, .50), .022, .022, "leather", n=4)  # lashed to the tusks
            tube(m, [V((sx * .085, -.70, .345)), V((sx * .205, -.66, .60)), V((sx * .150, -.60, .90)), V((0, -.58, .985))], .026, .026, "leather", n=4)  # the yoke's straps over the neck
        m.limb(b - V((0, -.04, 0)), b + V((0, -.10, .004)), .125, .118, "bone", n=8)  # the head: a bone collar ...
        m.limb(b + V((0, -.10, .004)), b + V((0, -.26, .010)), .110, .040, "bone", n=8)  # ... and its blunt beak
        for sx in (L, R):
            tube(m, [b + V((sx * .07, -.04, .05)), b + V((sx * .20, -.05, .12)), b + V((sx * .27, -.14, .16)), b + V((sx * .27, -.26, .15))], .040, .006, "horn", n=5)


# ---------------- the Sallow Covenant
def tentacle(m, pts, r0, r1, belly=(0, -1, 0)):
    """An arm of the deep through pts, pale suckers along the side that faces `belly`."""
    tube(m, pts, r0, r1, "drowned", n=7)
    side = V(belly).normalized()
    k = len(pts) - 1
    for i in range(k):
        for t in (.2, .7):
            r = r0 + (r1 - r0) * (i + t) / k
            c = V(pts[i]).lerp(V(pts[i + 1]), t)
            ax = (V(pts[i + 1]) - V(pts[i])).normalized()
            out = (side - ax * side.dot(ax))
            if out.length < .2:
                continue
            m.blob(c + out.normalized() * r * .80, (r * .42,) * 3, "drowned_pale", n=5)


@unit("ash_arbalest", "Ash Arbalest", "enemy")
def ash_arbalest(m):
    m.scale = FOOT
    # the steadiest of the penitents: ash-rubbed plates over the coat, a barred iron mask under the hood, a steel arbalest with a burning
    # bolt; a pot of live coals on the hip to light the next one
    legs(m, trousers=("sallow_dark", "sallow_dark"), shin=("ash", "ash"), boots=("leather", "leather"), stance=.18, fy=(-.12, .11), r=.074)
    torso(m, ["padded", "ash", "ash"], bulk=1.12, d=.13)
    skirt(m, "sallow", 1.04, .60, .18, .13, n=8, flare=1.26, jit=(0, .05, .1, .02, .07, .0, .04, .08))
    m.box((0, -.172, .80), (.17, .022, .42), "team", rot=(-.05, 0, 0))
    skirt(m, "team", 1.52, 1.26, .21, .14, n=8, flare=1.4, mud=None, jit=(0, .06, .02, .08, .0, .05, .03, .06))
    belt(m, "leather", w=.38, d=.26)
    cult_chain(m, (-.19, -.155, 1.24), (.19, -.155, 1.24), sag=.07, n=7, r=.016)
    head(m, 1.62)
    m.lathe([(.130, -.11), (.140, .0), (.128, .10), (.07, .17), (0, .19)], 8, "team", X((0, .004, 1.65)))  # hood
    m.limb((0, .10, 1.70), (0, .24, 1.52), .07, .01, "team", n=5)
    m.lathe([(.092, -.13), (.100, .0), (.082, .05)], 8, "char", X((0, -.052, 1.63)))  # the mask in its opening
    for sx in (L, R):
        m.box((sx * .040, -.148, 1.648), (.036, .014, .016), "ember")
    for k in (-1, 0, 1):
        m.box((k * .028, -.148, 1.565), (.010, .014, .060), "ash")
    for sx in (L, R):
        m.blob((sx * .30, 0, 1.455), (.13, .12, .085), "ash", n=6)
    quiver(m, (.21, .15, .78), (.15, .11, 1.10), r=.068, arrows=3)
    m.lathe([(.035, -.085), (.075, -.05), (.080, .03), (.070, .04)], 7, "char", X((-.245, -.02, .86)))  # the fire-pot at the right hip
    m.lathe([(.066, .02), (.050, .055), (0, .07)], 7, "ember", X((-.245, -.02, .86)))
    m.limb((-.245, -.02, .90), (-.185, -.01, .99), .012, .012, "steel", n=4)
    with m.gear("far"):
        with wield(m, "crossbow", ("ash", "padded", "leather"), ("ash", "padded", "leather"), r=.054) as (g, d, edge):
            crossbow(m, g + V((0, .22, .05)), d, stock=.84, span=.42)
            tip = g + V((0, .22, .05)) + d * 1.06 + V((0, 0, .04))
            with m.loose(LOAD):
                m.blob(tip - d * .06, (.026, .05, .026), "char", n=5)
                b = tip - d * .05  # no cult_flame: a flame cannot be hidden with the far gear
                m.limb(b, b + V((0, .02, .15)), .034, 0, "ember", n=6)
                m.limb(b, b + V((0, .01, .09)), .036, 0, "ember_hot", n=5)
        spare(m, g + d * .26, .42, r=.012)
    side_arm(m, short_axe, "ash", "padded", "leather")


@unit("chained_penitent", "Chained Penitent", "enemy")
def chained_penitent(m):
    m.scale = FOOT * 1.05
    # stripped to the waist, an iron collar and a sack over the head with two holes; his length of the chain that ties the
    # rank together hangs in loops from the girdle; a two-handed maul
    legs(m, trousers=("sallow_dark", "sallow_dark"), shin=("skin", "skin"), boots=("rust", "rust"), stance=.18, fy=(-.13, .12), r=.076)
    torso(m, ["skin", "skin", "skin"], bulk=1.16, d=.135)
    for x, z, a in ((-.07, 1.20, .5), (.08, 1.32, -.4), (-.02, 1.38, .3), (.05, 1.16, .2)):  # stripes of the scourge
        m.box((x, -.133, z), (.17, .016, .016), "demon", rot=(0, a, 0))
    skirt(m, "sallow_dark", 1.02, .50, .175, .135, flare=1.32, jit=(0, .10, .03, .15, .05, .12, .0, .08))
    m.box((0, -.178, .78), (.20, .022, .46), "team", rot=(-.06, 0, 0))
    belt(m, "rust", w=.40, d=.28)
    head(m, 1.62)
    m.lathe([(.120, -.13), (.128, -.02), (.118, .08), (.075, .15), (0, .165)], 7, "sallow", X((0, -.01, 1.64)))  # the sack
    for sx in (L, R):
        m.blob((sx * .044, -.122, 1.650), (.020, .014, .016), "hair", n=5)
    m.lathe([(.126, -.02), (.131, .015)], 7, "team", X((0, -.01, 1.545)))  # tied with a cord of the band's cloth
    m.limb((0, -.005, 1.465), (0, -.005, 1.525), .185, .150, "rust", n=8)  # the collar ...
    for k in range(6):
        t = k * pi / 3 + .5
        m.limb((.150 * cos(t), .150 * sin(t), 1.495), (.215 * cos(t), .215 * sin(t), 1.510), .016, 0, "steel", n=4)  # ... with its spikes
    m.limb((0, -.150, 1.49), (0, -.175, 1.44), .020, .020, "steel", n=5)
    cult_chain(m, (0, -.172, 1.44), (0, -.180, 1.02), sag=.0, n=7, r=.017)  # down to the girdle
    for sx in (L, R):
        m.limb((sx * .185, .02, .99), (sx * .235, .02, .99), .034, .034, "steel", n=6)
        cult_chain(m, (sx * .225, .02, .985), (sx * .04, .20, .985), sag=.24, n=11, r=.017)  # his length of the rank's chain, looped up at the girdle
    m.limb((0, .165, .99), (0, .215, .99), .040, .040, "steel", n=6)
    cult_chain(m, (0, .205, .98), (0, .225, .60), sag=.0, n=6, r=.017)
    m.limb((0, .228, .62), (0, .228, .53), .050, .050, "rust", n=8)  # the open shackle for the next man
    with wield(m, "pole", ("skin", "skin", "rust"), ("skin", "skin", "rust"), r=.064) as (g, d, edge):
        m.limb(g - d * .34, g + d * .98, .027, .025, "wood", n=6)
        for k in (-.04, .42):
            m.limb(g + d * (k - .06), g + d * (k + .06), .033, .033, "leather", n=6)
        c, e = g + d * .92, V(edge)
        m.limb(c - e * .17, c + e * .17, .078, .078, "char", n=6)
        for s in (-1, 1):
            m.limb(c + e * s * .11, c + e * s * .19, .090, .086, "rust", n=6)
        m.limb(c + d * .05, c + d * .16, .030, .012, "rust", n=5)


@unit("drowned_brother", "Drowned Brother", "enemy")
def drowned_brother(m):
    m.scale = FOOT * 1.07
    # he went down into the well and came back: a wet robe over a swollen body, the right arm one long tentacle, feelers under the hood where
    # a beard was, shells on the shoulder; the left hand is still a man's and holds his old hooked staff's head
    legs(m, trousers=("drowned", "sallow_dark"), shin=("drowned", "sallow_dark"), boots=("mud", "leather"), stance=.19, fy=(-.13, .11), r=.080)
    torso(m, ["sallow_dark", "sallow_dark", "sallow_dark"], bulk=1.18, d=.145)
    m.blob((0, -.055, 1.10), (.175, .125, .155), "sallow_dark", n=8)  # the swollen belly
    skirt(m, "sallow_dark", 1.02, .34, .185, .145, flare=1.42, jit=(0, .13, .04, .19, .07, .15, .02, .10))
    belt(m, "leather", w=.40, d=.32)
    for sy in (-1, 1):  # sash, front and back
        tube(m, [V((.18, sy * .12, 1.475)), V((.02, sy * (.195 if sy < 0 else .160), 1.25)), V((-.19, sy * .165, 1.02))], .036, .036, "team", n=4, wide=(1.6, .6))
    m.limb((.18, -.12, 1.475), (.18, .12, 1.475), .036, .036, "team", n=4, wide=(1.4, .6))
    m.blob((0, -.045, 1.61), (.100, .105, .118), "drowned_pale", n=7)  # the face: pale, noseless, wide black eyes
    m.limb((0, -.02, 1.56), (0, -.02, 1.42), .080, .100, "drowned", n=7)
    for sx in (L, R):
        m.blob((sx * .046, -.137, 1.640), (.026, .017, .021), "hair", n=6)
        m.limb((sx * .012, -.128, 1.680), (sx * .080, -.118, 1.668), .015, .013, "drowned", n=4)  # brow
    m.box((0, -.146, 1.565), (.062, .02, .014), "hair")
    m.lathe([(.150, -.12), (.158, .02), (.140, .11), (.085, .17), (0, .19)], 8, "team", X((0, .030, 1.64)))  # hood, pushed back
    m.limb((0, .13, 1.70), (0, .25, 1.50), .075, .01, "team", n=5)
    for x, l, b in ((-.062, .20, -.03), (-.022, .27, .015), (.022, .24, -.015), (.062, .18, .03)):  # feelers
        tube(m, [V((x, -.115, 1.545)), V((x * 1.25, -.185, 1.545 - l * .5)), V((x * 1.3 + b, -.195, 1.545 - l)), V((x * 1.3 + b * 2, -.235, 1.545 - l * 1.05))], .022, .005, "drowned", n=5)
    for x, y, z, r in ((.27, -.03, 1.49, .055), (.33, .03, 1.45, .045), (.22, .06, 1.52, .042), (.31, -.08, 1.43, .036)):  # shells grown on the shoulder
        m.limb((x, y, z - .02), (x + .02, y - .005, z + r), r, r * .45, "grey", n=6)
    sh = V((-.26, 0, 1.40))
    with m.part(ARM_R, sh):
        m.blob(sh + V((.01, 0, 0)), (.115, .110, .100), "drowned", n=7)
        tentacle(m, [sh, V((-.36, -.05, 1.18)), V((-.37, -.24, .98)), V((-.33, -.48, .93)), V((-.29, -.68, 1.05)), V((-.27, -.76, 1.23)), V((-.30, -.70, 1.36)), V((-.35, -.64, 1.33))], .090, .018, belly=(.25, -.3, 1))
        m.limb(sh.lerp(V((-.36, -.05, 1.18)), .55), sh.lerp(V((-.36, -.05, 1.18)), .95), .108, .100, "sallow_dark", n=7)  # what is left of the sleeve
    hl = arm(m, L, (.29, -.30, 1.10), "sallow_dark", "skin", "skin", r=.056, hint=(.4, .3, -1))
    with m.carry(hl):
        d = V((0, -.42, .90)).normalized()
        m.limb(hl - d * .20, hl + d * .44, .021, .019, "wood", n=6)
        c = hl + d * .44
        m.limb(c - d * .06, c + d * .05, .030, .028, "rust", n=6)
        tube(m, [c + d * .03, c + V((0, -.06, .13)), c + V((0, -.19, .12)), c + V((0, -.24, .00)), c + V((0, -.19, -.08))], .021, .004, "rust", n=5)


@unit("well_thing", "Thing from the Well", "enemy")
def well_thing(m):
    # it filled the well and took the top of it along: a broken ring of stones with the well-rope still sits round the swollen body; below
    # it a skirt of tentacles that carries it, two long arms on each side, above a blind dome split by a mouth, small eyes round it. About 4 m
    B = [(0, .06, .55, .82, .78), (0, .05, 1.15, .98, .92), (0, .0, 1.75, .92, .84), (0, -.05, 2.40, .80, .74), (0, -.10, 3.00, .66, .62), (0, -.12, 3.45, .40, .38), (0, -.10, 3.62, .10, .10)]
    m.loft([ring(*b, 10) for b in B], ["drowned", "drowned", "drowned", "drowned", "drowned", "drowned"])
    # the feet: six thick tentacles, three to a side, each group walks as a leg
    for sx, pid in ((L, LEG_L), (R, LEG_R)):
        with m.part(pid, (sx * .45, 0, 1.10)):
            for a, l in ((-1.05, 1.0), (.0, 1.08), (.95, .95)):
                u = V((sx * cos(a), sin(a), 0))
                p = [u * .60 + V((0, 0, .95)), u * .98 + V((0, 0, .62)), u * 1.22 * l + V((0, 0, .26)), u * 1.52 * l + V((0, 0, .15)), u * 1.82 * l + V((0, -.12, .16)), u * 1.92 * l + V((0, -.32, .30))]
                tentacle(m, p, .30, .045, belly=(0, 0, 1) if a else (0, -1, .4))
    # the ring of the well: ten stones, two of them gone, the rope wound round, the bucket's hook
    for k in range(12):
        if k in (3, 8):
            continue
        t = k * pi / 6 + .26
        c = V((1.02 * cos(t), .0 + .94 * sin(t), 1.78 + .05 * (k % 3)))
        m.box(c, (.30, .50, .40), "stone", rot=(0, 0, t), taper=.93)
        m.box(c + V((0, 0, .25)), (.34, .47, .13), "grey", rot=(0, 0, t), taper=.9)
    m.lathe([(1.0, -.05), (1.045, .0), (1.0, .05)], 12, "leather", X((0, 0, 1.52), (.05, .03, 0), (1, .93, 1)))
    for k, a in enumerate((-2.2, -1.57, -.94)):  # the cloths of those who fed it, hung on the stones
        c = V((1.19 * cos(a), 1.11 * sin(a), 1.90))
        m.box(c - V((0, 0, .32)), (.42, .035, .72 + .1 * (k % 2)), "team", rot=(0, 0, a + pi / 2), taper=.86)
    skirt(m, "team", 2.62, 1.98, .80, .74, cy=-.04, n=10, flare=1.25, mud=None, jit=(0, .16, .05, .24, .08, .19, .02, .13, .1, .04))  # an altar cloth it wears as a mantle
    # the face: a mouth of bone hooks, eyes set round it
    m.blob((0, -.63, 2.92), (.36, .17, .22), "horror", n=8)
    m.blob((0, -.73, 2.92), (.27, .10, .145), "mud", n=8)
    for k in range(10):
        t = k * TAU10
        r = V((.285 * cos(t), 0, .160 * sin(t)))
        m.limb(V((0, -.75, 2.92)) + r, V((0, -.86, 2.92)) + r * .42, .038, 0, "bone", n=4)
    for x, z, r, y in ((-.33, 3.20, .070, -.52), (.33, 3.20, .070, -.52), (-.13, 3.30, .055, -.565), (.13, 3.30, .055, -.565), (-.50, 3.03, .050, -.47), (.50, 3.03, .050, -.47)):
        m.blob((x, y, z), (r * 1.25, r * .9, r * 1.1), "drowned_pale", n=6)
        m.blob((x, y - r * .62, z), (r * .72, r * .5, r * .62), "ember", n=6)
    for x, l in ((-.30, .55), (-.12, .75), (.10, .70), (.29, .52)):  # feelers under the mouth
        tube(m, [V((x, -.70, 2.76)), V((x * 1.2, -.92, 2.76 - l * .5)), V((x * 1.35, -.95, 2.76 - l)), V((x * 1.5, -1.08, 2.76 - l * 1.1))], .070, .014, "drowned", n=6)
    # two arms to a side, the upper one high to strike
    for sx, pid in ((L, ARM_L), (R, ARM_R)):
        sh = V((sx * .66, -.12, 2.55))
        with m.part(pid, sh):
            tentacle(m, [sh, V((sx * 1.10, -.25, 2.72)), V((sx * 1.42, -.55, 3.05)), V((sx * 1.50, -.95, 3.32)), V((sx * 1.38, -1.35, 3.28)), V((sx * 1.18, -1.58, 3.02)), V((sx * 1.10, -1.55, 2.78))], .25, .040, belly=(0, -.6, -1))
            tentacle(m, [sh + V((0, 0, -.20)), V((sx * 1.05, -.42, 2.16)), V((sx * 1.20, -.88, 1.92)), V((sx * 1.10, -1.32, 1.92)), V((sx * .88, -1.60, 2.10)), V((sx * .72, -1.66, 2.32))], .20, .035, belly=(0, -.3, 1))


TAU10 = 2 * pi / 10


def cult_crew(m, off):
    """A hooded zealot at an engine of the Covenant: sallow coat, a sash and a mantle in the band's colour, both hands before him."""
    with m.at(off):
        legs(m, trousers=("sallow_dark", "sallow"), boots=("cloth_dark", "mud"), stance=.17, fy=(-.16, .08), r=.068)
        torso(m, ["sallow", "sallow", "sallow"], bulk=1.0)
        skirt(m, "sallow", .98, .50, .16, .12, flare=1.25)
        m.limb((.17, -.12, 1.43), (-.14, -.13, .99), .045, .045, "team", wide=(1.2, .35))
        skirt(m, "team", 1.52, 1.28, .17, .12, flare=1.55, mud=None)
        head(m, 1.60)
        hood(m, "sallow_dark", 1.61)


@unit("ember_censer", "Ember Censer", "enemy")
def ember_censer(m):
    # a temple censer made for war: on a four-wheeled bed of charred beams a long arm turns between two posts, on its end the pierced iron
    # censer full of live coals; behind, a brazier to fill it again. One of the crew holds the windlass, the other a coal shovel
    for sx in (L, R):
        m.box((sx * .72, .30, .70), (.18, 3.7, .20), "char")                          # beds
        for y in (-1.15, 1.45):
            wheel(m, (sx * .96, y, .48), r=.48)
            m.box((sx * .74, y, .56), (.20, .46, .16), "char")                       # axle beds
        m.limb((sx * .72, -.42, .76), (sx * .46, -.30, 2.30), .095, .080, "char", n=4)   # posts, leaning in to the axle
        m.limb((sx * .72, .62, .76), (sx * .52, -.24, 1.94), .070, .060, "char", n=4)    # braces
        m.limb((sx * .72, -1.25, .76), (sx * .54, -.40, 1.78), .060, .052, "char", n=4)
        m.lathe([(.14, -.07), (.14, .07)], 8, "rust", X((sx * .47, -.30, 2.26), (0, pi / 2, 0)))  # bearing plates
    for y in (-1.15, 1.45):
        m.limb((-.98, y, .48), (.98, y, .48), .052, .052, "rust", n=6)
    for y in (-1.35, -.30, .80, 1.95):
        m.box((0, y, .72), (1.36, .16, .14), "char")
    m.limb((-.56, -.30, 2.26), (.56, -.30, 2.26), .058, .058, "steel", n=8)           # the axle of the arm
    m.box((0, -.62, 1.42), (1.10, .05, .62), "team", rot=(-.12, 0, 0))                # an altar cloth hung before the posts ...
    m.limb((-.62, -.56, 1.73), (.62, -.56, 1.73), .040, .040, "char", n=6)
    m.blob((0, -.655, 1.44), (.13, .035, .13), "ember", n=8)                           # ... with the burning sun
    for k in range(8):
        t = k * pi / 4 + pi / 8
        m.limb((.14 * cos(t), -.655, 1.44 + .14 * sin(t)), (.25 * cos(t), -.655, 1.44 + .25 * sin(t)), .026, 0, "ember", n=3)
    with m.part(ENGINE_ARM, (0, -.30, 2.26)):
        a, b = V((0, -1.02, 2.62)), V((0, 1.90, 1.16))
        d = (b - a).normalized()
        m.limb(a, b, .085, .070, "wood", n=6)                                         # the arm, its long end laid back and down
        for t in (.12, .27, .62, .86):
            m.limb(a.lerp(b, t) - d * .05, a.lerp(b, t) + d * .05, .100, .096, "rust", n=6)
        m.box(a + V((0, .02, -.16)), (.44, .36, .42), "rust")                          # the weight on the short end
        m.box(a + V((0, .02, -.16)), (.47, .39, .08), "char")
        c = b + d * .22 + V((0, 0, .02))
        m.lathe([(.08, -.20), (.24, -.11), (.30, .02), (.27, .10), (.245, .10)], 10, "char", X(c))  # the censer's bowl ...
        for k in range(5):
            t = k * 2 * pi / 5 + .3
            m.blob(c + V((.262 * cos(t), .262 * sin(t), -.045)), (.036, .036, .045), "ember", n=5)  # ... pierced: the glow shows through
        m.lathe([(.315, .015), (.315, .055)], 10, "brass", X(c))
        with m.loose(LOAD):
            for k, (x, y, z, r) in enumerate(((0, 0, .13, .12), (.12, .05, .10, .09), (-.11, .07, .11, .09), (.04, -.12, .10, .095), (-.09, -.08, .10, .08))):
                m.blob(c + V((x, y, z)), (r, r, r * .85), "ember" if k % 2 else "ember_hot", n=6)
            cult_flame(m, c + V((0, 0, .17)), h=.42, r=.12)
    m.limb((-.72, 1.95, .98), (.72, 1.95, .98), .080, .080, "wood", n=7)               # windlass with its handspikes
    for sx in (L, R):
        m.box((sx * .72, 1.95, .92), (.14, .20, .36), "char")
        m.limb((sx * .74, 1.95, .98), (sx * 1.42, 1.95, 1.08), .028, .024, "wood", n=5)
    m.limb((0, 1.95, 1.05), (0, 1.86, 1.16), .015, .015, "leather", n=4)               # the rope to the arm
    m.box((-.36, -1.12, .84), (.52, .40, .10), "char")                                 # the brazier at the front corner
    m.lathe([(.12, .0), (.20, .14), (.24, .24), (.21, .25)], 8, "rust", X((-.36, -1.12, .88)))
    m.lathe([(.20, .22), (.13, .30), (0, .34)], 8, "ember", X((-.36, -1.12, .88)))
    cult_flame(m, (-.36, -1.12, 1.18), h=.36, r=.11)
    cult_crew(m, (-1.12, 2.36, 0))
    with m.at((-1.12, 2.36, 0)):
        arm(m, R, (-.26, -.40, 1.06), "sallow", "bone", "skin", r=.05)
        arm(m, L, (.26, -.40, 1.06), "sallow", "bone", "skin", r=.05)
    cult_crew(m, (1.18, 2.36, 0))
    with m.at((1.18, 2.36, 0)):
        arm(m, R, (-.26, -.40, 1.06), "sallow", "bone", "skin", r=.05)
        arm(m, L, (.26, -.40, 1.06), "sallow", "bone", "skin", r=.05)


# ---------------- the Sun-Forged Crown
def sun(m, c, r, normal_y=True):
    """The Crown's sun in brass at c, facing forward."""
    c = V(c)
    m.limb(c, c + V((0, -.03, 0)), r * .62, r * .55, "brass", n=10)
    for k in range(8):
        t = k * pi / 4 + pi / 8
        u = V((cos(t), 0, sin(t)))
        m.limb(c + u * r * .55 + V((0, -.012, 0)), c + u * r + V((0, -.012, 0)), r * .16, 0, "brass", n=4)


@unit("sun_guard", "Sun Guard", "player")
def sun_guard(m):
    m.scale = FOOT * 1.07
    # the general's own guard: gilded plate from throat to knee, a closed helmet under a comb with the sun's rays, a cloth in the band's colour
    # behind, a great sword as long as he is
    legs(m, trousers=("steel", "steel"), shin=("brass", "brass"), boots=("steel", "steel"), stance=.19, fy=(-.13, .11), r=.082)
    torso(m, ["steel", "brass", "brass"], bulk=1.16, d=.135)
    skirt(m, "team", 1.03, .60, .19, .14, n=8, flare=1.30)
    for sx in (L, R):  # tassets over the cloth
        m.box((sx * .125, -.170, .885), (.20, .035, .27), "brass", rot=(.13, 0, 0))
    m.limb((0, 0, 1.07), (0, 0, 1.43), .215, .250, "brass", n=8, wide=(1, .70))
    sun(m, (0, -.178, 1.29), .115)
    belt(m, "leather", w=.41, d=.29)
    m.limb((0, 0, 1.45), (0, 0, 1.57), .185, .125, "steel", n=8)
    for sx in (L, R):
        m.blob((sx * .315, 0, 1.455), (.140, .135, .095), "brass", n=8)
        m.limb((sx * .335, 0, 1.40), (sx * .355, 0, 1.27), .100, .085, "steel", n=7)
    head(m, 1.63)
    m.lathe([(.130, -.12), (.142, -.02), (.135, .09), (.085, .17), (0, .195)], 9, "steel", X((0, -.01, 1.66)))
    m.box((0, -.148, 1.668), (.165, .02, .022), "mud")
    m.box((0, -.150, 1.60), (.022, .022, .11), "brass")
    m.lathe([(.148, .035), (.150, .060)], 9, "brass", X((0, -.01, 1.66)))
    for k in range(7):  # a half ring of rays from ear to ear over the helmet
        t = pi * k / 6
        u = V((cos(t), 0, sin(t)))
        a = V((0, .01, 1.70)) + V((u.x * .125, 0, u.z * .135))
        m.limb(a, a + u * (.20 if k % 2 else .28), .024, .004, "brass", n=4, wide=(1, .5))
    m.limb((0, .10, 1.80), (0, .30, 1.62), .050, .030, "team", n=5, wide=(.6, 1))
    m.limb((0, .30, 1.62), (0, .33, 1.30), .030, .012, "team", n=5, wide=(1.2, .7))
    skirt(m, "team", 1.49, 1.33, .205, .15, n=8, flare=1.12, mud=None, jit=(0, .03, .01, .04, .0, .02, .03, .01))
    with wield(m, "great", ("steel", "steel", "steel"), ("steel", "steel", "steel"), r=.060) as (h, d, edge):
        g = h - d * .30
        m.limb(g, g + d * .46, .021, .021, "leather", n=6)
        m.blob(g - d * .02, (.044, .044, .044), "brass", n=7)
        c, e = g + d * .47, V(edge)
        m.limb(c - e * .22, c + e * .22, .020, .020, "brass", n=5)
        m.limb(c + d * .14 - e * .085, c + d * .14 + e * .085, .015, .015, "steel", n=4)  # the parrying lugs over the grip
        great_blade(m, c + d * .02, d, edge, 1.42, .20, .043, "steel")


@unit("longshot", "Longshot", "player")
def longshot(m):
    m.scale = FOOT * 1.02
    # a hunter in the Crown's pay: a long coat, a short cape in the band's colour, a low hat with the brim turned down behind; the gun is
    # as long as he is tall and carries a brass tube to look through
    legs(m, trousers=("cloth_dark", "cloth_dark"), boots=("leather", "leather"), stance=.17, fy=(-.12, .11), r=.070)
    torso(m, ["cloth_dark", "cloth_dark", "cloth_dark"], bulk=1.0)
    skirt(m, "cloth_dark", 1.02, .46, .17, .13, n=8, flare=1.42, jit=(0, .03, .0, .04, .02, .03, .0, .04))
    belt(m, "leather", w=.35, d=.25)
    for sy in (-1, 1):
        tube(m, [V((-.17, sy * .095, 1.475)), V((-.01, sy * .150, 1.27)), V((.17, sy * .125, 1.04))], .022, .022, "leather", n=4, wide=(1.4, .6))
    m.limb((-.17, -.095, 1.475), (-.17, .095, 1.475), .026, .026, "leather", n=4, wide=(1.3, .7))
    m.lathe([(.035, -.10), (.060, .0), (.040, .10), (.016, .13)], 7, "horn", X((-.225, -.02, .93), (.25, 0, 0)))  # powder horn at the right hip
    skirt(m, "team", 1.51, 1.10, .195, .14, cy=.01, n=8, flare=1.45, mud=None, jit=(0, .04, .01, .06, .02, .05, .0, .03))
    m.limb((0, 0, 1.44), (0, 0, 1.55), .145, .105, "cloth", n=8)
    head(m, 1.62)
    m.lathe([(.225, -.030), (.120, .005), (.115, .035)], 10, "leather", X((0, .02, 1.70), (.10, 0, 0)))
    m.lathe([(.118, .0), (.112, .08), (.085, .115), (0, .12)], 8, "leather", X((0, .02, 1.70), (.10, 0, 0)))
    m.lathe([(.122, .012), (.121, .040)], 8, "team", X((0, .02, 1.70), (.10, 0, 0)))
    m.limb((.112, .03, 1.73), (.17, .20, 1.86), .016, .004, "brass", n=4, wide=(.5, 1.4))
    with m.gear("far"):
        with wield(m, "crossbow", ("cloth_dark", "cloth_dark", "leather"), ("cloth_dark", "cloth_dark", "leather"), r=.050) as (g, d, edge):
            b = g + V((0, .22, .03))
            musket(m, b, d, length=1.86)
            up = V((0, 0, 1)) - d * d.z
            m.limb(b + d * .34 + up * .098, b + d * .72 + up * .098, .022, .022, "brass", n=8)  # the tube ...
            for k in (.34, .70):
                m.limb(b + d * k + up * .098, b + d * (k + .03) + up * .098, .028, .028, "brass", n=8)
            for k in (.44, .62):
                m.limb(b + d * k + up * .04, b + d * k + up * .09, .010, .010, "steel", n=4)     # ... on its two feet
            for k in (.95, 1.30, 1.62):
                m.limb(b + d * k + up * .018, b + d * (k + .03) + up * .018, .034, .034, "brass", n=6)
        ramrod(m, g + d * .26, 1.10)
    side_arm(m, short_sword(), "cloth_dark", "cloth_dark", "leather")


@unit("gilded_lancer", "Gilded Lancer", "player")
def gilded_lancer(m):
    m.scale = 1.07
    # the Crown's hardest charge: man and horse in plate edged with brass, a mane of rays on the horse's brow, the long lance with a forked pennon
    horse(m, "hide")
    barrel_cloth(m, "team", .98, -.12, k=1.17, steps=6, drops=(.05, .20, .18, .20, .18, .10))
    barrel_cloth(m, "steel", -.16, -.68, k=1.18, steps=4, drops=(.0,), mud="brass")
    with neck(m):
        m.limb((0, -1.10, 1.73), (0, -1.54, 1.49), .128, .080, "steel", n=6, wide=(.95, 1.0))  # chanfron
        m.limb((0, -1.52, 1.50), (0, -1.57, 1.47), .090, .086, "brass", n=6)
        for k in range(3):  # crinet, plate over plate up the neck
            c = V((0, -.72, 1.52)).lerp(V((0, -.98, 1.80)), k / 2)
            m.limb(c + V((0, .05, .06)), c + V((0, -.04, .10)), .125 - k * .012, .118 - k * .012, "steel" if k % 2 == 0 else "brass", n=6, wide=(.8, 1.1))
        for k in range(5):
            t = pi * (.15 + .7 * k / 4)
            u = V((cos(t), .15, sin(t)))
            a = V((0, -1.12, 1.83)) + u * .06
            m.limb(a, a + u * (.17 if k % 2 else .23), .020, .003, "brass", n=4)
    m.box((0, .08, 1.55), (.36, .54, .10), "leather")
    with m.at((0, 0, .70)):
        seat(m, sx_leg=.40, foot_y=-.06, trousers="steel", boots="brass")
        torso(m, ["steel", "steel", "steel"], bulk=1.16, d=.135)
        skirt(m, "team", 1.03, .74, .19, .14, flare=1.28)
        m.limb((0, 0, 1.07), (0, 0, 1.43), .212, .248, "steel", n=8, wide=(1, .70))
        sun(m, (0, -.176, 1.29), .125)
        for z in (1.09, 1.42):
            m.limb((0, 0, z - .016), (0, 0, z + .016), .222 if z < 1.2 else .254, .222 if z < 1.2 else .254, "brass", n=8, wide=(1, .71))
        belt(m, "leather", w=.40, d=.28)
        m.limb((0, 0, 1.45), (0, 0, 1.57), .180, .130, "brass", n=8)
        head(m, 1.62)
        m.lathe([(.138, -.11), (.150, .0), (.140, .10), (.085, .18), (0, .205)], 9, "steel", X((0, -.01, 1.65)))
        m.box((0, -.155, 1.655), (.17, .02, .024), "mud")
        m.lathe([(.153, .040), (.155, .068)], 9, "brass", X((0, -.01, 1.65)))
        m.limb((0, .03, 1.83), (0, .07, 1.98), .022, .040, "team", n=5, wide=(.7, 1))  # plume, from the crown of the helmet back
        tube(m, [V((0, .07, 1.98)), V((0, .22, 2.02)), V((0, .37, 1.88))], .048, .014, "team", n=5, wide=(.7, 1))
        for sx in (L, R):
            m.blob((sx * .340, 0, 1.465), (.155, .140, .100), "steel", n=8)
            m.limb((sx * .335, -.03, 1.52), (sx * .335, .03, 1.52), .075, .075, "brass", n=8, wide=(1, .5))
        arm(m, L, (.17, -.42, 1.12), "steel", "steel", "steel", r=.056, hint=(0, .2, -1))
        hand = arm(m, R, (-.28, -.28, 1.20), "steel", "steel", "steel", r=.056)
        d = V((0, -.97, .10)).normalized()
        tip = polearm(m, hand, d, back=.85, front=3.45, head="spear", r=.026)
        with m.carry(hand):
            m.limb(hand + d * .16, hand + d * .30, .095, .028, "brass", n=8)  # the guard before his hand
            for k in (.9, 1.7, 2.5):
                m.limb(hand + d * k, hand + d * (k + .10), .030, .029, "team", n=6)
            m.plate([(0, .06), (.42, .15), (.30, .02), (.62, -.07), (.30, -.10), (0, -.08)], .02, "team", X(tip + V((0, .16, 0))) @ RZ)


@unit("buckler_man", "Buckler Man", "player")
def buckler_man(m):
    m.scale = FOOT * .98
    # the quick one who dives under the pikes: shirt, jerkin and hose, a flat cap with a feather, a small steel buckler held well out, a short broad sword
    legs(m, trousers=("team", "cloth"), boots=("leather", "leather"), stance=.18, fy=(-.17, .13), r=.068)
    torso(m, ["leather", "leather", "leather"], bulk=.98)
    skirt(m, "leather", 1.01, .80, .165, .125, n=8, flare=1.22, jit=(0, .03, .0, .03, .0, .03, .0, .03))
    belt(m, "cloth_dark", w=.33, d=.24)
    for sy in (-1, 1):  # sash in the band's colour, chest and back
        tube(m, [V((.17, sy * .095, 1.475)), V((.0, sy * .148, 1.27)), V((-.17, sy * .122, 1.03))], .036, .036, "team", n=4, wide=(1.5, .6))
    m.limb((.17, -.095, 1.475), (.17, .095, 1.475), .034, .034, "team", n=4, wide=(1.3, .7))
    m.limb((0, 0, 1.44), (0, 0, 1.52), .14, .10, "cloth", n=8)
    head(m, 1.62)
    m.lathe([(.120, -.005), (.185, .030), (.175, .062), (.080, .080), (0, .085)], 9, "cloth_dark", X((.02, .0, 1.685), (0, .16, 0)))  # flat cap, over one ear
    tube(m, [V((-.10, .02, 1.75)), V((-.14, .16, 1.86)), V((-.10, .30, 1.82))], .012, .026, "team", n=4, wide=(.5, 1))
    hand = arm(m, R, (-.29, -.26, 1.16), "cloth", "cloth", "leather", r=.050)
    sword(m, hand, V((0, -.62, .78)), blade=.66)
    arm(m, L, (.22, -.42, 1.22), "cloth", "cloth", "leather", r=.050)
    shield_round(m, (.22, -.50, 1.22), r=.205, face="steel", yaw=-.08, boss="brass")


@unit("mortar", "Mortar", "player")
def mortar(m):
    # a squat bronze pot on a heavy bed, its mouth to the sky; two wheels at the front and two small ones behind to drag it, a box of shells,
    # a gunner with his match and a man who carries the next shell
    for sx in (L, R):
        m.box((sx * .46, .10, .62), (.26, 2.7, .34), "wood")                                # the cheeks of the bed
        for y in (-1.02, -.10, 1.10):
            m.box((sx * .46, y, .62), (.285, .10, .365), "rust")
        wheel(m, (sx * .80, -.62, .60), r=.60, t=.15)
        wheel(m, (sx * .76, 1.12, .40), r=.40, t=.13)
        m.box((sx * .46, -.10, .94), (.22, .52, .30), "wood", taper=.86)                    # blocks that carry the trunnions
        m.box((sx * .46, -.10, 1.115), (.235, .30, .07), "rust")
    m.limb((-.84, -.62, .60), (.84, -.62, .60), .065, .065, "rust", n=8)
    m.limb((-.80, 1.12, .40), (.80, 1.12, .40), .055, .055, "rust", n=8)
    for y in (-1.10, .52, 1.28):
        m.box((0, y, .60), (.72, .18, .22), "wood")
    m.box((0, -.42, .80), (.52, .20, .30), "wood", rot=(.5, 0, 0))                           # the wedge under the barrel
    with m.part(ENGINE_ARM, (0, -.10, 1.10)):
        p, d = V((0, -.10, 1.10)), V((0, -.62, .785)).normalized()
        m.limb((-.60, -.10, 1.10), (.60, -.10, 1.10), .085, .085, "brass", n=8)
        m.limb(p - d * .34, p + d * .10, .235, .300, "brass", n=12)                         # the powder chamber ...
        m.limb(p + d * .10, p + d * .92, .325, .300, "brass", n=12)                         # ... and the wide barrel
        m.blob(p - d * .38, (.12, .12, .12), "brass", n=8)
        for k, r in ((-.12, .290), (.12, .350), (.52, .335), (.88, .345)):
            m.limb(p + d * (k - .035), p + d * (k + .035), r, r, "brass", n=12)
        m.limb(p + d * .915, p + d * .932, .245, .245, "mud", n=12)                         # the mouth
        side = V((1, 0, 0))
        up = side.cross(d) * -1 if side.cross(d).z < 0 else side.cross(d)
        for s in (-1, 1):                                                                   # two lifting rings on the top
            c = p + d * .32 + up * .335 + side * s * .10
            m.limb(c - d * .06, c + d * .06, .026, .026, "brass", n=6)
        m.box(p + d * .32 + up * .345, (.34, .30, .04), "team", rot=(math.atan2(d.z, -d.y) * -1, 0, 0))
    m.box((0, .92, .84), (.60, .92, .30), "wood")                                            # the shell box on the bed
    for x, y, z in ((-.16, .83, 1.05), (.16, .83, 1.05), (0, 1.03, 1.05), (0, .90, 1.23)):
        m.blob((x, y, z), (.135, .135, .135), "char", n=9)
        m.limb((x, y, z + .12), (x, y, z + .18), .026, .022, "wood", n=5)
    crown_gunner(m, (1.28, .10, 0))
    with m.at((-1.24, .98, 0)):
        crown_crew(m, (0, 0, 0))
        hr = arm(m, R, (-.15, -.38, 1.06), "padded", "padded", "leather", r=.05)
        hl = arm(m, L, (.15, -.38, 1.06), "padded", "padded", "leather", r=.05)
        with m.carry(hr):                                                                    # the next shell, held against his chest
            m.blob((0, -.36, 1.12), (.135, .135, .135), "char", n=9)
            m.limb((0, -.36, 1.24), (0, -.36, 1.30), .026, .022, "wood", n=5)


@unit("boiler_wagon", "Boiler Wagon", "player")
def boiler_wagon(m):
    # a fort on wheels: sloped iron plates on a beam frame hide the crew, eight guns in two rows look out of the front, the boiler stands
    # behind under its chimney, a rod on either side turns the rear wheels; a lookout with a helmet in the hatch. 4.6 m long, 2.2 m wide
    for sx in (L, R):
        m.box((sx * .62, .25, .74), (.20, 4.2, .22), "wood")
        for y, r in ((-1.10, .56), (1.35, .68)):
            wheel(m, (sx * .98, y, r), r=r, t=.18)
            m.box((sx * .66, y, (r + .70) / 2), (.24, .40, max(.74 - r, 0) + .24), "wood")
    for y, z in ((-1.10, .56), (1.35, .68)):
        m.limb((-1.0, y, z), (1.0, y, z), .070, .070, "rust", n=8)
    for y in (-1.70, -.40, .60, 2.20):
        m.box((0, y, .74), (1.10, .18, .18), "wood")
    # the casemate: a tapered box with a sloped front
    def slab(y0, y1, w0, w1, z0, z1, mat_):
        """A solid between two cross sections at y0 and y1, w0 wide at the foot and w1 at the top."""
        def sec(y):
            return [V((w0, y, z0)), V((w1, y, z1)), V((-w1, y, z1)), V((-w0, y, z0))]
        m.loft([sec(y0), sec(y1)], [mat_])
    m.loft([[V((.80, -2.02, .84)), V((.74, -1.92, 1.24)), V((-.74, -1.92, 1.24)), V((-.80, -2.02, .84))],
            [V((.86, -1.40, .84)), V((.66, -1.28, 2.02)), V((-.66, -1.28, 2.02)), V((-.86, -1.40, .84))],
            [V((.86, .62, .84)), V((.66, .56, 2.02)), V((-.66, .56, 2.02)), V((-.86, .62, .84))]], ["steel", "steel"])
    for y in (-1.22, -.62, -.02, .50):  # iron straps down the sides and over the roof, with their rivets
        for sx in (L, R):
            a, b = V((sx * .872, y, .88)), V((sx * .676, y, 2.00))
            m.limb(a, b, .038, .038, "rust", n=4, wide=(.5, 1.3))
            for t in (.15, .5, .85):
                m.blob(a.lerp(b, t) + V((sx * .022, 0, 0)), (.022, .026, .026), "steel", n=5)
        m.box((0, y, 2.025), (1.34, .10, .035), "rust")
    for sx in (L, R):  # a slit with a hood in each side
        m.box((sx * .785, -.32, 1.52), (.05, .40, .055), "mud", rot=(0, sx * -.165, 0))
        m.box((sx * .800, -.32, 1.58), (.10, .46, .03), "rust", rot=(0, sx * .35, 0))
    with m.part(ENGINE_ARM, (0, -1.55, 1.42)):  # the gun block in the front plate: it jumps back as one when it fires
        m.box((0, -1.62, 1.42), (1.06, .42, .46), "rust", rot=(0, 0, 0))
        for z in (1.32, 1.53):
            for k in range(4):
                x = (k - 1.5) * .245
                m.limb((x, -1.70, z), (x, -2.36, z), .078, .062, "brass", n=8)
                m.limb((x, -2.30, z), (x, -2.39, z), .078, .078, "brass", n=8)
                m.limb((x, -2.385, z), (x, -2.397, z), .042, .042, "mud", n=6)
    m.box((0, -.42, 2.060), (.92, 1.10, .035), "team")                        # cloth over the roof, with the sun
    m.lathe([(.20, 0), (.20, .035), (0, .055)], 12, "brass", X((0, -.78, 2.078)))
    for k in range(8):
        t = k * pi / 4
        m.limb((.19 * cos(t), -.78 + .19 * sin(t), 2.092), (.33 * cos(t), -.78 + .33 * sin(t), 2.088), .040, 0, "brass", n=4)
    # the hatch with the lookout: only his upper body is there
    m.lathe([(.30, 0), (.30, .16), (.26, .17)], 10, "rust", X((0, -.10, 2.03)))
    m.lathe([(.25, .10), (0, .11)], 10, "mud", X((0, -.10, 2.03)))
    with m.at((0, -.10, .86)):
        torso(m, ["padded", "padded", "padded"], bulk=.98)
        m.limb((0, 0, 1.44), (0, 0, 1.53), .145, .10, "cloth", n=8)
        head(m, 1.62)
        morion(m, 1.70, .98)
        for sx in (L, R):
            arm(m, sx, (sx * .27, -.24, 1.30), "padded", "padded", "leather", r=.05, still=True)
    # the boiler: standing drum with hoops, fire door behind, chimney, dome
    m.lathe([(.50, 0), (.56, .06), (.56, 1.28), (.48, 1.44), (0, 1.52)], 14, "rust", X((0, 1.32, .82)))
    for z in (1.02, 1.50, 1.96):
        m.lathe([(.585, -.035), (.585, .035)], 14, "steel", X((0, 1.32, z)))
    m.box((0, 1.88, 1.14), (.46, .10, .40), "steel")
    m.box((0, 1.935, 1.10), (.32, .03, .07), "lamp")
    m.limb((-.02, 1.22, 2.26), (-.02, 1.22, 3.10), .155, .135, "rust", n=10)
    m.limb((-.02, 1.22, 2.24), (-.02, 1.22, 2.36), .215, .190, "steel", n=10)
    m.lathe([(.135, 0), (.225, .16), (.205, .20), (.12, .20)], 10, "steel", X((-.02, 1.22, 3.05)))
    m.limb((.30, 1.42, 2.18), (.30, 1.42, 2.42), .090, .075, "brass", n=8)
    m.blob((.30, 1.42, 2.43), (.085, .085, .06), "brass", n=8)
    for sx in (L, R):
        m.box((sx * .80, .36, 1.00), (.22, .60, .26), "steel")
        m.limb((sx * .845, .10, 1.02), (sx * .845, .72, 1.02), .115, .115, "brass", n=8)      # cylinder ...
        m.limb((sx * .835, .70, 1.02), (sx * .795, 1.30, .86), .036, .036, "steel", n=5)      # ... rod into the gear case on the axle
        m.limb((sx * .72, 1.35, .68), (sx * .86, 1.35, .68), .29, .29, "rust", n=10)
        m.limb((sx * .56, .98, 1.30), (sx * .82, .44, 1.12), .036, .036, "brass", n=6)        # steam pipe
    m.box((0, 2.24, .87), (1.30, .42, .06), "wood")
    m.box((-.40, 2.24, 1.04), (.42, .36, .30), "wood")
    for x, y, r in ((-.48, 2.20, .10), (-.32, 2.28, .10), (-.38, 2.16, .08)):
        m.blob((x, y, 1.20), (r, r, .07), "mud", n=5)


# ---------------- the Lantern Holds and the Hollow Host
@unit("lamp_wagon", "Lamp Wagon", "player")
def lamp_wagon(m):
    # a four-wheeled wagon that carries one great lantern between four posts under a pitched roof, cloths in the band's colour round the bed;
    # two men push at the bar behind
    for sx in (L, R):
        m.box((sx * .70, .05, .80), (.16, 3.3, .20), "wood")
        for y in (-1.05, 1.10):
            wheel(m, (sx * .96, y, .54), r=.54, t=.14)
            m.box((sx * .74, y, .66), (.20, .44, .18), "wood")
        m.box((sx * .795, .05, 1.02), (.06, 2.7, .30), "team")                                # side cloths over the bed's edge
        m.box((sx * .80, .05, 1.19), (.12, 2.8, .06), "wood")
    for y in (-1.05, 1.10):
        m.limb((-.98, y, .54), (.98, y, .54), .055, .055, "rust", n=6)
    m.box((0, .05, .93), (1.44, 3.1, .08), "wood")
    m.box((0, -1.42, 1.06), (1.50, .06, .36), "team")
    for sx in (L, R):
        for y in (-.72, .82):
            m.box((sx * .60, y, 1.95), (.13, .13, 2.0), "wood")                              # posts
            m.limb((sx * .60, y, 1.50), (sx * .60, y + (.42 if y < 0 else -.42), 1.02), .045, .045, "wood", n=4)
        m.box((sx * .60, .05, 2.92), (.15, 1.95, .13), "wood")
    for y in (-.72, .82):
        m.box((0, y, 2.92), (1.36, .14, .12), "wood")
    m.box((0, .05, 3.00), (.14, 1.6, .14), "wood")                                            # the beam it hangs from
    m.loft([[V((.92, -1.08, 3.02)), V((.92, 1.18, 3.02)), V((-.92, 1.18, 3.02)), V((-.92, -1.08, 3.02))],
            [V((.10, -.55, 3.56)), V((.10, .65, 3.56)), V((-.10, .65, 3.56)), V((-.10, -.55, 3.56))]], ["cloth_dark"])  # shingled roof
    m.limb((0, -.60, 3.58), (0, .70, 3.58), .06, .06, "wood", n=4)
    for y in (-.62, .72):
        m.limb((0, y, 3.55), (0, y, 3.84), .040, .006, "brass", n=5)
    c = V((0, .05, 2.05))                                                                      # the lantern: 1.3 m of glass and iron
    m.limb(c + V((0, 0, .66)), c + V((0, 0, .95)), .026, .026, "steel", n=5)
    m.lathe([(.50, .0), (.34, .20), (.10, .34), (.05, .38)], 8, "steel", X(c + V((0, 0, .36))))
    m.lathe([(.33, .0), (.44, .06), (.46, .14)], 8, "steel", X(c + V((0, 0, -.62))))
    m.lathe([(.36, -.48), (.40, .0), (.36, .37)], 8, "lamp", X(c))
    for k in range(8):
        t = k * pi / 4 + pi / 8
        u = V((cos(t), sin(t), 0))
        m.limb(c + u * .425 + V((0, 0, -.50)), c + u * .425 + V((0, 0, .38)), .022, .022, "steel", n=4)
    m.lathe([(.425, -.02), (.435, .0), (.425, .02)], 8, "steel", X(c - V((0, 0, .04))))
    m.lathe([(.20, .0), (.30, .16), (.30, .22)], 8, "wood", X((0, .05, .97)))                  # its foot on the bed
    m.limb((0, .05, 1.16), (0, .05, 1.46), .09, .16, "steel", n=8)
    for sx in (L, R):
        m.box((sx * .70, 1.72, .98), (.12, .12, .46), "wood")
    m.box((0, 1.72, 1.10), (1.62, .10, .10), "wood")                                           # push bar
    ram_crew(m, (-.42, 2.13, 0))
    ram_crew(m, (.42, 2.13, 0))


def grim_skull(m, c, s=1.0, jaw=True):
    """A human skull facing -Y, s its scale (1 = life size): cranium, brow over deep sockets, nose hole, cheekbones, teeth, jaw; worn bone."""
    c = V(c)
    P = lambda x, y, z: c + V((x, y, z)) * s
    m.blob(P(0, .025, .035), (.076 * s, .095 * s, .080 * s), "bone", n=8)
    m.limb(P(0, -.035, .010), P(0, -.062, -.052), .058 * s, .042 * s, "bone", n=6)               # the face
    for sx in (L, R):
        m.limb(P(sx * .006, -.094, .026), P(sx * .064, -.074, .020), .014 * s, .012 * s, "bone", n=5)  # brow
        m.blob(P(sx * .030, -.084, .000), (.021 * s, .020 * s, .018 * s), "hair", n=6)             # socket
        m.limb(P(sx * .060, -.030, -.016), P(sx * .040, -.082, -.030), .013 * s, .013 * s, "bone", n=5)  # cheekbone
    m.limb(P(0, -.098, -.014), P(0, -.092, -.036), .007 * s, .012 * s, "hair", n=3)               # nose hole
    m.box(P(0, -.078, -.058), (.062 * s, .040 * s, .022 * s), "bone")
    for k in range(5):
        m.box(P((k - 2) * .0125, -.099, -.066), (.0085 * s, .008 * s, .018 * s), "bone")
    if jaw:
        m.box(P(0, -.078, -.079), (.056 * s, .030 * s, .010 * s), "hair")
        m.limb(P(-.034, -.070, -.098), P(.034, -.070, -.098), .015 * s, .015 * s, "bone", n=5)
        for sx in (L, R):
            m.limb(P(sx * .034, -.070, -.098), P(sx * .056, -.005, -.040), .013 * s, .012 * s, "bone", n=5)


def long_bone(m, a, b, r, knob=1.55):
    """A bone from a to b, thick at both ends."""
    a, b = V(a), V(b)
    m.limb(a, b, r, r, "bone", n=6)
    for p in (a, b):
        m.blob(p, (r * knob,) * 3, "bone", n=6)


def bone_bundle(m, a, b, r, k=4, turn=0.0):
    """A limb of the Bone Giant: k long bones side by side, bound with rags at both ends."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    u = d.cross(V((0, 1, 0)) if abs(d.y) < .8 else V((1, 0, 0))).normalized()
    v = d.cross(u)
    for i in range(k):
        t = turn + i * 2 * pi / k
        o = (u * cos(t) + v * sin(t)) * r * .62
        long_bone(m, a + o, b + o * .8, r * .46, 1.35)
    for t in (.16, .84):
        c = a.lerp(b, t)
        m.limb(c - d * r * .34, c + d * r * .34, r * 1.16, r * 1.12, "rot", n=8)


@unit("bone_giant", "Bone Giant", "enemy")
def bone_giant(m):
    # many dead men bound into one: limbs of bundled bones, a chest of ribs with a cage of skulls and a grave light inside, one great
    # helmed skull low between the shoulders, a tattered banner for a loincloth; it swings a pillar of spines. About 4.4 m
    for sx, fy in ((L, -.26), (R, .16)):
        hip, ank = V((sx * .42, .06, 1.92)), V((sx * .54, fy, .22))
        kn, _ = ik(hip, ank, .90, .90, (0, -1, 0))
        with m.part(LEG_L if sx == L else LEG_R, hip):
            bone_bundle(m, hip, kn, .20, 4)
            m.blob(kn, (.20, .20, .19), "bone", n=7)
            grim_skull(m, kn + V((0, -.13, .02)), 1.35, jaw=False)  # a skull for a kneecap
            bone_bundle(m, kn, ank, .165, 4, .5)
            for k in (-1, 0, 1):  # toes of finger and shin bones
                tube(m, [ank + V((k * .08, .02, -.05)), ank + V((k * .14, -.26, -.10)), ank + V((k * .17, -.50, -.18))], .070, .034, "bone", n=5)
            m.limb(ank + V((0, 0, 0)), ank + V((0, .20, -.17)), .085, .050, "bone", n=5)
    m.loft([ring(0, .06, 1.80, .46, .28, 8), ring(0, .06, 2.02, .56, .34, 8), ring(0, .06, 2.14, .40, .26, 8)], ["bone", "bone"])  # pelvis
    for k in range(6):  # spine
        z = 2.12 + k * .20
        m.blob((0, .16 + .02 * k, z), (.15, .14, .095), "bone", n=7)
        m.limb((0, .24 + .02 * k, z), (0, .44 + .02 * k, z - .05), .055, .012, "bone", n=4)
    for k in range(5):  # ribs, each a hoop from the spine round to the breast bone
        z, w, f = 2.34 + k * .20, .50 + .075 * k, .40 + .03 * k
        for sx in (L, R):
            tube(m, [V((0, .20, z + .10)), V((sx * w * .72, .22, z + .10)), V((sx * w, -.06, z + .02)), V((sx * w * .74, -f * .86, z - .07)), V((sx * .06, -f - .04, z - .12))], .052, .040, "bone", n=5)
    m.limb((0, -.42, 2.18), (0, -.60, 3.10), .060, .085, "bone", n=5, wide=(1.4, .6))  # breast bone
    m.blob((0, -.05, 2.72), (.24, .20, .30), "glow", n=8)  # the grave light that holds it together ...
    for x, y, z in ((-.24, -.20, 2.52), (.22, -.22, 2.60), (.02, -.30, 2.40), (-.16, -.24, 2.86), (.20, -.20, 2.92)):
        grim_skull(m, (x, y, z), 1.25, jaw=False)  # ... behind the skulls of those it is made of
    skirt(m, "team", 2.10, .98, .54, .36, cy=.05, n=8, flare=1.22, mud="mud", jit=(0, .28, .08, .38, .14, .32, .04, .22), band=.22)
    m.lathe([(.610, -.07), (.615, .035)], 8, "leather", X((0, .05, 2.08), (0, 0, 0), (1, .66, 1)))
    # collar bones, shoulders
    for sx in (L, R):
        long_bone(m, (sx * .06, -.46, 3.18), (sx * .88, -.02, 3.30), .065)
        long_bone(m, (sx * .12, .28, 3.22), (sx * .88, .06, 3.28), .075)
        m.blob((sx * .92, .0, 3.26), (.25, .24, .21), "bone", n=8)
        for k, (dx, dy, l) in enumerate(((.02, -.08, .42), (.13, .04, .50), (-.10, .08, .36))):
            m.limb((sx * (.92 + dx), dy, 3.34), (sx * (.98 + dx * 1.8), dy * 2, 3.40 + l), .055, 0, "bone", n=5)
        m.box((sx * .92, -.02, 3.445), (.40, .40, .05), "rust", rot=(0, sx * .28, 0))
    skirt(m, "team", 3.36, 2.62, .66, .40, cy=.14, n=8, flare=1.22, mud=None, jit=(0, .22, .06, .30, .1, .26, .02, .18))  # what is left of a host's banners, over back and shoulders
    m.limb((0, .10, 3.22), (0, -.22, 3.44), .13, .12, "bone", n=7)  # neck
    grim_skull(m, (0, -.42, 3.56), 3.3)
    m.lathe([(.290, .0), (.305, .06), (.27, .22), (.14, .34), (0, .37)], 9, "rust", X((0, -.36, 3.70), (.10, 0, 0)))  # a helmet that three smiths made of ten
    for sx in (L, R):
        m.blob((sx * .099, -.71, 3.560), (.030, .020, .026), "glow", n=6)
        tube(m, [V((sx * .24, -.34, 3.82)), V((sx * .46, -.36, 3.98)), V((sx * .54, -.46, 4.22)), V((sx * .46, -.58, 4.42))], .080, .008, "bone", n=6)
    # the arms; the right one swings the pillar
    for sx, end in ((L, (1.18, -.52, 1.72)), (R, (-1.06, -.92, 2.42))):
        sh = V((sx * .94, -.02, 3.20))
        el, hand = ik(sh, V(end), .84, .82, (sx * .8, .7, -.5))
        pid = ARM_L if sx == L else ARM_R
        with m.part(pid, sh):
            bone_bundle(m, sh, el, .170, 4, .3)
            m.blob(el, (.165, .165, .165), "bone", n=7)
            bone_bundle(m, el, hand, .140, 4)
            m.blob(hand, (.150, .160, .130), "bone", n=7)
            if sx == L:
                for k in range(4):
                    tube(m, [hand + V(((k - 1.5) * .075, -.05, -.04)), hand + V(((k - 1.5) * .11, -.20, -.18)), hand + V(((k - 1.5) * .10, -.18, -.40))], .046, .012, "bone", n=5)
            else:
                d = V((-.10, -.52, .84)).normalized()
                for k in range(3):  # fingers round the shaft
                    m.limb(hand + V((.10, -.09, (k - 1) * .09)), hand + V((-.13, -.11, (k - 1) * .09)), .042, .042, "bone", n=5)
                a, b = hand - d * .62, hand + d * 1.56
                for j in range(3):
                    t = j * 2 * pi / 3
                    o = V((cos(t), sin(t), 0)) * .055
                    m.limb(a + o, b + o, .062, .070, "bone", n=6)
                for t in (.06, .20, .36, .54, .70):
                    c = a.lerp(b, t)
                    m.limb(c - d * .05, c + d * .05, .135, .135, "rot" if t < .5 else "rust", n=8)
                for j in range(3):  # the head: spines and skulls bound round the end
                    t = j * 2 * pi / 3 + .5
                    o = V((cos(t), sin(t) * .8, 0)) * .13
                    m.blob(b + o - d * .10, (.17, .17, .19), "bone", n=7)
                    m.limb(b + o - d * .10, b + o * 3.0 + d * .06, .060, 0, "bone", n=5)
                m.limb(b, b + d * .34, .10, 0, "bone", n=6)


# ---------------- The Coiled Throne (note 71)
# Snake people of the jungle: scales, bone, jade and obsidian. All have a snake's body from the hips down (note 141). Spiders and beasts of the jungle. Wave and stride lengths are those of GameData.CREEP: change both together.
PALETTE.update({
    "scale": ("#968260", 0.75, 0.0),  # the common ones: sand and brown bands (note 141: snakes, not green lizards)
    "scale_dark": ("#392a1e", 0.75, 0.0),
    "scale_band": ("#cbbf9f", 0.7, 0.0),
    "belly": ("#d6ccb0", 0.85, 0.0),
    "coral_scale": ("#26211f", 0.6, 0.0),  # who spits, flays and kills with blood: black with red rings
    "coral_scale_dark": ("#120f10", 0.6, 0.0),
    "coral_scale_band": ("#a3281c", 0.65, 0.0),
    "coral_belly": ("#d8c07c", 0.8, 0.0),
    "ivory_scale": ("#b9ae98", 0.7, 0.0),  # the old and high ones: bone white, black and rust
    "ivory_scale_dark": ("#2a2626", 0.7, 0.0),
    "ivory_scale_band": ("#7c3b22", 0.7, 0.0),
    "ivory_belly": ("#e4dcc6", 0.85, 0.0),
    "jade": ("#4f9478", 0.45, 0.0),
    "obsidian": ("#22252b", 0.25, 0.0),
    "gold": ("#ad8236", 0.42, 0.55),
    "blood": ("#5a1c17", 0.9, 0.0),
    "chitin": ("#2e2723", 0.55, 0.0),
    "chitin_red": ("#6a2a1c", 0.6, 0.0),
    "venom": ("#c3d13c", 0.5, 0.0),
    "ape": ("#38332f", 1.0, 0.0),
    "cat": ("#8a6a3a", 0.95, 0.0),
})


def fine(path, radii, step):
    """The same body with a point every `step` metres on a smooth curve, so that a wave bends it round and not in corners."""
    P = [V(p) for p in path]
    P, out, rr = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]], [], []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        k = max(1, round((c - b).length / step))
        for j in range(k):
            t = j / k
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            rr.append(radii[i - 1] + (radii[i] - radii[i - 1]) * t)
    return out + [V(path[-1])], rr + [radii[-1]]


def snake_body(m, path, radii, mats, n=8, squash=1.0, step=.17):
    """A round body along path, one radius for each point; mats: a name for each stretch of `step` metres, gone round."""
    pts, radii = fine(path, radii, step)
    rings, u = [], V((1, 0, 0))
    for i, (p, r) in enumerate(zip(pts, radii)):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = (u - t * u.dot(t)).normalized()  # carried along the body, so it may coil to any side
        w = u.cross(t).normalized()  # the way its back faces
        rings.append([p + u * r * cos(a) + w * r * squash * sin(a) for a in (2 * pi * k / n for k in range(n))])
    m.loft(rings, [mats[i % len(mats)] for i in range(len(rings) - 1)])


NAGA = [(0, .0, 1.02), (0, .055, .80), (0, .13, .56), (0, .14, .33), (0, .30, .155), (0, .62, .12), (0, .98, .105), (0, 1.34, .085), (0, 1.66, .06), (0, 1.94, .035)]
NAGA_R = [.165, .170, .178, .182, .165, .140, .115, .086, .054, .014]


BANDS = ("scale", "scale", "scale_dark", "scale_band", "scale_dark")  # one ring of a banded snake


def naga(m, big=1.0, mats=BANDS, belly="belly", ring_mat=None):
    """From the hips down a snake: it stands on the bend and trails the rest. big: how thick."""
    radii = [r * big for r in NAGA_R]
    m.skeleton = "snake"
    with m.creep(NAGA):
        snake_body(m, NAGA, radii, mats, step=.15)
        for (a, ra), (b, rb) in zip(zip(NAGA[:4], radii), zip(NAGA[1:5], radii[1:])):  # the broad plates of the belly, on the front of the bend
            for t in (.0, .34, .67):
                p, r = V(a).lerp(V(b), t), ra + (rb - ra) * t
                m.box(p + V((0, -r * .80, 0)), (r * 1.30, r * .52, .062), belly, rot=(-.12, 0, 0), taper=.86)
        if ring_mat:
            for i in (6, 7):  # rings of metal round the tail
                m.lathe([(radii[i] * 1.16, -.028), (radii[i] * 1.16, .028)], 8, ring_mat, X(NAGA[i], (pi / 2 - .05, 0, 0)))


def coil_seat(m, big=1.0, mats=BANDS, ring_mat=None):
    """A snake-bodied rider on a spider (note 184), relative to a standing figure raised by COIL_SEAT: the hips rise out of one coil on the saddle, from
    there the tail goes back, once round the spider's narrow waist, which is its hold, and the tip curls up on the spider's back."""
    path, radii = [V((0, 0, 1.03)), V((0, .015, .97))], [.160, .160]
    for k in range(11):  # the coil, from the back round by the left side and out a little
        a = pi / 2 - 2 * pi * k / 10
        q = .16 + .125 * min(1, k / 3)
        path.append(V((cos(a) * q, sin(a) * q * 1.05, .925 - .028 * min(1, k / 4))))
        radii.append(.145 - .0045 * k)
    dy, dz = -COIL_SEAT[1], -COIL_SEAT[2]
    for x, y, z, q in ((.10, .30, 1.40, .088), (.175, .315, 1.20, .078), (.12, .315, 1.00, .070), (-.03, .315, .945, .064), (-.165, .315, 1.05, .058),
                       (-.185, .325, 1.24, .052), (-.13, .36, 1.44, .046), (-.10, .45, 1.60, .038), (-.17, .55, 1.70, .026), (-.27, .56, 1.735, .010)):
        path.append(V((x, y + dy, z + dz)))
        radii.append(q)
    with m.part(LEG_L, (0, .04, .92)):  # it stays on the saddle when the trunk leans
        snake_body(m, path, [q * big for q in radii], mats, step=.125)
        if ring_mat:
            m.lathe([(.056, -.022), (.056, .022)], 8, ring_mat, X(path[-4], (-.45, 0, 0)))


COIL_SEAT = (0, -.12, .62)  # where the figure on the coil stands


SERPENT = [(0, -.62, 1.30), (0, -.44, .98), (0, -.40, .66), (0, -.26, .38), (0, .10, .27), (0, .70, .27), (0, 1.35, .27), (0, 2.05, .25), (0, 2.75, .21), (0, 3.45, .155), (0, 4.10, .10), (0, 4.70, .05)]


def snake_head(m, z=1.60, s=1.0, mat_="scale", crest=None, hood_=0.0, y=0.0, eye="venom", neck=True):
    """A viper's head facing -Y on a long thin banded neck that swings back and up: flat, broad behind the jaws and narrow at the snout, slit eyes at the
    sides under a brow, open mouth with two long fangs, forked tongue. hood_: how wide a cobra's hood spreads. neck: False where a body carries it."""
    lift = .085 if neck else 0.0
    c = V((0, y - .01, z + lift * s))
    P = lambda x, yy, zz: c + V((x, yy, zz)) * s
    if neck:
        snake_body(m, [P(0, .03, -.36), P(0, .075, -.22), P(0, .085, -.10), P(0, .045, .012), P(0, -.02, .022)], [r * s for r in (.082, .064, .056, .054, .050)],
                   (mat_, "scale_dark", "scale_band", "scale_dark"), n=7, step=.05 * s)
    m.loft([[P(x * w, yy, zz) for x, zz in ((-1, 0), (-.62, h), (0, h * 1.12), (.62, h), (1, 0), (.6, -.028), (-.6, -.028))]
            for yy, w, h in ((.115, .052, .052), (.050, .112, .066), (-.03, .118, .072), (-.12, .082, .062), (-.23, .055, .044), (-.30, .034, .024))],
           [mat_, "scale_dark", mat_, mat_, "scale_dark"])  # upper head, a dark mark behind the eyes and on the snout
    m.loft([[P(x * w, yy, zz + dz) for x, zz in ((-1, 0), (1, 0), (.7, -.030), (-.7, -.030))]
            for yy, w, dz in ((.06, .092, -.030), (-.10, .070, -.075), (-.255, .034, -.135))], "belly")  # lower jaw, hanging open
    m.loft([[P(x * w, yy, zz + dz) for x, zz in ((-1, .012), (1, .012), (.8, 0), (-.8, 0))]
            for yy, w, dz in ((.02, .080, -.034), (-.10, .060, -.066), (-.23, .028, -.116))], "blood")  # inside of the mouth
    for sx in (L, R):
        m.limb(P(sx * .030, -.250, -.004), P(sx * .028, -.215, -.112), .0115 * s, 0, "bone", n=4)
        m.limb(P(sx * .092, -.02, .070), P(sx * .062, -.185, .050), .015 * s, .008 * s, "scale_dark", n=4)  # brow
        m.blob(P(sx * .080, -.115, .040), (.014 * s, .024 * s, .018 * s), eye, n=6)
        m.box(P(sx * .093, -.117, .040), (.006 * s, .007 * s, .030 * s), "hair")
        m.limb(P(sx * .006, -.19, -.090), P(sx * .024, -.43, -.120), .0055 * s, 0, "blood", n=3)  # tongue
    if hood_:
        pts = [(.05, .10), (.13, .07), (.20 * hood_, -.03), (.21 * hood_, -.13), (.15 * hood_, -.25), (.07, -.34)]
        m.plate([(-x * s, v * s) for x, v in pts] + [(x * s, v * s) for x, v in reversed(pts)], .035 * s, ("belly", mat_, mat_), X(c + V((0, .085 * s, 0)), (-.10, 0, 0)))
        for sx in (L, R):  # the eyes on its back
            m.blob(c + V((sx * .10 * hood_, .112, -.075)) * s, (.036 * s, .012 * s, .046 * s), "scale_band", n=7)
    if crest:
        for k in range(5):  # a comb of feathers over the head
            a = -.5 + k * .38
            b = P(0, .02 + .045 * sin(a) + .01 * k, .070 - .010 * k)
            m.limb(b, b + V((0, sin(a), cos(a))) * (.20 - .012 * abs(k - 1)) * s, .030 * s, .006, crest, n=4, wide=(.35, 1))


def scaled_torso(m, bulk=1.0, d=.125, mat_="scale", plates="belly"):
    """A lean scaled body with the plates of the belly up its front."""
    torso(m, [mat_, "scale_band", mat_], bulk, d)
    for k in range(6):
        z = .97 + k * .085
        w = (.150 - .010 * abs(k - 3.5)) * bulk
        m.box((0, -d * (.80 + .03 * k), z), (w, .050, .072), plates, rot=(-.10, 0, 0), taper=.9)


def loin(m, mat_="team", z=1.0, w=.17, drop=.52):
    """A belt with a long cloth before and behind."""
    m.belt = (.36, .27, z)
    m.lathe([(.195, -.035), (.195, .035)], 8, "leather", X((0, 0, z), (0, 0, 0), (1, .74, 1)))
    for s, jit in ((-1, (0, .07, .02, .09, .03)), (1, (.05, 0, .08, .02, .07))):
        xs = [-w * .5, -w * .25, 0, w * .25, w * .5]
        m.plate([(-w * .62, 0), (w * .62, 0)] + [(x, -drop + jit[i]) for i, x in reversed(list(enumerate(xs)))], .022, mat_, X((0, s * .158, z)))
    m.blob((0, -.172, z), (.050, .022, .050), "jade", n=6)


def fang_collar(m, z=1.455, r=.155, n=9, mat_="bone"):
    """A string of fangs on the chest and shoulders."""
    m.lathe([(r, -.014), (r, .014)], 10, "leather", X((0, 0, z), (0, 0, 0), (1.12, .82, 1)))
    for k in range(n):
        a = -pi / 2 + (k - (n - 1) / 2) * .34
        p = V((cos(a) * r * 1.12, sin(a) * r * .82, z))
        m.limb(p, p + V((cos(a) * .025, sin(a) * .035, -.075)), .013, 0, mat_, n=4)


def sharktooth(m, grip, d, length=.62, w=.052, edge=None):
    """A flat wooden club set with blades of obsidian along both edges."""
    g, d = V(grip), V(d).normalized()
    e = V(edge).normalized() if edge else V((0, -1, 0)) - d * V((0, -1, 0)).dot(d)
    e.normalize()
    m.limb(g - d * .16, g + d * .12, .019, .021, "wood", n=6)
    m.blob(g - d * .17, .030, "jade", n=6)
    m.limb(g - d * .05, g + d * .05, .026, .026, "leather", n=6)
    side = d.cross(e)
    M = Matrix.Translation(g + d * .10) @ Matrix((e, side, d)).transposed().to_4x4()
    m.plate([(-w * .7, 0), (w * .7, 0), (w, length * .3), (w, length), (w * .5, length + .035), (-w * .5, length + .035), (-w, length), (-w, length * .3)], .034, "wood", M)
    k = max(4, int(length / .105))
    for i in range(k):
        v = length * (.22 + .78 * i / k) + .03
        for sx in (1, -1):
            m.plate([(sx * w * .9, v), (sx * w * .9, v + .072), (sx * (w + .052), v + .056), (sx * (w + .046), v + .012)][::sx], .013, "obsidian", M)


@unit("coil_guard", "Coil Guard", "player")
def coil_guard(m):
    # the throne's own guard: snake from the hips down, jade and bone over scales, a comb of the side's feathers, a great toothed blade in both hands
    m.skin = "ivory_"
    m.scale = FOOT * 1.14
    naga(m, 1.12, ring_mat="gold")
    scaled_torso(m, 1.16, .140)
    loin(m, drop=.40, z=1.03, w=.22)
    for k in range(3):  # breastplate of jade bars on cords
        m.box((0, -.166 - .004 * k, 1.40 - k * .062), (.25 - .03 * k, .026, .048), "jade")
    fang_collar(m, 1.475, .172, 9)
    for sx in (L, R):
        m.lathe([(.125, -.06), (.135, .0), (.095, .075), (0, .10)], 7, ["gold", "scale_dark", "scale_dark"], X((sx * .275, .0, 1.455), (0, sx * .45, 0)))
        for k in range(3):
            m.limb((sx * (.25 + .05 * k), .02, 1.53 - .02 * k), (sx * (.30 + .10 * k), .05, 1.70 - .06 * k), .024, 0, "bone", n=4)
    with wield(m, "great", ("scale", "scale", "gold"), ("scale", "scale", "gold"), r=.058) as (fist, d, edge):
        sharktooth(m, fist + d * .10, d, 1.02, .066, edge)
        m.limb(fist - d * .30, fist + d * .10, .021, .021, "wood", n=6)
        m.blob(fist - d * .32, .034, "jade", n=6)
    snake_head(m, 1.63, 1.10, crest="team", hood_=1.0)


def spider(m, size=1.0, shell="chitin", mark="team", hair="chitin_red"):
    """A riding spider facing -Y: chest and belly joined by a waist, eight legs in two groups that take turns, eyes, fangs and feelers."""
    chest = [(-.62, 1.06, .15, .13), (-.44, 1.10, .27, .22), (-.10, 1.12, .32, .27), (.20, 1.11, .20, .18), (.30, 1.11, .10, .10)]
    belly = [(.28, 1.12, .10, .10), (.42, 1.16, .27, .24), (.74, 1.20, .44, .37), (1.12, 1.18, .42, .35), (1.42, 1.08, .24, .21), (1.56, 1.01, .08, .08)]
    m.loft([ring_xz(y, z, rx, rz, 8) for y, z, rx, rz in chest], shell)
    m.loft([ring_xz(y, z, rx, rz, 8) for y, z, rx, rz in belly], [shell, hair, shell, hair, shell])
    for k, (y, z) in enumerate(((.62, 1.575), (.86, 1.605), (1.10, 1.560))):  # the side's colour painted on its back
        m.box((0, y, z - .035), (.24 - .03 * k, .15, .05), mark, rot=(.10 - .14 * k, 0, 0))
    for y, z in ((1.00, 1.56), (1.22, 1.46), (1.38, 1.32)):
        for sx in (L, R):
            m.limb((sx * .19, y, z - .10), (sx * .26, y + .10, z + .13), .020, 0, hair, n=3)
    for sx in (L, R):
        m.limb((sx * .085, -.60, 1.04), (sx * .100, -.76, .93), .060, .050, shell, n=6)  # jaws and fangs
        m.limb((sx * .100, -.76, .95), (sx * .055, -.80, .72), .034, 0, "bone", n=5)
        for x, z, r in ((.045, 1.150, .030), (.105, 1.165, .022), (.060, 1.205, .017), (.135, 1.120, .015)):
            m.blob((sx * x, -.615 + abs(x) * .35, z), r, "venom", n=6)
        tube(m, [V((sx * .15, -.54, 1.02)), V((sx * .24, -.80, 1.08)), V((sx * .20, -.98, .84))], .034, .016, hair, n=5)  # feelers
    m.skeleton = "spider"
    for k, (sx, i, group, hip, knee, shin, foot) in enumerate(spider_legs()):
        for j, (a, b, r0, r1, mat_) in enumerate(((hip, knee, .070, .056, shell), (knee, shin, .056, .036, shell), (shin, foot, .036, .010, hair))):
            n0 = len(m.bm.verts)
            with m.part(SPIDER_A + group, hip):
                m.limb(a, b, r0, r1, mat_, n=6)
                if j == 0:
                    m.blob(hip, (.085, .085, .075), shell, n=6)
                if j == 1:
                    m.blob(knee, .064, hair, n=6)
                    m.limb(knee.lerp(shin, .30), knee.lerp(shin, .42), .060, .056, hair, n=6)
                if j == 2:
                    m.blob(shin, .037, hair, n=5)
            for v in list(m.bm.verts)[n0:]:
                v[m.bl[1]] = 4 + 3 * k + j  # its bone, see spider_bones


@unit("spider_rider", "Spider Rider", "player")
def spider_rider(m):
    spider(m)
    m.box((0, -.10, 1.40), (.50, .50, .045), "leather")  # saddle cloth and girth
    m.loft([ring_xz(y, 1.12, .335, .285, 8) for y in (-.14, -.04)], "leather")
    with m.at(COIL_SEAT):
        coil_seat(m)
        scaled_torso(m, .92)
        loin(m, w=.16, drop=.26)
        fang_collar(m)
        with wield(m, "spear", ("scale", "scale", "leather")) as (fist, d, edge):
            m.limb(fist - d * .80, fist + d * 1.50, .020, .018, "wood", n=6)
            m.plate([(-.050, 0), (.050, 0), (.062, .10), (0, .34), (-.062, .10)], .018, "obsidian", Matrix.Translation(fist + d * 1.48) @ Matrix((edge, d.cross(edge), d)).transposed().to_4x4())
            m.limb(fist + d * 1.40, fist + d * 1.52, .034, .034, "leather", n=6)
            for k in range(3):
                m.limb(fist + d * (1.36 - .03 * k) + edge * .02, fist + d * (1.10 - .05 * k) + edge * (.10 + .02 * k), .022, .006, "team", n=4, wide=(.3, 1))
        arm(m, L, (.30, -.26, 1.14), "scale", "scale", "leather")
        shield_round(m, (.33, -.36, 1.16), r=.22, face="team", boss="jade")
        snake_head(m, 1.60, .95)


@unit("great_serpent", "Great Serpent", "player")
def great_serpent(m):
    # a snake as long as four men: it carries its head man-high on a raised neck, the rest runs in waves behind it
    m.skin = "coral_"
    path = SERPENT
    m.skeleton = "serpent"
    radii = [.150, .185, .225, .265, .290, .300, .295, .270, .225, .165, .100, .018]
    mats = BANDS
    neck_, rn = path[:4], radii[:4]
    with m.part(MOUNT_NECK, (0, -.10, .34)):  # it strikes with all that is off the ground
        snake_body(m, neck_, rn, mats, n=9, step=.2)
        for (a, ra), (b, rb) in zip(zip(neck_, rn), zip(neck_[1:], rn[1:])):
            for t in (0, .5):
                p, r = V(a).lerp(V(b), t), ra + (rb - ra) * t
                m.box(p + V((0, -r * .80, -.02)), (r * 1.25, r * .5, .13), "belly", rot=(-.25, 0, 0), taper=.86)
        with m.at((0, -.70, 0)):
            snake_head(m, 1.42, 2.15, hood_=.92, neck=False)
        m.lathe([(.205, -.05), (.215, .05)], 9, "team", X((0, -.435, .92), (.35, 0, 0)))  # the band of its keepers
    with m.creep(path[3:]):
        snake_body(m, path[2:], radii[2:], mats, n=9, step=.27)


def feather_cape(m, zt=1.50, zb=1.05, w=.24, mat_="team"):
    """A short cape of long feathers over the shoulders, each rooted under the collar."""
    for row, (z0, l) in enumerate(((zt - .10, zt - zb), (zt, (zt - zb) * .62))):
        for k in range(9):
            a = pi / 2 + (k - 4) * .30
            p = V((cos(a) * w * .80, .02 + sin(a) * .115, z0))
            q = V((cos(a) * w * 1.22, .05 + sin(a) * .24, z0 - l + .03 * (k % 2)))
            m.limb(p, q, .050, .012, mat_ if (k + row) % 3 else "bone", n=4, wide=(1, .30))


def dart_case(m, a, b, n=5):
    """Darts with feathered butts in a bark case on the back."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    m.limb(a, b, .062, .074, "wood", n=7)
    m.limb(b - d * .04, b + d * .012, .082, .082, "leather", n=7)
    for k in range(n):
        t = k * 2 * pi / n
        o = V((cos(t), sin(t) * .8, 0)) * .040
        m.limb(b + o - d * .1, b + o * 1.3 + d * .26, .009, .009, "wood", n=3)
        m.limb(b + o * 1.2 + d * .17, b + o * 1.4 + d * .30, .026, .012, "team" if k % 2 else "bone", n=3)


@unit("fangling", "Fangling", "player")
def fangling(m):
    # the young of the throne: bare scales, a short toothed club and a hide buckler
    m.scale = FOOT * .97
    naga(m, .80)
    scaled_torso(m, .92)
    loin(m, drop=.38)
    fang_collar(m, n=5)
    sharktooth(m, arm(m, R, (-.30, -.30, 1.16), "scale", "scale", "leather"), (.05, -.42, .90), .44, .044)
    c = arm(m, L, (.27, -.34, 1.16), "scale", "scale", "leather")
    shield_round(m, c + V((.01, -.055, .01)), r=.20, face="hide", boss="bone")
    snake_head(m, 1.60, .98)


@unit("flayer", "Flayer", "player")
def flayer(m):
    # they cut the fallen open: two hooked knives, blood to the elbows, a flayed skin for a cape
    m.skin = "coral_"
    m.scale = FOOT
    naga(m, .88)
    scaled_torso(m, .98)
    loin(m, "blood", drop=.30, w=.20)
    skirt(m, "team", 1.50, 1.12, .20, .14, cy=.02, flare=1.5, mud=None, jit=(0, .14, .04, .20, .02, .16, .08, .22))
    fang_collar(m, 1.51, .165, 9)
    for sx in (L, R):
        h = arm(m, sx, (sx * .30, -.32, 1.18 if sx == L else 1.24), "scale", "blood", "blood")
        with m.carry(h):
            d = V((0, -.50, .86)).normalized()
            e = V((0, -.86, -.50))
            m.limb(h - d * .11, h + d * .08, .020, .020, "bone", n=6)
            pts = [(-.012, .06), (-.030, .20), (-.004, .36), (.075, .46), (.17, .47), (.090, .42), (.040, .32), (.028, .18), (.036, .06)]
            m.plate(pts, .015, "obsidian", Matrix.Translation(h) @ Matrix((e, d.cross(e), d)).transposed().to_4x4())
    for k, x in enumerate((-.13, .0, .13)):  # what he took, on the belt behind
        grim_skull(m, (x, .185, .90 - .02 * (k % 2)), .62, jaw=False)
    snake_head(m, 1.61, 1.0, mat_="scale_dark")


@unit("scaleguard", "Scaleguard", "player")
def scaleguard(m):
    # the line of the throne: a long obsidian spear, a tall shield of turtle shell, a jade gorget and half a helm of bone
    m.scale = FOOT * 1.03
    naga(m, .98)
    scaled_torso(m, 1.06, .130)
    loin(m)
    for k in range(3):
        m.box((0, -.150 - .003 * k, 1.41 - k * .060), (.23 - .03 * k, .024, .046), "jade")
    m.lathe([(.205, -.03), (.190, .03)], 9, "gold", X((0, 0, 1.475), (0, 0, 0), (1, .76, 1)))
    for sx in (L, R):
        m.lathe([(.105, -.05), (.112, .0), (.080, .060), (0, .08)], 7, ["bone", "scale_dark", "scale_dark"], X((sx * .255, .0, 1.440), (0, sx * .45, 0)))
    with wield(m, "spear", ("scale", "scale", "leather")) as (fist, d, edge):
        m.limb(fist - d * .85, fist + d * 1.40, .021, .019, "wood", n=6)
        m.plate([(-.050, 0), (.050, 0), (.060, .10), (0, .32), (-.060, .10)], .018, "obsidian", Matrix.Translation(fist + d * 1.38) @ Matrix((edge, d.cross(edge), d)).transposed().to_4x4())
        m.limb(fist + d * 1.30, fist + d * 1.42, .034, .034, "leather", n=6)
    c = arm(m, L, (.25, -.36, 1.14), "scale", "scale", "leather")
    with m.carry(c):  # the shell: a domed oval of plates with the side's cloth hung below
        s = c + V((.0, -.075, -.02))
        m.lathe([(.27, 0), (.245, .045), (.13, .095), (0, .105)], 9, ["bone", "scale_dark", "jade"], X(s, (pi / 2, 0, 0), (1, 1.42, 1)))
        m.lathe([(.27, 0), (0, -.012)], 9, "leather", X(s, (pi / 2, 0, 0), (1, 1.42, 1)))
        for k in range(6):
            t = k * pi / 3
            m.limb(s + V((cos(t) * .10, -.088, sin(t) * .14)), s + V((cos(t) * .235, -.045, sin(t) * .335)), .012, .010, "gold", n=4)
        m.plate([(-.15, 0), (.15, 0), (.12, -.30), (.05, -.22), (0, -.33), (-.07, -.23), (-.13, -.28)], .016, "team", X(s + V((0, -.030, -.30))))
    snake_head(m, 1.62, 1.03)
    m.loft([[V((x * w, y, z)) for x, z in ((-1, z0), (-.6, z0 + h), (.6, z0 + h), (1, z0))] for y, w, z0, h in ((.115, .070, 1.750, .060), (.02, .128, 1.752, .062), (-.075, .112, 1.752, .058))], "bone")  # the helm over the skull
    m.limb((0, .06, 1.790), (0, .16, 2.03), .040, .008, "team", n=4, wide=(.35, 1))


@unit("dartman", "Dartman", "player")
def dartman(m):
    # a hunter who throws poisoned darts: a bark case on the back, a green-smeared point in the hand
    m.scale = FOOT * .98
    naga(m, .86)
    scaled_torso(m, 1.0)
    loin(m, drop=.34)
    for sy in (-1, 1):
        tube(m, [(-.17, sy * .10, 1.50), (.0, sy * .150, 1.27), (.16, sy * .125, 1.03)], .022, .022, "leather", n=4, wide=(1.4, .7))
    dart_case(m, (.05, .205, .96), (-.16, .215, 1.42))
    fang_collar(m, n=5)
    with m.gear("far"):
        arm(m, L, (.30, -.34, 1.22), "scale", "scale", "leather", r=.050, hint=(0, .3, -1))
        hand = arm(m, R, (-.24, .06, 1.66), "scale", "scale", "leather", r=.050, hint=(.4, .6, -.2), elbow=True)
        with m.carry(hand), m.swing(hand), m.loose(LOAD):
            d = V((0, -1, .10)).normalized()
            m.limb(hand - d * .34, hand + d * .52, .012, .012, "wood", n=4)
            m.limb(hand - d * .36, hand - d * .16, .032, .012, "team", n=4)
            m.limb(hand + d * .50, hand + d * .68, .022, 0, "venom", n=4)
    side_arm(m, lambda mm, g, drawn: sharktooth(mm, g if drawn else g + V((0, .02, -.02)), (0, -.45, .9) if drawn else (.04, .40, -.90), .30, .034), "scale", "scale", "leather")
    snake_head(m, 1.60, .98, crest="team")


@unit("venom_spitter", "Venom Spitter", "player")
def venom_spitter(m):
    # a swollen throat full of venom and a wide hood; its hands are free, it spits
    m.skin = "coral_"
    m.scale = FOOT * 1.02
    naga(m, .95)
    scaled_torso(m, 1.04, .135, plates="venom")
    loin(m, drop=.44)
    m.blob((0, -.105, 1.455), (.098, .085, .100), "venom", n=8)
    for sx in (L, R):
        arm(m, sx, (sx * .34, -.30, 1.10), "scale_dark", "scale", "scale_dark", r=.047)
        for k in (-1, 0, 1):
            with m.carry((sx * .34, -.30, 1.10)):
                m.limb((sx * .34 + k * .025, -.33, 1.09), (sx * .34 + k * .040, -.42, 1.07), .013, 0, "bone", n=4)
        m.limb((sx * .165, -.06, .95), (sx * .175, -.07, .80), .050, .058, "hide", n=6)  # gourds of venom at the belt
        m.limb((sx * .165, -.06, .95), (sx * .165, -.06, .985), .022, .026, "bone", n=5)
    snake_head(m, 1.62, 1.10, mat_="scale_dark", hood_=1.15)


@unit("coil_archer", "Coil Archer", "player")
def coil_archer(m):
    # a snake from the hips down that rears up to draw a bow of horn taller than a man
    m.skin = "ivory_"
    m.scale = FOOT * 1.03
    naga(m, 1.0)
    scaled_torso(m, 1.0)
    loin(m, drop=.34, z=1.03)
    fang_collar(m, 1.475)
    m.lathe([(.075, -.05), (.085, .05)], 7, "gold", X((-.255, 0, 1.36), (0, 0, 0)))
    quiver(m, (.12, .18, .98), (-.12, .19, 1.46), r=.06, arrows=6)
    for sy in (-1, 1):
        tube(m, [(-.17, sy * .10, 1.50), (.0, sy * .150, 1.27), (.16, sy * .125, 1.05)], .022, .022, "leather", n=4, wide=(1.4, .7))
    with m.gear("far"):
        archer_arms(m, ("scale", "leather", "leather"), ("scale", "scale", "leather"), h=1.95, bulge=.30, mat_="bone")
    side_arm(m, lambda mm, g, drawn: sharktooth(mm, g if drawn else g + V((0, .02, -.02)), (0, -.45, .9) if drawn else (.04, .40, -.90), .34, .036), "scale", "scale", "leather")
    snake_head(m, 1.63, 1.02, crest="team")


@unit("brood_rider", "Brood Rider", "player")
def brood_rider(m):
    # a keeper of spiders on a red-backed mother with egg sacks on her; he throws nets of web
    spider(m, shell="chitin_red", hair="chitin")
    for x, y, z, r in ((.0, .52, 1.545, .13), (.20, .70, 1.51, .11), (-.21, .74, 1.51, .12), (.02, .94, 1.60, .14), (.22, 1.08, 1.46, .10), (-.20, 1.12, 1.45, .11)):
        m.blob((x, y, z), (r, r, r * .85), "bone", n=7)
    m.box((0, -.10, 1.40), (.50, .50, .045), "leather")
    m.loft([ring_xz(y, 1.12, .335, .285, 8) for y in (-.14, -.04)], "leather")
    with m.at(COIL_SEAT):
        coil_seat(m)
        scaled_torso(m, .94)
        loin(m, w=.16, drop=.26)
        feather_cape(m)
        fang_collar(m)
        with m.gear("far"):
            arm(m, L, (.30, -.34, 1.22), "scale", "scale", "leather", r=.050, hint=(0, .3, -1))
            hand = arm(m, R, (-.24, .06, 1.66), "scale", "scale", "leather", r=.050, hint=(.4, .6, -.2), elbow=True)
            with m.carry(hand), m.swing(hand), m.loose(LOAD):
                m.blob(hand + V((0, -.05, .07)), (.105, .105, .095), "bone", n=7)
                for k in range(6):
                    t = k * pi / 3
                    m.limb(hand + V((0, -.05, .07)), hand + V((cos(t) * .17, -.05 + sin(t) * .17, .06 + .06 * (k % 2))), .012, .004, "bone", n=3)
        side_arm(m, lambda mm, g, drawn: sharktooth(mm, g, (0, -.45, .9), .40, .040), "scale", "scale", "leather", hip=False)
        snake_head(m, 1.60, .98, mat_="scale_dark", crest="team")


@unit("hunting_cat", "Hunting Cat", "player")
def hunting_cat(m):
    # a sabre-toothed cat (note 142), heavier than a man: high strong shoulders, a thick neck, a back that falls to low hindquarters, a stub of a tail,
    # the mouth torn open round two fangs as long as a hand's span; a collar of the side's cloth
    B = [(-.62, .84, .14, .18), (-.44, .82, .24, .275), (-.18, .78, .235, .26), (.14, .71, .185, .205), (.42, .68, .185, .205), (.60, .67, .150, .165), (.68, .67, .07, .09)]
    m.loft([ring_xz(y, zc, rx, rz, 9) for y, zc, rx, rz in B], "cat")
    m.loft([ring_xz(y, zc, rx, rz, 7) for y, zc, rx, rz in ((-.46, .625, .13, .10), (-.18, .600, .15, .10), (.14, .575, .12, .085), (.46, .555, .09, .08))], "fur_pale")  # belly
    for sx in (L, R):
        m.blob((sx * .150, -.40, .82), (.120, .180, .190), "cat", n=9)  # shoulder
        m.blob((sx * .115, .46, .63), (.105, .165, .165), "cat", n=9)  # haunch
        for k, y in enumerate((-.16, -.04, .08, .20, .31)):  # dark bars down the flank, lying on the coat
            a, b = next((a, b) for a, b in zip(B, B[1:]) if a[0] <= y <= b[0])
            t = (y - a[0]) / (b[0] - a[0])
            zc, rx, rz = (a[n] + (b[n] - a[n]) * t for n in (1, 2, 3))
            on = [V((sx * cos(q) * rx * .925, y + .03 * n, zc + sin(q) * rz * .925)) for n, q in enumerate((1.32, .85, .38, -.02 - .12 * (k % 2)))]
            tube(m, on, .032, .012, "ape", n=5)
    with m.part(MOUNT_NECK, (0, -.46, .90)):
        m.limb((0, -.40, .88), (0, -.78, 1.02), .205, .150, "cat", n=8)
        m.lathe([(.196, -.040), (.188, .040)], 9, "team", X((0, -.60, .953), (1.22, 0, 0)))
        m.blob((0, -.88, 1.065), (.140, .150, .125), "cat", n=8)  # skull
        m.limb((0, -.94, 1.045), (0, -1.12, 1.020), .098, .070, "cat", n=7)  # muzzle
        m.limb((0, -1.06, 1.000), (0, -1.145, .990), .072, .056, "fur_pale", n=6)
        m.blob((0, -1.165, 1.030), (.030, .018, .020), "hair", n=5)  # nose
        m.limb((0, -.92, .965), (0, -1.10, .955), .062, .045, "blood", n=6, wide=(1.1, .5))  # the roof of the mouth
        m.limb((0, -.88, .960), (0, -1.015, .765), .072, .040, "fur_pale", n=6, wide=(1.0, .62))  # the jaw, dropped wide
        m.limb((0, -.925, .945), (0, -1.030, .795), .046, .026, "blood", n=5, wide=(1.0, .5))
        for sx in (L, R):
            tube(m, [(sx * .050, -1.090, .990), (sx * .054, -1.125, .890), (sx * .053, -1.115, .790), (sx * .050, -1.070, .700)], .025, .004, "bone", n=5, wide=(.62, 1.15))  # the sabres
            m.limb((sx * .024, -1.012, .785), (sx * .024, -1.045, .845), .010, 0, "bone", n=4)
            m.limb((sx * .100, -.83, 1.135), (sx * .135, -.81, 1.205), .046, .022, "cat", n=6)  # ears, short and round
            m.blob((sx * .072, -.995, 1.092), (.020, .018, .017), "gold", n=6)
            m.limb((sx * .038, -1.005, 1.118), (sx * .100, -.950, 1.122), .020, .016, "cat", n=4)  # brow
    quad_legs(m, "cat", (.130, .092, .074), (.130, .092, .056, .052), "cat", "cat", lambda f, t, front: paw(m, f, t, "fur_pale", r=.074 if front else .060))
    tail = [(0, .62, .73), (0, .74, .70), (0, .84, .645), (0, .91, .59)]
    with m.tail():
        snake_body(m, tail, [.052, .048, .042, .026], ("cat", "cat", "ape"), n=6, step=.08)


def hunting_cat(m):
    # a spotted cat of the jungle as heavy as a man, long and low, a collar of the side's cloth
    B = [(-.56, .72, .12, .16), (-.34, .72, .19, .23), (.02, .70, .175, .19), (.38, .71, .165, .19), (.64, .72, .175, .20), (.80, .72, .10, .13)]
    m.loft([ring_xz(y, zc, rx, rz, 8) for y, zc, rx, rz in B], "cat")
    for i, (y0, y1) in enumerate(((-.42, .0), (.0, .40), (.40, .72))):
        for sx in (L, R):
            for k in range(4):  # spots, sunk into the coat
                y, t = y0 + (y1 - y0) * (k + .5) / 4, .35 + .42 * (k % 2) + .1 * i
                rx, rz, zc = .172, .195, .71
                m.blob((sx * cos(t) * rx * .80, y, zc + sin(t) * rz * .80), (.036, .044, .036), "ape", n=6)
    with m.part(MOUNT_NECK, (0, -.46, .80)):
        m.limb((0, -.46, .80), (0, -.72, .93), .135, .110, "cat", n=7)
        m.lathe([(.142, -.035), (.138, .035)], 8, "team", X((0, -.60, .865), (1.12, 0, 0)))
        m.blob((0, -.82, .97), (.115, .130, .110), "cat", n=7)  # skull
        m.limb((0, -.88, .945), (0, -1.02, .915), .078, .056, "belly", n=6)  # muzzle
        m.limb((0, -.86, .885), (0, -1.00, .840), .050, .036, "blood", n=5, wide=(1.2, .7))  # jaw, open
        m.blob((0, -1.025, .940), (.024, .016, .016), "hair", n=5)
        for sx in (L, R):
            m.limb((sx * .034, -1.00, .895), (sx * .032, -1.00, .815), .013, 0, "bone", n=4)
            m.limb((sx * .070, -.80, 1.045), (sx * .100, -.78, 1.125), .038, .012, "cat", n=5)
            m.blob((sx * .052, -.925, .995), (.018, .014, .015), "venom", n=5)
    quad_legs(m, "cat", (.090, .058, .044), (.115, .080, .048, .044), "cat", "cat", lambda f, t, front: paw(m, f, t, "belly", r=.050))
    tail = [(0, .78, .76), (0, .98, .68), (0, 1.22, .50), (0, 1.48, .44), (0, 1.72, .56), (0, 1.84, .70)]
    with m.tail():
        snake_body(m, tail, [.050, .046, .040, .036, .034, .026], ("cat", "cat", "ape"), n=6, step=.10)


def ape(m, mark="team"):
    """A temple ape, built man-sized and scaled: great arms and shoulders, short legs, a crested skull with bared fangs, a jade gorget."""
    for sx, fy in ((L, -.14), (R, .10)):
        hip, ank = V((sx * .16, .06, .86)), V((sx * .25, fy, .10))
        kn, _ = ik(hip, ank, .42, .42, (sx * .5, -1, 0))
        with m.part(LEG_L if sx == L else LEG_R, hip):
            m.limb(hip, kn, .150, .110, "ape", n=7)
            m.limb(kn, ank, .108, .080, "ape", n=7)
            m.lathe([(.086, -.04), (.090, .04)], 8, "gold", X(ank + V((0, 0, .10))))
            m.box(ank + V((0, -.09, -.055)), (.16, .32, .09), "ape", taper=.85)
    m.loft([ring(0, .05, .78, .22, .17, 8), ring(0, .03, 1.00, .25, .20, 8), ring(0, -.03, 1.22, .30, .22, 8), ring(0, -.07, 1.42, .34, .21, 8), ring(0, -.05, 1.56, .22, .17, 8)], ["ape", "ape", "ape", "ape"])
    m.blob((0, -.205, 1.30), (.21, .075, .15), "grey", n=8)  # bare chest
    m.blob((0, .11, 1.50), (.25, .16, .13), "grey", n=8)  # silver back
    m.lathe([(.262, -.05), (.262, .05)], 9, "leather", X((0, .03, .96), (0, 0, 0), (1, .82, 1)))
    for s, y, dz in ((-1, -.195, 0), (1, .255, .02)):
        m.plate([(-.15, 0), (.15, 0), (.13, -.44), (.06, -.36), (0, -.47), (-.07, -.35), (-.12, -.42)], .024, mark, X((0, y, .98 + dz)))
    c = V((0, -.24, 1.60))
    m.blob(c, (.135, .145, .150), "ape", n=8)
    m.blob(c + V((0, .045, .085)), (.034, .130, .082), "ape", n=10)  # the ridge along the skull
    m.blob(c + V((0, -.095, -.03)), (.100, .070, .095), "grey", n=7)
    m.box(c + V((0, -.125, .045)), (.190, .060, .038), "ape")  # brow
    m.box(c + V((0, -.155, -.085)), (.110, .055, .050), "blood")  # open mouth
    for sx in (L, R):
        m.blob(c + V((sx * .042, -.152, .012)), (.017, .012, .014), "venom", n=5)
        m.limb(c + V((sx * .036, -.180, -.055)), c + V((sx * .036, -.186, -.115)), .013, 0, "bone", n=4)
        m.limb(c + V((sx * .030, -.178, -.112)), c + V((sx * .032, -.184, -.070)), .010, 0, "bone", n=4)
        m.blob(c + V((sx * .135, .01, .01)), (.020, .035, .045), "grey", n=5)
    m.lathe([(.20, -.03), (.215, .02)], 9, "jade", X((0, -.13, 1.445), (.45, 0, 0), (1.15, .85, 1)))


def ape_arm(m, sx, end, pid=None, hint=None):
    sh = V((sx * .37, -.05, 1.44))
    el, hand = ik(sh, V(end), .44, .42, hint or (sx * .7, .5, -.5))
    pid = pid or (ARM_L if sx == L else ARM_R)
    with m.part(pid, sh):
        m.blob(sh, (.150, .150, .145), "ape", n=8)
        m.limb(sh, el, .120, .098, "ape", n=7)
        m.limb(el, hand, .108, .078, "ape", n=7)
        d = (hand - el).normalized()
        m.limb(hand - d * .16, hand - d * .08, .098, .094, "gold", n=8)
        m.blob(hand, (.085, .090, .080), "grey", n=7)
    m.hands.append((V(hand) + m.off, pid, sh + m.off))
    return hand


@unit("temple_ape", "Temple Ape", "player")
def temple_ape(m):
    m.scale = 2.05
    ape(m)
    for sx, end in ((L, (.62, -.36, .72)), (R, (-.60, -.44, .84))):
        h = ape_arm(m, sx, end)
        with m.carry(h):  # iron-hard fists: knuckles bound with obsidian
            for k in range(4):
                m.limb(h + V(((k - 1.5) * .040, -.055, -.02)), h + V(((k - 1.5) * .052, -.155, -.045)), .020, 0, "obsidian", n=4)
    for x, z in ((-.15, .90), (.15, .90)):
        grim_skull(m, (x, -.215, z), .62, jaw=False)


@unit("ape_ram", "Ape Ram", "player")
def ape_ram(m):
    # a temple ape that breaks gates with a stone head of the god on a tree trunk
    m.scale = 2.15
    ape(m)
    ape_arm(m, L, (.46, -.52, .92))
    h = ape_arm(m, R, (-.36, -.56, 1.12))
    with m.carry(h):
        d = V((.10, -.50, .86)).normalized()
        m.limb(h - d * .34, h + d * .72, .050, .060, "wood", n=8)
        for t in (-.22, .10, .52):
            m.limb(h + d * (t - .03), h + d * (t + .03), .066, .070, "leather", n=8)
        idol(m, h + d * .84, 1.0)


def idol(m, c, s=1.0):
    """The god's head in grey stone, squared, with jade eyes and a row of teeth."""
    c = V(c)
    P = lambda x, y, z: c + V((x, y, z)) * s
    m.box(c, (.27 * s, .25 * s, .26 * s), "stone", taper=.86)
    m.box(P(0, -.125, .065), (.23 * s, .045 * s, .040 * s), "stone")
    m.box(P(0, -.135, .0), (.050 * s, .050 * s, .100 * s), "stone")
    m.box(P(0, -.124, -.078), (.17 * s, .020 * s, .055 * s), "hair")
    for k in range(5):
        m.box(P((k - 2) * .032, -.134, -.070), (.020 * s, .012 * s, .036 * s), "bone")
    for sx in (L, R):
        m.blob(P(sx * .066, -.122, .022), (.026 * s, .014 * s, .022 * s), "jade", n=6)
        m.box(P(sx * .150, 0, -.01), (.045 * s, .10 * s, .14 * s), "gold")


@unit("idol_thrower", "Idol Thrower", "player")
def idol_thrower(m):
    # an ape that hurls stone heads: one over its shoulder, two in a net on the back
    m.scale = 1.95
    ape(m)
    ape_arm(m, L, (.52, -.34, .86))
    h = ape_arm(m, R, (-.40, -.30, 1.92), pid=ENGINE_ARM, hint=(-1, .5, -.2))
    with m.part(ENGINE_ARM, m.hands[-1][2] - m.off), m.loose(LOAD):
        idol(m, h + V((0, -.02, .17)), .95)
    for x, z in ((.10, 1.32), (-.10, 1.12)):
        idol(m, (x, .28, z), .72)
    for sx in (L, R):  # the net's ropes over the shoulders
        tube(m, [(sx * .20, .44, 1.02), (sx * .24, .44, 1.42), (sx * .19, .20, 1.63), (sx * .19, -.16, 1.52), (sx * .21, -.24, 1.12), (sx * .22, -.10, 1.00)], .020, .020, "leather", n=5)
    for z in (1.00, 1.22, 1.44):
        tube(m, [(-.24, .24, z), (-.22, .45, z), (.0, .50, z), (.22, .45, z), (.24, .24, z)], .015, .015, "leather", n=4)


def snake_staff(m, hand, h=2.05, orb="venom"):
    """A staff with a carved snake wound round its head."""
    h0 = V((hand[0], hand[1], 0))
    m.limb(h0, h0 + V((0, 0, h)), .026, .022, "wood", n=6)
    pts = [h0 + V((cos(a) * .050, sin(a) * .050, h - .42 + a * .035)) for a in (k * pi / 3 for k in range(13))]
    tube(m, pts + [h0 + V((0, -.09, h + .16)), h0 + V((0, -.17, h + .10))], .017, .022, "jade", n=5)
    m.blob(h0 + V((0, -.02, h + .05)), .058, orb, n=7)


@unit("blood_priestess", "Blood Priestess", "player")
def blood_priestess(m):
    # she gives the blood of the fallen to her own: a long stained robe, a bowl in one hand, an obsidian knife in the other
    m.skin = "coral_"
    m.scale = FOOT
    scaled_torso(m, .92)
    skirt(m, "blood", 1.02, .46, .195, .170, cy=.02, flare=1.30, n=10, jit=(0, .06, .02, .10, .03, .08, .01, .05, .09, .04))
    m.plate([(-.09, 0), (.09, 0), (.10, -.50), (.03, -.43), (-.02, -.54), (-.09, -.45)], .020, "team", X((0, -.176, 1.02), (-.06, 0, 0)))
    belt(m, "gold", z=1.00, w=.35, d=.27)
    naga(m, .86)
    feather_cape(m, 1.51, 1.02)
    fang_collar(m, 1.485, .160, 9)
    for sx in (L, R):
        m.lathe([(.060, -.04), (.064, .04)], 7, "gold", X((sx * .262, 0, 1.33)))
    c = arm(m, L, (.25, -.42, 1.22), "scale", "scale", "gold")
    with m.carry(c):
        m.lathe([(.03, .0), (.085, .025), (.125, .085), (.110, .080), (0, .066)], 9, ["bone", "bone", "bone", "blood"], X(c + V((0, -.03, .045))))
    k = arm(m, R, (-.29, -.34, 1.24), "scale", "scale", "gold")
    with m.carry(k):
        d = V((0, -.40, .92)).normalized()
        m.limb(k - d * .09, k + d * .07, .018, .018, "jade", n=6)
        m.plate([(-.030, .06), (.030, .06), (.036, .16), (0, .32), (-.036, .16)], .014, "obsidian", Matrix.Translation(k) @ Matrix((V((0, -.92, -.40)), V((1, 0, 0)), d)).transposed().to_4x4())
    snake_head(m, 1.62, .98, crest="team", hood_=.80)


@unit("dream_speaker", "Dream Speaker", "player")
def dream_speaker(m):
    # an old one, snake from the hips down, pale with age, who sends evil dreams from the smoke of her staff
    m.skin = "ivory_"
    m.scale = FOOT * 1.06
    naga(m, 1.0)
    scaled_torso(m, .94)
    loin(m, z=1.03, drop=.44, w=.24)
    skirt(m, "team", 1.52, 1.10, .20, .14, cy=.01, flare=1.55, mud=None, jit=(0, .10, .02, .13, .05, .11, .0, .08))
    fang_collar(m, 1.53, .168, 9, "jade")
    h = arm(m, R, (-.33, -.34, 1.18), "scale", "scale", "bone")
    with m.carry(h):
        snake_staff(m, h, 2.15)
    c = arm(m, L, (.32, -.38, 1.24), "scale", "scale", "bone")
    with m.carry(c):
        grim_skull(m, c + V((.0, -.03, .085)), .80, jaw=False)
    snake_head(m, 1.63, 1.04, mat_="belly", hood_=.95)


@unit("coiled_queen", "Coiled Queen", "player")
def coiled_queen(m):
    # the war leader: the greatest of the snake-bodied, gold and jade from hood to tail, a great toothed blade
    m.skin = "ivory_"
    m.scale = FOOT * 1.12
    naga(m, 1.12, mats=("scale", "scale", "scale_dark", "jade", "scale_dark"), ring_mat="gold")
    scaled_torso(m, 1.05, .135)
    loin(m, drop=.46, z=1.03, w=.24)
    hero_sash(m)
    for sx in (L, R):
        m.blob((sx * .080, -.128, 1.335), (.078, .052, .070), "gold", n=8)
        m.lathe([(.120, -.06), (.130, .0), (.092, .075), (0, .10)], 8, ["gold", "jade", "gold"], X((sx * .268, .0, 1.455), (0, sx * .45, 0)))
        for k in range(4):
            m.limb((sx * (.23 + .04 * k), .03, 1.54 - .02 * k), (sx * (.30 + .10 * k), .10, 1.86 - .10 * k), .030, .006, "team", n=4, wide=(.35, 1))
    m.lathe([(.215, -.035), (.175, .035)], 10, "gold", X((0, -.005, 1.505), (0, 0, 0), (1, .78, 1)))
    with wield(m, "great", ("scale", "scale", "gold"), ("scale", "scale", "gold"), r=.054) as (fist, d, edge):
        sharktooth(m, fist + d * .10, d, 1.08, .072, edge)
        m.limb(fist - d * .30, fist + d * .10, .021, .021, "gold", n=6)
        m.blob(fist - d * .33, .040, "jade", n=7)
    snake_head(m, 1.65, 1.10, hood_=1.25)
    m.lathe([(.108, -.018), (.112, .030)], 9, "gold", X((0, .015, 1.745), (-.10, 0, 0), (1, 1.05, 1)))  # crown with tall feathers
    for k in range(7):
        a = (k - 3) * .30
        b = V((sin(a) * .085, .055, 1.77))
        m.limb(b, b + V((sin(a) * .34, .10, cos(a) * .46)), .034, .008, "team" if k % 2 else "jade", n=4, wide=(1, .3))


@unit("brood_matron", "Brood Matron", "player")
def brood_matron(m):
    # she leads the riders from the back of the oldest spider, white with age
    spider(m, shell="bone", hair="chitin_red", mark="team")
    m.box((0, -.10, 1.40), (.54, .54, .050), "team")
    m.loft([ring_xz(y, 1.12, .338, .288, 8) for y in (-.16, -.02)], "gold")
    with m.at(COIL_SEAT):
        coil_seat(m, 1.06, ring_mat="gold")
        scaled_torso(m, .96)
        loin(m, w=.17, drop=.26)
        hero_sash(m)
        feather_cape(m, 1.53, .95, .27)
        fang_collar(m, 1.485, .165, 11)
        with wield(m, "spear", ("scale_dark", "gold", "leather")) as (fist, d, edge):
            m.limb(fist - d * .80, fist + d * 1.60, .022, .020, "bone", n=6)
            for sx in (1, -1):  # two fangs of a spider for a point
                q = d.cross(edge) * sx
                tube(m, [fist + d * 1.54 + q * .02, fist + d * 1.72 + q * .085, fist + d * 1.96 + q * .045], .030, .004, "obsidian", n=5)
            m.limb(fist + d * 1.46, fist + d * 1.60, .040, .040, "gold", n=6)
        arm(m, L, (.30, -.30, 1.14), "scale_dark", "gold", "leather")
        shield_round(m, (.33, -.40, 1.16), r=.26, face="team", boss="gold")
        snake_head(m, 1.61, 1.02, mat_="scale_dark", hood_=.9)
        for k in range(5):
            a = (k - 2) * .34
            b = V((sin(a) * .07, .045, 1.70))
            m.limb(b, b + V((sin(a) * .26, .08, cos(a) * .34)), .030, .007, "team" if k % 2 else "bone", n=4, wide=(1, .3))


@unit("first_priestess", "First Priestess", "player")
def first_priestess(m):
    # the oldest voice of the throne: a snake's body in blood-red and gold, a staff with the coiled god, a mask of bone
    m.skin = "coral_"
    m.scale = FOOT * 1.12
    naga(m, 1.02, ring_mat="gold")
    scaled_torso(m, .96, mat_="scale_dark")
    loin(m, z=1.03, drop=.50, w=.26)
    hero_sash(m)
    feather_cape(m, 1.54, .92, .28)
    m.lathe([(.225, -.040), (.175, .035)], 10, "gold", X((0, -.005, 1.505), (0, 0, 0), (1, .80, 1)))
    h = arm(m, R, (-.34, -.36, 1.20), "scale_dark", "scale_dark", "gold")
    with m.carry(h):
        snake_staff(m, h, 2.35, "ember")
    c = arm(m, L, (.34, -.40, 1.26), "scale_dark", "scale_dark", "gold")
    with m.carry(c):
        m.blob(c + V((0, -.02, .085)), (.055, .050, .065), "blood", n=7)  # a heart
        m.limb(c + V((.01, -.02, .135)), c + V((.03, -.01, .185)), .018, .014, "blood", n=5)
    snake_head(m, 1.65, 1.08, mat_="scale_dark", hood_=1.2, crest="team")
    m.plate([(-.075, .055), (.075, .055), (.060, -.02), (.035, -.055), (-.035, -.055), (-.060, -.02)], .020, "bone", X((0, -.115, 1.745), (.95, 0, 0)))


@unit("beast_caller", "Beast Caller", "player")
def beast_caller(m):
    # a hunter under the hide of a great cat, with a horn of bone at the belt and a hooked goad
    m.scale = FOOT * 1.09
    naga(m, 1.0)
    scaled_torso(m, 1.08, .135)
    loin(m, drop=.46)
    hero_sash(m)
    skirt(m, "cat", 1.55, .98, .235, .160, cy=.02, flare=1.45, mud=None, jit=(0, .12, .03, .20, .02, .15, .05, .10))
    for sx in (L, R):  # its paws crossed on the chest
        m.limb((sx * .20, -.12, 1.47), (sx * .035, -.205, 1.24), .046, .034, "cat", n=6)
        m.blob((sx * .030, -.212, 1.22), (.044, .034, .044), "belly", n=6)
    fang_collar(m, 1.56, .160, 9)
    horn_a, horn_b, horn_c = V((.20, -.10, 1.02)), V((.28, -.06, .86)), V((.30, -.18, .70))
    m.limb(horn_a, horn_b, .022, .045, "bone", n=6)
    m.limb(horn_b, horn_c, .045, .080, "bone", n=6)
    m.limb(horn_a, V((.17, -.06, 1.03)), .014, .014, "leather", n=4)
    with wield(m, "pole", ("scale", "cat", "leather"), ("scale", "cat", "leather"), r=.055) as (g, d, edge):
        m.limb(g - d * .70, g + d * 1.10, .024, .022, "wood", n=6)
        M = Matrix.Translation(g + d * 1.06) @ Matrix((edge, d.cross(edge), d)).transposed().to_4x4()
        m.plate([(-.03, 0), (.03, 0), (.05, .16), (.20, .26), (.30, .16), (.27, .32), (.12, .40), (-.02, .34)], .020, "obsidian", M)
        m.limb(g + d * 1.00, g + d * 1.12, .036, .036, "gold", n=6)
        for k in range(3):
            m.limb(g + d * (.98 - .04 * k), g + d * (.70 - .06 * k) + edge * (.08 + .03 * k), .024, .006, "team", n=4, wide=(.3, 1))
    snake_head(m, 1.63, 1.05)
    m.blob((0, .045, 1.745), (.125, .125, .060), "cat", n=8)  # the cat's skull and ears over his own
    for sx in (L, R):
        m.limb((sx * .080, .04, 1.77), (sx * .115, .05, 1.88), .040, .010, "cat", n=5)
        m.limb((sx * .055, -.065, 1.745), (sx * .058, -.095, 1.685), .012, 0, "bone", n=4)


SKELETONS = skeletons()

if __name__ == "__main__":
    main()
