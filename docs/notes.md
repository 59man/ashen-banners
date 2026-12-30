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
- **GitHub:** one push of `main` when all notes are done, not before.

## Notes

- [x] **78. Music: he has listened (2026-12-27); his judgement is 143 to 156.** 21 weak tracks were made anew and five for the Coiled Throne added (2026-12-27); every line in `assets/sounds/SOURCES.txt` says "not yet heard by the owner". What he does not like is remade with the skill `game-music`.

- [x] **143 to 156. Music: he has heard it, "music for now is fine"** (2026-12-27). Left for later, only if he asks: battle music for the Throne that is mysterious, a second organ piece for the Dead.
- [x] **175. The hero panel redone, with the hero as a real 3D model that changes** ("coudl you note do redo poprely the menu of the hero panel to look bettwer like coudl there real blender hero whihc could change with the traits and experecinece and aslo wit hthe newly itesm added - notthiscoudl be also be seen on baatlefiedl"). Look-up: `HeroPanel` shows a small picture, texts and gear slots;
  each of the 25 hero types has one fixed model (`tools/blender/units.py`), the item slots are weapon, armour, helmet, shield, banner and trinket (`GameData.ITEMS`). Wanted: the hero standing in the panel, his look changing with level, traits and worn items, and the same look on the battlefield. Too big for a note task: a short design with his answers first (what is seen of an item, how many steps
  of experience, all factions at once or one first), then its own plan, by the skills `blender-asset-check` and `unit-animation`.
  His answers, 2026-12-27: **every** item shows on the 3D hero, not only the big ones, and traits and experience also show, by something one sees or by other animations ("3d evetyrihng even there could something visible or differnent animations with the added traits and experince about hero"). Start with one faction so he can judge it.
  Answer (2026-12-27): start with the Humans. All 25 heroes built 2026-12-28 (`docs/decisions.md`, "The hero one can see").
  **State 2026-12-28: the five heroes of the Humans are built and on `main`** (panel, battle, map). Open: his judgement, then the other five factions.
  To judge them: `tools/hero_room.sh` (2026-12-28; he asked where he can see it properly).
  **His word on the Humans, 2026-12-28: "looks good".** So the other five factions follow (plan step 9), after 192.
- [x] **176. Side roads and treasures** (built 2026-12-28). Every camp has a road of its own that ends at it, and 2 to 4 unguarded treasures (gold or the finder's own second resource) lie in the wild at the end of one; an army takes a treasure by marching there, the computer factions do too. `docs/decisions.md`, "Side roads and treasures".
- [x] **177. Checked: what the enemies do in his save, slot 2** (turn 18, the Cult, normal, 13 towns). They hardly fight one another. The Kin and the Coiled Throne are already gone; the Lantern Holds and the Crown have one town and about 200 men each, the Hollow Host two towns and 459 men. Played 25 turns on with him idle: five attacks in all by the three of them (Humans on Crown, Crown on Humans, Dead on Crown, two on him),
  one town changed hands between them, and the **five unclaimed towns stayed empty for all 43 turns**. Only the Hollow Host grew (2614 men). Reported to him; if they shall take empty towns and fight one another more, that is a note of its own once he says so.
- [x] **178. The Lessons sign is part of the main menu's picture** (built 2026-12-28): a straw practice dummy beside the way in each of the six pictures, the faction's own board hung from its arms, a wooden sword leaning on it; it lights up when pointed at.
- [x] **179. The people in the towns** (built 2026-12-28): the soldiers in the streets, at the gates and on the walls are the troops that really lie in the town, drawn from their own models; townspeople are new models in the same style. `docs/decisions.md`, "The people of the towns".
- [x] **183. Test the computer's skill on every difficulty, fully, once 181 is fixed** ("make note to then fully test the competen of ai on every difficulty that it works this is pretty big problem"). Look-up: levels in `CampaignData.AI_LEVELS` (easy, normal, hard) and what they change in battle (`SideAI.knobs`). To measure over many maps, every faction and every level: towns known, taken and lost, attacks, gold left lying, armies without men, men in the field, and whether
  hard beats normal and normal beats easy; the same for field battles and sieges. Nothing counts as working without its numbers.
  Answer (2026-12-27): "yes only play more smarter /aggresive - or also have bigger player bias so it go more against the player": no extra gold or men; harder means smarter and more aggressive, and the harder it is the more the computer factions lean towards attacking the player. First measurement: in the open field Easy beat Normal 4 to 0 with the Crown, the Beasts and the Throne (`tests/ai_skill.gd`).
  **State 2026-12-28:** measured and on `main`; in battle Hard beats Normal 27:9 and Easy 36:0, and storms and holds towns somewhat better (`docs/decisions.md`, "Does harder play better?"). **Open: on the campaign map Hard does
  not attack the person more often than Normal** (3.6 against 3.9 attacks in 40 turns): most computer factions never find his towns in the fog. Asked him how they may find him sooner.
  **Answer (2026-12-28):** "better scouting no advatage through computer": they scout better, by the same rules and the same fog as a player; no rumours and no hidden knowledge. Built straight after 175.
  **Built 2026-12-28:** Hard hires a scout and wastes no marches: 2.6 attacks on the person a game instead of 1.8, level with Normal; even perfect knowledge would give only 2.65 (`docs/decisions.md`, "Better scouting"). Hard above Normal on the map would need bolder or bigger armies: his decision.
  **His answer, 2026-12-28: "183 yes":** Hard shall be bolder on the map, so that it presses him harder than Normal; still by decisions only, no extra gold, men or knowledge.
  **Built 2026-12-28, the bolder Hard:** only a foe who would take the town calls a Hard army home. On 40 fresh maps he is attacked 3.4 times a game (Normal 2.3, Hard before 2.5); numbers in `docs/decisions.md`.
- [x] **184. The serpent riders on spiders** (built 2026-12-28): the hips rest on a full coil on the saddle, the tail goes round the spider's waist with its tip up on the back.
- [x] **189. The Hollow Host's summoned dead come out of the graveyard in one smooth motion** ("note on hoolow host undead the sunmmong shoudl move from grazeard and not ksip few step nad alredz the asset so it does not change")
  Read as: the dead who are called up climb out of a grave and walk on from it, without skipping steps of the motion, and are drawn from the first moment as the troop they will be, so the model does not change on the way.
  Look-up: in battle a raised man simply appears at the spot (`BattleSim._spawn_raised`, event `raise`) and the view only draws a ring and removes the body near it (`UnitRenderer.BODY_NEAR`). The town has a graveyard too
  (`CampaignData`, building `graveyard`). To be confirmed: battle, the town picture, or both. By the skill `unit-animation`.
  **Built 2026-12-28, for both:** in battle and in the town a Ghoul claws his way out of the grave in one motion, in his final model, and walks off from that spot (`docs/decisions.md`, "The dead climb out of their graves").
- [x] **190. Error lines in the terminal when the game closes** (he pasted them: "1 RID allocations of type Texture were leaked at exit", "Texture with GL ID of 22: leaked 5460 bytes", "Parameter RenderingServer::get_singleton() is null").
  Look-up: harmless, they come only after the game has ended. One picture of 32 x 32 pixels (5460 bytes with its smaller copies) is kept in a static variable and freed after the graphics have shut down; the likely one is
  the mouse pointer (`ui/cursors.gd`, `_made`). To do: let go of such pictures when the game closes, and check that the lines are gone.
  **Built 2026-12-28:** the mouse pointer's picture was the one kept too long; it is handed back when the game closes (`ui/cursors.gd`). No error line any more from the menu, a battle or a campaign.
- [x] **191. The hero panel shows the hero's own stats too** ("in thea panel tehers hould aslo hist stats", said on seeing the new panel of note 175)
  Look-up: the right column of `ui/hero_panel.gd` lists only what level, items and traits add (`EFFECT_ICONS`, `EFFECT_WHO`), not his own numbers. Wanted: health, damage, armour, speed, range and so on as symbol and number, as he
  goes into battle with level and items counted, and the change while an item in the pack is pointed at.
  **Built 2026-12-28:** his numbers in battle stand under him in the panel, and pointing at an item shows what it would change, green or red (`UnitStats.hero_numbers`, the same sum as `BattleSim.spawn`).
- [x] **192. The Captain rides a horse** ("looks good just make the capitan mounted so it has an horse", on the heroes of 175)
  Look-up: `GameData.UNITS.hero` has no `rig`, so he is a man on foot (speed 9.5; the riding Grand Lancer has `rig = "rider"` and 12.5). His pieces `hero_look.glb` are made for a standing man; every item, rank and mark must sit on a rider,
  the cloak over the horse's back, each weapon with a rider's blow; also the stone in the panel, the map figure, the card picture, ladders and stairs (a rider climbs none), and what a horse means for his numbers.
  **Built 2026-12-28:** horse, saddle and blows from the saddle for sword, axe and glaive, in the panel, in battle, on the map and on his card; speed 12.0 (was 9.5) and a charge.
- [x] **193. Eight sounds made anew** ("music snakes loop needs to be redone aslos erpent 1 and 2 to some like serpensniake hrose die and 2 also canoon 1 and 2 adn 3", while listening with `tools/hear_new.sh`)
  Read as: `snake_loop`; `serpent_1` and `serpent_2`, which shall sound like a real snake; `horse_die_1` and `horse_die_2`; `cannon_1`, `cannon_2` and `cannon_3`. "Music" is taken for the sound `snake_loop`, not the Throne's battle music (he found that fine on 2026-12-27).
  Look-up: all from Stable Audio 3 (`tools/make_sfx.py`, prompts in `assets/sounds/SOURCES.txt`); the serpents were ordered as "monster roars". The Freesound search is the other source for real snakes, horses and guns. Through `tools/gpu_guard.sh`.
  What he does not name among the clips up to there is not yet judged: he may still be listening.
  **Built 2026-12-28 from real recordings** (rattlesnake, frightened horses, guns at reenactments), not generated; sources and licences in `assets/sounds/SOURCES.txt`. For him to hear: `tools/hear_new.sh "note 193"`.
- [x] **194. Battle music 2 and 3 without stops** ("battle mnuisc 2 has weird stops in the music at least one else ok / battle music 3 ahs weird 2 stops and changes between stops sound ahrmoniyation adn loud harmoyniazion shoudl be doen on this track"; "listen th the beaset music that was ok")
  Look-up: `battle_music_2` has a hole of 0.85 s at 17.5 s and one of 0.7 s at 101 s; `battle_music_3` holes of 0.9 s at 19.3 s and 23.4 s with other music between them, and is 13 dB louder at once at 128 s. Cause: `tools/make_music.sh`
  shortens every silence to 0.3 s and puts the two sides together as they are. Wanted: the same pieces, joined where harmony and beat agree, and an even loudness in 3. The Beasts' battle music is fine.
  **Built 2026-12-28:** both are the same pieces, joined where the tune, beat and loudness of the two sides agree (`tools/mend_music.py`): 2 is 104 s now (was 144), 3 is 113 s (was 141) and its loudness even (7 dB between loud and quiet, was 14). `tools/make_music.sh` joins new tracks the same way. He has not heard them yet.
- [x] **195. `tools/hear_new.sh` remembers what he has heard** ("could zou edit shell taht would mark the music i lisetned so wehn the ni peopned again it oulf not star form begginig")
  Look-up: the script starts at the first clip every time. Wanted: a clip that was played or skipped with q is not played again until its file changes.
  **Built 2026-12-28:** kept in `~/.local/state/ashen-banners/heard`; `--again` starts from the beginning.
- [x] **196. Battle music: high and loud sounds, and Crown 3 anew** ("battle music crown 3 has weir backourn g lie honking varhasn and the end is bsliglty broke so change thistra ck compeltelet"; "battle music crown there is some uncontabel huig h osund decibel sound also too loud decibel for some aprts"; "cult music 3 battle also hugh pith high soundign sound htere"; "battle music dead 3 als ohuigh pitch osund or loud sounds there"; "battle music dead aslo hig hsound")
  Read as: `battle_music_crown_3` is made anew (it sounds like honking cars, its end is broken); `battle_music_crown`, `battle_music_cult_3`, `battle_music_dead` and `battle_music_dead_3` lose their uncomfortable high tones and their too loud parts.
  Pauses in the other tracks: he listens first and names the tracks ("i will listen ot toehr before removing so wait"). Nothing is taken out before that.
  Added the same day ("alsaprt of the musics has some weird sound or sound whihc are relaly almost uncorfotable for hearing porbably some hug hdecibe lsound could you finmd it and remove it"): look through all tracks for it, not only the four.
  Also named: `campaign_music_cult_2` ("campaign_music_cult_2 aslo weird hgh sund").
  `campaign_music_throne_2` is made anew ("campaign_music_throne_2 aslo bad sounding and huig hpith music").
  Then: "check the huigh nteo for allm usic trac ks": every track of the game.
  **Built 2026-12-28:** no whistle and no distortion in any track; what hurt were single notes at 900 to 1800 Hz, 5 to 15 dB over the rest, turned down in all tracks (`tools/mend_music.py --soft`; in the tracks he had not complained about only the notes). `battle_music_crown_3` and `campaign_music_throne_2` are new. Heard by him the same day: "new music ok so for now all okay".
- [x] **197. Beasts' campaign music: stops, and one long note at the beginning** ("campoain music betas stops and long music one on note at begging")
  Look-up: `campaign_music_beasts` stops at 2.8, 27.4 and 39.0 s, `_2` at 26.2, 51.0 and 67.2 s, `_3` at 12.3 and 56.2 s. The stops go out, the long held note at the start is cut or shortened.
  **Built 2026-12-28:** `campaign_music_beasts` held one note for 16 s and is made anew (100 s); 2 (114 s) and 3 (63 s, was 143 s) are joined without their stops. Heard by him the same day: "new music ok so for now all okay".
- [ ] **201. More different animations, and animations that fit together between two men who fight each other** ("animatiosn more aniamtons divesity and synchornzoed aniamtion beetwen units who are fighting againts each otehr", 2026-12-29; "this will take probaly a bg task": large work of its own)
  Look-up: blows, blocks, flinches and deaths have several versions each already (`alts` in `GameData.ANIM`), and the poses are worked out in Rust. The renderer answers a hit: the attacker strikes and the target flinches or blocks (`UnitRenderer`, from the sim's events).
  Nothing pairs two men beyond that: no blow that is met by the fitting parry, no duel, no finishing blow with its own fall. Needs a plan first, with questions to him (which fights: all men, or heroes and big creatures first; may a pair stand still for a finishing blow; are his examples Total War's matched fights).
  Looks only, by the skill `unit-animation`; measure the frame rate before and after.
  **Found 2026-12-30 (read in the code and measured):** the simulation does a blow in one instant, and `MenView.play` starts the attacker's clip and the target's answer together. The weapon lands 0.24 to 0.56 s later (`land` in `GameData.ANIM`), so in a
  melee a man flinches or falls before he is struck; arrows are held back until they land (`_held_deaths`), blows are not. A man in the middle of his own blow does not answer at all. The answer (block or flinch) hangs on his shield, not on the blow.
  30 kinds on foot share the `strike` clips; 88 of 128 clip ids are used, but men and giants share a page of 63 with only 4 free (`docs/plans/fight-exchanges.md`, "The limit on clips"). Holding the answer back until `land` is the base of anything that shall fit together.
  **His answer (2026-12-30):** "when two units go against each other, or multiple against one, it should be more synchronized: the unit is responding to the enemy's attacks and the attacker to the defender's; and this should be across all variations; the
  variations is a possible goal but don't know if possible" (spelling mended). Read as: every man of every kind, not only heroes; blow and answer fit together, one against one and several against one; more different motions as far as it can be done.
  He added: "it's like reactions to attacks and defense, the animations also" (spelling mended): attacks and defences each have motions of their own, and each man reacts to what the other does.
  **He chose the exchanges in which fighters take turns, looks only (2026-12-30: "ok lets start with B").** He added: a kill shall be seen as an animation of its own. Plan: `docs/plans/fight-exchanges.md`, part 1 (timing and turns) is built; parts 2 and 3 are open.
  **Measured (four battles of 1200 men and fewer, melee only):** a man strikes every 0.8 s and is struck every 0.10 to 0.13 s (median; sweeping blows count for each man they reach); in 3 s nearly half are struck by three or more; 32 to 43 % are in their own swing when a blow
  lands; only 5 to 21 % of the blows go to a man who aims at the striker; 1 to 2 % kill in the open field. So not every blow can be shown with its answer.
- [ ] **202. Heads and limbs cut off in the fight animations** ("also note about possible body part decapitation or beheadings", "for the animation", spelling mended; 2026-12-30). *Look-up:* arms and legs are parts of their own in the models (`GameData.PARTS`), the head of a man
  is not (`neck` is the mounts'), so the models of men need one part more; the shader can hide a part, the piece that flies off would be a small mesh of its own. A finishing blow of the plan `docs/plans/fight-exchanges.md`, part 2. **His answers (2026-12-30):** about 1 in 10 kills, only by swords and axes ("ok"); a switch in the options turns it off ("ok do switch").
- [ ] **203. Special animations against giants, and for giants who fight each other** ("also there could be special animations against giants vs giants fighting against each other", spelling mended; 2026-12-30). Read as both: men against a giant, and giant against giant. *Look-up:* giants have 8 clips and share a page of 63 with the men;
  a page of their own (plan `docs/plans/fight-exchanges.md`, "The limit on clips") gives them 55 free. Part 2 of that plan.
- [ ] **204. The screens after a battle, redone properly, icons instead of text** ("additional, with screenshot: redo properly this post battle screens again, use more icons instead of text", spelling mended; 2026-12-30). *Look-up:* two screens: `BattleHud._build_result` and `_fill_result_cards` (`ui/battle_hud.gd`: heading, "X against Y",
  "Battle time", "lost 5 of 40, killed 12" as words, then the cards), and in a campaign the campaign's own panel after it. **His screenshot shows the campaign's panel** ("VICTORY - Field battle", `game/campaign_scene.gd`; kept as `docs/refs/note-204-battle-report.png` until the note is built). `UnitIcons` and `InkIcons` hold the symbols.
  Seen in it: hero, bones, gold and experience as four lines of words ("Sexton Grael: 16 experience. Bones: 15.", "Gold: +60", "Experience: +40"); "Attackers: The Hollow Host, lost 5 of 360 troops, killed 32" as a sentence; 13 equal cards of one Ribauldequin each, so that the last regiment falls below the edge and the list scrolls.
- [ ] **205. The hero steered like every other unit: click to move, click to attack** ("the hero could also be controlled like other units, so to click to move and click to attack", spelling mended; 2026-12-30). *Look-up:* today a person walks him by keys (`BattleSim._steered`) or lets him fight alone (`SimSide.hero_auto`, key J); a click
  orders regiments only. To settle when built: whether the keys stay beside it.
- [ ] **206. An army without ladders or siege engines may storm a walled town** ("check my captain, he could have attacked the settlement even though I did not have ladders or siege equipment, why could I do that", spelling mended; 2026-12-30). *Look-up, with his own save of turn 4:* the Hollow Host's army (Ghouls, two `shooter`, two `charger`) stormed a
  city with wall level 1 on the turn it came, with 0 ladders. `Campaign.can_assault` lets any army in that has a unit with `breaks_walls`, and the Dead's riders (`charger`) have it since the first sieges (`docs/decisions.md`, "Chargers"), beside the real engines and giants. Proposal: take it from the riders, so that they need ladders or an engine
  like everybody; then look again at how the computer's Dead take towns and at the siege balance.
- [ ] **207. Bug: besieging infantry cannot get on the walls when ordered, though the gate is broken** ("bug: infantry as besieging units won't or can't get on the wall when ordered to when they should be able; the gate is broken but units still can't get on walls", spelling mended; 2026-12-30). His screenshot, `docs/refs/note-207-besiegers-and-the-wall.png`:
  his men stand in the town, archers of the defender still shoot from the wall over the street. *Look-up (read in the code, not rebuilt yet):* `BattleSim._wall_plan` returns nothing for any side but the defender (`side != defender`), so an attacker's order onto a wall is a plain move; attackers get up by ladders only. To build: attackers inside the town
  take the stair doors, by order; look at the computer's attackers too (they should clear the wall by the same rule) and at doors held by a foe (`_door_free`).
- [ ] **208. A click on an enemy hero on the campaign map tells about his army** ("when clicking on an enemy hero there should be some information about the army, like how many units and possibly what types of units; it would depend on scouting plus how long he was in his scouting vision", spelling mended; 2026-12-30).
  *Look-up:* today a click on a foe army drops the selection (`docs/decisions.md`, "click ... a foe army ... the selection is dropped") and shows nothing. `Campaign.in_sight` knows the cells a faction sees now, `army_sight` a scouting bonus of the hero; nothing counts how long an army has been seen, so that count is new and goes into the save.
  To settle with him: the steps (for example at once a rough size, after a turn in sight the kinds, after two the numbers). The computer gets the same knowledge and no more.
- [ ] **209. "Select all cavalry" gets a horse as its icon** ("better icon for select all cavalry, make it a horse so it can be recognized that it is cavalry", spelling mended; 2026-12-30). A button of the battle's command bar (`ui/command_bar.gd`, `ui/ink_icons.gd`); the regiment cards have a horse's head already.
