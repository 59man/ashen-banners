extends RefCounted
## What makes big battles run smoothly (owner note 167): no step in which everybody thinks because the computer ordered.

var tree: SceneTree


func needs_tree() -> bool:
	return true


func test_the_computers_orders_do_not_make_everybody_think_at_once() -> void:
	var st := Presets.make("field", 1)
	for d in st.sides:
		d.controller = "ai"
	var sim := BattleSim.new(st)
	sim.step() # the first step: all think
	for i in 150:
		sim._orders_dirty = false
		sim._orders_phase()
		T.ok(not sim._rethink, "step %d: nobody but those whose turn it is" % sim._step_index) if sim._rethink else null
		sim._step_index += 1
	T.ok(true, "150 steps with the computer's orders")
	sim.give_order(0, "all", BattleSim.Order.CHARGE) # as a person's click, between two steps
	sim.give_order(0, "all", BattleSim.Order.HOLD, Vector2(300, 100))
	sim._orders_phase()
	T.ok(sim._rethink, "a person's order is taken up at once")


## Owner note 168: a computer with its graphics in the processor starts at Low, with a coarser 3D picture; a real card at High.
func test_weak_graphics_start_at_low() -> void:
	for n: String in ["AMD Ryzen 5 7600X 6-Core Processor (radeonsi, raphael_mendocino)", "AMD Radeon Graphics (radeonsi, renoir, ACO)", "Mesa Intel(R) UHD Graphics 620 (KBL GT2)", "AMD Radeon(TM) Graphics", "llvmpipe (LLVM 23.1.7, 256 bits)"]:
		T.ok(Settings.weak_chip(n), n)
	for n: String in ["AMD Radeon RX 9060 XT (radeonsi, gfx1200)", "NVIDIA GeForce RTX 3060/PCIe/SSE2", "Intel(R) Arc(TM) A750 Graphics", ""]:
		T.ok(not Settings.weak_chip(n), "a card of its own: " + n)
	var was := [Settings.shadows, Settings.msaa, Settings.detail, Settings.render_scale]
	Settings.set_quality("Low")
	T.eq([Settings.shadows, Settings.render_scale], [0, Settings.LOW_SHARP], "Low: no shadows, coarser 3D")
	Settings.set_quality("High")
	T.eq(Settings.render_scale, 1.0, "High: sharp")
	Settings.shadows = was[0]
	Settings.msaa = was[1]
	Settings.detail = was[2]
	Settings.render_scale = was[3]


## Owner note 169: what suits a computer comes from its graphics chip (how fine) and from its processor (how many men).
func test_the_recommendation_follows_the_computer() -> void:
	var card := "AMD Radeon RX 9060 XT (radeonsi)"
	var built_in := "AMD Radeon Graphics (radeonsi, renoir, ACO)"
	T.eq(Settings.recommended(card, 1.0), { quality = "High", battle_size = 3.0 }, "the owner's desktop")
	T.eq(Settings.recommended(built_in, 1.6), { quality = "Low", battle_size = 1.5 }, "a laptop like the owner's: its graphics are the limit")
	T.eq(Settings.recommended(card, 3.0).battle_size, 1.5, "a slow processor beside a good card: half the men")
	T.eq(Settings.recommended(built_in, 0.4).battle_size, 1.5, "a fast processor does not help weak graphics")
	T.eq(Settings.recommended(built_in, 100.0).battle_size, GameData.BATTLE_SIZES[0], "the slowest: the smallest battles")
	T.eq(Settings.recommended(card, 0.4).battle_size, GameData.BATTLE_SIZES[-1], "a computer of the future")
	T.ok(Settings.processor_factor() > 0.1 and Settings.processor_factor() < 50.0, "this one is measured: %.2f" % Settings.processor_factor())


func test_the_options_offer_it_and_the_button_sets_the_rows() -> void:
	var vp := SubViewport.new()
	vp.size = Vector2i(1280, 800)
	tree.root.add_child(vp)
	var o := OptionsScreen.new()
	vp.add_child(o)
	await tree.process_frame
	Settings._factor = 3.0 # as if this were a slow computer
	var fit := Settings.recommended_here()
	T.ok(o._recommend.visible, "it stands above the Display page")
	o.use_recommended()
	T.near(o._size.get_item_metadata(o._size.selected), fit.battle_size, 0.001, "the battle size row")
	T.eq(o._quality.get_item_text(o._quality.selected), fit.quality, "the quality row")
	o.show_tab("Sound")
	T.ok(not o._recommend.visible, "not above the sound")
	Settings._factor = 0.0
	vp.free()
