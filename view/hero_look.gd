class_name HeroLook
extends RefCounted
## What a hero looks like (owner note 175): his record (campaign/heroes.gd) alone decides, so the panel, the battle and the map show the same man.
## The pieces are the meshes of assets/models/<faction>/<type>_look.glb (tools/blender/hero_looks.py); a type without that file has no look of
## his own and is drawn by his plain model.

const RANKS := [1, 4, 7, 10] # the level from which a hero wears the cloak rank_1, rank_2 ...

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
	return GameData.ITEMS[item].clip if item != "" else GameData.attack_clip_of(rec.type)


## The pieces he is made of. A shield goes on the arm when the weapon leaves that hand free, else on his back.
static func pieces(rec: Dictionary) -> Array[String]:
	var worn := { }
	for slot in Heroes.SLOTS:
		worn[slot] = rec.gear.get(slot, "own")
	var grip: String = GameData.ANIM[clip(rec)].get("arm", "one")
	var rank := 0
	while rank < RANKS.size() and rec.level >= RANKS[rank]:
		rank += 1
	var out: Array[String] = ["head", "armour_" + worn.armour, "arms_%s_%s" % [grip, worn.armour], "weapon_" + worn.weapon, "helmet_" + worn.helmet]
	out.append(("shield_" if grip == "one" else "shieldback_") + worn.shield)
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
