# Open owner notes

What the owner asked for and is not built yet, in his numbering (notes of 2026-12-23 and 2026-12-24). A new note gets the next number (42), with
what was looked up about it. When a note is built, its entry and its picture in `docs/refs/` are deleted and its numbers go to `docs/decisions.md`; the notes built
so far are in git: `git show 08fc173:docs/plans/owner-notes-2026-12-23.md`.

## His answers (2026-12-23, evening)

- **Order of work:** small tasks 1 to 5, then the town screen, then the other notes.
- **Town (12):** the town screen first; the siege town after it, with walls on several sides, dense streets and a main square (with the flag of note 25).
  - Town screen: a painted, animated view with bigger details, over the whole screen; a click on a building opens its panel over the picture. Style like the street
    of the main menu, not the ink drawings. What moves: fire, smoke and flags; people and animals; buildings going up behind scaffolding; weather and time of day.
  - Each faction has its own town shape and its own buildings (the Beasts a war camp).
- **Split by type (16):** remove the button, F11 and the help line.
- **Tutorial (21):** two short lessons from the main menu, with the Lantern Holds, text only.
- **Bow or blade (22):** key R, and a button beside the orders.
- **End of a campaign (31):** a victory and a defeat scene of its own for each faction (eight scenes).
- **Owner task 46 F, ladders:** more than two men on a ladder and faster climbing, and the defenders get something against it: they can push ladders off the wall. Needs
  new balancing (with three or four men and no such defence the defender lost every siege).
- **Owner task 46 O, a calculated battle:** the loser keeps 50 % of his men, not 75 % (`CampaignData.AUTO_ROUT_KEEP`).

Added 2026-12-24 ("do every note, in order"):

- **Siege town (12):** walls all round and several gates, 1 in a village, 2 in a town, 3 in a city. The attacker can split up and attack several sides
  at once. The computer has to learn it, attacking and defending; new balancing.
- **Pictures** (town screens, main menus, end scenes): no waiting for his OK on drafts. Build them all, he looks at the end.
- **Prices (29):** correct what is clearly wrong and show him a table of old and new prices; close calls stay.
- **GitHub:** one push of `main` when all notes are done, not before.

## Notes

- [ ] **27. Make siege engines stronger against walls and gates, and give gates and walls fewer hit points** (two messages: "make sieges stronger against
  the walls and gates", then "make gates and walls weaker, having less hit points"). Looked up, one engine against a level 1 town:
  a Ram breaks the gate in about 195 s with the march, a Mangonel a tower in about 120 s and a wall section in about 215 s; two Mangonels against a level 2
  wall with four towers open the first breach only after 631 s, of the 900 s a siege lasts (`docs/decisions.md`). Gate, wall sections and towers share one factor, `GameData.GATE_HP_SCALE`
  (3.75; gate 30000 / 60000, section 6000 / 9000 by wall level). The two changes multiply: double damage and half the hit points would be four times as
  fast. Fewer hit points also let soldiers break a gate faster by hand, so that question is answered by the second message. Careful: in phase 6 a factor
  of 3.5 let the walls hold 4 of 5 against 1.5 times the men and 3 let them hold 0 of 5; troops and gates have changed since, today such an attacker without engines
  or ladders never breaks the gate (small task 4), so there is room, but it can tip suddenly. Recommendation: a third fewer hit points (3.75 to 2.5) and
  half as much damage again for the engines, together about 2.25 times as fast; towers were not named, so their own hit points go up to stay as they
  are. Numbers only in `data/`. Measure 3, 2.75 and 2.5 with `tests/siege_balance.gd`, keep `walls_hold` at 3 of 5 or more, fit the calculated sieges again, and
  do it together with small task 4.
- [ ] **29. Check the balance of the gold cost per unit for every faction.** Not checked yet, only the prices in `data/game_data.gd` were read (gold a man, promotions included): first
  tier Humans 20 to 30, Beasts 12 to 45, Cult 18 to 25, the Dead 3 to 10 plus 1 to 3 bones; second tier for example Spearman 50 (130 hit points, damage 15),
  Bone Spear 15 plus bones (90, 13), Rider 70 (100, 17), Barrow Rider 50 plus bones (110, 18, with armour). The Dead's low gold prices are meant (they
  also pay bones and have a cap on their men), but nobody has measured whether the whole price is fair. To do: fights at equal price, every
  troop against the same few opponents, both sides swapped; a price for a bone in gold; upkeep and regiment size beside it; then a table by faction with
  the troops that are too cheap or too dear, shown to the owner before a price changes. Prices only in `data/`.
- [ ] **68. The hills must be part of the land, and the battlefields more varied, with proper slopes** (owner, 2026-12-24). Looked up: the simulation is flat; a hill is one patch of ground (`GameData.TERRAIN.hill`) with the same effect
  all over it, and the view lays a separate mound mesh on a flat plane there (`BattleView._hill_height`, `_dome_point`), so it looks set on top. The rules know only on or off a hill (15 % slower, 30 % more range, 25 % more damage to anyone below), not the way up or down. Recommendation: one height map for
  the whole battlefield, made from the seed and the campaign cell's ground (rolling land, ridges, valleys, a slope on one side), one terrain mesh as on the campaign map, and everything drawn stands on it. Rules read the
  slope from the same map: slower uphill, faster and a stronger charge downhill, arrows further from above, the hill's present numbers as the guide. Positions stay flat 2D (design rule), only a height is looked up. This is a big
  piece: its own design and plan first, with the computer's choice of ground, sieges, rivers and the balance; belongs together with note 61. To ask him: only the look first, or the look and the rules for slopes at once
  (recommended: both, in that order).
- [ ] **69. More units for the Briarhorn Kin and the Sallow Covenant; they have fewer than the Humans and the Hollow Host** (owner, 2026-12-24). Looked up (`GameData.UNITS`, without heroes): Humans 16, Hollow Host 16, Covenant 14 (with the
  ash fiend and the bound horror), Briarhorn Kin 11. The Kin have no third rank on foot, one engine and no foot shooters but the rock thrower; the Covenant have no third rank of shooters and one engine. Recommendation: bring
  both to about 16 with kinds of their own, never copies of the Humans' tree: the Kin stay without mages, the Covenant without cavalry (his rule). First a list of proposed units with their role for him to choose from, then models
  (skill `blender-asset-check`), animations, cards, prices (with note 29) and a balance measurement.
  **His answers, 2026-12-25:** the Kin get a Horned Axe-lord (third rank on foot, two-handed axe, breaks shield walls), Thorn Thrower (foot shooter, short range, heavy javelins), Boar Rider pack (boars without riders, strong
  charge, weak afterwards), Tusk Ram beast (second engine, breaks gates) and one more foot unit of our choice. The Covenant get an Ash Arbalest (third-rank shooter, burning bolts), Ember Censer (second engine, burning
  coals over walls), Chained Penitents (cannot flee) and two sea-horror units with tentacles, "Cthulhu-like" (our own beings and names). Some of the cultists should look as if they slowly change into strange creatures.
- [ ] **70. Better graphics and more detail on the battle map and the campaign map, and the two should look alike** (owner, 2026-12-25). Looked up on `main`: the two share almost nothing. The battle has a pale warm sun, shadows and
  filmic tone mapping; the map a cold blue sun, no shadows (`sun.shadow_enabled = false` in `view/map_view.gd`, a limit from the integrated GPU that is gone) and no tone mapping. The ground colours differ (`view/ground.gdshader`
  brown mud and olive grass, `view/map_terrain.gdshader` brighter green) and the map's trees are plain cones. A battle takes only the ground type, river yes or no and the weather from the map, never a road, a town near by or
  the slope. Steps, in this order: (1) one look: the same sun, tone mapping, ground colours and tree shapes on both, shadows on the map, soft contact shadows (SSAO; Godot's docs list it for the present renderer, not tried
  here); (2) more detail: thicker grass in clumps, pebbles and worn ground in battle; mixed forests, rocks on hills, fields round towns and a softer edge on the map; (3) the battlefield matches its place on the map: its road,
  a town or hills on the horizon, the same kind of forest; (4) perhaps the Forward+ renderer: both scenes draw with it on the RX 9060 XT, but all lights need setting again and the frame rate is not measured. No photo
  textures (`docs/design.md`: low-poly, readable from above). Step 1 can go before note 68; the battlefield's ground in steps 2 and 3 comes after 68, which replaces that ground. Build after the notes round is merged, its
  branches change both view files. Start step 1 with before and after pictures for him. Skills for it: `godot-3d-essentials`, `godot-shaders`.
- [ ] **71. New faction: a cannibal people from the depths of the jungle** (owner, 2026-12-25). His words: they ride spiders, and have jungle creatures, fantastic and mysterious, "like big snakes or snake hybrids", Amazon-like.
  Looked up: a faction is a block in `GameData.FACTIONS` with its troops in `UNITS`, four heroes, `recruits` for the four recruit buildings, a town look (`town_style`), two rival names, `CampaignData.HOME` / `START` / `AI`, a menu
  picture and victory and defeat scenes. The rigs of `GameData.GAITS` are man, rider, beast, giant and engine: a spider (eight legs) and a snake each need a new rig and new clips. An invented people, not a real one (`docs/design.md`, setting).
  **His answers, 2026-12-25:** the people are mostly snake hybrids. Being cannibals does three things: they heal in battle by eating the fallen (needs note 74), captives are their food on the campaign map, and they cause fear.
  To settle in the design: how their fear differs from the Hollow Host's (`fear` in a unit block).
  Bodies are mixed: common troops and spider riders have legs, with a snake head, scales and a tail (the present animations fit); elites and heroes have a snake's lower body instead of legs (new rig). They live in real towns that look
  like Mayan pyramids. Creatures besides the spider riders: a giant snake, poison spitters, big hunting cats; big gorillas are possible too.
- [ ] **73. More varied land on the generated campaign map: deep forest, jungle (a new kind), mountains, plains; a map need not have all of them** (owner, 2026-12-25). Looked up: the land kinds are plain, hills, forest, marsh, road and ford
  (`CampaignData.MAP_TERRAIN`), laid from noise over the whole map (`campaign/map_grid.gd`), so every map looks like the same mix. New: large areas drawn by lot per map, with jungle, deep forest and mountains as kinds of their own,
  and a battle ground for each (`CampaignData.GROUND`). Belongs with notes 68 and 70. Before 71, whose people live in the jungle.
  **His answers, 2026-12-25:** mountains block the way (armies go through passes); jungle is slow and hides armies; each kind has its own battlefield; a map may be mixed or have one main kind of land, drawn at random.
- [ ] **74. Dead bodies stay on the battlefield** (owner, 2026-12-25). Looked up: a fallen man tips over and sinks into the ground within 1 s (`DEATH_TIME`, `DEATH_SINK` in `view/unit_renderer.gd`), and the simulation keeps no place
  for him. For note 71 the simulation must know where bodies lie and how much is left to eat. To measure first: up to 3000 bodies drawn at once. Before 71.
- [ ] **75. Skeleton animation for animals: snakes and spiders, and the mounts and beasts there are now** (owner, 2026-12-25: "for the beast ones also, probably for Briarhorn Kin and horses"). Looked up: every unit is moved as stiff parts by the
  vertex shader (`GameData.ANIM`, `view/unit_anim.gdshaderinc`); a horse's leg has one joint below the hip, its back and neck do not bend. Four-legged today: horses of the riders (Squire, Rider, Outrider, Knight, Barrow Rider, Doom Rider),
  the beasts (Charger, Ghoul Hound, War Hound) and the centaurs of the Kin with the Brood Chief. The Kin on two legs (Brute, Gorehorn, Bramblehide, Horn Caller) and the men stay with stiff parts; the giants (Colossus,
  Rock Thrower, Bound Horror) only if the test is good. Way: bones in Blender, their positions baked into a texture, still one MultiMesh per look; no `Skeleton3D` per unit. **Test before anything is rebuilt:** one horse and one giant
  snake, each with stiff parts (the snake as a wave in the shader) and with baked bones, 300 of them on the field; frame rate and pictures, then he chooses. Before 71. The rider on a horse and armour on the horse must follow its back.
- [ ] **76. The new campaign screen: a properly drawn map, and a proper place to pick your faction** (owner, 2026-12-25). His words: the map "should be drawn, not how it is created today"; picking a faction should tell about the faction, its
  advantages and disadvantages and its playstyle. Looked up: `ui/map_preview.gd` draws only rivers, dashed roads, small rings for towns and a coloured disc for each home on plain paper, no land at all. A faction is one button,
  "The Lantern Holds: Person", that steps through Person / Computer / Absent, with a hero button beside it; nothing says what a faction is like (`game/new_campaign.gd`). Recommendation: (1) the map as an old hand-drawn one: woods,
  hills, marshes and later the kinds of note 73 as small ink drawings at their true places on the generated map, towns as little houses, homes with the faction's banner; (2) a picture card for each faction; the chosen one opens a panel with a
  picture, a few lines of story, strong and weak sides, playstyle, its special troops and its heroes to choose from; who plays the others stays a small setting. Room for six factions (notes 71, 72). Strong and weak sides
  must be true to the rules and numbers in `data/`. Show him a picture of the layout before building.
  **His answer to the picture (2026-12-26, `docs/suggestions/`):** the row of faction cards must be able to grow: it scrolls sideways when there are more factions than fit. "How to play" also tells how to play the faction in the campaign
  (economy, growing, its special resource, sieges), not only in battle. He objected to nothing else in the layout.
- [ ] **78. Repair the music** (owner, 2026-12-25: later, only noted; **2026-12-26: no longer on hold, go on with it**). **Installed the same day:** the project skills `game-music` (how to order, several takes, how to judge) and `acestep-songwriting` (ACE-Step's own guide), the listening
  check `tools/listen_music.py`, and the MCP server `audio-analyzer`; `tools/make_music.sh` now makes four takes and keeps the best. **Left to do:** 19 of the 27 tracks sound too little like medieval or orchestral music by that check (`fits` under
  0.70 of 1.00), worst the Beasts' tracks, `battle_music_2`, `campaign_music_dead`, `victory_music`. Two were remade as a trial, neither good enough yet: `battle_music` 0.69 (before 0.61), `battle_music_2` 0.68 (before 0.15) with four gaps;
  they lie in `build/music` of the worktree `select`, not in the game. The check cannot judge drums alone or choirs, so the owner's ears decide. First thing to try: more takes, and orders with fewer drums; old orders are lists of words, which
  gave 0.00 in the test.
- [ ] **83. The quick battle's army builder shakes when the pointer moves between the Powder Master and the Ribauldequin** (owner, 2026-12-26). Looked up: pointing at a card writes its text into one centred label
  (`_info`, `_describe` in `game/army_builder.gd`), which has no fixed height or width. Likely cause, not yet rebuilt: the Ribauldequin's text is much longer than the Powder Master's, so the label grows, the centred page moves, the card slips
  from under the pointer, and it jumps back. Way: a fixed place for the text, sized for the longest one; a test that no card moves while every troop of every faction is pointed at.
- [ ] **84. Every faction has at least 15 different units, built by tiers: infantry, cavalry, ranged and so on each with their steps, and some special units** (owner, 2026-12-26). Widens note 69. Looked up (`GameData.UNITS`, without
  the four heroes of each): Humans 16, Hollow Host 16, Covenant 14, Briarhorn Kin 11, Sun-Forged Crown 10. So at least 1 more for the Covenant, 4 for the Kin and 5 for the Crown. Tiers today: only the Humans and the Hollow Host
  have several third-tier units (three each); the Kin and the Covenant have one, the Crown has none. Factions stay different (the Covenant has no cavalry, the Kin no mages): a missing line is replaced by something of their own.
  First a list for him to choose from, as with 69.
  **His answer (2026-12-26): yes to the lists for 69 and 84 in `docs/suggestions/README.md`, the Bone Giant and the Lamp Wagon too.** Read as the recommended ones: Kin: the four chosen before and the Antler Warden (K1); Covenant: the three chosen before, the
  Drowned Brother (S1) and the Thing from the Well (S2); Crown: Sun Guard, Longshot, Gilded Lancer, Mortar, Buckler Man, Boiler Wagon (N1 to N6); Lamp Wagon (L1); Bone Giant (H1). Not taken: Moss Stalker (K2), Tide Maw (S3).
- [ ] **85. In the quick battle's army builder, pointing at a troop shows its stats properly, not as a text below** (owner, 2026-12-26). Looked up: `_describe` in `game/army_builder.gd` writes one line of text (`UnitStats.facts`) under
  the cards. Way: a stat panel in a fixed place with a symbol and a number for each stat, as he asked for the other panels; it replaces the text label, so it also removes the likely cause of note 83. Build 83 and 85 together.
- [ ] **86. The range of the Ribauldequin cannot be seen** (owner, 2026-12-26). He did not say on which screen. Looked up: its reach is 55 m (4 m at the nearest) in `GameData.UNITS`; the army builder writes it into the text line
  (`UnitStats.facts`), the stat card has a "Reach" row (`UnitStats.rows`), and in battle holding Space draws a full ring for every ranged troop (`Battle.range_rings`). None of these was checked in play. Way: rebuild both places; the
  range stands in the stat panel of note 85 as a number with its symbol, and in battle the ring shows for the cart too, better as the fan its barrels really cover.
- [ ] **87. Before a battle the hero can be moved like the other troops** (owner, 2026-12-26). Looked up: the deployment moves regiments (`BattleSim.deploy_line`, `_deploy_own`, `_deploy_band`), and the picking in
  `game/battle.gd` (`pick_band`, `units_in_box`) leaves the hero out on purpose, and `_deploy_own` moves only the classes in `GameData.GROUPS`. Way: he can be picked and dragged in the deployment zone, on a wall too; the computer's side places its hero by the same rules.
- [ ] **88. A switch for shooting on their own: with it on, shooters fire at once when a foe comes into range; for siege engines too, except the ram** (owner, 2026-12-26). Looked up: the code has no such switch (nothing named
  fire at will or hold fire in `sim`, `game`, `ui`, `data`). Engines are aimed by a click on a tower, wall or gate (`Battle.right_click_target`), and an `engine` never aims at troops today (comment at the Ribauldequin in `GameData.UNITS`).
  Way: a button on the command bar for the selected regiments, with a symbol, shown lit when on; off means they hold their fire until told. The computer uses the same switch. Still to settle: whether engines on their own pick
  only walls, towers and gates, or men too.
- [ ] **89. The Ribauldequin starts to move weirdly when it is ordered to shoot at a certain regiment** (owner, 2026-12-26). Looked up in `sim/battle_sim.gd`: an attack order is a charge for every troop (`attack` calls
  `order_units(.., Order.CHARGE)`), and the cart turns only 40 degrees a second (`turn`) while it moves at once in any direction. Likely cause, not yet rebuilt: it rolls sideways or backwards while it still turns, and turns again
  each time the nearest man of the target changes. Way: rebuild it in a scripted battle; then the cart stands and turns when the foe is in range, else drives forwards in an arc to its range, stops and fires. Same look at the Great Cannon.
- [ ] **90. A selected regiment is marked more clearly on the battlefield** (owner, 2026-12-26). First step: a picture of today's marks at play distance, then two or three ways for him to choose from (a bright ground ring under every man,
  an outline round the whole regiment, a lit flag). **His choice (2026-12-26): A, a ring under every man.** Ready to build.
- [ ] **91. A proper explanation of what each building in the town does** (owner, 2026-12-26). Looked up: each level of a building has one short `effect` line only (`CampaignData.BUILDINGS` and `FACTION_BUILDINGS`: "Hires ...", "Stalls and
  horses"). Way: pointing at a building, in the picture or the list, shows a panel in a fixed place: what it is for in a sentence or two, what the present level gives and what the next one adds, in numbers (gold, food, troops
  with their pictures, wall and tower strength), what it needs first, cost and turns. The numbers come from the data, never typed twice; every faction's own buildings too.
- [ ] **92. Centaurs and mounted shooters can also be told to fight hand to hand** (owner, 2026-12-26). Looked up: the Pistoleer, the Centaur and the Centaur with the bow (`GameData.UNITS`) strike only at a foe within 4 m, with 40 % of
  their shot's damage (13.6, 4.8 and 4.8), and they ride away from a foe nearer than half their range (`kite` 0.5), so they never close by themselves. Way: a switch on the command bar for these regiments, shoot or charge: with
  charge they draw a melee weapon, stop riding away and charge like cavalry, with damage of their own to be set and measured; the computer uses it too, against shooters and when its arrows are spent. Belongs with note 88.
  **He added (2026-12-26):** when a regiment has no ammunition left, the button for the switch is greyed out: it fights hand to hand only.
- [ ] **93. On the campaign map, pointing at a unit does not show its stats and its upkeep** (owner, 2026-12-26). Looked up: a regiment card in the army panel says only name and men (`tooltip_text`, `ui/army_panel.gd` 520), and the
  panel gives one upkeep figure for the whole army (`_line`, 124); a town's garrison card has name and men too (`ui/city_screen.gd` 744). Only the cards for hiring name upkeep and stats, as text. Way: the stat panel of note 85, with symbols
  and numbers, on every regiment card in the campaign (army, garrison, hiring), with the upkeep of that regiment in a turn and its food or coal.
- [ ] **94. Routing made clear and set anew: how long a routing regiment stays on the field before it is gone for good** (owner, 2026-12-26; he wants to be asked first). Looked up (`GameData.MORALE`, `BattleSim._rout`, `_rally_band`): at
  morale 0 the whole regiment runs at 1.3 times its speed from the nearest foe within 30 m, else to its own edge, and is gone at the edge. There is no time limit. It rallies at most once a battle: after 10 s with no foe within 40 m,
  with at least half its men, at 40 % morale. Broken a second time, or with fewer men, it runs off for good. Men who reach the edge are survivors. Routing works in field battles only, not in sieges.
  **His answers (2026-12-26):** a routing regiment has about 20 s on the field in which it can still rally; after that it is broken for good and only runs off. It rallies by itself when no foe is near, and faster with the hero close to
  it. It rallies once a battle; the second break is final. In sieges the attackers can rout, the defenders fight on.
- [ ] **95. How much ammunition each unit has cannot be seen** (owner, 2026-12-26). Looked up: only the stat card shows it ("Shots", `UnitStats.rows` in `ui/unit_stats.gd`), as the full number a man starts a battle with; nothing in `ui`,
  `game` or `view` shows how much is left. Way: on every shooter's regiment card in battle a bar or number with an arrow, ball or stone, for what is left; a mark on its flag when it runs low and when it is empty; the full number in
  the stat panel of notes 85 and 93.
- [ ] **96. Traits say clearly whom they affect: the hero himself, his army, one kind of troop and so on** (owner, 2026-12-26). Looked up: a hero's story traits are shown as "Story: +10% troop morale" (`HeroPanel.traits_text`,
  `effect_words` in `ui/hero_panel.gd`), and a troop's own traits only on a help page (`ui/battle_hud.gd` about 1190). Neither has a fixed word or sign for who gets the effect. Way: every effect, of traits, skills, gear and auras alike,
  names its target with a sign and a word: this hero, his whole army, his infantry, cavalry or shooters, troops within so many metres, the town, the enemy; and when it works (always, in battle, on the map). The target comes
  from the data, so no text can be wrong. Same wording in the hero panel, the story choices, the skill tree and the stat panels of notes 85 and 93.
- [ ] **97. A beaten army of the Briarhorn Kin is not removed after it loses a battle, even when its town is won** (owner, 2026-12-26). Looked up: after a lost field battle the men who got away stay an army; every other faction's army
  goes back to one of its towns, but a horde holds none, so `Campaign._retreat` leaves it on the very cell where it lost (comment "it stays where it broke", also at `campaign.gd` 2966). Its defeat therefore looks as if nothing had
  happened. To rebuild from his play: whether the camp stays as well. Way: a beaten horde army falls back several cells away from the winner and its camp is lost with the field; one beaten in its own camp, or with too few men left, is
  gone. Belongs with note 94.
- [ ] **98. After attacking an army you lose all movement points for the turn** (owner, 2026-12-26, said together with note 97). Looked up: this is today's rule for every attack, also on the Kin; the help says "an attack ends that army's
  day". With note 97 it means a beaten horde army still stands there and nothing can be done about it that turn. Read as a complaint; to be confirmed with him before building. Way: the winner of a field battle keeps the points it had left,
  less a fixed cost for the attack, and may march on or attack again while it has points; the loser has none. The computer plays by the same rule. Belongs with note 97.
  **His answer (2026-12-26): yes, the army keeps its leftover movement points.** Ready to build.
- [ ] **99. He could settle again in a town of the Briarhorn Kin, which is weird** (owner, 2026-12-26; he asked for a look at his save). Looked up in a copy of his `auto.save` (turn 20, he plays the Crown): the Kin are out, with one town
  burnt. He holds Vellmoor with a keep of level 1 and no garrison, most likely that burnt town: today a ruin may be taken and rebuilt by any faction but a horde (`Campaign._burn`). The Kin's own start place (map node 1) is no town in
  the save, only a spot where roads meet, because a horde starts without one (`HOME.town` false). To ask him: which of the two felt weird, and what should be there. Proposal: a ruin looks burnt on the map and costs gold and some turns to
  settle; the Kin's start place is drawn as their camp ground, which can be destroyed but not settled. Belongs with note 97.
  **His answer (2026-12-26): what felt weird was that the Kin did not move:** they stayed in one place and had to be beaten several times until they were dead. So this is note 97 seen from the other side, and the proposal about ruins and
  the camp ground is not asked for. To check while building 97: whether the computer's horde also stands still when nobody has beaten it, and why.
- [ ] **100. The tutorial's victory screen has a yellow square round the button back to the menu** (owner, 2026-12-26). Looked up: most likely the lesson's pulsing gold frame (`Tutorial.Frame`), which on the result panel is put round its Back
  button on purpose; the gold outline of the focused button (`UiTheme._focus`) may lie on top of it. Way: no frame on the result screen, the button is plain enough by itself. Look at a picture of it first.
- [ ] **101. Neutral towns on the map may stand at different stages of building, not all as starter towns** (owner, 2026-12-26). Looked up: every neutral town gets the same `CampaignData.NEUTRAL_BUILDINGS` (keep 1, nothing else); only its
  size and garrison grow with the distance from the nearest home (`Campaign.setup`). Way: a few building sets for each size, drawn by the map's seed: a village with a keep or a market, a town with barracks or a wall, a far city with
  keep 2, wall and market. Better built towns get the stronger garrison, so the prize matches the fight; the homes' nearest towns stay equal for fairness. Changes the balance: scripted campaigns before and after.
- [ ] **102. No icon when clicking on the gate in battle** (owner, 2026-12-26). Looked up: in `Battle.cursor_at` the pointer over a gate, tower or wall section turns into a sign, and the gate lights up, only with a siege engine selected
  (`_selection_has_engine`). With foot troops selected, who can hew at a gate too, neither pointer nor light shows. Read this way; if he means the attacker's or the defender's side, or a picture on the gate itself, he will say. Way: the
  siege pointer and the light over a gate for every troop that can strike it, a mark on the gate once the order is given, and for the defender a sign for "guard the gate". Belongs with note 91's clear signs and note 90.
  **He added the same day: a bug, he cannot click on the gate and cannot break it.** Cause in the code: a right click aims at a gate only when a *shooting* engine is selected (`_selection_has_engine` asks `u.engine and u.ranged`), so with
  a ram or with foot troops the click becomes a move to the spot in front of it. They strike the gate only under Charge. To fix: `BattleSim.aim` and the click take every troop that can strike a gate; rebuild his siege first. First of the
  bugs to be built after the land, or at once when he says so.
- [ ] **103. When part of a shooter regiment runs out of ammunition, those men must not go off to fight on their own: the regiment stays in formation until all are out** (owner, 2026-12-26). Looked up: ammunition is counted for each man
  (`SimUnit.ammo`), and a man at 0 falls back to the reach of a hand blow (`BattleSim._set_mods`), so under an attack order he walks up to the foe while his comrades still shoot. `BattleSim._shoots(men)` already says whether a regiment has
  a shot left. Way: an empty man keeps his place while `_shoots` is true, and the regiment goes in together once nobody has a shot, or when ordered to; whoever is attacked defends himself. Built with notes 92 and 95.
- [ ] **104. The controls menu does not show all of its input: part of it is out of the screen** (owner, 2026-12-26). Looked up: the controls are the pause panel's help pages (`BattleHud._build_help`), a scroll of at most 60 % of the screen's
  height and 960 wide, with a row of icon tabs and three buttons under it; the panel itself has no limit, so a wide table or a large interface size can push it over the edge. Not rebuilt yet: take it at 1920x1080 and at his size, every
  page, and the same page opened from the main menu. Way: the panel never larger than the screen, the table's columns shrink and wrap, a test that every page lies inside the screen at each interface size.
- [ ] **105. Heroes have their damage shown as ranged even when they are not ranged** (owner, 2026-12-26). Looked up: a hero's blow reaches 6 to 6.5 m (`UNITS.hero.reach`), and the stat panels (`ui/unit_stats.gd`) write that reach beside
  the damage; which panel shows the ranged sign is still to be found on a picture of each (battle, hero screen, army builder). Way: sword sign and "strikes up to 6 m" for a hero who fights by hand, the bow only for one who shoots.
  **Cause found:** the simulation itself calls everyone with a reach of `GameData.RANGED_REACH` = 5 m or more ranged (`SimUnit`, `u.ranged = u.reach >= RANGED_REACH`), and a hero strikes 6 to 6.5 m. So a hero's blow is not only shown as
  ranged: against a shield, a roof or a gate it is reckoned as an arrow. Way: `ranged` for a hero only when his block has a missile or spell; every place that asks `u.cls != "hero"` for this reason goes. Changes the fights, so the heroes'
  balance is measured before and after.
- [ ] **106. A bigger explosion for the Grenadier, bigger to look at and with its own sound** (owner, 2026-12-26). Looked up: a grenade lands with a puff of dust 2.2 m wide and the sound of a musket shot (`MISSILES.grenade.lands`,
  `BattleView._on_missile_landed`). Way: a flash, a ball of fire, earth thrown up, smoke that hangs, a scorched spot and a short shake close by; a grenade 30 % larger in the hand and in flight; a real blast sound with two or three takes.
  Read as look and sound, not more damage; the width of the harm (`splash`) stays, unless he says otherwise. The Engineer's grenade gets the same.
- [ ] **107. The Horn-Caller should give his buff passively and fight as an infantry unit** (owner, 2026-12-26). Looked up: he is an infantry block with a horn (`UNITS.horn_caller`), but blows it as a spell at every `attack_time` instead of
  striking (`BattleSim._cast`). Way: his buff becomes an aura round him that always works while he lives and has not routed (as the heroes' army skills, shown by the gold ring), no casting; he gets a real blow (club or axe, its clip through
  the skill `unit-animation`), and the horn hangs at his belt or is blown once when a charge begins. Balance measured, his regiment size looked at.
- [ ] **108. Halberdiers and pikes should have a bonus against giants too** (owner, 2026-12-26). Looked up: both have `vs = { cav = ... }` (Halberdier 1.325, Pikeman 1.45), keyed by the foe's class, and a giant is class `inf`, so they get
  nothing. Way: a `vs` key for giants (rig giant: Horned Colossus, Bound Horror, Rock Thrower), first number 1.5 for both, the same for each faction's other long spears if it fits; shown in the stat panel and the help ("+N damage against
  giants"). Balance of the Kin and the Covenant measured before and after.
- [ ] **109. Fewer formations: remove those no longer needed, keep a few for the troops they fit** (owner, 2026-12-26). His examples: a charge formation for cavalry, a shield wall for shield units, and a spear wall in which spears, halberds and
  similar weapons are braced; each gives buffs and debuffs (higher defence, lower speed and so on). Looked up: `GameData.SHAPES` has six (line, shield wall, loose, hollow square, ring, wedge), given out by class (`classes`), so any infantry can
  form a shield wall. Way: line stays as the normal state; shield wall only for troops with a shield, wedge only for cavalry, a new spear wall for long weapons (braced against charges, slow, weak in the flank); hollow square, ring and loose go,
  with their keys, help and the computer's use of them. **His answer (2026-12-26): yes, loose goes too.** Balance measured before and after.
- [ ] **110. Heroes get more skills, some of them ranged; mage heroes get spells that fit their faction** (owner, 2026-12-26). His examples: raise dead, fireball, lightning attack. Looked up: a hero has at most one battle ability
  (`ABILITIES`, all of them calls that strengthen own troops), four have none; the level-up skills (`HERO_SKILLS`) are 14, mostly passive; `SPELLS` belong to mage troops. Way: a list of skills and spells for each hero and faction for him
  to choose from first; new kinds (a bolt at one target, a blast at a place, raising the dead) as data blocks, with aiming by the mouse; the computer uses them too. Belongs with 96, 105 and 111.
  **His answer to the list (2026-12-26, `docs/suggestions/README.md`):** the Grand Lancer gets no pistol volley (R3) but a supercharge, since he is cavalry: a much harder charge for him and the riders with him. He changed nothing else in the list.
  A spell costs only a waiting time "for now" (110 A), and the Lamp Bearer, a new mage hero of the Lantern Holds (M4), is made: his yes to both, 2026-12-26.
- [ ] **111. Proper visuals and animations for magic and magic attacks** (owner, 2026-12-26). Looked up: a spell shows as `view/spell_fx.gd` effects, a flash of the target's banner and a ring (`BattleView._show_spell`), one sound for nearly all
  (`spell.ogg`). Way: for each spell a cast motion (skill `unit-animation`), something that flies or falls, an impact and its own sound; the new spells of 110 get theirs at once. Pictures for him first. With 110 and 106.
- [ ] **112. A calmer, less annoying sound when units are moved before the battle** (owner, 2026-12-26). Looked up: every order plays the full order horn (`BattleAudio.order_given`, `order_horn.ogg`), in deployment too. Way: while deploying a
  short soft sound instead (a drum tap or the rustle of a banner), never more than one in a short time; the horn stays for orders in battle.
- [ ] **113. Different colours for the range of attacks and the range of influence** (owner, 2026-12-26). Looked up: the rings Space shows (`Battle.range_rings`, drawn in `BattleView`) are the side's colour, lighter or darker, for the reach of
  shooters and one aura colour (`RING_AURA`) for the hero. Way: one fixed colour for reach and a clearly different one for influence (hero's aura, calls, the Horn-Caller's aura of 107), foes' darker, with a small key in the help. With 86.
- [ ] **114. Damage and kills of a regiment, seen when the pointer is over it** (owner, 2026-12-26). Way: the name panel under the pointer (`BattleHud.show_pointed`) and the regiment's card show the damage it dealt and the foes it killed in
  this battle. With 85.
- [ ] **115. Bug: troops face the wrong way after a right click or a drawn line** (owner, 2026-12-26, two pictures: `docs/refs/2026-12-26_line_faces_wrong_1.jpg` and `_2.jpg`). Seen in them: the gold arrows (where the regiment faces) and
  the white marks (where each man looks) point different ways, and between the two pictures the line's front turned round. Looked up: the front of a line is the side of the nearest foe (`BattleSim.line_facing`), wherever that foe is, not
  the way the line was drawn or the troops march; why the men's marks differ from the arrows is not found yet (`OrderPreview._band`, `BattleView.show_marks`). To rebuild first: his line, with the foe on each side, and whether the men
  really end up as the marks say.
- [ ] **116. Bug: told where to go, troops first change their formation instead of setting off at once** (owner, 2026-12-26). Looked up: a move order lays the regiment out anew at the goal with its new width and facing (`Formations.lay_bands`),
  and `BattleSim._march` wheels and walks the block while it waits for men who lag behind their new places. Way: they set off at once as they stand and take the new width and facing on the way or on arrival. To measure: seconds from the
  order to the first metre walked, before and after. With 115.
- [ ] **117. Town screen: the buildings hover over the ground, and the night must be brighter** (owner, 2026-12-26, picture `docs/refs/2026-12-26_town_houses_hover.jpg`). Seen in it: the houses' stone feet end in a straight cut line with no
  dark edge or earth against them, there is no path to the doors, and the shadow starts beside the house. Looked up: each building is its own layer drawn over the land (`tools/blender/town.py`); whether it also stands too high is to be
  measured first. The night's light (`TownPicture.LIGHT`) falls to about 0.13 to 0.35 of the day's colour from 21:30 to 4:30. Way: every foot sunk into the ground, a dark contact edge, some earth, grass and stones against it, a worn path to
  the door, for all four towns; the night light raised until every building can be told apart, still clearly night. Before and after pictures for him.
- [ ] **118. Town screen: the people behave like people** (owner, 2026-12-26). They walk from place to place chosen by lot and vanish into the buildings; guards stand on the wall, before the gates and before the keep. Looked up: a walker goes up
  and down one road for ever and turns round at its end (`TownPicture._walk`), four to a road, and nobody stands still. Way: the roads joined into one net with the doors of the standing buildings and the gate as goals; a walker picks one by
  lot, goes in, is gone for a while and comes out there or elsewhere; guards at fixed posts that depend on the level of wall and keep, with a standing picture of their own. Fewer people at night, the guards stay. With 117.
- [ ] **119. Something special for each faction, like the cultists worshipping some deity there** (owner, 2026-12-26). Read as: a scene of its own in each faction's town screen, since it came right after 118; if he means a rule of the game or
  the battle, he will say. Looked up: the towns differ in buildings and in who walks there (`assets/ui/town/folk`), nobody does anything; the Covenant has a Temple. Way, first ideas for him to choose from: the Covenant kneels in a ring round
  the idol of its deity, a priest before it, by night with fires; the Hollow Host summons skeletons (his own idea, 2026-12-26), which climb out of open graves; the Kin dance and drum round a great fire; the Crown's gunners load cannons (his own idea, 2026-12-26), a smoking forge behind them; the Lantern
  Holds light the lamps at dusk and hold a procession. All our own inventions, no deity or symbol taken from Warhammer. With 118.
  **His answer (2026-12-26): yes to all five scenes (T1 to T5).**
- [ ] **120. Refilling regiments costs the faction's own resource, and every faction has one to manage** (owner, 2026-12-26). His examples: bones for the Hollow Host ("bones or their food"), coal for the Crown; the resources work mostly the same
  for all; the second resource is seen in the campaign's top bar beside the gold. Looked up: refilling costs gold a man, and bones too for the Dead (`Campaign.refill_plan`); stores exist for the Dead (bones), the Crown (coal, for machines
  only), the Kin (meat) and the Covenant (converts), the Lantern Holds have only their food; the top bar already shows these after the gold (`MapScreen.RESOURCES`). Way: one shared rule in data, `resource` in `CampaignData.ECONOMY` with its
  name, sign, income building and price a man; refilling is paid mostly with it and only a little gold; bones, coal, meat and converts take it over, the Lantern Holds get grain (**his yes, 2026-12-26**); shown larger in the top
  bar with the gain or loss a turn; the computer manages it by the same rule. Read "regeneration" as the refilling of regiments. Balance of the campaign measured before and after.
- [ ] **121. In the settings one must see properly that a switch is off** (owner, 2026-12-26). Seen in a picture of the Options: a switch that is on has a box with a tick, one that is off ("Show FPS in battle") shows no box at all, only an empty
  place before its words. Way: a clearly drawn empty box when off and the same box with a gold tick when on, in one place for every switch of the game (the theme, `UiTheme`), with a picture of both on the dark panel and on parchment.
