extends RefCounted
## The town kits per faction (phase 8 Part 5 Task 1): every style has every piece of the Humans' kit at the same size
## (the sim and the siege code never change for a kit). The painted towns: tests/test_city_screen.gd.

const STYLES := ["dead", "beasts", "cult", "crown", "throne"]
const PIECES := [
	"wall", "wall_broken", "gate", "gate_open", "gate_broken", "tower", "tower_broken", "keep", "door", "house",
	"barracks", "market", "range", "stable", "smithy", "farm", "sanctum", "workshop",
]
const SIZE_TOLERANCE := 0.05


func _mesh_size(path: String) -> Vector3:
	var scene := load(path) as PackedScene
	if scene == null:
		return Vector3.ZERO
	var root := scene.instantiate()
	var box := AABB()
	var first := true
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null:
			continue
		box = mi.mesh.get_aabb() if first else box.merge(mi.mesh.get_aabb())
		first = false
	root.free()
	return box.size


func test_every_style_has_every_piece_at_the_humans_size() -> void:
	for piece: String in PIECES:
		var base := _mesh_size("res://assets/models/city/%s.glb" % piece)
		T.ok(base != Vector3.ZERO, "the Humans' %s loads" % piece)
		for style: String in STYLES:
			var path := "res://assets/models/city/%s/%s.glb" % [style, piece]
			T.ok(ResourceLoader.exists(path), "%s exists" % path)
			var size := _mesh_size(path)
			T.ok(size != Vector3.ZERO, "%s loads with a mesh" % path)
			for axis in 3:
				T.ok(
					absf(size[axis] - base[axis]) <= base[axis] * SIZE_TOLERANCE,
					"%s/%s axis %d: %.2f against the Humans' %.2f" % [style, piece, axis, size[axis], base[axis]],
				)


## Playtest round 3 (2026-12): the Cult's own buildings and the Dead's graveyard had no model, so a fought town had an empty
## plot nobody could walk on.
func test_every_building_of_a_town_has_a_model_in_a_battle() -> void:
	for kind: String in GameData.campaign_factions():
		if CampaignData.economy(kind).get("horde", false):
			continue # no towns
		var style := GameData.town_style(kind)
		for key: String in CampaignData.buildings_of(kind):
			if not CampaignData.needs_place(key, kind):
				continue
			var st := BattleSetup.new()
			st.sides.assign([{ }, { }])
			st.add_city(CityLayouts.TOWN, 1, 0, 0.0, 0, { key: 0 }, kind)
			var piece: String = st.blocks.filter(func(b: Dictionary) -> bool: return b.piece not in ["house", "keep"])[0].piece
			T.ok(
				ResourceLoader.exists("res://assets/models/city/%s/%s.glb" % [style, piece]) or ResourceLoader.exists("res://assets/models/city/%s.glb" % piece),
				"%s: %s stands as '%s'" % [kind, key, piece],
			)
			var view := CityView.new()
			view.setup(st.blocks, Rect2(-50, -50, 100, 100), PackedVector2Array(), kind)
			var place: Vector2 = CityLayouts.TOWN.places[0].size
			var foot: Vector3 = view._mesh_of(piece).get_aabb().size * view.piece_transforms(piece)[0].basis.get_scale()
			T.near(foot.x, place.x, 0.01, "%s fills its place, x" % key)
			T.near(foot.z, place.y, 0.01, "%s fills its place, z" % key)
			view.free()


## Note 131: nobody's way leads through a great fire on the ground (`net` of places.json, written by town_net.py).
func test_no_way_through_a_fire() -> void:
	for f: String in GameData.FACTIONS:
		var path := "res://assets/ui/town/%s/places.json" % f
		if not FileAccess.file_exists(path):
			continue
		var places: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
		for fire: Array in places.layers.base.get("fire", []):
			if fire[2] < 30.0: # a brazier on its stand, not a bonfire
				continue
			var wide := Vector2(1.0, 0.5) # a circle on the ground as the picture shows it, from above and in front
			var c := Vector2(fire[0], fire[1]) / wide
			for l: Array in places.net.links:
				var a := Vector2(places.net.at[l[0]][0], places.net.at[l[0]][1]) / wide
				var b := Vector2(places.net.at[l[1]][0], places.net.at[l[1]][1]) / wide
				var d := Geometry2D.get_closest_point_to_segment(c, a, b).distance_to(c)
				T.ok(d > fire[2], "%s: way %s passes %d px from a fire" % [f, l, d])
