class_name SimUnit
extends RefCounted
## One unit's stats and state. Flat plane, metres, seconds.

var id: int
var key: String
var side: int
var cls: String
var pos: Vector2
var facing := Vector2.RIGHT
var hp: float
var max_hp: float
var dmg: float
var reach: float
var min_reach := 0.0 # ranged units: a foe inside this (plus its radius) is hit as melee for melee_dmg (BattleSim.hits_melee)
var melee_dmg := 0.0
var bow := { } # a shooter with his blade drawn by order (BattleSim.set_blades): what he is with the bow; { } while he shoots
var attack_time: float
var speed: float
var radius: float
var charge: float = 1.0
var ranged: bool
var armour := 0 # GameData.UNITS armour plus its side's smithy (BattleSim); GameData.armour_factor
var pierce := 0
var lethal := 1.0 # a gun: one ball in so many strikes, with so many times the damage (note 135); `dmg` is the mean
var through := 0 # men behind the one it killed that a ball still flies on into (note 135)
var arc := false # shoots high: may shoot over a wall for GameData.ARC_DMG of its damage
var brace := false # braced against a charge into its front also while walking (GameData.UNITS brace; Combat.charge_applies)
var shield := false # arrows into its front do GameData.SHIELD_RANGED_IN of their damage (Combat.hit_multiplier)
var cleave := 1 # a melee blow hits up to this many foes in all, the target first (GameData.UNITS cleave; BattleSim._hit)
var undoes: Array = Combat.NONE # shapes whose protection does not count against it (GameData.UNITS undoes; Combat._guard, BattleSim._hit)
var inflicts := "" # the GameData.EFFECTS key its blow, or a shooter's shot, puts on who lives through it (BattleSim._hit, _splash)
var hunts: Array = Combat.NONE # classes a shooter shoots before all others in reach (BattleSim._quarry)
var feeds := 0.0 # the share of its full health it gets back from a body it eats (GameData.UNITS feeds; BattleSim._feast)
var fed_until := 0.0 # the time it can eat again
var sure_foot := false # woods and marsh do not slow it (GameData.UNITS sure_foot; BattleSim._set_mods)
var remains := { } # { key, count }: men who rise where it falls (BattleSim._die)
var fog_k := 1.0 # what its reach was divided by for the fog (BattleSim.apply_weather); a light gives part of it back (EFFECTS clears)
var giant := false # GameData.rig_of: a long spear's `vs` giant counts against it
var vs := { } # extra damage multiplier against a class (class key to x); the class counters come on top (Combat.hit_multiplier)
var spell := "" # a mage: its GameData.SPELLS key, cast every attack_time instead of a shot (BattleSim._cast); "" for every other troop
var mage := false # spell != "", cached for the per-step loops
var summoned := false # called by a summon spell (GameData.UNITS summoned): no loss, no survivor, not fighting for the end of a battle
var summoner := -1 # a summoned troop: its caster's id
var called := 0 # a summoner: its summoned troops alive or on their way (max_alive counts these)
var ammo := -1 # a shooter's shots left (GameData.UNITS ammo; BattleSim._hit counts it down); -1 = no limit; at 0 its reach shrinks to min_reach and it fights as a weak melee man
var kite := 0.0 # a mounted shooter: under Charge it rides away from a foe closer than this x its reach (GameData.UNITS kite; BattleSim._update)
var casts_left := -1 # a summoner with `uses`: casts left this battle; -1 = no limit
var martyr := false # a Zealot-line troop: an ember_mend heal takes its share from it (GameData.SPELLS sacrifice)
var machine := false # an engine or a steam cart (GameData.UNITS machine): no morale, no fear, no effects, no healing, never raised
var volley := { } # { barrels, spread }: a shot is a fan of balls (BattleSim._volley)
var boiler := { } # { radius, dmg }: what its end does round it (BattleSim._die)
var falloff := 0.0 # share of a shot's blow lost at full reach: a pistol seldom hits far off, a hit counts on average (BattleSim._hit)
var powder := false # a gun: the weather's powder rule instead of the bows' (BattleSim.apply_weather)
var misfire := 0.0 # chance that a shot does not go off, from the weather
var salvo := false # his regiment fires rank by rank (BattleSim._ranks_turn)
var turn := 0.0 # degrees a second it can turn; 0 = at once. It shoots only at what it faces
var no_climb := false # a giant (GameData.UNITS no_climb): never climbs a ladder, stands on a wall-top or uses a stair door (audit BUG-22)
var engine := false # a siege engine (GameData.UNITS engine): hits only structures, not fighting, no morale, never healed
var gate_mult := 1.0 # x its damage on a structure (GameData.UNITS gate_mult: a sapper's blow on a gate; Combat.hit_multiplier)
var ranged_in := 1.0 # arrow damage it takes (GameData.UNITS ranged_in: an engine's roof, a gate's planks; Combat.hit_multiplier)
var splash := { } # a shot that bursts: { radius, dmg } hurts every man of either side within radius of the landing point, wall-top men included (BattleSim._splash; the Rock Thrower)
var structure := false # a gate: never moves or thinks, not a troop (GameData.UNITS.gate)
var on_wall := false # on a wall-top: GameData.WALL_TOP mods; a defender's is in a band of its own (BattleSim._wall_band)
var stair := 0.0 # seconds left on the stairs of door `door` (BattleSim._start_stair); 0 when not on them
var ride_to := Vector2.INF # where the ride on the stairs ends (the door's top going up, its spot going down); the view lifts him along it
var door := -1 # the stair door (BattleSim.doors) the unit heads for or is on; -1 for none
var door_wait := 0.0 # a person's Captain in a door's spot: seconds there (BattleSim._enter_door); negative after a ride until he leaves it
var door_block := 0.0 # a man on a wall-top waiting at a door foes hold: seconds so far (BattleSim._to_door, STAIR_BLOCK_WAIT)
var up_to := Vector2.INF # a defender on its way up the stairs: the wall place it takes at the top (BattleSim.wall_order)
var climb := 0.0 # seconds left on a ladder (a siege attacker climbing, see BattleSim); 0 when not on one
var ladder := -1 # a siege attacker on its way to this ladder's foot holds one of its places (BattleSim._ladder_for)
var went_down := false # a siege attacker that came down off the wall-top into the town (BattleSim._go_down)
var cooldown := 0.0
var waits := 0.0 # > 0: his shots are gone but not his regiment's: he comes no nearer to the foe than this many metres (BattleSim._waits_at)
var blocked := false # a ranged unit whose shot a wall blocks and that has no other target: walks on towards its target
var run := 0.0 # metres moved without stopping
var knock := Vector2.ZERO # m/s he is thrown back by a cavalry impact, fading (BattleSim._ride_in)
var speed_now := 0.0 # metres moved last step x 30 (set by BattleSim; phase E Ruling 7)
var rest := 0.0 # seconds until a charge counts again after the unit's last hit (GameData.CHARGE_REST); counts down
var dead := false
var target: SimUnit
var slot := Vector2.ZERO
var band := -1 # SimSide.bands id: its regiment, from spawn to the end; -1 for the hero and structures
var rank := -1 # phase E: its rank in its band's ranks (0 = the front), -1 while loose (Formations.in_ranks)
var file := -1 # and its file, counted from one end of the rank; -1 while loose
var brawl := false # a man in ranks who left his slot to fight a foe near it (BattleSim._rank_target, melee at contact)
var rank_face := Vector2.ZERO # its band's facing while it stands in ranks, else ZERO (Ruling 6; Combat.arrival_side judges hits by it)
var column := -1 # a besieger waiting in a ladder column: the ladder (BattleSim._ladder_columns); -1 for none
var wall_post := false # its place is on the wall-top (BattleSim._wants_wall): a wall order, a post or a halt up there
var terrain := ""
var mods := { }
var high := 0.0 # metres of ground under it (BattleLand), 0 on a wall
var grade := 0.0 # how steeply the ground rises the way it faces, metres per metre (below 0: downhill)
var high_range := 1.0 # what its height adds to a shooter's reach (GameData.SLOPE.range)
var shape := "line" # its band's formation shape if its class may take it (GameData.SHAPES), set by BattleSim._unit_shape
var fx := { } # live timed effects (GameData.EFFECTS): key to seconds left, one entry per kind (BattleSim.apply_effect, _fx_step)
var fx_attack := 1.0 # cached from fx by refresh_fx: x attack time (1 / attack_speed), damage dealt, damage taken, armour added, speed, reach, morale lost
var fx_dmg := 1.0
var fx_taken := 1.0
var fx_armour := 0.0
var fx_speed := 1.0
var fx_reach := 1.0
var fx_morale := 1.0
var fx_charge := 1.0 # x the charge of its first blow
var fx_magic := 1.0 # x the harm a spell does to it
var fx_burn := 0.0 # hit points a second it loses to fire
var lit_by := -1 # who set it alight, for the tally
var duel := -1 # the hero who has challenged him (Powers), until duel_until
var duel_until := 0.0
var impact_k := 1.0 # x its charge impact (the battle's weather, BattleSim.apply_weather; Combat.impact)
var survived := 0
var max_morale := 0.0 # its troop's morale; field battles keep it on the band (BattleSim bands[b].morale, phase E Task 5); 0 = never routs
var breaks := "rout" # at 0 morale: "rout" runs, "crumble" fights on and loses hit points (GameData.MORALE.crumble_rate); "never": it has no morale to lose
var crumbling := false # its band crumbles (BattleSim.Morale.CRUMBLING): keeps its order, loses hp until the band's morale is above waver_at
var routed := false # its band broke (BattleSim._break_band): running, no target, takes no order (BattleSim._update); rallies with it or has fled
var fled := false # reached the arena edge while routed: left the field, dead = true for every loop, a survivor in the result
var flee_dir := Vector2.LEFT # where a routed unit runs, set when it thinks
var mode: BattleSim.Mode = BattleSim.Mode.FREE # set when the unit thinks
var rise := 0.0 # seconds left of climbing out of his grave (GameData.RISE_TIME): he stands still and strikes nobody
var raised := false # phase 8 Part 2: a man raised in this battle (BattleSim._spawn_raised); counted in BattleResult.raised


## Recomputes the cached multipliers from `fx` (call after it changed).
func refresh_fx() -> void:
	var keys := fx.keys()
	fx_attack = 1.0 / GameData.effect_product(keys, "attack_speed")
	fx_dmg = GameData.effect_product(keys, "dmg")
	fx_taken = GameData.effect_product(keys, "dmg_taken")
	fx_armour = GameData.effect_sum(keys, "armour")
	fx_speed = GameData.effect_product(keys, "speed")
	fx_reach = GameData.effect_product(keys, "reach") * (1.0 + (fog_k - 1.0) * minf(GameData.effect_sum(keys, "clears"), 1.0))
	fx_morale = GameData.effect_product(keys, "morale_loss")
	fx_charge = GameData.effect_product(keys, "charge")
	fx_magic = GameData.effect_product(keys, "magic")
	fx_burn = GameData.effect_sum(keys, "burn") * GameData.TROOP_DMG_SCALE


static func from_data(key: String, side: int, pos: Vector2, id: int) -> SimUnit:
	var d: Dictionary = GameData.UNITS[key]
	var u := SimUnit.new()
	u.id = id
	u.key = key
	u.side = side
	u.pos = pos
	u.cls = d.cls
	u.hp = GameData.hp_of(d) # battle pace scales troops, not structures
	u.max_hp = u.hp
	u.dmg = GameData.dmg_of(d)
	u.reach = d.reach
	u.min_reach = d.get("min_reach", 0.0)
	u.ammo = d.get("ammo", -1)
	u.kite = d.get("kite", 0.0)
	u.melee_dmg = GameData.dmg_of(d, "melee_dmg")
	u.attack_time = d.attack_time
	u.speed = d.speed
	u.radius = d.radius
	u.charge = d.get("charge", 1.0)
	u.ranged = u.reach >= GameData.RANGED_REACH and (u.cls != "hero" or d.has("missile")) # a hero's long reach is his blow, not a shot (note 105)
	u.arc = d.get("arc", false)
	u.brace = d.get("brace", false)
	u.shield = d.get("shield", false)
	u.vs = d.get("vs", { })
	u.giant = d.get("giant", GameData.rig_of(key) == "giant")
	u.cleave = d.get("cleave", 1)
	u.undoes = d.get("undoes", Combat.NONE)
	u.inflicts = d.get("inflicts", "")
	u.hunts = d.get("hunts", Combat.NONE)
	u.remains = d.get("remains", { })
	u.feeds = d.get("feeds", 0.0)
	u.sure_foot = d.get("sure_foot", false)
	u.spell = d.get("spell", "")
	u.mage = u.spell != ""
	u.casts_left = GameData.SPELLS[u.spell].get("uses", 0) if u.mage else 0
	if u.casts_left <= 0:
		u.casts_left = -1
	u.summoned = d.get("summoned", false)
	u.martyr = d.get("martyr", false)
	u.engine = d.get("engine", false)
	u.machine = d.get("machine", u.engine)
	u.volley = d.get("volley", { })
	u.turn = d.get("turn", 0.0)
	u.falloff = d.get("falloff", 0.0)
	u.powder = d.get("powder", false)
	u.salvo = d.get("salvo", false)
	u.boiler = d.get("boiler", { })
	if not u.boiler.is_empty():
		u.boiler = u.boiler.duplicate()
		u.boiler.dmg = GameData.dmg_of(u.boiler)
	u.no_climb = d.get("no_climb", false)
	u.gate_mult = d.get("gate_mult", 1.0)
	u.ranged_in = d.get("ranged_in", 1.0)
	u.splash = d.get("splash", { })
	if not u.splash.is_empty():
		u.splash = u.splash.duplicate() # BUG-37: its dmg in battle numbers, like `dmg`
		u.splash.dmg = GameData.dmg_of(u.splash)
	u.armour = d.get("armour", 0)
	u.pierce = d.get("pierce", 0)
	u.through = d.get("through", 0)
	u.lethal = d.get("lethal", 1.0)
	u.slot = pos
	if not d.get("structure", false) and d.cls != "hero" and not u.machine:
		u.max_morale = d.get("morale", GameData.MORALE.default)
		u.breaks = d.get("breaks", "rout")
		if u.breaks == "never": # nothing shakes them (the Chained Penitents)
			u.max_morale = 0.0
	u.structure = d.get("structure", false)
	if u.structure:
		u.mods = { cav_in = d.get("cav_in", 1.0) } # Combat reads it like a terrain's (its ranged_in is the field above)
	return u
