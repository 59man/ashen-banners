class_name HeroLook
extends RefCounted
## What a hero looks like (owner note 175): his record (campaign/heroes.gd) alone decides, so the panel, the battle and the map show the same man.
## The pieces are the meshes of assets/models/<faction>/<type>_look.glb (tools/blender/hero_looks.py); a type without that file has no look of
## his own and is drawn by his plain model.

const RANKS := [1, 4, 7, 10] # the level from which a hero wears the cloak rank_1, rank_2 ...

static var _clips := { } # stance and grip to its clip texture
static var _files := { } # hero type to { piece name: Mesh }, { } without a file


static func _meshes(type: String) -> Dictionary:
	if not _files.has(type):
		var out := { }
		var path := GameData.model_path(type).trim_suffix(".glb") + "_look.glb"
		if ResourceLoader.exists(path):
			var root: Node = (load(path) as PackedScene).instantiate()
			for n: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
				out[String(n.name)] = n.mesh
			root.free()
		_files[type] = out
	return _files[type]


static func has(type: String) -> bool:
	return not _meshes(type).is_empty()


## The man's ANIM clip of his blow: the worn weapon's, else his type's own.
static func clip(rec: Dictionary) -> String:
	var item: String = rec.gear.get("weapon", "")
	if item != "":
		return GameData.ITEMS[item].clip
	return "strike" if shoots(rec) else GameData.attack_clip_of(rec.type)


## Does he shoot, and draws the weapon of `clip` only when a foe is near?
static func shoots(rec: Dictionary) -> bool:
	return GameData.UNITS[rec.type].get("side_arm", false)


## The pieces he is made of. A shield goes on the arm when that hand is free, else on his back.
static func pieces(rec: Dictionary) -> Array[String]:
	var worn := { }
	for slot in Heroes.SLOTS:
		worn[slot] = rec.gear.get(slot, "own")
	var grip: String = GameData.ANIM[_clip_name(rec, "blow")].get("arm", "one") # a rider's lance is in one fist, a footman's spear leads both
	var rank := 0
	while rank < RANKS.size() and rec.level >= RANKS[rank]:
		rank += 1
	var out: Array[String] = ["horse", "head", "armour_" + worn.armour, "arms_%s_%s" % [grip, worn.armour], "weapon_" + worn.weapon, "helmet_" + worn.helmet]
	if shoots(rec):
		out.append("arms_bow_" + worn.armour)
	var keep := "keep_" + grip if worn.weapon != "own" else "" # the lamp stays with him when he takes up a weapon
	out.append(keep)
	out.append(("shield_" if grip == "one" and not shoots(rec) and not _meshes(rec.type).has(keep) else "shieldback_") + worn.shield)
	out.append("banner_" + worn.banner)
	out.append("trinket_" + worn.trinket)
	out.append("rank_%d" % rank)
	for key in marks(rec):
		out.append("mark_" + key)
	if rec.get("wounded", 0) > 0:
		out.append("mark_wounded")
	var there := _meshes(rec.type)
	return out.filter(func(p: String) -> bool: return there.has(p)) # who starts without a shield or a trinket has no `own` of it


## Has he a shield on his arm?
static func guarded(rec: Dictionary) -> bool:
	return pieces(rec).any(func(p: String) -> bool: return p.begins_with("shield_"))


## The kinds of effect his skills and stories gave him, for the better: each has its mark.
static func marks(rec: Dictionary) -> Array[String]:
	var sum := { }
	for e: Dictionary in rec.skills.map(func(k: String) -> Dictionary: return GameData.HERO_SKILLS[k].effect) + rec.get("traits", []):
		for key: String in e:
			sum[key] = sum.get(key, 0.0) + (1.0 if key == "ability" else float(e[key]))
	var out: Array[String] = []
	for key in Heroes.EFFECT_KEYS:
		if sum.get(key, 0.0) > 0.0:
			out.append(key)
	return out


## How he stands (GameData.HERO_STANCES): hurt, or as most of what his skills and stories gave him says; "" as every man.
static func stance(rec: Dictionary) -> String:
	if rec.get("wounded", 0) > 0:
		return "hurt"
	var best := ""
	var most := 0
	for name: String in GameData.HERO_STANCES:
		var n := marks(rec).filter(func(k: String) -> bool: return k in GameData.HERO_STANCES[name].kinds).size()
		if n > most:
			best = name
			most = n
	return best


## The clips he moves by: everybody's, with his stance in the place of `idle`.
static func clips(rec: Dictionary) -> Texture2D:
	var rides := GameData.rig_of(rec.type) == "rider"
	var name := stance(rec) if rides or GameData.rig_of(rec.type) == "man" else ""
	var arm: String = GameData.ANIM[GameData.attack_clip_of(rec.type)].arm if shoots(rec) else GameData.ANIM[_clip_name(rec, "blow")].get("arm", "") if name != "" else ""
	var key := "%s/%s/%s/%s" % [name, arm, clip(rec), rides]
	if not _clips.has(key):
		var over := { }
		if name != "":
			var s: Dictionary = GameData.HERO_STANCES[name]
			var idle: Dictionary = GameData.ANIM.idle.duplicate()
			idle.bob = s.bob
			idle.swings = { }
			idle.keys = s.keys.duplicate()
			if arm != "":
				idle.arm = arm
				idle.keys.erase("arm_r") # the weapon leads the arms
				idle.keys.erase("arm_l")
				idle.keys.merge(s.grips.get(clip(rec), s.grips.get(arm, { }))) # a great sword is held otherwise than a short axe
			over.idle = idle
			if rides: # the horse stands as always; he shows it from the hips up, and plants no weapon through its back
				var seat: Dictionary = GameData.ANIM.mount_idle.duplicate()
				seat.keys = seat.keys.duplicate()
				for part: String in ["arm_r", "arm_l", "hand_r", "pole"]:
					if idle.keys.has(part) and not (part in ["hand_r", "pole"] and name != "shoulder"):
						seat.keys[part] = idle.keys[part]
				seat.keys.body = idle.keys.body.map(func(k: Array) -> Array: return [k[0], 0, k[2], k[3]])
				if clip(rec) == "thrust": # a lance stands upright, whatever his mood: lowered it would plough the ground
					seat.keys.arm_r = GameData.HERO_STANCES.shoulder.keys.arm_r
				if arm != "":
					seat.arm = arm
				over.mount_idle = seat
		_clips[key] = UnitRenderer._pack(over).texture
	return _clips[key]


## One drawn figure of him, standing: MultiMesh instance 0, moved by `pose`. A type without pieces is his plain model.
static func figure(rec: Dictionary, colour: Color) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = true
	mm.mesh = mesh(rec) if has(rec.type) else UnitRenderer.load_mesh(GameData.model_path(GameData.model_of(rec.type) + "_ss"))
	mm.instance_count = 1
	mm.set_instance_transform(0, Transform3D.IDENTITY)
	mm.set_instance_color(0, Color.WHITE)
	var out := MultiMeshInstance3D.new()
	out.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = load("res://view/team_colour_mm.gdshader")
	m.set_shader_parameter("clip_tex", clips(rec))
	m.set_shader_parameter("side_color", colour)
	UnitRenderer.dress_bones(m, rec.type)
	out.material_override = m
	pose(out, rec, "idle", 0.0)
	return out


## Stands figure `f` at second `t` of clip `name` ("idle", "blow" or an ANIM key of the man).
static func pose(f: MultiMeshInstance3D, rec: Dictionary, name: String, t: float) -> void:
	var id: int = GameData.ANIM[_clip_name(rec, name)].id
	f.multimesh.set_instance_custom_data(0, Color(0, UnitRenderer.looks(rec.type, id), -id if name == "blow" and shoots(rec) else id, t)) # below 0: the side arm is drawn


## The seconds clip `name` of him takes (as in `pose`).
static func seconds(rec: Dictionary, name: String) -> float:
	return GameData.ANIM[_clip_name(rec, name)].length


static func _clip_name(rec: Dictionary, name: String) -> String:
	var rig := GameData.rig_of(rec.type)
	if name == "idle":
		return "mount_idle" if rig == "rider" else GameData.clip_for(rig, "idle")
	var c := GameData.clip_for(rig, clip(rec) if name == "blow" else name)
	return c if c != "" else GameData.clip_for(rig, "strike") # as UnitRenderer: a rig without that blow strikes


## His pieces as the surfaces of one mesh, for UnitRenderer and whoever else draws him; null for a type without a look.
static func mesh(rec: Dictionary) -> ArrayMesh:
	return put_together(rec.type, pieces(rec))


## The same from the names of the pieces.
static func put_together(type: String, names: Array) -> ArrayMesh:
	if not has(type):
		return null
	var out := ArrayMesh.new()
	for name: String in names:
		var m: Mesh = _meshes(type)[name]
		for i in m.get_surface_count():
			out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, m.surface_get_arrays(i), [], { }, _custom(m.surface_get_format(i)))
	return out


## The format bits of the custom layers, which an array alone does not tell.
static func _custom(format: int) -> int:
	var bits := 0
	for shift: int in [Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT, Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT]:
		bits |= format & (Mesh.ARRAY_FORMAT_CUSTOM_MASK << shift)
	return bits
