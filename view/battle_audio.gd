class_name BattleAudio
extends Node
## Battle sounds. What BattleView draws becomes clips near the camera focus (play_noises: each blow by its weapon as it lands,
## shots loosed and landing), sim events the gate hits, the gate break and the calls (play_events), plus a distant-battle loop that never drops below LOOP_FLOOR_DB while the battle runs (silent in deployment
## and pause) and swells with the hits per second heard, an order horn and the result
## stings. Players are pooled (MAX_VOICES one-shots, PRIORITY_VOICES for the crashes of a gate, tower or wall, one loop, one
## sting, the horn and a cue player); none is created while playing. Every battle sound plays on the SFX bus (owner 2026-12-22); only the tracks (UiSound) are Music.
## Sounds are not positional: a hit is heard or not by its distance to the camera focus (HEAR_RADIUS).

const MAX_VOICES := 16
const PRIORITY_VOICES := 2 # their own players: a melee clash can never cut a gate_break off
const HEAR_RADIUS := 60.0 # metres from the camera focus
## The one-shot pools and how many takes each has (<pool>_1.ogg ...): what a weapon sounds like (GameData.blow_of), what it
## strikes, what looses a missile and what it lands with (GameData.MISSILES). A blow lands SOUND_LEAD (rust/src/men.rs) into its clip.
const CLIPS := {
	sword = 6, cut = 4, axe = 3, club = 6, spear = 3, claw = 3, smash = 3, shield = 4,
	bow = 4, crossbow = 3, throw = 3, catapult = 2, arrow_hit = 4, boulder = 2, hex = 3, hex_hit = 2, charge_hit = 2,
	musket = 4, volley = 2, blast = 3, pistol = 2, cannon = 3, mortar_shot = 2, many_barrels = 2, ram_hit = 2, venom_spit = 2, web_shot = 1,
	# creatures and machines (GameData.VOICES)
	death = 9, death_woman = 2, # the cries of men and women: one file for all of them was heard as one (note 185)
	hound = 2, hound_die = 3, cat = 2, cat_die = 3, boar = 2, boar_die = 3, ape = 2, ape_die = 3, giant = 2, giant_die = 3, bone_giant = 2, spider = 2, spider_die = 3,
	snake = 3, snake_die = 4, serpent = 2, horror = 2, horror_die = 3, fiend = 2, fiend_die = 3, bones_die = 4, horned = 2, horned_die = 4, horse_die = 4, machine_break = 2, boiler_burst = 1,
	# the heroes' skills and spells (GameData.ABILITIES sound)
	fire_throw = 1, embers = 1, bolt = 1, lightning = 1, frost = 1, tentacles = 1, thorns = 1, gale = 1, light = 1, ward = 1, bash = 1, whirl = 1, arrow_rain = 1, challenge = 1,
}
const SHIELD_SHARE := 0.4 # of the blows at a man with a shield are taken on it
const CUT_SHARE := 0.4 # of the blades at a man in little armour go into flesh
const FIRST_DB := 5.0 # a noise marked `first` (a charge that lands) is louder, and is heard before the blows round it
const CRY_SHARE := 0.3 # of a creature's blows come with its voice (GameData.VOICES cry) ...
const CRY_GAP := 0.35 # ... but one kind cries at most this often, s
const POOL_GAP := 0.05 # seconds between two clips of one pool
const FAR_DB := 14.0 # softer at HEAR_RADIUS than at the camera
const ZOOM_FAR := 0.35 # metres farther per metre the camera is up
const LOOP_FULL_HPS := 30.0 # hits per second heard at which the loop is at full volume
const LOOP_SILENT_DB := -60.0
const LOOP_FLOOR_DB := -26.0 # the quiet battle bed under everything while the battle runs
const LOOP_FULL_DB := -8.0
const LOOP_SMOOTH := 1.5 # seconds the heard hit rate is averaged over
const LOOP_FADE := 0.4 # seconds the bed takes to cover its whole range: no jump (a click) on pause or at the end
const HIT_DB := -8.0
## The crowd beds (phase 10 Part 6): loops that swell with the men fighting hand to hand and the horses riding near the
## camera, and with every other kind of creature and machine that moves faster than `speed` m/s (GameData.VOICES bed, note 162). `full` = the men (weighted by their distance, crowd()) at which the bed is at its `db`.
const BEDS := {
	melee = { clip = "melee_loop", full = 90.0, db = -9.0 },
	hooves = { clip = "hooves_loop", full = 30.0, db = -10.0 },
	paws = { clip = "paws_loop", full = 25.0, db = -12.0, speed = 3.0 },
	spider = { clip = "spider_loop", full = 20.0, db = -11.0, speed = 1.0 },
	snake = { clip = "snake_loop", full = 40.0, db = -13.0, speed = 1.0 },
	giant = { clip = "giant_loop", full = 3.0, db = -10.0, speed = 0.8 },
	wheels = { clip = "wheels_loop", full = 4.0, db = -11.0, speed = 0.5 },
	engine = { clip = "engine_loop", full = 2.0, db = -12.0, speed = -1.0 }, # its boiler works while it stands too
}
const BED_REACH := 150.0 # metres from the camera itself (zoom counts) at which a man is not heard any more
const CROWD_ALL := 600 # units up to which every man is counted (crowd)
const BED_EVERY := 0.25 # seconds between two counts of the crowd
const BED_FADE := 40.0 # dB per second
const RIDE_SPEED := 4.0 # m/s: a slower horse makes no bed
const WIND_DB := -22.0
const WEATHER_DB := -14.0 # a weather loop (GameData.WEATHER look.loops) on the SFX bus, so the SFX volume setting rules it
const THUNDER_DB := -6.0
## Seconds before a clip of the same key sounds again: a rout or a death comes once per man, the ear needs one voice.
const CALL_GAP := { rout_horn = 3.0, rally_horn = 3.0, spell = 0.5, heal = 0.5, raise = 1.0, feast = 0.8, death = 0.25, crumble = 0.25, charge = 2.0, war_cry = 2.0 }

const SPELL_CLIP := { heal = "heal", buff = "ward_1", curse = "hex_2", area = "fire_throw_1", summon = "raise" } # by the spell's kind (note 111)

var running := true # false in deployment and pause (set by Battle): the loop is silent
var _camera: CameraRig
var _voices: Array[AudioStreamPlayer] = []
var _next := 0
var _taken := { } # pool -> the clip of it played last
var _prio: Array[AudioStreamPlayer] = []
var _prio_next := 0
var _cue: AudioStreamPlayer # the run / halt / ability cues, apart from the horn
var _loop: AudioStreamPlayer
var _horn: AudioStreamPlayer
var _sting: AudioStreamPlayer
var _call: AudioStreamPlayer # the rout and rally horns and the war cry: one at a time, apart from every other voice
var _magic: AudioStreamPlayer # spell, heal and raise
var _weather: Array[AudioStreamPlayer] = [] # the weather's loops, made by set_weather
var _thunder: AudioStreamPlayer
var _beds := { } # BEDS key -> its player
var _bed_db := { } # and the volume it moves to
var _bed_wait := 0.0
var _wind: AudioStreamPlayer # the open-field wind bed under the battle loop (Music bus)
var _clock := 0.0
var _last := { } # clip key -> clock of its last play, for CALL_GAP
var _streams := { }
var _rate := 0.0 # smoothed heard hits per second
var _heard := 0 # hits heard since the last _process
var _rng := RandomNumberGenerator.new()


## The noises the person hears: within HEAR_RADIUS of `focus`, a landed charge before the rest, then nearest first, at most MAX_VOICES.
static func pick(noises: Array[Dictionary], focus: Vector2) -> Array[Dictionary]:
	var out := noises.filter(func(n: Dictionary) -> bool: return n.at.distance_to(focus) <= HEAR_RADIUS)
	out.sort_custom(
		func(a: Dictionary, b: Dictionary) -> bool:
			if a.has("first") != b.has("first"):
				return a.has("first")
			return a.at.distance_squared_to(focus) < b.at.distance_squared_to(focus),
	)
	out.resize(mini(out.size(), MAX_VOICES))
	return out


## The CLIPS pool of a blow of `by` on `on`: the weapon's own, but wood when a shield (or a wall) takes it, and a cut
## when a blade finds a man in little armour. `roll` (0 to 1) picks between them.
static func blow_pool(by: String, on: String, roll: float) -> String:
	var kind := GameData.blow_of(by)
	var foe: Dictionary = GameData.UNITS[on]
	if kind in ["smash", "ram_hit"]:
		return kind
	if foe.get("structure", false) or (foe.get("shield", false) and roll < SHIELD_SHARE):
		return "shield"
	if kind in ["sword", "axe"] and foe.get("armour", 0) <= 1 and roll > 1.0 - CUT_SHARE:
		return "cut"
	return kind


func setup(camera: CameraRig) -> void:
	_camera = camera
	_rng.seed = 1
	for i in MAX_VOICES:
		_voices.append(_player(HIT_DB))
	for i in PRIORITY_VOICES:
		_prio.append(_player(HIT_DB))
	_loop = _player(LOOP_SILENT_DB)
	_horn = _player(-6.0)
	_cue = _player(-8.0)
	_sting = _player(-4.0)
	_call = _player(-6.0)
	_magic = _player(-8.0)
	_wind = _player(WIND_DB)
	_loop.stream = _stream("battle_loop")
	if _loop.stream is AudioStreamOggVorbis:
		_loop.stream.loop = true
	_horn.stream = _stream("order_horn")
	_wind.stream = _stream("wind")
	if _wind.stream is AudioStreamOggVorbis:
		_wind.stream.loop = true
	_loop.play()
	_wind.play()
	for key: String in BEDS:
		var p := _player(LOOP_SILENT_DB)
		p.stream = _stream(BEDS[key].clip)
		if p.stream is AudioStreamOggVorbis:
			p.stream.loop = true
		p.play()
		_beds[key] = p
		_bed_db[key] = LOOP_SILENT_DB


## The weather's sound under the battle: one looping player per clip of GameData.WEATHER[kind].look.loops (none when clear or fog).
func set_weather(kind: String) -> void:
	for p in _weather:
		p.queue_free()
	_weather.clear()
	for key: String in GameData.weather(kind).get("look", { }).get("loops", []):
		var p := _player(WEATHER_DB)
		p.stream = _stream(key)
		if p.stream is AudioStreamOggVorbis:
			p.stream.loop = true
		p.play()
		_weather.append(p)
	if _thunder == null:
		_thunder = _player(THUNDER_DB)
		_thunder.stream = _stream("thunder")


## The thunder clip (WeatherFx.thunder), heard everywhere on the field.
func thunder() -> void:
	if _thunder != null and running:
		_thunder.play()


## The clips of the weather loops now playing, for tests.
func weather_loops() -> Array[String]:
	var out: Array[String] = []
	for p in _weather:
		out.append(p.stream.resource_path.get_file().get_basename())
	return out


## Counts the hits for the loop and plays the gate and the calls; call after each sim step with `sim.events`.
func play_events(events: Array[Dictionary], sim: BattleSim) -> void:
	if _camera == null:
		return
	for e in events:
		if e.get("kind", "") == "hit" and _in_range(e, sim):
			_heard += 1
		else:
			_event_sound(e, sim)
	var struck := false
	for e in events: # heard wherever the camera is: the battering is the siege's sound
		if e.get("kind", "") in ["gate_break", "tower_break", "wall_break"]:
			_play("gate_break", true)
		elif e.get("kind", "") in ["gate_hit", "ladder_fall", "ladder_up"] and not struck: # wood on wood or stone
			struck = true
			_play("gate_hit")


## Plays what pick() chose of BattleView.noises; call after each view sync. Farther is softer. A clip of a pool waits POOL_GAP
## for the last one of it (many men strike in one frame), and no playing voice is cut off: with all busy a noise is lost.
func play_noises(noises: Array[Dictionary], sim: BattleSim) -> void:
	if _camera == null or noises.is_empty():
		return
	for n in pick(noises, _camera.focus):
		var pool: String = n.clip if n.has("clip") else blow_pool(sim.units[n.by].key, sim.units[n.on].key, _rng.randf())
		if _clock - _last.get(pool, -99.0) < POOL_GAP:
			continue
		var free := _voices.filter(func(p: AudioStreamPlayer) -> bool: return not p.playing)
		if free.is_empty():
			return
		_last[pool] = _clock
		var far := Vector2(n.at.distance_to(_camera.focus), _camera.distance * ZOOM_FAR).length()
		var p: AudioStreamPlayer = free[0]
		p.stream = _stream(_take(pool))
		p.pitch_scale = _rng.randf_range(0.92, 1.08)
		p.volume_db = HIT_DB - FAR_DB * clampf(far / HEAR_RADIUS, 0.0, 1.0) + (FIRST_DB if n.has("first") else 0.0)
		p.play()
		var cry: String = GameData.voice_of(sim.units[n.by].key).get("cry", "") if n.has("by") else ""
		if cry != "" and free.size() > 1 and _rng.randf() < CRY_SHARE and _clock - _last.get(cry, -99.0) >= CRY_GAP:
			_last[cry] = _clock
			var v: AudioStreamPlayer = free[1]
			v.stream = _stream(_take(cry))
			v.pitch_scale = _rng.randf_range(0.9, 1.1)
			v.volume_db = p.volume_db
			v.play()


## One take of a pool of CLIPS, by lot; any other name is a clip of its own.
func _take(pool: String) -> String:
	if not CLIPS.has(pool):
		return pool
	var n: int = CLIPS[pool]
	var k := _rng.randi_range(1, n)
	if n > 1 and k == _taken.get(pool, 0): # never the same one twice running
		k = k % n + 1
	_taken[pool] = k
	return "%s_%d" % [pool, k]


## The clips of the other sim events, heard like a hit (near the camera focus) and not too often (CALL_GAP): a rout or a
## rally sounds a horn, a death or a crumble a short cry or clatter, a spell its kind (a heal its own chime), raise the grave.
func _event_sound(e: Dictionary, sim: BattleSim) -> void:
	var key := ""
	var player := _call
	match e.get("kind", ""):
		"rout":
			key = "rout_horn"
		"rally":
			key = "rally_horn"
		"death":
			key = GameData.voice_of(sim.units[e.id].key).die if e.get("id", -1) >= 0 and e.id < sim.units.size() else "death"
		"crumble":
			key = "crumble"
		"spell":
			var sp: Dictionary = GameData.SPELLS.get(e.get("spell", ""), { })
			key = "spell" if sp.get("craft", false) and sp.kind != "heal" else SPELL_CLIP.get(sp.get("kind", ""), "spell")
			player = _magic
		"feast":
			key = "feast"
		"raise":
			key = "raise"
			player = _magic
		_:
			return
	if _camera == null or not _event_heard(e, sim) or _clock - _last.get(key, -99.0) < CALL_GAP.get(key, 0.25 if e.kind == "death" else 0.5):
		return
	_last[key] = _clock
	if e.kind in ["death", "crumble"]:
		_play(_take(key))
		return
	player.stream = _stream(key)
	player.pitch_scale = _rng.randf_range(0.95, 1.05)
	player.play()


func _event_heard(e: Dictionary, sim: BattleSim) -> bool:
	var at: Variant = e.get("at", null)
	if at == null:
		var id: int = e.get("id", -1)
		if id < 0 or id >= sim.units.size():
			return false
		at = sim.units[id].pos
	return (at as Vector2).distance_to(_camera.focus) <= HEAR_RADIUS


## Stops every player and drops its stream, so no playback handle outlives the node (they leaked at exit).
func _exit_tree() -> void:
	for p in get_children():
		if p is AudioStreamPlayer:
			p.stop()
			p.stream = null
	_streams.clear()


## The order horn. `cue` says which order it was: "run" and "halt" sound the horn on the cue player at another
## pitch, "ability" the war cry and "charge" the hooves and shouts of a charge (cavalry; the computer's charges are not
## cued), anything else the plain horn.
const TAP_GAP := 0.4
var _tapped := -1.0
const CUE_PITCH := { run = 1.3, halt = 0.75 }
const CUE_CLIP := { ability = "war_cry", charge = "charge" }


## `quiet`: before the battle, where a soft drum tap answers instead of the horn, once in TAP_GAP seconds at most (owner note 112).
func order_given(cue := "", quiet := false) -> void:
	if _horn == null:
		return
	if quiet:
		var now := Time.get_ticks_msec() / 1000.0
		if now - _tapped >= TAP_GAP:
			_tapped = now
			_cue.stream = _stream("drum_tap_%d" % _rng.randi_range(1, 3))
			_cue.pitch_scale = 1.0
			_cue.play()
		return
	if CUE_CLIP.has(cue):
		if _clock - _last.get(CUE_CLIP[cue], -99.0) >= CALL_GAP[CUE_CLIP[cue]]:
			_last[CUE_CLIP[cue]] = _clock
			_cue.stream = _stream(CUE_CLIP[cue])
			_cue.pitch_scale = 1.0
			_cue.play()
		return
	if CUE_PITCH.has(cue):
		_cue.stream = _stream("order_horn")
		_cue.pitch_scale = CUE_PITCH[cue]
		_cue.play()
	else:
		_horn.play()


func victory() -> void:
	_sting_play("victory")


func defeat() -> void:
	_sting_play("defeat")


## What each of BEDS has near the camera: the men heard fighting hand to hand, the horses, creatures and carts heard moving, each weighted from 1 at the camera to 0 at BED_REACH.
static func crowd(sim: BattleSim, focus: Vector2, zoom: float) -> Dictionary:
	var out := { }
	for key: String in BEDS:
		out[key] = 0.0
	var by := 1 if sim.units.size() < CROWD_ALL else 3 # in a big battle every third man speaks for three: nobody hears the difference (note 168)
	for i in range(0, sim.units.size(), by):
		var u := sim.units[i]
		if u.dead or u.structure:
			continue
		var fights := not u.ranged and u.cooldown > 0.0
		var bed: String = GameData.voice_of(u.key).get("bed", "")
		if bed != "" and u.speed_now <= BEDS[bed].get("speed", RIDE_SPEED):
			bed = ""
		if not fights and bed == "":
			continue
		var w := maxf(0.0, 1.0 - Vector2(u.pos.distance_to(focus), zoom).length() / BED_REACH) * by
		if fights:
			out.melee += w
		if bed != "":
			out[bed] += w
	return out


## Counts the crowd every BED_EVERY seconds and sets the volume each bed moves to; call once a frame.
func hear_crowd(sim: BattleSim, delta: float) -> void:
	_bed_wait -= delta
	if _bed_wait > 0.0 or _camera == null:
		return
	_bed_wait = BED_EVERY
	var heard := crowd(sim, _camera.focus, _camera.distance)
	for key: String in BEDS:
		var share := clampf(heard[key] / BEDS[key].full, 0.0, 1.0)
		_bed_db[key] = BEDS[key].db + linear_to_db(sqrt(share)) if share > 0.001 else LOOP_SILENT_DB


## Current volume of the battle loop in dB (tests, tuning).
func loop_volume_db() -> float:
	return _loop.volume_db


func _process(delta: float) -> void:
	tick(delta)


## Moves the loop volume toward the hits per second heard since the last tick.
func tick(delta: float) -> void:
	if _loop == null:
		return
	var k := 1.0 - exp(-delta / LOOP_SMOOTH)
	_rate = lerpf(_rate, _heard / maxf(delta, 0.001), k)
	_heard = 0
	var swell := clampf(_rate / LOOP_FULL_HPS, 0.0, 1.0)
	var target := lerpf(LOOP_FLOOR_DB, LOOP_FULL_DB, swell) if running else LOOP_SILENT_DB
	_clock += delta
	_wind.volume_db = WIND_DB if running else LOOP_SILENT_DB
	for p in _weather:
		p.volume_db = WEATHER_DB if running else LOOP_SILENT_DB
	for key: String in _beds:
		_beds[key].volume_db = move_toward(_beds[key].volume_db, _bed_db[key] if running else LOOP_SILENT_DB, BED_FADE * delta)
	_loop.volume_db = move_toward(_loop.volume_db, target, (LOOP_FULL_DB - LOOP_SILENT_DB) / LOOP_FADE * delta)


func _in_range(e: Dictionary, sim: BattleSim) -> bool:
	var at: Variant = e.get("pos", null)
	if at == null:
		var id: int = e.get("target", -1)
		if id < 0 or id >= sim.units.size():
			return false
		at = sim.units[id].pos
	return (at as Vector2).distance_to(_camera.focus) <= HEAR_RADIUS


func _play(key: String, priority := false) -> void:
	var p: AudioStreamPlayer
	if priority:
		p = _prio[_prio_next]
		_prio_next = (_prio_next + 1) % _prio.size()
	else:
		p = _voices[_next]
		_next = (_next + 1) % _voices.size()
		p.volume_db = HIT_DB
	p.stream = _stream(key)
	p.pitch_scale = _rng.randf_range(0.92, 1.08)
	p.play()


func _sting_play(key: String) -> void:
	_sting.stream = _stream(key)
	_sting.play()


func _stream(key: String) -> AudioStream:
	if not _streams.has(key):
		_streams[key] = load(Sounds.path(key))
	return _streams[key]


func _player(db: float) -> AudioStreamPlayer:
	Settings.ensure_buses()
	var p := AudioStreamPlayer.new()
	p.volume_db = db
	p.bus = "SFX"
	add_child(p)
	return p
