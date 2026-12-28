extends RefCounted
## UnitRenderer with `multimesh` (audit OPT-27): the same poses written into one MultiMesh buffer per look. Needs the tree.

const DT := 1.0 / 60.0
const STEP := 1.0 / 30.0

var tree: SceneTree
var r: UnitRenderer


func needs_tree() -> bool:
	return true


func setup() -> void:
	r = UnitRenderer.new()
	r.multimesh = true
	tree.root.add_child(r)
	r.setup([Color.BLUE, Color.RED] as Array[Color])


func teardown() -> void:
	r.free()


func unit(id: int, key: String, side: int, pos: Vector2) -> SimUnit:
	return SimUnit.from_data(key, side, pos, id)


func frame(us: Array[SimUnit], step: int, blend := 1.0) -> void:
	r.sync(us, blend, DT, step * STEP)


func groups() -> Array[MultiMeshInstance3D]:
	var out: Array[MultiMeshInstance3D] = []
	for c in r.get_children():
		if c is MultiMeshInstance3D:
			out.append(c)
	return out


func test_one_instance_per_man_in_few_nodes() -> void:
	var us: Array[SimUnit] = []
	for i in 40:
		us.append(unit(i, "spearman", i % 2, Vector2(i, 3)))
	frame(us, 0)
	T.eq(r.visible_count(), 40, "40 drawn")
	var total := 0
	for g in groups():
		total += g.multimesh.visible_instance_count
	T.eq(total, 40, "all 40 are instances")
	T.ok(groups().size() <= 2 * r.variant_count("spearman"), "one node per look and side, not per man: %d" % groups().size())
	T.ok(r.node_of(0) == null, "no node per man")


func test_position_and_side_colour_in_the_buffer() -> void:
	var u := unit(7, "spearman", 1, Vector2(12, 5))
	var us: Array[SimUnit] = [u]
	frame(us, 0)
	var g := groups()[0]
	var b := g.multimesh.buffer
	T.near(b[3], 12.0, 0.01, "x")
	T.near(b[11], 5.0, 0.01, "z")
	T.eq(groups()[0].material_override.get_shader_parameter("side_color"), Color.RED, "the side colour is the group's")
	T.ok(b[17] >= 0.0 and b[17] < 8.0, "tint step, no flash")


func test_flash_and_death_and_release() -> void:
	var u := unit(1, "spearman", 0, Vector2(2, 2))
	var us: Array[SimUnit] = [u]
	frame(us, 0)
	r.play({ kind = "hit", attacker = 9, target = 1 })
	frame(us, 1)
	T.ok(groups()[0].multimesh.buffer[17] >= 8.0, "flashing: tint step + 8")
	r.play({ kind = "death", id = 1 })
	u.dead = true
	for i in 100:
		frame(us, 2 + i, 1.0)
	T.eq(r.visible_count(), 0, "the corpse is gone after the fall")
	T.eq(groups()[0].multimesh.visible_instance_count, 0, "no longer among the living")
	T.eq(r.body_count(), 1, "his body stays (owner note 74)")
	var body: PackedFloat32Array = r._bodies.values()[0].mm.buffer
	T.near(body[3], 2.0, 0.01, "where he fell")
	T.eq(body[17], float(UnitRenderer.BODY_TINT), "darker than the living")
	r.play({ kind = "raise", id = 2, at = Vector2(9, 9) })
	T.eq(r.body_count(), 1, "somebody else was raised")
	r.play({ kind = "raise", id = 2, at = Vector2(2.5, 2) })
	for i in 20:
		frame(us, 200 + i)
	T.eq(r.body_count(), 1, "raised: his body goes into the ground")
	T.ok(r._bodies.values()[0].mm.buffer[7] < body[7] - 0.2, "a little with every frame")
	for i in ceili(UnitRenderer.SINK_TIME / DT):
		frame(us, 220 + i)
	T.eq(r.body_count(), 0, "and is gone")
	T.eq(r._bodies.values()[0].mm.visible_instance_count, 0, "and is no longer drawn there")


func test_what_was_called_from_below_leaves_no_body() -> void:
	var u := unit(1, "spearman", 0, Vector2(2, 2))
	u.summoned = true
	var us: Array[SimUnit] = [u]
	frame(us, 0)
	u.dead = true
	for i in 10:
		frame(us, 1 + i, 1.0)
	T.eq(r.body_count(), 0, "gone where it came from")


func test_ring_follows_the_unit() -> void:
	var u := unit(3, "spearman", 0, Vector2(4, 6))
	var us: Array[SimUnit] = [u]
	r.set_selected([3] as Array[int])
	frame(us, 0)
	var ring: Variant = r.ring_of(3)
	T.ok(ring != null, "ring made")
	T.near(ring.origin.x, 4.0, 0.01, "ring x")
