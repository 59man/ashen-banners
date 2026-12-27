extends RefCounted
## The animals' skeletons (owner note 75, view/unit_bones.gd): feet that stand do not skate, legs keep their length, loops close, and every
## model that names a skeleton carries it.

const T := preload("res://tests/t.gd")


func test_a_planted_hoof_stays_on_its_spot() -> void:
	for sk: String in UnitBones.BUILD:
		var b := UnitBones.new(sk)
		for gait: String in UnitBones.GAIT:
			var g: Dictionary = UnitBones.GAIT[gait]
			var ground: float = GameData.ANIM[gait].stride * UnitBones.BUILD[sk].stride
			for i in 4:
				var leg: String = UnitBones.LEGS[i]
				var last: String = leg[0] + ("d" if leg[0] == "f" else "e") + leg[1]
				var bone: int = b.ids[leg[0] + ("c" if leg[0] == "f" else "d") + leg[1]]
				var toe: Vector3 = b.at[b.ids[last]]
				var first := NAN
				var worst := 0.0
				var low := 0.0
				for s in 9: # from landing to leaving
					var u := fposmod(g.at[i] + g.down * s / 8.0, 1.0)
					var p: Vector3 = b.pose_of(gait, u)[bone] * toe
					var spot: float = p.z + ground * g.down * s / 8.0
					first = spot if is_nan(first) else first
					worst = maxf(worst, absf(spot - first))
					low = maxf(low, absf(p.y - toe.y))
				T.ok(worst < 0.06, "%s %s %s slides %.3f m" % [sk, gait, leg, worst])
				T.ok(low < 0.06, "%s %s %s leaves the ground by %.3f m" % [sk, gait, leg, low])


func test_poses_are_sound() -> void:
	for sk: String in UnitBones.new("horse")._file:
		var b := UnitBones.new(sk)
		T.ok(b.at.size() <= UnitBones.BONES, sk + " fits its rows of the texture")
		var clips := b.clips_of()
		for id: int in clips:
			for f in 9:
				for t in b.pose_of(clips[id], f / 8.0):
					T.ok(t.is_finite() and absf(t.basis.determinant() - 1.0) < 0.02, "%s %s: a bone neither stretches nor breaks" % [sk, clips[id]])
			if clips[id] in ["mount_idle", "mount_walk", "trot", "gallop", "creep", "cheer"]:
				var a := b.pose_of(clips[id], 0.0)
				var z := b.pose_of(clips[id], 1.0)
				for i in a.size():
					T.ok(a[i].origin.distance_to(z[i].origin) < 0.02, "%s %s closes its loop" % [sk, clips[id]])


func test_every_animal_has_its_bones() -> void:
	for k: String in GameData.UNITS:
		var sk := GameData.bones_of(k)
		if sk == "":
			continue
		var most: int = UnitBones.new(sk).at.size()
		var n := 0
		while true:
			var path := GameData.model_path(GameData.model_of(k) + ("_ss" if n == 0 else "_v%d_ss" % n))
			if not ResourceLoader.exists(path):
				break
			n += 1
			var root: Node = load(path).instantiate()
			var mesh: Mesh = root.find_children("*", "MeshInstance3D", true, false)[0].mesh
			var tags: Variant = mesh.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM1]
			root.free()
			var boned := 0
			var high := 0
			for i in range(0, tags.size() if tags != null else 0, 4):
				if tags[i + 3] > 0.0:
					boned += 1
					high = maxi(high, maxi(int(tags[i] + 0.5) & 63, int(tags[i] + 0.5) >> 6))
			T.ok(boned > 50, "%s carries the skeleton %s" % [path.get_file(), sk])
			T.ok(high < most, "%s names only bones of %s" % [path.get_file(), sk])
			T.ok(UnitBones.pace(sk, mesh) > 0.2, path.get_file() + " has a pace")
