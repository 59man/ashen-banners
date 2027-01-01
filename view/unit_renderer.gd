class_name UnitRenderer
extends Node3D
## Draws all men: one MultiMesh for each look of each troop and side (team_colour_mm.gdshader plays the clips of GameData.ANIM). Where every man
## stands, what he does and the numbers of the buffers come from the Rust core (MenView, rust/src/men.rs); here are the models,
## materials and textures, and the hand-over of the battle's state, once a step (_state).

# View tuning (not rules data).
const HERO_SCALE := 1.15
const FALLBACK_COLOUR := Color(0.5, 0.5, 0.5)
const POINT_FOE := Color(0.75, 0.08, 0.04)
const POINT_OWN := Color(0.5, 0.38, 0.1)
const RING_COLOUR := Color(1.0, 0.8, 0.2)
const RING_INNER := 0.76 # its inner radius, a share of the outer
## Variety inside a regiment (phase E Task 10, view only): a unit draws look id % count of its troop (<key>_ss.glb, then
## <key>_v1_ss.glb ...), is SIZE_JITTER larger or smaller and TINT_JITTER lighter or darker, all from its id.
const SIZE_JITTER := 0.04 # fraction of its size
const TINT_JITTER := 0.06 # fraction of its brightness
const TINTS := 5 # shared materials per side, evenly from 1 - TINT_JITTER to 1 + TINT_JITTER

const FIELDS := 18 # numbers a man in _state: rust/src/men.rs, FIELDS
## Blows that a man also strikes hand to hand; with any other one (a shot, a spell) he has `near` for that.
const MELEE: Array[String] = ["strike", "claw", "sword", "staff", "duel", "thrust", "chop", "cleave", "lash", "ram", "fire"]


## One look of one troop of one side.
class Group extends RefCounted:
	var side := 0
	var number := 0 # MenView's
	var mm: MultiMesh
	var node: MultiMeshInstance3D
	var dead: MultiMeshInstance3D # the bodies that lie on the field
	var arm := "" # the GameData.ARMS block its blow leads with (a weapon led by both hands, a drawn bow), for the cheer


var men := MenView.new()
var struck: Array[Dictionary] = [] # the blows that land in this frame, { by, on } (BattleView gives them their sound)
var landed: Array[int] = [] # who was struck home in melee in this frame (BattleView lets him bleed)
var held := { } # ids of dead units that stay standing until a `death` event plays (BattleView holds them while their killing missile flies)
var champions: Array = [] # per side the record of its hero (SimSide.champion): what he wears and carries (HeroLook)
## Ground point (Vector2, sim plane) -> height in metres, the same for one on a wall-top, and -> the turn that lays a flat thing on the land
## there. Asked only where set_ground gave no answer (off the field, tests); without them the ground is flat.
var ground_height: Callable:
	set(f):
		men.ground_height = f
var top_height: Callable:
	set(f):
		men.top_height = f
var ground_tilt: Callable:
	set(f):
		men.ground_tilt = f
var _colours: Array[Color] = []
var _groups := { } # key, look index and side -> Group
var _mm_shader: Shader
var _meshes := { } # key to Array[Mesh]: the looks of that troop (empty when the model could not be loaded)
var _ring_group: MultiMeshInstance3D
var _human := -1 # the side the person plays, for the colour of the light on the regiment under the pointer
var _tables: Dictionary # GameData.ANIM packed for the shader (anim_tables)
var _cheers := { } # arm kind to the clip texture whose idle rows cheer (cheer_texture)
var _cheer_side := -1
var _fed_time := -1.0 # sim time and number of units of the last hand-over
var _fed_units := -1


func _init() -> void:
	var rise := PackedVector2Array([Vector2.ZERO])
	for k: Array in GameData.ANIM.rise.keys.body:
		rise.append(Vector2(k[0], k[4] if k.size() > 4 else 0.0))
	if rise[-1].x < 1.0:
		rise.append(Vector2(1.0, 0.0))
	men.setup(
		GameData.ANIM,
		{
			gaits = GameData.GAITS,
			rise_keys = rise,
			clip_page = GameData.CLIP_PAGE,
			neck = NECK,
			height_ease = GameData.HEIGHT_EASE,
			wheel = GameData.WHEEL_CIRCUMFERENCE,
			climb_time = GameData.CLIMB_TIME,
			stair_time = GameData.STAIR_TIME,
			wall_height = GameData.WALL_HEIGHT,
		},
	)


func setup(side_colours: Array[Color]) -> void:
	_colours = side_colours
	for g: Group in _groups.values(): # a second setup recolours what is already drawn
		g.node.material_override.set_shader_parameter("side_color", _colour_of(g.side))


## The baked land and what stands on it (rust/src/ground.rs), so that the core need not ask for each man's height.
func set_ground(d: Dictionary) -> void:
	men.set_ground(d)


## Draws every unit (and those whose fall is still running) between its previous and its current sim position (`blend` 0 to 1).
## `dt` is the frame time, `sim_time` tells whether the sim has stepped since the last call.
func sync(units: Array[SimUnit], blend: float, dt: float, sim_time: float) -> void:
	var rows := PackedFloat64Array()
	var fed := sim_time != _fed_time or units.size() != _fed_units
	if fed:
		_fed_time = sim_time
		_fed_units = units.size()
		rows = _state(units)
		var new := men.strangers(rows)
		if not new.is_empty():
			for u in units:
				if new.has(u.id):
					_add(u)
	men.set_cut_share(GameData.CUT_SHARE if Settings.gore else 0.0)
	men.sync(fed, rows, blend, dt, sim_time, PackedInt64Array(held.keys()))
	struck.clear()
	var blows := men.struck()
	for i in range(0, blows.size(), 2):
		struck.append({ by = blows[i], on = blows[i + 1] })
	landed.clear()
	var home := men.landed()
	for i in range(1, home.size(), 2):
		landed.append(home[i])


## What the core must know of every unit, in the order of rust/src/men.rs, FIELDS (as are the flags). Of the dead only that they are.
func _state(units: Array[SimUnit]) -> PackedFloat64Array:
	var out := PackedFloat64Array()
	out.resize(units.size() * FIELDS)
	var shapes := GameData.STANCES.keys()
	var k := 0
	for u in units:
		if u.structure: # a gate is drawn by the city, not here
			continue
		out[k] = u.id
		if u.dead or u.fled:
			out[k + 1] = (1 if u.dead else 0) + (2 if u.fled else 0)
			k += FIELDS
			continue
		var flags := 0
		if u.routed:
			flags += 4
		if u.brawl:
			flags += 8
		if u.on_wall:
			flags += 16
		if u.ammo == 0:
			flags += 64
		if (u.brawl and u.ranged) or not u.bow.is_empty():
			flags += 128
		out[k + 2] = u.pos.x
		out[k + 3] = u.pos.y
		out[k + 4] = u.facing.x
		out[k + 5] = u.facing.y
		out[k + 6] = u.climb
		out[k + 7] = u.stair
		if u.stair > 0.0 and u.ride_to != Vector2.INF:
			flags += 256
			out[k + 8] = u.ride_to.x
			out[k + 9] = u.ride_to.y
		if u.shape != "line":
			out[k + 10] = shapes.find(u.shape) + 1
		out[k + 11] = u.rank
		if u.ranged and u.target != null and not u.target.dead: # only a shooter aims
			flags += 32
			out[k + 15] = u.target.pos.x
			out[k + 16] = u.target.pos.y
			out[k + 17] = u.target.radius
		out[k + 12] = u.cooldown
		out[k + 13] = u.reach
		out[k + 14] = u.min_reach
		out[k + 1] = flags
		k += FIELDS
	out.resize(k)
	return out


## A unit comes into the picture; nothing happens when its model is missing (reported once).
func _add(u: SimUnit) -> void:
	var rec := _record_of(u)
	var meshes := _meshes_of(u.key) if rec.is_empty() else ([HeroLook.mesh(rec)] as Array[Mesh])
	if meshes.is_empty():
		return
	var block: Dictionary = GameData.UNITS[u.key]
	var rig := GameData.rig_of(u.key)
	var bones := GameData.bones_of(u.key)
	var side_arm: bool = block.get("side_arm", false)
	var near := "strike" if rec.is_empty() else HeroLook.clip(rec)
	var attack := GameData.attack_clip_of(u.key) if rec.is_empty() or side_arm else near
	var shot := GameData.clip_for(rig, attack)
	var shield: bool = block.get("shield", false) if rec.is_empty() else HeroLook.guarded(rec)
	var look := u.id % meshes.size()
	var g := _group_of(u.key, u.side, look, meshes[look])
	g.arm = GameData.ANIM[shot].get("arm", "") if shot != "" else ""
	_dress(g)
	if not rec.is_empty() and _cheer_side != u.side:
		g.node.material_override.set_shader_parameter("clip_tex", HeroLook.clips(rec)) # he stands as the man he has become
	var hero := u.cls == "hero"
	var man := {
		id = u.id,
		group = g.number,
		side = u.side,
		band = BattleSim.band_key(u) if u.band != -1 or hero else -2,
		rig = rig,
		bones = bones,
		shot = _clip(rig, attack),
		near = _clip(rig, near),
		melee = attack in MELEE,
		strike = _clip(rig, attack if rig == "man" and g.arm == "" and attack in MELEE else "strike"), # the blow he changes for strike_up at a giant
		aim = GameData.ANIM[GameData.ANIM[shot].aim].id if u.ranged and shot != "" and GameData.ANIM[shot].get("aim", "") != "" else 0,
		guarded = _clip(rig, "block" if shield and rig == "man" else "flinch"),
		flinch = _clip(rig, "flinch"),
		defence = _clip(rig, _defence(u, g.arm, shield)),
		stagger = _clip(rig, "stagger"),
		duck = _clip(rig, "duck"),
		rebound = _clip(rig, "rebound"),
		to_giant = _clip(rig, "shove" if rig == "giant" else "strike_up" if g.arm == "" else ""),
		to_man = _clip(rig, "stamp"),
		heavy = rig == "giant" or attack in HEAVY or near in HEAVY,
		finish = _clip(rig, "finish" if g.arm == "" else "finish_" + g.arm) if not u.ranged else 0,
		thrown = _clip(rig, "die_thrown"),
		headless = _clip(rig, "die_headless"),
		cuts = u.key in GameData.CUTTERS,
		neck = u.key not in GameData.NO_NECK,
		cast = _clip(rig, "cast"),
		throw = _clip(rig, "throw"),
		switch = _clip(rig, "switch"),
		die = _clip(rig, "die"),
		stances = _stances_of(g.arm) if rig == "man" else PackedInt32Array(),
		scale = HERO_SCALE if hero else 1.0 + (_noise(u.id, 1) * 2.0 - 1.0) * SIZE_JITTER,
		tint = TINTS / 2 if hero else mini(int(_noise(u.id, 2) * TINTS), TINTS - 1),
		radius = u.radius,
		speed = u.speed,
		pace = UnitBones.pace(bones, meshes[0]),
		creep = GameData.CREEP.get(bones, 0.0),
		side_arm = side_arm,
		stays = not u.summoned, # his body stays where it fell (owner note 74)
	}
	if u.rise > 0.0 and _clip(rig, "rise") > 0:
		man.rise_t = GameData.RISE_TIME - u.rise
	men.add(man)


## What `u` does against a blow from the front that he can stop or evade: his shield, his weapon, or a step aside.
func _defence(u: SimUnit, arm: String, shield: bool) -> String:
	if shield:
		return "block"
	if arm in ["spear", "pole", "great"]:
		return "parry_" + arm
	return "parry" if arm == "" and u.armour >= PARRY_ARMOUR and not u.ranged else "dodge"


## INSTANCE_CUSTOM.g for a figure posed by hand, as MenView packs it: the plain tint, the page of clip `id`, and for a body that creeps
## (GameData.CREEP) how far it is through its turn, 0 to 1.
static func looks(key: String, id: int, turn := 0.0) -> int:
	var creeps := GameData.CREEP.has(GameData.bones_of(key))
	if GameData.rig_of(key) != "man":
		return 2 + 16 * (int(turn * MenView.TURN) % MenView.TURN if creeps else 0)
	return 2 + 16 * (int(id > GameData.CLIP_PAGE_MORE) + (4 * (MenView.CREEP_FROM + int(turn * MenView.CREEP_TURN) % MenView.CREEP_TURN) if creeps else 0))


## The ANIM id of the one-shot clip `base` in that rig, 0 when it has none.
func _clip(rig: String, base: String) -> int:
	var n := GameData.clip_for(rig, base)
	return GameData.ANIM[n].id if n != "" else 0


## For each shape of GameData.STANCES, for the first rank and for those behind it: the clip a man with that arm stands in, and his blow out of it.
func _stances_of(arm: String) -> PackedInt32Array:
	var out := PackedInt32Array()
	for arms: Dictionary in GameData.STANCES.values():
		var ranks: Array = arms.get(arm, [])
		for i in 2:
			for j in 2:
				out.append(GameData.ANIM[ranks[i][j]].id if not ranks.is_empty() else 0)
	return out


## Reacts to sim events: a hit makes the attacker strike and the target flinch, a death starts the fall. A man who is not drawn is left out.
func play(event: Dictionary) -> void:
	if event.get("kind") == "power": # a hero's skill or spell: his blow, his shot, a throw, or the gesture of a spell
		var a: Dictionary = GameData.ABILITIES[event.power]
		var kind: String = a.get("kind", "call")
		men.act(event.caster, kind if kind in ["strike", "shot"] else "throw" if a.get("look", "") in ["spear", "bomb"] else "cast")
	else:
		men.play(event)


## Lights up the men of band `key` (a BattleSim.band_key, -1 for none): red for a foe of side `human`, gold for his own.
func set_pointed(key: int, human: int) -> void:
	men.pointed = key
	if human != _human:
		_human = human
		for g: Group in _groups.values():
			g.node.material_override.set_shader_parameter("point_color", _point_colour(g.side))


func _point_colour(side: int) -> Color:
	return POINT_OWN if side == _human else POINT_FOE


## Side `side` has won: its living men throw up their arms until the renderer goes (note 31). View only. The winners' looks get a clip texture of their own in which the idle rows are GameData.CHEER.
func cheer(side: int) -> void:
	_cheer_side = side
	for g: Group in _groups.values():
		_dress(g)
	men.cheer(side)


func cheering() -> int:
	return _cheer_side


func _dress(g: Group) -> void:
	if g.side == _cheer_side:
		g.node.material_override.set_shader_parameter("clip_tex", cheer_texture(g.arm))
		g.node.material_override.set_shader_parameter("bone_idle", UnitBones.CHEER)


## The clip texture of a winner whose weapon is held by the ARMS block `arm` ("" for a plain arm).
func cheer_texture(arm: String) -> Texture2D:
	if not _cheers.has(arm):
		var over := { }
		for name: String in GameData.CHEER:
			var a: Dictionary = GameData.CHEER[name].duplicate(true)
			a.merge({ id = GameData.ANIM[name].id, rig = GameData.ANIM[name].rig, loop = true, swings = { } })
			if arm == "":
				a.keys.erase("hand_r")
				a.keys.erase("pole")
			else:
				a.arm = arm
				if not GameData.ARMS[arm].has("shaft"):
					a.keys.erase("arm_r") # the hand's path bends the elbow arm: a swing on top would turn it twice
			over[name] = a
		_cheers[arm] = _pack(over).texture
	return _cheers[arm]


## The units with a selection ring from now on: one MultiMesh for all, a whole army may be selected.
func set_selected(ids: Array[int]) -> void:
	if _ring_group == null:
		if ids.is_empty():
			return
		_ring_group = MultiMeshInstance3D.new()
		_ring_group.multimesh = MultiMesh.new()
		_ring_group.multimesh.transform_format = MultiMesh.TRANSFORM_3D
		_ring_group.multimesh.mesh = _make_ring_mesh()
		_ring_group.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_ring_group)
	men.set_rings(_ring_group.multimesh, PackedInt64Array(ids))


## Test hook: how many looks (model variants) a troop key has.
func variant_count(key: String) -> int:
	return _meshes_of(key).size()


## Test hooks: how many units and how many bodies are drawn, what a man does (MenView.man), where he is (Vector3.INF when he is not
## drawn), and his ring (null for none).
func visible_count() -> int:
	return men.count()


func body_count() -> int:
	return men.body_count()


func man(id: int) -> Dictionary:
	return men.man(id)


func drawn_at(id: int) -> Vector3:
	return men.man(id).get("pos", Vector3.INF)


func ring_of(id: int) -> Variant:
	return men.ring_of(id)


## Shows every drawn unit at its sim position at once, without the slide from the previous step: for units the sim
## moved between steps (deployment places them before the first step).
func snap(units: Array[SimUnit]) -> void:
	men.snap(_state(units))


## The record of a hero who is drawn in pieces (HeroLook), { } for everybody else. Without one from the campaign he is a new hero of his type.
func _record_of(u: SimUnit) -> Dictionary:
	if u.cls != "hero" or not HeroLook.has(u.key):
		return { }
	var rec: Dictionary = champions[u.side] if u.side < champions.size() else { }
	return rec if rec.get("type", "") == u.key else Heroes.new_record(u.key, "")


func _exit_tree() -> void:
	for g: Group in _groups.values(): # no MultiMesh outlives the node (they leaked at exit)
		for n: MultiMeshInstance3D in [g.node, g.dead]:
			n.multimesh.mesh = null
			n.multimesh = null
	_groups.clear()


func _group_of(key: String, side: int, look: int, mesh: Mesh) -> Group:
	var gk := "%s#%d#%d" % [key, look, side]
	var g: Group = _groups.get(gk)
	if g == null:
		g = Group.new()
		if _mm_shader == null:
			_mm_shader = load("res://view/team_colour_mm.gdshader")
		var m := ShaderMaterial.new()
		m.shader = _mm_shader
		m.set_shader_parameter("clip_tex", anim_tables().texture)
		dress_bones(m, key)
		m.set_shader_parameter("side_color", _colour_of(side))
		m.set_shader_parameter("tint_jitter", TINT_JITTER)
		m.set_shader_parameter("point_color", _point_colour(side))
		g.side = side
		g.node = _draw(mesh, m)
		g.mm = g.node.multimesh
		g.dead = _draw(mesh, m)
		g.dead.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		g.number = men.add_group(g.mm, g.dead.multimesh)
		_groups[gk] = g
	return g


func _draw(mesh: Mesh, material: ShaderMaterial) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.visible_instance_count = 0
	mm.custom_aabb = AABB(Vector3(-600, -10, -600), Vector3(1200, 60, 1200)) # units spread over the arena: never culled by the origin
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = material
	add_child(node)
	return node


## Gives the material of a model of `key` its page of clips and the poses of its animal (view/unit_bones.gd). Whoever draws a unit calls it.
static func dress_bones(m: ShaderMaterial, key: String) -> void:
	m.set_shader_parameter("clip_page", GameData.clip_page(GameData.rig_of(key)))
	var bones := GameData.bones_of(key)
	if bones != "":
		m.set_shader_parameter("has_bones", true)
		m.set_shader_parameter("bone_tex", UnitBones.texture(bones))


func _colour_of(side: int) -> Color:
	return _colours[side] if side < _colours.size() else FALLBACK_COLOUR


const NECK := Vector3(0, 1.47, 0.03) # of the models of men, as `neck` in unit_anim.gdshaderinc
const HEAVY := ["chop", "cleave", "lash"] # blows that no blade stops: who is struck staggers
const PARRY_ARMOUR := 2.0 # who wears less than that dodges
const CLIP_ROWS := 25 # and CLIP_FRAMES: as in unit_anim.gdshaderinc
const CLIP_FRAMES := 32
const HIPS := { man = 0.85, rider = 1.5, mount = 1.5, beast = 9.0, giant = 1.5, engine = 9.0 } # metres: a trunk twists and bows above them


## GameData.ANIM for the shader: `texture` (see unit_anim.gdshaderinc: CLIP_ROWS rows per clip id, sampled poses) and
## `clips[id]` = the clip's block (id 0 is empty), for the renderer's own timing. Built once.
func anim_tables() -> Dictionary:
	if _tables.is_empty():
		_tables = _pack({ })
	return _tables


## GameData.ANIM packed, with the blocks of `over` (by clip name) in place of its own.
static func _pack(over: Dictionary) -> Dictionary:
	var img := Image.create_empty(
		CLIP_FRAMES + 1,
		GameData.ANIM_MAX_CLIPS * CLIP_ROWS,
		false,
		Image.FORMAT_RGBAF,
	)
	var clips: Array[Dictionary] = []
	clips.resize(GameData.ANIM_MAX_CLIPS)
	for name: String in GameData.ANIM:
		var a: Dictionary = over.get(name, GameData.ANIM[name])
		clips[a.id] = a
		var row: int = a.id * CLIP_ROWS
		for x in CLIP_FRAMES + 1:
			var led: bool = a.has("arm") and GameData.ARMS[a.arm].has("shaft")
			img.set_pixel(
				x,
				row,
				Color(
					a.length,
					1.0 if a.loop else 0.0,
					HIPS[a.rig],
					GameData.ARMS[a.arm].hand.y if led else 0.0,
				),
			)
			for part: String in GameData.PARTS:
				if part != "body":
					img.set_pixel(
						x,
						row + GameData.PARTS[part],
						pose_at(a, part, x / float(CLIP_FRAMES)),
					)
			img.set_pixel(x, row + CLIP_ROWS - 1, pose_at(a, "body", x / float(CLIP_FRAMES)))
	return { texture = ImageTexture.create_from_image(img), clips = clips }


## The pose of `part` at u = 0 to 1 along clip block `a`: its swing plus its keys. (pitch, sweep, slide, bend), for "body"
## (lean, twist, bow, rise), for "string" and "load" (up, across, forward, gone), for "weapon" (pitch, sweep), for the halves of the arms, "pole" and "ball" a quaternion.
static func pose_at(a: Dictionary, part: String, u: float) -> Color:
	if part == "spare" or part == "spare_at":
		return _spare(a, part, u)
	var out := Color(0, 0, 0, 0)
	if part == "body":
		out.r = a.get("lean", 0.0) * (1.0 if a.loop else sin(PI * u))
		if a.has("bob"):
			out.a = a.bob[0] * (0.5 + 0.5 * sin(TAU * (u * a.bob[1] + a.bob[2])))
	elif a.swings.has(part):
		var w: Array = a.swings[part]
		var sw := sin(TAU * (u * (w[2] if w.size() > 2 else 1.0) + w[1]))
		out.r = w[0] * sw
		out.b = (w[3] if w.size() > 3 else 0.0) * sw
	if (
		a.has("arm") and GameData.ARMS[a.arm].has("shaft")
		and part in ["hand_r", "fore_r", "upper_r", "pole", "fore_l", "upper_l", "ball"]
	):
		return _wielded(a, part, u)
	if part in ["pole", "fore_l", "upper_l", "ball"]:
		return Color(0, 0, 0, 1)
	if part == "fore_r" or part == "upper_r":
		var turn := Quaternion.IDENTITY
		if a.has("arm"):
			var arm: Dictionary = GameData.ARMS[a.arm]
			var off := pose_at(a, "hand_r", u)
			var to: Vector3 = arm.hand + Vector3(off.g, off.r, off.b)
			turn = _bent(arm, arm.hand, to, part == "upper_r")
		return Color(turn.x, turn.y, turn.z, turn.w)
	if part == "weapon" and a.has("whirl"): # full turns before the pose its keys give, faster and faster
		out.g = -360.0 * a.whirl * (1.0 - pow(u, 1.6))
	var off := _keyed(a, part, u)
	return Color(out.r + off.x, out.g + off.y, out.b + off.z, out.a + off.w)


## What the keys of `part` give at u, eased from key to key.
static func _keyed(a: Dictionary, part: String, u: float) -> Vector4:
	var out := Vector4.ZERO
	var keys: Array = a.get("keys", { }).get(part, [])
	if keys.is_empty():
		return out
	var from: Array = [0.0]
	var to: Array = [1.0]
	for k: Array in keys:
		if k[0] <= u:
			from = k
		else:
			to = k
			break
	var e := 0.0 if to[0] <= from[0] else smoothstep(from[0], to[0], u)
	for i in 4:
		out[i] += lerpf(
			from[i + 1] if from.size() > i + 1 else 0.0,
			to[i + 1] if to.size() > i + 1 else 0.0,
			e,
		)
	return out


## A weapon that leads its arms (an ARMS block with a `shaft`): where the fist, the shaft and the left hand are at u.
## { fist, turn (the shaft's basis), left }: the right hand goes where `hand_r` puts it, as far as the arm reaches, the shaft points where
## `pole` turns it, the left hand holds it `apart` from the right one (`grip_l` slides it along).
static func wield(a: Dictionary, u: float) -> Dictionary:
	var arm: Dictionary = GameData.ARMS[a.arm]
	var to := _keyed(a, "hand_r", u)
	var pole := _keyed(a, "pole", u)
	var fist: Vector3 = _elbow(arm, arm.hand + Vector3(to.y, to.x, to.z))[1]
	var turn := _pointing(arm.shaft.x + pole.x, arm.shaft.y + pole.y, pole.z)
	var along: float = arm.get("apart", 0.0) + _keyed(a, "grip_l", u).x
	if arm.has("left"): # it slides back along the shaft to where the left arm reaches
		var from: Vector3 = fist - arm.left.shoulder
		var near := -from.dot(turn.z)
		var reach: float = arm.left.upper + arm.left.fore - 0.005
		var span := sqrt(maxf(0.0, reach * reach - from.length_squared() + near * near))
		along = clampf(along, near - span, near + span)
	var left := fist + turn.z * along
	var free := _keyed(a, "hand_l", u) # the left hand off the weapon, at a place of its own
	if free.w > 0.0:
		left = _elbow(arm.left, left.lerp(arm.left.shoulder + Vector3(free.y, free.x, free.z) / free.w, free.w))[1]
	return { fist = fist, turn = turn, left = left }


## The arrow or bolt a hand fetches: how it lies in the fist and how far that is from its place at rest (`spare` keys: [u, degrees up from
## level, to the left], seen from the first to the last of them). A led weapon leaves it to the left hand.
static func _spare(a: Dictionary, part: String, u: float) -> Color:
	var keys: Array = a.get("keys", {}).get("spare", [])
	var on: bool = not keys.is_empty() and u >= keys[0][0] and u <= keys[-1][0]
	if part == "spare":
		var k := _keyed(a, "spare", u) if on else Vector4.ZERO
		var q := _pointing(k.x, k.y, 0).get_rotation_quaternion()
		return Color(q.x, q.y, q.z, q.w)
	if not on:
		return Color(0, 0, 0, 0)
	var arm: Dictionary = GameData.ARMS[a.arm]
	var d := Vector3.ZERO
	if arm.has("shaft"):
		d = wield(a, u).left - (arm.hand + _pointing(arm.shaft.x, arm.shaft.y, 0).z * arm.apart)
	else:
		var to := _keyed(a, "hand_r", u)
		d = _elbow(arm, arm.hand + Vector3(to.y, to.x, to.z))[1] - arm.hand
	return Color(d.y, d.x, d.z, 1)


## The axes of a shaft that points `up` degrees above level and `left` degrees off straight ahead, rolled about itself; it runs along z.
static func _pointing(up: float, left: float, roll: float) -> Basis:
	return Basis(Vector3.UP, deg_to_rad(left)) * Basis(Vector3.RIGHT, -deg_to_rad(up)) * Basis(
		Vector3.BACK,
		deg_to_rad(roll),
	)


static func _wielded(a: Dictionary, part: String, u: float) -> Color:
	var arm: Dictionary = GameData.ARMS[a.arm]
	var now := wield(a, u)
	if part == "hand_r":
		var d: Vector3 = now.fist - arm.hand
		return Color(d.y, d.x, d.z, 0)
	var rest := _pointing(arm.shaft.x, arm.shaft.y, 0)
	var q := Quaternion.IDENTITY
	if part == "pole":
		q = (now.turn * rest.inverse()).get_rotation_quaternion()
	elif part == "ball":
		var k := _keyed(a, "ball", u)
		q = Quaternion(Vector3.UP, deg_to_rad(k.y)) * Quaternion(Vector3.RIGHT, -deg_to_rad(k.x))
	elif part.ends_with("_r"):
		q = _bent(arm, arm.hand, now.fist, part == "upper_r")
	elif arm.has("left"):
		q = _bent(arm.left, arm.hand + rest.z * arm.apart, now.left, part == "upper_l")
	return Color(q.x, q.y, q.z, q.w)


## How far the upper arm (else the forearm) of `arm` turns when its hand goes from `rest` to `to`.
static func _bent(arm: Dictionary, rest: Vector3, to: Vector3, upper: bool) -> Quaternion:
	var from := _elbow(arm, rest)
	var now := _elbow(arm, to)
	return _turn(from[0] - arm.shoulder, now[0] - arm.shoulder) if upper else _turn(
		from[1] - from[0],
		now[1] - now[0],
	)


## Elbow and hand of `arm` (GameData.ARMS) reaching for `to`; an arm too short stretches towards it.
static func _elbow(arm: Dictionary, to: Vector3) -> Array[Vector3]:
	var d: Vector3 = to - arm.shoulder
	var dist := clampf(d.length(), 0.001, arm.upper + arm.fore - 0.001)
	d = d.normalized()
	var along: float = (arm.upper * arm.upper - arm.fore * arm.fore + dist * dist) / (2.0 * dist)
	var side: Vector3 = (arm.elbow - d * arm.elbow.dot(d)).normalized()
	return [
		arm.shoulder + d * along + side * sqrt(maxf(arm.upper * arm.upper - along * along, 0.0)),
		arm.shoulder + d * dist,
	]


static func _turn(from: Vector3, to: Vector3) -> Quaternion:
	return Quaternion(from.normalized(), to.normalized())


## Deterministic 0..1 noise from a unit id (same on every run); k picks which of the independent values.
func _noise(id: int, k: int) -> float:
	return float(hash(id * 7919 + k * 104729) & 0xFFFF) / 65535.0


func _meshes_of(key: String) -> Array[Mesh]:
	if _meshes.has(key):
		return _meshes[key]
	var out: Array[Mesh] = []
	var model := GameData.model_of(key) # a hero type may share another type's model until it has its own
	var i := 0
	while true:
		var path := GameData.model_path(model + ("_ss" if i == 0 else "_v%d_ss" % i))
		if not ResourceLoader.exists(path):
			break
		var mesh := load_mesh(path)
		if mesh != null:
			out.append(mesh)
		i += 1
	if out.is_empty():
		push_error("UnitRenderer: no model mesh for unit key '%s'" % key)
	_meshes[key] = out
	return out


static func load_mesh(path: String) -> Mesh:
	var mesh: Mesh = null
	var root: Node = (load(path) as PackedScene).instantiate()
	var stack: Array[Node] = [root]
	while not stack.is_empty() and mesh == null:
		var c: Node = stack.pop_back()
		if c is MeshInstance3D:
			mesh = c.mesh
		stack.append_array(c.get_children())
	root.free()
	return mesh


## A flat ring of outer radius 1.
func _make_ring_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 24:
		var a := Vector2.from_angle(TAU * i / 24.0)
		var b := Vector2.from_angle(TAU * (i + 1) / 24.0)
		for q: Vector2 in [a, b, b * RING_INNER, a, b * RING_INNER, a * RING_INNER]:
			st.add_vertex(Vector3(q.x, 0.0, q.y))
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_color = RING_COLOUR
	st.set_material(m)
	return st.commit()
