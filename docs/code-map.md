# Code map

What each file and system does. Moved from `CLAUDE.md` on 2026-12-22; the rules stay there.

- `data/game_data.gd` (`GameData`): every balance number (unit stats, the troop classes `CLASSES` (name, `place`
  front / back / flank / rear, follow offset, siege `post`, `walls`, `climbs`; `GROUPS`, `GROUP_NAMES`,
  `DEFAULT_POSTS`, `WALL_GROUPS`, `STAIR_GROUPS`, `CLIMB_GROUPS` are built from it, `class_of_place`, `place_of`,
  ), class counters `BEATS` (a list per class), timed effects `EFFECTS` (time, attack_speed, dmg, dmg_taken, armour, speed, reach, morale_loss), spells `SPELLS` (kind heal / buff / area / curse, targets, radius, effect, friendly, morale, colour, `ai_dps`, desc; a mage's unit block names its `spell`, its `dmg` is the power; `SPELL_WAIT`) and hero abilities `ABILITIES` (name, icon, radius, wait, effect, desc; the hero block's `abilities` lists them; `effect_product` / `effect_sum`, `abilities_of`, `hero_abilities`), charge, terrain with its help `desc`, factions, wall-top, towers, siege posts, deployment zones, field arena scale and time limit, unit `recruit` / `upkeep` / `armour` / `pierce`, `armour_factor`; a troop block's `cls`, `sub` (subclass), `tier`, `next` (promotion choices, a list), `up` (one promotion's price), `batch`, traits `brace` / `shield` / `vs`, siege fields `engine` / `breaks_walls` / `gate_mult` / `ladder_work` / `ranged_in`; `FACTIONS[].recruits` lists what each faction hires; `FACTIONS[].town_style` names the faction's town kit folder, `GameData.town_style(kind)`, "" = the Humans' base kit). `data/campaign_data.gd` (`CampaignData`:
  buildings with `place` / `income` / `support` / `armour` lists, upkeep and desertion numbers, the map, start state, the computer's turn `AI`, gate repair, save version) and `data/city_layouts.gd`
  (`CityLayouts`: village, town, city; walls on all four sides, `gates` 1 / 2 / 3, `towers` and `ladders` as (side, metres along it), rows of houses filled in by `_filled`, `places` for the buildings on even metres, `DEFAULT_STANDING`; `side_at` / `OUT`: which side a point belongs to and which way is out, `arena`: the square field round the town). Change balance only in `data/`.
- Factions (phase 8): `CampaignData.buildings_of(kind)` / `building(kind, key)`
  (the base `BUILDINGS` with `FACTION_BUILDINGS[kind]` laid over; `promotes_key`), `CampaignData.ECONOMY` / `economy(kind)`
  (the rules a faction runs: food, bones, ...), `CampaignData.AI_LEVELS` / `ai_level` (difficulty = decision knobs only,
  never resources; `state.difficulty`, carried to battles as the side's `ai_level`, `SideAI.knobs`; Hard's knobs `scout` (a captain who only explores: `CampaignAI._hire_scout`, `explore`), `gather`,
  `threat_odds`, `reserve`, `weak_bias`, `person_bias`, `men_first`, `wedge`, `clump`, `ability_bands`, test `test_hard_ai.gd`, measured by `tests/ai_skill.gd`;
  auto-resolve counts fear with `CampaignData.AUTO_FEAR`), `Campaign.setup(seed,
  size, plan, difficulty)` (one plan entry per faction: kind, controller human / ai / absent, hero), `game/new_campaign.gd` (cards, `about` page, the drawn map of `ui/map_preview.gd`)
  (a row per faction, hero type, difficulty).
- The Dead (phase 8 Part 2): `ECONOMY.dead` switches `bones` and `binding` (no
  food, upkeep or desertion). Bones: `state.factions[i].bones`, a troop's `bones` price beside its gold, the fallen of a
  battle (`CampaignData.BONES_PER_MAN`), the graveyard's `bones_income`; `Campaign.bones` / `bone_price` / `binding`
  (the `binding` lists of the Dead keep and graveyard) / `bound` (men in regiments, heroes not counted); `refill` pays
  bones too. `Campaign._take_city` (every change of owner) tears down buildings the new owner's set lacks. In battle a
  unit's `fear` (morale loss to living foes within `GameData.FEAR_RADIUS`, `_fear_step`; `undead` and `fear_immune` are
  spared) and `raise = {radius, max}` (a man who falls near it rises after `RAISE_DELAY`, climbing for `RISE_TIME` (`SimUnit.rise`, clip `rise`, `UnitRenderer._sink_body`), with `RAISE_CHANCE` as the
  side's `raise_key`, `_raise_fallen`, `raise` events; the winner keeps them as a regiment). Dead tier 3 and a second
  promotion per line, the `bone_catapult` engine.
- The Cult's converts (phase 8 Part 4): `ECONOMY.cult` switches `converts`
  (`convert_unit` zealot). A won battle gives `CONVERT_SHARE` of the beaten living men (`Campaign.convert_worth`: no
  `breaks = "crumble"`, no `summoned`, no `engine`), a taken town `CONVERT_TOWN[size]`; the pool `state.factions[i].converts`,
  `converts_of`, `place_converts({army = id} | {city = i}, n)` (full regiments only, the rest waits; an army only near an own
  town, `own_town_near`, never in foe land or a besieged town). Buildings `FACTION_BUILDINGS.cult` (pyre yard, penitent hall,
  temple, martyr works; town pictures are stand-ins of their role). Heroes' effects `spell_power` / `summon_max`
  (`BattleSim.spawn`, `_cast_summon`; auto-resolve does not read them). Computer: `CampaignAI.place_converts` first every turn.
  Screens: `Converts n` in the top bars, Place converts plates on the map panel and the garrison panel, a help page.
- `data/regiments.gd` (`Regiments`, phase E): a band is a regiment. `size_of(key)` (a troop's full size: `GameData.CLASSES[cls].regiment`, overridden by a unit's `regiment`; the hero and structures count 1), `split`, `from_counts`, `counts`, `men`, `take_losses`, `losses_of`, `fit(regs, cap)` (what takes the field and what waits). Campaign armies and garrisons hold `{id, key, men}` lists.
- The Beasts horde (phase 8 Part 3): `ECONOMY.beasts` switches `horde` (no towns:
  every army carries its own camp) and `meat` (no food). Camp: an army's `camp` (buildings, growth, level, `encamped`,
  `building`), `Campaign.is_horde` / `camp_of` / `encamp` / `can_build_camp` / `start_build_camp` / `can_recruit_camp` /
  `recruit_camp`, growth `CampaignData.CAMP_GROWTH` / `CAMP_LEVELS`, `camp_core` (the Den). Plunder: `raid` (an army within
  `RAID_REACH` of a foe town, the nearest one (`foe_town_near`; the map marks the land, `MapView.show_raid`, `MapScreen._raid_towns`): `RAID_GOLD`, `RAID_MEAT`, `RAID_INCOME_CUT`), `in_foe_land`, a beaten town is `_burn`ed to a
  neutral ruin (`BURN_SHARE`, `BURN_MEAT`; `_claim` for town factions), meat `state.factions[i].meat`, `meat`, `_eat`
  (`HORDE_EAT` outside foe land, `HORDE_STARVE` when short). Computer: `CampaignAI._horde_turn` (encamp, build, recruit,
  raid only seen towns, burn, go to foe land when meat is below `HORDE_MEAT_LOW`). Screens: `city_screen.gd` opens on a
  camp (`CampaignScene.show_camp`), the map panel's Encamp / Raid / Open camp plates, tents and a totem on the map. Sieges:
  the Horned Colossus on gates, the `rock_thrower` engine.
- Heroes and camps (phase D Part 2): data `GameData.HERO_SKILLS`, `GameData.ITEMS`, hero
  type blocks (`cls = "hero"`, the faction's `heroes` list), `CampaignData.HERO_*`, `CAMPS`, `CAMP_*`, `AI.camp_worth` /
  `hire_weights`. `campaign/heroes.gd` (`Heroes`: `new_record`, `effect`, `level_for`, `offer`, `wear`, `value`); an army's
  `champion` record (type, name, xp, level, pending, skills, gear, pack); in `campaign.gd`: `hire_offer`,
  `raise_army(city, type)`, `dismiss_hero`, `hero_escape`, `level_offer` / `choose_skill`, `equip` / `unequip`, camps
  (`state.camps`, `camp_at`, `known_camp` / `camp_seen`, a camp battle and its loot `_camp_loot`, `beaten_by`; a treasure is a camp without regiments, taken in `_walk`; side roads: the camp's `trail` in the map, `MapGen._trail_town`, `MapGrid.ways`); camps
  placed by `MapGen` (`_guard_pool`). A side's `bonus` / `abilities` in `BattleSetup` carry the hero into battle and
  `AutoResolve` (`side_strength`: the square law; a walled defender's times `_approach`, the men lost under the walls until
  the gate breaks or the ladders are up, numbers `CampaignData.AUTO_SIEGE`). The computer: `CampaignAI.pick_hire`, `pick_skill`, `equip`, camps in its targets (`camp_odds`).
  How a hero looks (note 175): `view/hero_look.gd` (`HeroLook`: `pieces(rec)` names the pieces, `mesh(rec)` puts them together, `clips(rec)` the clips by weapon and stance, `figure` / `pose` for one
  figure alone), pieces from `tools/blender/hero_looks.py` (`LOOKS`: a block for each hero) in `assets/models/<faction>/<key>_look.glb`; a hero without that file is drawn as his type. Into battle:
  `BattleSetup` side key `champion`, `SimSide.champion`, `UnitRenderer.champions`; onto the map: the army dictionary's `look`. Tests: `test_hero_look.gd`.
  Screens: `ui/hero_panel.gd` (`HeroPanel`: slots round the hero, pack, level, xp, his own battle numbers (`UnitStats.hero_numbers` by `BattleSim.strengthen`, as at spawn; an item pointed at shows its change), effects as symbol and number, skills, traits), `ui/hero_stage.gd` (`HeroStage`: the hero in 3D on a stone; drag turns
  him, a click plays his blow), `ui/level_up_panel.gd`
  (`LevelUpPanel`), the hire choice in `city_screen.gd`, the camp panel in `map_screen.gd`, camps on the 3D map
  (`MapView.set_camps`). Battle controls (Task 9): Alt / Shift / Ctrl + right button orders (`BattleSim.move_route`,
  `face`), groups start empty (Ctrl + N), Space never moves the camera, double click centres it.
- A landed charge: `BattleView._charge_blow` counts the charge blows of a regiment, shows the mark on its banner and adds the noise `charge_hit` with `first`, which `BattleAudio` plays louder and before the blows round it.
- Faults of battlefields: `tests/battlefield_check.gd` makes them as the quick battle does (`Presets.built`) and counts them (`FIELDCHECK` lines); `tests/test_battlefields.gd` plants each fault to prove the check finds it.
- Faults of generated maps: `tests/map_check.gd` counts them (double roads, road cells no link uses, dead ends; `--show` prints the place), `tests/test_map_grid.gd` runs the same count.
- Living map (phase D): `campaign/map_grid.gd` (`MapGrid`: the map as square cells of
  `CampaignData.MAP_CELL`, ground kind and flags road / river / bridge / ford / town per cell, built from the map Dictionary
  every time (never saved); `path` (A*, ground `MAP_TERRAIN` costs, held cells, unknown cells priced as plain for the
  computer), `circle`, `rivers` in order), `campaign/fog.gd` (`Fog.sight`), and in `campaign.gd`: movement points
  (`ARMY_POINTS`), `plan` / `move_army` / `move_to_node` / `take_moves`, held ground round armies (`JOIN_REACH`),
  `attack_army` (an army follows a foe army and attacks; who joins), the battle ground from the cell, `move_log`, and the
  fog: `update_sight`, `in_sight`, `sees_cell`, `has_seen`, `sees_army`, `known_city` / `city_seen` (a town as last seen:
  owner, size, garrison, wall, towers, gate, armour) and `state.last_seen` / `army_seen`. The computer (`campaign_ai.gd`)
  reads foes only through these and explores unseen land (`explore`, `AI_MEMORY`, `AI_EXPLORE_COST`). The 3D map:
  `view/map_view.gd` (`MapView`: terrain mesh, river ribbons, one stone bridge for each crossing of a road (`bridges`, `_find_bridges`, `_deck_height`; `ground_height_at` answers with the deck, `spot(cell)` says where an army on a river cell stands), fords, trees, towns (`set_towns` entries carry the owner's `style`: the keep comes from `assets/models/city/<style>/`), armies, path and reach marks,
  `pick`, `walk`) with `map_terrain.gdshader` (reads two pictures made once by `MapView`: `_kinds_image`, the share of hills, forest and marsh, and `_roads_image`, roads as line segments, `ROAD_TEXELS` to a cell), `map_prop.gdshader` and the fog `map_fog.gdshaderinc`.
  The regions of a generated map: `campaign/map_land.gd` (`MapLand.lay` puts the kinds down, `passes` cuts ways through mountains by `MapGrid.carve`, `lift` raises hills and mountains); `MapGrid._generated` calls it when the map
  has `land`. `Campaign._in_view` hides an army in a jungle.
  What lies round a field: `Campaign.battle_place(cell, from)` (quick battles `Presets.some_place`) puts `road`, `town` and `peaks` into the setup's `land`; `view/field_ways.gd` (`FieldWays`) lays the road and the plots as two pictures for
  `ground.gdshader` and says where nothing may grow (`is_free`); `BattleLand.town_place` and `_peak_at` make the land beyond; `BattleView._build_town_beyond` draws the town with `CityView`. The map's plots: `MapView._plots_image`.
  A battle's ground: `BattleSetup.lay_ground(rng, g)` for a field battle (river or `add_pass`, features, heights), used by `Campaign.battle_setup`, `Presets.built` and the auto-resolve check. Pieces `river` and `cliff` in `blocks` are
  land, not buildings (`BattleLand.natural`).
  The height of a battlefield: `sim/battle_land.gd` (`BattleSim.land`: `at(p)`, `slope(p)`, `lines`), from `BattleSetup.land` (empty = flat but for hills). `BattleView._land_mesh` draws it with the same triangles, its UVs saying how deep in a
  hill, wood or marsh a place lies (`ground.gdshader`, `land`); `land_tilt` lays rings, marks and engines on it; the rules (`GameData.SLOPE`) read it in `BattleSim._stand`, `_set_mods` and `Combat.above`, `downhill`; `CameraRig.ground_point` walks its ray to the land.
  Both maps share one look: `view/land_look.gd` (`LandLook`: `atmosphere()` = sun, fill light, sky, tone mapping; the tree shapes, plain ones with `far` for the campaign map; the ground `noise()`)
  and `view/land.gdshaderinc` (the ground's colours). Each view keeps its own haze (`FOG_DENSITY`) and shadow distance; `apply_graphics` switches shadows on both.
- `campaign/`: the campaign rules as plain objects, no drawing. `campaign_state.gd` (everything a campaign is, to and
  from a Dictionary; armies' `regiments` and cities' `garrison_regiments` are lists of `{id, key, men}`, `new_regiments`,
  `next_regiment`; `migrate_regiments` converts saves of version 6 and older), `campaign.gd` (upkeep / support / feed / desertion, `free_places` / `place_of` (read only) / `standing_in` / `assign_places`, `armour` (the smithy), city actions incl. `raise_army` (limit `army_limit`, leader names `CampaignData.CAPTAIN_NAMES`), `recruit` (one full regiment), `transfer(army, rid, to_army)` and `promote(city, rid, to)` by regiment id (a target of tier t needs barracks t), `batch` (the army builder's only), `ladder_men`, `can_assault` (ladders, or a ram with men beside it), map movement, turn loop, battle hand-over), `auto_resolve.gd`,
  `campaign_ai.gd` (a computer faction's turn; `economy`: build by `_wanted` / `_needed` from the data fields, then hire; `muster`: the city a faction gathers in, builds its hiring buildings in and hires in first; mage and ram caps, `promote` into the thinnest choice; `best_target`), `save_game.gd` (slots, version check).
- `sim/`: the battle rules on a flat 2D plane, no drawing. `battle_sim.gd` (fixed 30 Hz step, deterministic from
  the seed; morale, rout (it spreads to allies near, `MORALE.ally_rout*`), rally and the end-of-battle rule in field battles without waves (`morale_on`), band shapes
  `set_shape`, the river strip with its crossings, `_ladder_columns`: a Charge sends columns of at most
  `AI_LADDER_COLUMN` to each ladder, waiting in file `LADDER_QUEUE_GAP` apart, the rest to the gate; person and computer alike), `_cast`: a mage's spell every attack_time (`_cast_heal` / `_cast_buff` / `_cast_area` / `_cast_curse`, `spell` events; a healer or support mage under Charge `_follow_fight`s), towers with hit points (`BattleSetup.tower_hp`; a broken one stops shooting, `tower_break` event) and the Mangonel's `_engine_mark` (the nearest tower, then the wall section nearest it, then the gate; under Charge it stands at `STOP_AT` x reach, person and computer alike); wall sections (`BattleSetup.sections`, `CityLayouts.section_rects`) are structure units, a broken one is a breach (`_breach`, `breaches`, `town_shut()`: gate standing and no breach; men on it `_fall`, a ladder on it is `ladder_down`), `sim_unit.gd` (`fx` live effects, cached `fx_*` multipliers from `refresh_fx`), `sim_side.gd` (`plan`: the computer's field plan
  state; `ability_waits`), `combat.gd` (damage rules incl. flank and rear hits, shape protection, armour, effect multipliers; `BattleSim.apply_effect` / `_fx_step` / `_fx_units` / `ability_wait(side, k)`), `formations.gd` (line, shield wall,
  spear wall, wedge: `GameData.SHAPES`, who takes which: `GameData.takes_shape`, a block's `forms`), `side_ai.gd` (the computer side, standing classes by their `place` (`BattleSim.place_ids`, `_hold_back`; odds `power` count a mage by its spell's `ai_dps`): field plan `_field` with stances hold / advance / engage / charge, the
  riders' wing point `_wing_point`, the river plan `_river` hold / force; a target band per regiment `_aim` (`BattleSim.attack`) in engage, charge,
  the flank charge and a river crossing; spear bands turn to face riders `_brace`; siege plans (the attacker charges, `BattleSim._ladder_columns` splits it)
  and the defender's ladder help), `battle_setup.gd` /
  `battle_result.gd` (what goes into and comes out of a battle; side `smithy`; `add_city` builds a siege, `standing` says which buildings stand on which place, `add_river` a river with a
  bridge and a ford, `holder` the side that waits), `nav_grid.gd` (blocked ground, paths).
- Regiments in the sim (phase E): a band is a regiment, made once at spawn (`BattleSim._new_band`), with an anchor, facing, width, ranks, `morale`, `state` (`enum BattleSim.Morale`: STEADY, WAVERING, ROUTING, SHATTERED, CRUMBLING; `band_state(side, b)`, `band_ids`). Men keep slots (`Formations.lay_bands` sets several bands of one Hold side by side; `Formations.step_up` fills a gap from behind) and march in ranks; a band halts where its men fight (`band.fight`, `_march`), and a melee man of a line whose slot has a foe within `GameData.MELEE_ENGAGE_R` leaves it to fight him (`SimUnit.brawl`, `_brawl_target`; Total War style, owner 2026-12-22) and walks back when none is near; shapes with `holds_ranks` (shield wall, square, ring, wedge) still strike from their slots. Orders go to whole bands: `attack(side, ids, target_band)`, `aim(side, ids, structure)` (engines), `set_run`. Charge damage grows with speed (`Combat.impact`, `Combat.impact_fraction`, `SimUnit.speed_now`, `GameData.IMPACT_*`). Morale is the band's (`_shake_band`, `_break_band`, `_spread_rout`: one break can spread). A field bigger than `BattleSetup.cap` keeps the rest waiting (`BattleSetup.side_cap` / `fit`, `SimSide.waiting`, `BattleSim.waiting` / `entry_point` / `set_waiting_order`). A drawn line faces to its left hand (`line_facing`: left to right on the screen looks away from the camera, note 115); a point faces the nearest foe. A regiment sent farther than `GameData.REFORM_R` with a new width marches as it stands and takes the width on arrival (`bands[b].then`, note 116).
- Weather (phase 10 Part 3): `GameData.WEATHER` (clear / rain / fog / storm: battle
  multipliers, `map_cost_mult`, `sight`, `look`, `desc`), `BattleSetup.weather`, `BattleSim.apply_weather` at spawn
  (engines keep their reach), auto-resolve `_weather_dps`; `view/weather_fx.gd` (`WeatherFx`: rain, depth fog, storm
  light and lightning), `BattleAudio.set_weather`, the builder's Weather button, the top bar label. Campaign:
  `CampaignData.SEASONS` / `TURNS_PER_SEASON` / `WEATHER_REGION` / `WEATHER_ODDS`, `state.weather {now, next}` (save 12),
  `Campaign.season` / `weather_at` / `forecast_at` / `pending_weather`, `MapGrid.set_weather` (path costs), `Fog.radius`
  (sight), `MapView.set_weather`, the map's season text and hover line, the pre-battle weather row, help page 8.
  Model building also has `Model.carry(hand)` (everything built inside follows that arm) and `flame` (UV.y flag: flames
  flicker and glow in the shader whatever the clip).
- Animation (phase 10 Part 2): every `_ss.glb` vertex carries a part tag (UV.x:
  `GameData.PARTS`, body, legs, arms with what each hand holds, mount legs and neck, engine arm, wheel) and its joint
  (UV2: pivot height, depth), set by `tools/blender/units.py` (`Model.part`, `@held`). `view/unit_anim.gdshaderinc` turns
  each part about its joint by the clip in `GameData.ANIM` (swings, lean, bob; a table texture from
  `UnitRenderer.anim_tables()`); `team_colour_mm.gdshader` reads four numbers from INSTANCE_CUSTOM (`UnitRenderer._write`).
  They reach the shader in half precision, so every packed whole number stays under 2048; the side colour is the
  material's (`side_color`), one MultiMesh per look and side. Clips are sampled poses (`GameData.ANIM`: `keys` per part and
  for the body, `alts` other versions, `then`, `hold`, `rest`); blows, blocks, flinches and deaths have several, the last
  clip fades out over `FADE_TIME`, and a man who strikes on the move keeps his legs in the gait. Film strips:
  `tests/render_clip_strip.gd`; all clips moving, on a page for the editor: `tools/anim_page.sh`. A clip adds to the pose the model
  is built in: mounts are modelled standing, men and giants with the left foot 8 degrees forward, which their gaits take out
  again. What a horse wears on its head is built inside `neck(m)`. Loose parts of a model: `tools/blender/check_parts.py`. `GameData.rig_of` (man, rider, beast, giant, engine, none; a block's `rig`), `attack_clip_of` (a block's
  `attack_clip`, else from its missile (`shoot`, `crossbow`, `throw`, `hex`), spell or `brace`), `GAITS`, `clip_for`; `UnitRenderer.clip_of(slot)`. A shooter's shot has an `aim` clip before it (`UnitRenderer._aim`); strings, loads and arms with an elbow are parts over 15 (`Model.loose`, `arm(elbow=True)`, `GameData.ARMS`, CUSTOM0). Units always
  draw by MultiMesh (`Settings.multimesh_units`, not saved, no Options row): the node path has no clips.
- Weapons that lead their arms (owner notes 18, 19, 33): spears, pole weapons, great swords, crossbows and flails. The clip moves the right fist (`hand_r`) and turns the shaft (`pole`, a flail also `ball`), and the arms are solved
  onto it, so no hand leaves the shaft. How each is held at rest is `GameData.ARMS` (a block with `shaft`; `left` and `apart` for the second hand). `tools/blender/units.py` builds the model to the same numbers
  (`wield`, `HOLDS`, parts `Model.loose` 5 to 8), `UnitRenderer.wield` computes the pose, `view/unit_anim.gdshaderinc` applies it. Clips: `thrust`, `chop`, `push`, `cleave`, `lash` and their second forms. Tests:
  `test_a_led_weapon_moves_and_keeps_its_hands`, `test_a_wielded_weapon_is_built_as_its_clips_expect`.
- Side arms (2026-12-23): a unit block with `side_arm = true` has a model with two sets of arms, `Model.gear("far")` (bow, UV.y .25)
  and `gear("near")` (short sword or axe, UV.y .4; `side_arm()` in `units.py`). `UnitRenderer._arm` plays the clip `switch` when the
  sim says `brawl` and sends the clip code negative while the side arm is drawn; `gear_hidden` in `unit_anim.gdshaderinc` folds the
  other set away. `team_colour.gdshader` always shows the bow. Tests: `test_unit_anim`, `test_unit_parts`.
- Battle sounds (2026-12-23): `BattleView.noises` lists what is to be heard of one sync: a blow when the drawn weapon lands
  (`UnitRenderer.struck`, `land` in the `GameData.ANIM` clip, `SOUND_LEAD` early), a shot as it leaves and as it lands (`loose` and
  `lands` in `GameData.MISSILES`). `BattleAudio.play_noises` plays the nearest ones; `CLIPS` is the number of takes per pool, `blow_pool`
  picks it from `GameData.blow_of` (field `blow`, else by rig) and the man struck. Gate, breaks and calls stay sim events (`play_events`).
- `view/`: 3D pictures of the sim. `unit_renderer.gd` + `team_colour.gdshader` (approach B, `docs/decisions.md`),
  `battle_view.gd` (ground via `ground.gdshader`, hill/forest/marsh, the river via `water.gdshader` with bridge and ford,
  range rings (`show_rings` from `Battle.range_rings`: `RING_OWN` orange, `RING_FOE` dark red, `RING_AURA` blue for a hero's influence; a volley cart's fan), a mark for shooters short of shots (`GameData.AMMO_LOW`, `InkIcons.draw_shots`, also on the regiment card),
  band banners (`set_banners`: one billboard per band from `BattleSim.band_banners`, troop icon on the side colour,
  amber / red / gold frame; selected bands show gold there, only the Captain keeps a ring; under it the men left and one's own morale as bars, `_bars_tex`), the regiment under the pointer lit red or gold (`UnitRenderer.set_pointed`), order lines (`set_route_lines`: march and, in red, attack), light, effects, ground height incl. wall-tops, spell looks from `spell` events (`_show_spell` -> `view/spell_fx.gd` `SpellFx` by `GameData.SPELLS[k].fx`, the target's banner flashes), missiles (`view/missiles.gd` `Missiles`: one MultiMesh per `GameData.MISSILES` kind, a troop's `missile` field; a man a missile kills falls when it lands, `_held_deaths` / `flush_deaths`), band dust, charge bursts, blood, wall debris and smoke columns (phase 10 Part 1)), `camera_rig.gd`,
  `city_view.gd` (the town from the kit), `battle_audio.gd`.
- Phase 9 Part 1 UI: `game/options_screen.gd` (Display rows; Controls tab: click a key, press the new one, `Controls.rebind` swaps with the action that had it, kept in `Settings.keys`; `Settings.apply(window)`, `Settings.file` the settings path, tests point it at a scratch file), `ui/minimap.gd` (`Minimap`: round, drawn from data, `set_world` / `set_ground` / `set_marks` / `set_view`, `jump`; campaign and battle), `ui/hero_card.gd` (`HeroCard`: campaign bottom-left hero, or the battle Captain card with abilities), `ui/army_panel.gd` (`ArmyPanel`: the campaign bottom panel, orders through `action`), `ui/cursors.gd` (`Cursors.use(kind)`: the drawn mouse pointers; `Battle.cursor_at`, `MapScreen._show_cursor` choose), `ui/input_chip.gd` (`InputChip`: a key cap or a mouse with the button to press), `ui/tips.gd` (`Tips.show(parent, key, near)`: one first-time tip at a time, `Settings.tips` / `seen_tips`; the test runner turns tips off), unit pictures `UnitCard.portrait_of(key)` on every card.
- Hero armies (phase 9 Part 2): hero record fields `main` (the starting hero, never dies), `wounded` (turns left), `won`, `took`, `story`, `traits` (summed by `Heroes.effect`; save version 11); `Campaign.can_exchange` / `exchange(a, rid, b)` (own armies side by side or in one town, `CampaignData.ARMY_CAP`), `hero_escape` wounds (`HERO_WOUND_TURNS`) or kills (`HERO_DEATH_CHANCE`; skill `hard_to_kill`, effect `deathless`), `_wound_step` at a faction's turn start, `can_march` refuses a wounded hero; stories `GameData.HERO_STORIES` (3 moments per hero type, trigger level / won / took, two choices: trait, skill, item, gold, xp), `Campaign.story_due` / `choose_story`, `ui/story_panel.gd` (`StoryPanel`), the army panel's Exchange view; computer `CampaignAI._choose_stories` / `_exchange`.
- `ui/`: `battle_hud.gd` (selection, deploy panel and hint, help pages `help_pages()` built from the control tables
  `help_tables()`, shown in the pause menu as picture tabs and tiles, `rule_tiles`; the rule's words appear under the tiles on hover), `top_bar.gd` (`TopBar`, the battle top bar: sides, balance, time, Captain, his ability, siege line), `command_bar.gd` (the battle
  command bar: unit cards per control group, order and formation plates and the Captain's ability plate from his `abilities`; `Battle.run_order` is the one order path),
  `unit_stats.gd` (`UnitStats`, the hold-Space panel: the Captain's card and one troop card, rows with ink symbols and
  bonus numbers from `GameData.BEATS` / `ADV` / `DISADV`; `strip` is the same rows as one low strip for a troop outside a battle, in the army builder), `unit_card.gd` (`UnitCard`, the troop card used on every screen; `set_loss(n)` adds the "-n" line of the result panel, `set_price(n, ok)` a coin and price; `compact` is the 48 x 64 card of the map panel; `set_doing(what, winning)` the mark for fighting, shooting or marching, green or red while it wins or loses its melee, from `Battle.band_info`; pointing at a card shows its name at once, in battle the icon panel of `command_bar.gd`, whose lines and "counts as" come from `UnitStats`),
  `map_screen.gd` (phase D: the 3D map `view/map_view.gd` in a SubViewport with a `CameraRig`; clicks pick through `MapView.pick`: left click selects an army or plans a path (green this turn, red after), a second click marches, a click on a seen foe army attacks it, right click deselects; the viewer's fog, towns as `known_city`, foe armies only when `sees_army`; move playback; a pass screen between people; the iron top bar, the side panel with headings Siege / Garrison / Army / Buildings (another faction's town: garrison as last seen, no buildings) and compact unit cards, Assault / Sally out, the Marching on you panel from `Campaign.attack_marks` / `turn_report`),
  `city_screen.gd` (the painted town over the whole screen, a building's panel on a click, the list of them all; its X panel is recruit cards on top and garrison and army card strips), `town_picture.gd` (`TownPicture`: the layers of `assets/ui/town/<kind>/` put together for a town's buildings, the hour's and the weather's light, flames, smoke, flags, walkers (`_errand`: from door to door over the roads of `places.json`), guards (`_posts`, `_rounds`) and the faction's scenes (`_scene`); `_gap` / `_sheet_at` put people behind what stands before them; a `Spot` for each building is clicked on its outline; layers from `tools/blender/town.py` with `town_kit.py`, `town_<kind>.py`, `town_net.py` (roads, doors, posts, scenes, and which layers hide each point), the shared paints in `paint.py`, the graphics card in `cycles_gpu.py`, `scene_check.py` behind `--check`), `ink_icons.gd` (ink glyphs: one per troop type via `GameData.UNITS[k].icon`,
  food, ladder, banner, ground), `campaign_help.gd` (campaign help, four pages), `ui_theme.gd`
  (parchment panels, iron bars, oak buttons, fonts, `top_bar` the iron top bar of the map and the town, `menu_folder` / `backdrop` the main menu's
  picture (its faction drawn by lot once a run, `menu_kind`), dimmed, behind the other menu screens, `hint(action)` key + pad text), `oak_plate.gd` (`OakPlate`, the StyleBox of every button:
  a nine-slice of `assets/ui/oak_<state>.png` at 2.5 picture pixels to a unit, the `oak_tall_` planks for high buttons), `ink.gd` (ink drawing kit: wobble lines,
  mountains, forests, castles, banner pins, buildings) + `parchment.gdshader`, `ui_sound.gd`, `confirm_dialog.gd` (`ConfirmDialog`, the one yes/no dialog: End turn, leave a siege, Build). Fonts in `assets/fonts/`,
  UI textures in `assets/ui/` (panel and bar: `tools/make_ui_textures.gd`; oak buttons and the main menu's pictures: `tools/blender/menu.py` with the four places in `menu_scenes.py`).
- Regiment UI (phase E): `command_bar.gd` is the card bar, one `UnitCard` per regiment (`UnitCard.set_regiment(men, full, morale, state)`: men / full, men bar, morale bar, frame by state) in a box per control group under a heading, plus a "Waiting n" box in entry order (`BattleHud.card_groups()`, `waiting_cards()`; a drag reorders them through `Battle.move_waiting`). `game/battle.gd`: right click on a foe regiment attacks it (`right_click_target`), on a structure with engines selected aims them, a second right click runs (`set_run`, key F12), right drag lays the selected regiments along a line (`line_slots`). While the right button is held (drag, deployment, or still on a plain move click) `Battle.preview_order(a, b)` asks `sim/order_preview.gd` (`OrderPreview`: the order's own layout, `_hold_spot` / `_deploy_fit` / `lay_bands` / `rank_slots` / `_deploy_spots` / `_wall_plan`, on copies of the band data, the battle untouched) where every man will stand, and `BattleView.show_marks` draws one MultiMesh of arrowheads and an arrow per regiment; after the order `fade_marks` (`MARK_HOLD`, `MARK_FADE`), cleared by the next order or selection. A new way of placing men must go into `OrderPreview` too (`tests/test_formation_preview.gd` compares them); box select takes whole regiments. Help has a "REGIMENTS" page (15 pages). Mouse and keyboard only; listed under "Gamepad deferred to phase 11" in `docs/decisions.md`.
- Bow or blade (owner note 22): `BattleSim.set_blades(side, ids, on)` turns a whole regiment of shooters into melee men and back; what the man is with his bow waits in `SimUnit.bow`; `has_blade` says who can (no mage, engine or
  hero). Player: action `blades` (key R) and a plate in `command_bar.gd`, shown only with shooters selected (`Battle.blades_of`: -1 none, 0 bow, 1 blade; all change as the first one does). Computer: `SideAI._blades`.
- Morale signs (owner note 23): `InkIcons.morale_sign(state, troop)` gives `waver`, `rout` or `crumble` (a troop whose `breaks` is `crumble`), drawn on the cards (`UnitCard`) and on the banners (`BattleView`, where a routing
  regiment's frame flashes too).
- The Captain's portrait in battle (owner notes 17, 63): `HeroCard.face_pressed` calls `Battle.select_captain(add)`, which also moves the camera to him; `Battle._double_press` puts the camera over a card or men pressed twice, the zoom stays.
- Selecting by kind (owner note 62): `Controls.pick_action(class or "all")` from `GameData.CLASSES[..].pick`, `Battle.pick_kind`, the buttons `BattleHud._picks` (`CommandBar.Plate` with `paper`). `Controls.picking()` stops the camera keys meanwhile.
- Lessons (owner note 21): `ui/tutorial.gd` (`Tutorial`, a CanvasLayer). Two step tables, `_battle_steps` and `_campaign_steps`: each step is a title, a line of text, `at` (the rect to frame), `done` (reads the real state; `was` / `on` run once when the step starts). `begin(kind)` sets up the made battle or the made campaign and gives the scene to open; `Battle.start()` and `CampaignScene._ready()` call `attach`; `stop` ends it. Which lesson and step are static, so they survive the trip into the siege and back. A lost battle or a failed assault ends in a last box with Try again and Main menu (`_lost`, `again`). The lesson never moves the battle camera: with the foe out of view the text says to move there and a mark sits on their side. The foe's controller is "idle" (neither `SideAI` nor `CampaignAI` plays it) until the last battle step. While a lesson runs there are no tips, autosave, save or load; the only thing kept is `Settings.tutorial_offered`. Main menu: the Lessons button and `offer_lessons` (first start only). Test: `test_tutorial.gd` (both lessons with real mouse and key events).
- The ends (note 31). Of a campaign: `CampaignScene._show_ending` (from `_advance`, `advance()` says "over") lays `ui/ending_screen.gd` over everything and
  starts `victory_music` / `defeat_music` (`UiSound`; a missing file is silent). `EndingScreen.describe` gives won, whose place, sentence, turns, towns (a horde:
  towns burnt) and battles won (`burnt`, `won`, `peak_towns` in the faction's state). The pictures, `places.json` and standard layers come from
  `tools/blender/endings.py` into `assets/ui/endings/<kind>/`; `ui/war_banner.gd` puts the standard together (`ripple.gdshader` stirs it). A victory draws the
  faction's own models in a `SubViewport` with the picture's camera (hero left of the standard, giants `GIANT_X` out). A click, Enter or Esc skips the movement.
  Of a battle: `Battle._check_end` calls `view.cheer(winner)` (`UnitRenderer.cheer`: the winners' groups get a clip texture whose idle rows are `GameData.CHEER`),
  and `BattleHud.show_result` puts `ui/end_banner.gd` over the field (3 s, a click or Enter / Esc skips); the losses panel is there all along, only unseen
  (`_result.modulate.a`), so the hand-over to the campaign does not wait. A draw or a watched battle has no standard. The camera is not moved.
- `game/`: `main_menu.tscn` (main scene; `main_menu.gd` lays `assets/ui/menu/<faction>/street.webp` over the window (one picture for each faction, `UiTheme.menu_folder`), puts the signs where that folder's `places.json` says (picture pixels, `_fit`), each a Button whose text is live (Quit and Lessons stand on the ground and do not swing), and adds what moves from the same file: flames (`flame.gdshader`) on its `fires`, `smoke` (`TownPicture.puffs`), embers and ash in its colours;
  `menu.py` hangs the six signs at the same places in all four (`SIGNS`) and dresses them by faction (`look()`); `menu_scenes.py` builds each place from the town screen's parts (`town_kit.py`, `town_<kind>.py`), `-- <kind> --check` runs `scene_check.py` on it, `--out <folder>` draws a draft elsewhere; the load list and messages lie on a parchment panel, `_show_panel`), `campaign_scene.gd` (owns the campaign, screens, battle hand-over; the pre-battle and result panels with unit cards),
  `quick_battle.tscn` (preset menu and the "Build armies" plate), `army_builder.gd` / `.tscn` (`ArmyBuilder`: the quick battle army builder by gold, any faction incl. those with `campaign = false`; `price`, `siege_price`), `settings.gd` (battle size), `battle.gd` / `battle.tscn` (owns sim, view, HUD; input
  to orders), `controls.gd` (every input action with its key and gamepad binding; `rebind`, `apply_keys`, `key_of`, `FIXED_KEYS` cannot be changed), `presets.gd` (ready battles; `roster`: every troop type of both sides; `Presets.built` makes the builder's battle).
- `tests/`: `run.gd` runner, `t.gd` assertions, `test_*.gd` (phase 3: `test_morale`, `test_shapes`, `test_river`,
  `test_field_ai`, `test_flank_ai`, `test_river_ai`; phase 4: `test_recruit_buildings`, `test_building_places`, `test_upkeep`, `test_armour`; phase 6: `test_map_clicks`, `test_unit_stats`, `test_deploy_shapes`, `test_ladder_queue`, `test_campaign_ai_map`, `test_attack_marks`, `test_save_versions` with the real save files in `tests/saves/`; phase 7: `test_classes`, `test_effects`, `test_traits`, `test_mages`, `test_siege_class`, `test_promotion`, `test_groups`, `test_unit_models`, `test_beasts`, `test_unit_models_cult`, `test_towers`, `test_breach`, `test_army_builder`), phase E: `test_regiments`, `test_regiments_sim`, `test_regiment_ai`, `test_regiment_orders`, `test_band_morale`, `test_impact`, `test_reinforcements`, `test_campaign_regiments`, `test_save_regiments`, `test_card_bar`, and `exit_test_e.gd` (the phase E exit test: the flank or rear plan against the frontal one, charge from distance against standing, rout spread; `EXIT` lines), `mage_check.gd` (mage balance), `exit_test_p7.gd` (phase 7 exit test, Ruling 22: two 20000-gold Humans armies against the same Dead army, `EXIT` lines), `scripted_battle.gd`, `auto_resolve_check.gd` and its grid search
  `auto_resolve_fit.gd`, and the dev shot scripts (`render_menu_shot.gd`: main menu, quick battle, `--scene=ending` and `--scene=battle_end`; give the latter two a scratch `XDG_DATA_HOME`).
- `assets/models/<faction>/`: unit models built by `tools/blender/units.py`, which reads the faction from the unit's block (`model_dir`); in the game and the tests always `GameData.model_path(file)`; `assets/models/city/` by `tools/blender/city.py`.
  `assets/sounds/` with `SOURCES.txt` (source and licence of every clip), sorted for people: `music/` (`screens`, `campaign`, `battle`) and `effects/` (`weapons`, `magic`, `horns_and_calls`, `battlefield`, `weather`, `misc`). The code asks `Sounds.path(<name>)` (`data/sounds.gd`), so a clip can move between folders; its name stands only once.
- Checking models: `tools/blender/asset_check.py` (one run over every unit, or `--glb` files such as the city kit): faces in
  one plane (`ZFACE` with both colours, area and place), inside-out faces, loose parts (`check_parts.loose_parts`; z 0 is the
  ground, a footing goes below it), and four views of each. In `units.py`: `_outward` turns closed parts that came out inside
  out, `legs(bone=)` shortens thigh and shin under a long robe, `cult_chain` draws flat links turned in turn. `folk.py`:
  `skirt_cone` stretches a long coat to where the legs are.
- Unit detail (phase 10 Part 5): the shared builders in `tools/blender/units.py` give every man a face (`face`: eyes, brow,
  nose, jaw; bone gets sockets and teeth), cuffs and thumbs (`arm`), knee caps and boot cuffs (`legs`), a buckle and a pouch
  (`belt`), a rim and a chest strap on a back quiver (`quiver`), rivets and a scar on heater shields. Median model: 846
  triangles (was 660).
- Crowd beds and faction music (phase 10 Part 6): `BattleAudio.BEDS` (`melee_loop`, `hooves_loop`): `hear_crowd` counts
  the men fighting hand to hand and the horses riding (`crowd`, weighted by the distance from the camera, zoom included)
  four times a second and sets each bed's volume. `UiSound.faction_music(key, kind)` picks `campaign_music_<kind>` or
  `battle_music_<kind>` (dead, beasts, cult; the Humans use the plain keys): the campaign plays the viewer's faction
  (`CampaignScene.show_map`), a battle the person's side (`Battle.start`). Tests: `test_battle_audio.gd`.
- Graphics settings (phase 10 Part 7): `Settings.QUALITY` (Low, Medium, High, Ultra) sets `shadows`, `msaa`, `detail`;
  the Graphics tab of `game/options_screen.gd`. `Settings.apply` sets the viewport and the shadow atlas and calls
  `apply_graphics` on the group `graphics` (`BattleView`: sun shadows, grass share), so a running battle changes at once;
  dust and blood read `Settings.detail` per burst. Test: `test_display_settings.gd`.
- A town with walls all round (note 12, 2026-12-24): `BattleSetup.gates` / `BattleSim.gates` (`gates[0]` the main, west one; `gate` and `gate_rect` are it, read only), `gate_open(k)`, `gate_near(p)`, `gate_inside(d, k)`, `out_at(p)` (outwards at a place). The ladders stand where the besieger's climbers are (`_place_ladders`). The wall-top is a ring: `_wall_way` leads round its corners. A besieger deploys in the whole field but `deploy_hole`; `_deploy_band` gives a man whose place a house takes the nearest free spot. The computer: `SideAI.deploy_siege` (fronts, only with `BattleSetup.fronts`), `garrison_posts`, `_shift_walls`. The campaign keeps one `gate_hp`, the mean of the gates. Tests: `test_siege_paths.gd` (regiments round the town, in by every gate, to every corner), `test_city_layouts.gd`, `test_deploy.gd`.
- Ladders (owner task F): `BattleSim.ladder_down[k]` is `Ladder.UP`, `GONE` (its wall section broke, or it fell `GameData.LADDER_FALLS` times: its file is let go and joins the men at the gate) or `LYING` (pushed over; by chance, `LADDER_PUSH_WORK` man-seconds on average); `_ladder_phase(k)` runs while men are on it or it lies: defenders at the top push (`GameData.LADDER_PUSH_*`), men at the foot raise it (`LADDER_RAISE*`); events `ladder_fall`, `ladder_up`; `BattleView._ladder_place` tips it. Test: `test_ladders.gd`.
- The main square (note 25): `view/square_mark.gd` (`SquareMark`, `BattleView.square`; `square_ring.gdshader`, `square_flag.gdshader`) draws the ring round `BattleSim.keep` and the flag from `keep_hold`, `keep_by` and `keep_contested` (`_keep_phase`); `Minimap` marks with `flag`. Test: `test_battle_minimap.gd`.
- Town dressing in a siege (phase 10 Part 4b): `view/town_dress.gd` (`TownDress`, built by `BattleView.setup` next to
  `CityView`): earth yard, the square, a street from every gate to it (`streets`), a lane to every building, clutter along the walls
  (`clutter_spots`). Looks only, the sim knows none of it. The kits' colours are
  lightened at export (`LIGHTEN`, `LIT` in `tools/blender/city.py`). On the campaign map
  `MapView._add_houses` puts a ring of small houses round a town's keep (`TOWN_HOUSES` by size). Test: `test_city_view.gd`.
- Terrain outlines (phase 10 Part 4): `sim/terrain_shape.gd` (`TerrainShape.outline(f)`: 96 radii, 1.2 times or more as long as wide, made from the feature's
  position, `r` is the farthest one, a ford stays round; `radius`, `polygon`, `area`). The sim (`BattleSim.terrain_at`), the placing
  (`BattleSetup._fits`, `_touch`) and the view (`_patch_mesh`, `_scatter`, `ground_height_at`) all use it, so the drawn
  edge is the rule's edge. Props in `view/battle_view.gd`: pines, leafy and dead trees, bushes, boulders, reeds, `_grass`.
  Tests: `tests/test_terrain_shape.gd`.
- Fix round 2026-12-22: battle: `SimSide.hero_auto` (a person's Captain fights by
  himself, `BattleSim._auto_target`, `_steered`; the Auto button of `HeroCard`, action `hero_auto`, `Settings.hero_auto`);
  a shooter with a foe inside his `min_reach` fights him hand to hand (`BattleSim._close_foe`, `SHOOTER_MELEE_REACH`).
  Campaign: a person's march order of an earlier turn waits (`Campaign.has_order` / `can_march_on` (the next step can be paid) / `march_on` / `cancel_march`;
  `_new_round` moves only the computer's armies on), `ui/realm_ribbon.gd` (`RealmRibbon`: the battles he can start this turn (`Campaign.battle_options`, each tried on a `_trial` copy; `start_option`), the heroes and towns down the
  left edge), `MapView.pick` counts the drawn figure and the town (`_figure_at`, `_town_at`, `skip` = the army being
  ordered), move keys pan the map, `Settings.map_range` (Range plate, action `map_range`) keeps the reach drawn.
- Playtest fixes (2026-12-23): `ui/tips.gd` `done(parent, key)` (the player did it) and `clear(parent)` (a question opens), the
  order of the first turn's tips in `MapScreen._next_tip`; `Campaign.hire_men` and `withdraw`; `Campaign._tell` / `take_news` (what was read stays in `told` until the turn ends, so a loaded campaign shows its list again; kept in the faction's `news`, read
  when the map opens); `ArmyPanel.rough`; `UiTheme.turns(n)`; `FitScroll.fixed` (help pages of one height);
  `CommandBar.shape_effect` / `marks_text` (words for formations and card marks, from `GameData.SHAPES`);
  `BattleHud._notice` (large words that fade); `BattleSim.climb` with `Battle.ladder_at` and the `climb` pointer;
  `UnitCard.portrait_of(key, plain)`; `CameraRig.close_view`.
- Playtest fixes, round 2 (2026-12-23): `BattleHud.show_pointed` (name panel beside the pointer, built by `UnitCard.name_plate` /
  `write_plate`); `UnitStats.facts` / `spell_words` / `role_words` (what a troop does, on hiring and quick battle cards);
  a battle card's tooltip adds the spell's `short` line (`GameData.SPELLS`), what the spell has done (`Battle.spell_sums`, filled by
  `count_spell`, worded by `UnitStats.spell_done`) and each effect on the regiment (`UnitStats.effect_words`); `BattleSim.ladder_of` and
  `way_along` (where order lines run: to the ladder, over the crossing); `BattleSim._caller` (one regiment of casters calls one
  regiment); `Minimap` has y down, as the 3D view; `Campaign.meat_due`; `no_refill` in a city's or a camp's block (the refill switch);
  `Campaign.refill_plan` (what each regiment below full gains, for how much, or why not), applied by `refill` and shown by `refill_forecast` as the +N on
  the cards (`UnitCard.set_refill`);
  the resource of a faction (note 120): `CampaignData.resource(kind)`, `Campaign.resource_key / store / resource_income / resource_due / refill_need`; the computer reads `CampaignAI._short_of_resource`;
  `MapView._build_beyond` (dark land round the map), `PIN_FIGURE` (banners of one size), `army_in_town` / `town_foot` (the plate leaves
  the army's number free); `MapScreen.ZOOM_OUT`.
- Trees and the Captain (2026-12-23): `view/tree.gdshader` on every tree of a battle; `BattleView.see_through(pos)` thins what stands
  between the camera and `pos`, and between `pos` and the sun, within `CLEAR_ROUND`; `Battle` calls it each frame in Captain mode.
- Wall-top (2026-12-23): `BattleSim._wall_spots` sets the ranks back from the outer parapet (`WALL_RANK_GAP`), `_door_top` lies behind them.
- Priced cards (2026-12-23): `UnitCard.PRICED_SIZE`, the troop's name (`_title`) in place of the bar. Second light on shaded walls: `BattleView._fill`.
- Help page 1 (2026-12-23): `CampaignHelp._fill_first` builds "Your first turns" from `Tips.TIPS`. Result panel: `apply_result(...).gains`.
- Opening of a campaign (2026-12-23): `Campaign.open_campaign()`, called by `new_campaign.gd`, writes the first turn report.
- Lit targets (2026-12-23): `Battle._point` asks `BattleView.light_ladder(k)` and `light_block(rect)` (`BattleSim.block_of(unit)`);
  `Battle.structure_at(px)` picks with the ray against the same box (`BattleView.block_box`), so the front of a wall counts;
  a defender's own wall comes from `BattleSim.wall_block_at(point)`.
- A click on a gate, tower or wall (note 102): `Battle.right_click_target` calls `BattleSim.aim`; who may go is `BattleSim.can_strike` (the pointer asks it too).
  Foot, riders and rams batter a gate (`_aimed`, read by `_think` and `gate_of`) until it falls or their next order.
- Attack marks (2026-12-23): `Battle._alarms()` ({icon, pos}: `BattleSim.ladders_climbed()`, the gate for `ALARM_TIME` after a `gate_hit`),
  drawn by `BattleView.set_alarms`; only for a person who defends a shut town.
- A building in a fought town (2026-12-23): `BattleSetup.add_city` puts the block's `piece` (a `FACTION_BUILDINGS` field, default the
  building's key) on its place; `CityView._on_places` stretches those models to the plot. A new building needs a model or a `piece`.
- What a building gives (2026-12-23): `CampaignData.effect_text` fills the level's `effect` line; `{troops}` is every troop of the
  faction whose `recruit` block names that building and level, and a level that also promotes has "; hires ..." added.
- Marks of wall shooters (2026-12-23): `BattleSim.attack` leaves shooters posted on their own wall there and files the foe band in
  `_marked` (`mark_of`, `unmark`); `_think` shoots at it first. `halt_units` must not clear marks: `Formations.assign` calls it
  every think cycle for bands that follow a dead hero.
- Seats of a new campaign (2026-12-23): `NewCampaign._seats()` are the rows that get a home; any factions may fill a small map.
- Recruit cards: `UnitCard.set_hire(n)` writes "+n" in the corner; a card that only had the text set hid it.
- Battle fog: a look with `fog_span` uses depth fog from `WeatherFx._to_ground()` on, so the camera's height adds none.
- Turn report (2026-12-23): `ui/turn_report.gd` `TurnReport` lists `Campaign.take_news(f)` ({text, cell, icon} each; written with
  `Campaign._tell`): built, refilled, plundered, burnt, raided, besieged, lost, and foes in sight that were not when the
  faction's last turn ended (`seen` in the faction's block). `MapScreen.open` fills it; a click goes to the cell.
- Forecast (2026-12-23): `Campaign.forecast()` calculates the pending battle 50 times with dice of its own: chance to win and
  the middle 80 % of the person's losses. `ArmyPanel.forecast_text` words it, beside the strength bar and in the battle list's question.
- The Sun-Forged Crown (note 72, numbers in `docs/decisions.md`): all of it is data on the units, no branch on the faction key. `powder` (rain: `misfire`, `powder_reload` in the weather blocks), `salvo` (fire by ranks, `BattleSim._ranks_turn`),
  `lethal`, `through`: a gun's ball (`BattleSim._strike`, `_struck`, `_fly_on`; `hit` and `volley` events tell the misses). Worth for the gold: `tests/price_check.gd` (one troop), `tests/army_check.gd` (whole armies).
  `volley = { barrels, spread }` (`BattleSim._volley`, one `volley` event), `turn` (degrees a second), `machine` (no morale, no buffs but those with `guns`), `boiler` (bursts in `_die`), `muzzle` (where the view draws flash and smoke), `room` (a cart's place in the line),
  `coal` / `burn`. Mages without magic: SPELLS with `craft`, `machines`, `guns`, `otherwise`. Computer: `SideAI._carts`, `plan.hero_at`, `guns` in the stance. View: `BattleView._show_salvo`, `_show_volley`, `_powder`.
  Coal: `ECONOMY.crown.coal`, `Campaign.coal`, `coal_income`, `coal_need`, `short_of_coal`, `coal_price`, `_coal_round`. Pictures of its town: `tools/blender/town_crown.py`. Tests: `test_volley.gd`, `test_powder.gd`, `test_coal.gd`; prices of all line troops: `tests/price_check.gd`.
- A battle's new rules (notes 87 to 126, numbers in `docs/decisions.md`), all in `sim/battle_sim.gd`: hero placed with his men `_deploy_hero`; free fire `set_free_fire`, `_may_fire`; empty shooters `is_dry`, `_waits_at`; machines on wheels `_drive` (`turn`);
- Result panels (note 134): `BattleSim.result()` fills `BattleResult.regiments` (one entry for each regiment and lone man), `Battle` HUD `_fill_result_cards` and `CampaignScene._fill_sides` draw a card for each through `UnitCard.of_result`; both scroll. The campaign adds up by type only past `MAX_CARDS` (200 a side).
- Formations seen (notes 132, 133): `GameData.STANCES` gives each shape and weapon a loop to hold and a blow out of it, for the front rank and for the ranks behind; `UnitRenderer._stand` puts a man into it a moment after his neighbour (`Slot.stance`), the walk goes on under it. `Battle.shapes_on` says which shapes are on: their plates are lit (`CommandBar.set_shapes_on`), a second press (`Battle.set_shape`) goes back to the line, and `BattleView.set_banners` hangs the sign of the shape beside the banner. Clip ids 1 to 63 belong to men and giants, 65 to 127 to engines, mounts, riders and beasts (`GameData.clip_page`).
- Speed (note 167): `BattleSim._orders_phase` (`at_once`: only a person's order or an event makes all think; `_fresh`: the regiments the computer gave another order; `_slots_dirty` for ladders), `_band_box`; `UnitRenderer.look` / `_waits` / `Slot.off` (who is worked out in this frame). Without `look` every man is, as in tests and pictures. Tests: `test_speed.gd`.
- Lists behind the bars' figures (note 171): `campaign/ledger.gd` (rows), `ui/ledger_tip.gd` (`LedgerTip.over(control, ...)`). A new income or cost needs its row there, `test_ledger.gd` compares the sums. Hiring (172): `CityScreen._add_recruit`, `_show_recruit`. Turning about (173): `Formations.turn_to`. Leaving a campaign battle (174): `Battle.leave`, `AutoResolve.finish`, `test_leave_battle.gd`.
- What suits a computer (notes 168, 169): `Settings.recommended`, `processor_factor`, `weak_chip`, `LOW_SHARP`; the panel `OptionsScreen._recommend_row`. Tests: `test_speed.gd`.
- Voices (note 162): `GameData.VOICES` (cry with a blow, sound of the fall, loop of many moving) and `voice_of(key)` (a block's `voice`, else its body); `shot` in a gun's block. `BattleAudio.play_noises` adds the cry, `_event_sound` the fall, `BEDS` and `crowd` the loops. A new creature needs its pools in `BattleAudio.CLIPS` and an order in `tools/sfx_orders.json`. Tests: `test_battle_audio.gd`.
- Shooters on foot fire only while they stand (`BattleSim.SHOOT_STILL`, note 188). The Sharpshooter (key `navigator`, note 187) is a hero with a musket, by the same rules as the bow below; tests `test_hero_musket.gd`.
- Heroes with a bow (note 163): a hero's block with a `missile` and a `blade`; `BattleSim._hero_arms` changes arms, `_take_arms` does it (for regiments too, `set_blades`). A hero's bonuses against classes: `vs` in his block, in words `UnitStats.vs_icons`. Damage and kills on the result (note 165): `BattleSim.tally` to `BattleResult.regiments`, through `Campaign.apply_result` (`regiments`, `heroes`) to `UnitCard.set_tally`. Tests: `test_hero_bow.gd`.
- Orders after the searches of 2026-12-27: `BattleSim._break_off` / `_still_away` (riders ride out of a melee, foot in ranks walks out), `_shot_reach` and `band.shot` (how far a regiment stops from its foe), `_kites` and `band.kiting` (mounted shooters ride off as one), `_rally_band` halts, `Formations._off_houses` (no place inside a house). `Campaign.store_change` is the figure beside the store on both bars. Tests: `test_findings.gd`.
- Orders of notes 127 and 128: the run plate is `BattleSim.set_run(.., keep)`: `band.jog` makes every later order a run (`Battle.runs_of`, `CommandBar.set_run`). A hero is in no band but has a key, `side * BAND_KEY + HERO_BAND`: `band_key`, `attack`, `face`, `_aim` and `Battle.foe_band_at` take it, so a regiment can be sent at him.
  spear wall `_spiked`; steady auras `_auras` (a block's `aura`); rally time `_hero_by`, `_rally_band`; the tally of damage and kills `_tally`, `tally`. Computer: `SideAI._rides_down` (mounted shooters with a `blade`), `_shape_line`.
- Skills and spells of heroes (110, 111): blocks in `GameData.ABILITIES` with a `kind`; `BattleSim.hero_abilities` / `use_ability`, `sim/powers.gd` (`Powers.use`, `pick`, `step`), aiming in `Battle._show_aim` / `stop_aiming`, looks in `view/power_fx.gd`
  from the `power` event. `GameData.all_abilities(type)` is what a hero can learn. Whom an effect touches, in words: `HeroPanel.EFFECT_WHO`. Tests: `test_powers.gd`.
- The dead (74): `UnitRenderer._lay_down`, `_take_body` (raised or eaten), `body_count` for tests.
- Cards and plates: `CommandBar.ammo_level`, `tally_row`, `UnitCard.set_ammo`, `Campaign.keep_rows` (what men cost a turn, as rows), `UnitStats.special_words` (rules only some troops have, also in the help), `BuildingInfo` (`ui/building_info.gd`, a building
  level by level, words from `CampaignData.about_building`). `UiSound.hush` ends the music before the piece for victory or defeat.
- Campaign: hordes flee `Campaign._flee_cell` (`HORDE_FALLBACK`, `HORDE_SCATTER`), promote in camp (`promote_camp`) and send out a second one (`split_horde`); neutral towns `CampaignData.NEUTRAL_STAGES`; orders a turn `CampaignAI.ORDERS_A_TURN`; resources `CampaignData.start_stores`, `MapScreen.RESOURCES`.
- People of a painted town (117 to 119): `tools/blender/town_net.py` writes ways, doors, guards and scenes into `places.json`; `TownPicture` walks them (`WALKERS`). `TownPicture.troops` (men per troop key: the garrison and the owner's armies in the town, or the camp's horde, set by `CityScreen`) decides who they are:
  `_dress` draws a soldier (15 to 45 % of the walkers, by the number of men) or somebody of the faction's `FOLK`, `_stand` puts a foot soldier of the garrison at the gate, the keep and on the wall (`WATCH` when there is none). Their strips `assets/ui/town/folk/<key>.webp` (16 steps) and
  `<key>_post.webp` (8, standing) and the raised Ghoul's `swarm_rise.webp` (32, out of his grave: `TownPicture._climb_out`) come from the troops' own models (`tools/make_folk.gd`, note 179), the civilians' models from `tools/blender/townsfolk.py`, the animals and those with a craft (dancer, drummer, gun crew) from `folk.py`; a faction's scene is `SCENES` in `town_<kind>.py`. `Net.round` leads every road round what stands or burns on it (131); it prints what is left.
- Skeletons of the animals (note 75): `SKELETONS` in `tools/blender/units.py` (joints, written to `data/skeletons.json`; `to_bones` gives every point of a model its two bones) and `view/unit_bones.gd` (`UnitBones`: the poses clip by clip, legs solved from hip to hoof, baked
  by `texture`; `KEYS` = the numbers of the blows, falls and the idle, `GAIT` the three gaits, `BUILD` what differs between the kinds). A troop's block names its `skeleton`, a rider's is a horse (`GameData.bones_of`). `view/unit_anim.gdshaderinc` moves an animal's points by bones alone and a rider by his
  clip first, then with the seat. `UnitRenderer.dress_bones` gives a material the poses.
- The Coiled Throne (note 71): data on the units again. `feeds` (`BattleSim._feast`, `_eat`, `FEAST_*`, event `feast`), `inflicts = "poisoned" / "webbed"` (`_afflict`; an effect with `living` spares the undead and machines), `sure_foot`, `impact` (a cat or spider
  rides nobody down), `GameData.CREEP` (snake, tail, serpent, spider wind or step by the ground covered), `captives` (a price in captives). Captives: `ECONOMY.throne`, `Campaign._take_people` (after a battle and a taken town), `captives_eaten` (they feed men the
  land does not), `store_price`. Pictures: `tools/blender/town_throne.py`, style "throne" in `city.py`, `menu_scenes.py`. Tests: `test_feast.gd`, `test_captives.gd`.
- What a new faction touches, in this order: `GameData.UNITS` and `FACTIONS` (with `about`), `units.py`; `CampaignData` (`FACTION_BUILDINGS`, `ECONOMY`, `HOME`, captain names), `city.py`, `town_<kind>.py`, `townsfolk.py`, `tools/make_folk.gd`, `TownPicture.WATCH`, `menu.py` (`NIGHTS`, `look`),
  `menu_scenes.py`, `endings.py`, music by file name, `Presets`, `tests/hero_check.gd`, `tools/selfcheck.sh`.
