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

- [ ] **75. Skeleton animation for animals: snakes and spiders, and the mounts and beasts there are now** **Tested 2026-12-27; his choice the same day: B, real skeletons, for all of them ("do b real skeleteons"). Being built on the branch `bones-75`.** (owner, 2026-12-25: "for the beast ones also, probably for Briarhorn Kin and horses"). Looked up: every unit is moved as stiff parts by the
  vertex shader (`GameData.ANIM`, `view/unit_anim.gdshaderinc`); a horse's leg has one joint below the hip, its back and neck do not bend. Four-legged today: horses of the riders (Squire, Rider, Outrider, Knight, Barrow Rider, Doom Rider),
  the beasts (Charger, Ghoul Hound, War Hound) and the centaurs of the Kin with the Brood Chief. The Kin on two legs (Brute, Gorehorn, Bramblehide, Horn Caller) and the men stay with stiff parts; the giants (Colossus,
  Rock Thrower, Bound Horror) only if the test is good. Way: bones in Blender, their positions baked into a texture, still one MultiMesh per look; no `Skeleton3D` per unit. **Test before anything is rebuilt:** one horse and one giant
  snake, each with stiff parts (the snake as a wave in the shader) and with baked bones, 300 of them on the field; frame rate and pictures, then he chooses. **Do it as the last one (owner, 2026-12-26), after 71.** The rider on a horse and armour on the horse must follow its back.
- [ ] **78. Music: he has to listen.** 21 weak tracks were made anew and five for the Coiled Throne added (2026-12-27); every line in `assets/sounds/SOURCES.txt` says "not yet heard by the owner". What he does not like is remade with the skill `game-music`.
- [ ] **127. A button for running** (owner, 2026-12-27: "notes button for running"). Read as: a plate on the battle screen that lets the selected regiments run or walk. Looked up: today they run by a double right click, and F12 switches between running and walking
  (action `run`, `game/battle.gd`, `game/controls.gd`); the oak plates above the group cards (`ui/battle_hud.gd`) have none for it.
- [ ] **128. No sword pointer over the enemy hero** (owner, 2026-12-27: "when clickogn on emeenmy hero there is no sword icon change on mouse"). Looked up (read in the code, not tried): in battle `cursor_at` gets its foe from `foe_band_at`, `game/battle.gd`,
  which skips everyone without a regiment (`u.band != -1`), and a hero has none. A right click there probably does not order an attack on him either: check both together. If he meant the campaign map, the pointer there comes from `hover_action`, `ui/map_screen.gd`.
- [ ] **129. The range in the information about a unit** (owner, 2026-12-27: "in the informations about units htere should be also range"). Looked up: the big stats panel (`ui/unit_stats.gd`) has a row "Reach ... m" for every unit; it is not called range, and the short
  information (the tooltip and rows of a card, `stat_rows` in `ui/unit_card.gd`) still has to be checked. Way: shooters, mages and engines show "Range N m" everywhere a unit is described: battle card, stats panel, recruiting, army list.
- [ ] **130. The Powder Master holds a pistol in his second hand** (owner, 2026-12-27: "powder mastor shoulc have on the second hand pisttols"). Looked up: `powder_master` in `tools/blender/units.py` carries the linstock in his right hand; his left hand is empty.
  Way: a pistol in the left fist, gripped and pointing forward, checked with the skill `blender-asset-check`; then `tools/build_units.sh powder_master`. Looks only, his fighting stays as it is unless the owner says he should shoot it.
- [ ] **131. The Briarhorn Kin walk through the fire in their town** (owner, 2026-12-27: "briharon kin are passin through the fire in the town"). Looked up: the main path of their town runs straight over the bonfire. In `assets/ui/town/beasts/places.json` the
  walking points 11 to 15 of `net` stand at x 1278 to 1280, y 1036 to 946, and the fire is at (1280, 982). Way: the paths go round the fire (`tools/blender/town_net.py`), with a check that no walking point or link of any faction's town touches a fire; look at the other three towns too.
- [ ] **132. Proper animations for bracing in the spear wall** (owner, 2026-12-27: "popre spear wall bracing aniamtiosn"). Looked up: the formation "spears" (`GameData.SHAPES`) changes only numbers and spacing. The renderer (`view/unit_renderer.gd`) does not know the formation, so the men stand in the
  common `idle` and strike with `thrust`. Way: taking the stance (a step back, knees bent, the butt of the shaft set in the ground, the point forward at chest height), holding it, a short thrust out of it, and standing up again; the front rank low, the ranks behind with the shaft over it. For every troop
  that may form the spear wall: pikes, halberds and spears of all factions. Look at the shield wall as well: the renderer does not know that formation either. Through the skill `unit-animation`, proved in a battle.
- [ ] **133. One must see whether the spear wall or another formation is on or off** (owner, 2026-12-27: "the separ wall baattle and other foramtion visbilitythat it turned on off"). Looked up: the formation plates (`set_orders`, `ui/command_bar.gd`) are only grey or usable; the lit
  state that the free fire plate has (`Plate.lit`) is not used for them. The formation of a regiment shows only as a small sign on its card (`"shape_" + bd.shape`, `ui/battle_hud.gd`), nothing on the field. Way: the plate of the formation the selection stands in is lit, a second press puts it out
  (back to the line), and the regiment on the field shows it as well (a sign at its banner). The men's own stance comes with 132.
- [ ] **134. The defeat screen lists the units, not the totals of units** (owner, 2026-12-27: "deafut screen should list units not the toals of units"). Read as: one entry for each regiment, not one sum for each troop type. Looked up: after a quick battle `_fill_result_cards` (`ui/battle_hud.gd`) makes one card
  per troop type with all its men added up. In the campaign `_fill_sides` (`game/campaign_scene.gd`) has a card per regiment, but adds them up by type (`_by_type`) once there are more than `MAX_CARDS`, and a defeat adds the line "N of your men are lost, M got away". Way: both list every regiment
  with its name, its men left and lost; a long list scrolls instead of being added up. The same panel serves victory, so it changes there too.
- [ ] **135. The Crown's troops feel weak, above all their gunpowder guns** (owner, 2026-12-27: "the troops for crwon are feeling weaikng expiecial yhteir gunpowder guns"). Looked up: on paper the hand guns are not weak. Musketeer 85 damage every 9 s = 9.4 a second against 4.9 for the Crossbowman, 5.0 for
  the Longbowman, 5.3 for the Wight Archer. So the weakness shows in the fight, likely causes, none measured: few volleys before contact (one shot in 9 s, reach 62 m); a shot of 85 is wasted on a man with 26 to 50 health; friends in the line of fire spoil flat shots. Weak on paper too: Grenadier 2.2 a second,
  Ribauldequin (280 gold) and Mortar (225 gold) 60 damage every 14 s, area not counted. Known: in the fights of 6000 gold each the Crown lost all 8 against the Cult and the Dead (`docs/decisions.md`, "The Sun-Forged Crown"), and in campaigns it has few men. Way: first measure his situation, army against army deployed in
  full: damage done per man and gold for each gun, shots fired, shots wasted, next to the shooters of the other factions; then raise what falls short in `data/`. The feel counts as well: a volley must visibly throw men down and break the front rank's morale.
- [ ] **136. Gold: troops of the higher tiers cost too much, and the factions are not consistent with each other** (owner, 2026-12-27: "and gold balncing too high cost for higer tier stroops band incostienceies betweens factions"). Looked up: price of one man with all his promotions (`Campaign.unit_value`: `cost` plus `up`), tier 1 / 2 / 3:

  | Faction | Foot | Shooters | Riders |
  |---|---|---|---|
  | Lantern Holds | 20 / 50 / 100 | 25 / 53 / 103 | 30 / 70 / 130 |
  | Hollow Host | 3 / 15 / 75 | 7 / 32 / 82 | 10 / 50 / 105 |
  | Crown | 25 / 65 / 145 | 50 / 90 / 180 | 40 / 100 / 190 |
  | Kin | 25 / 60 / 120 | 34 / none / none | 45 / 105 / 185 |
  | Covenant | 28 / 63 / 108 | 18 / 48 / 108 | none |
  | Coiled Throne | 23 / 58 / 138 | 27 / 77 / 157 | 42 / 122 / none |

  A tier 3 man costs 4 to 6 times his tier 1 (the Host up to 25 times); the same tier 3 costs up to 2.2 times as much in another faction (Wight Archer 82, Longbowman 103, Longshot 180), and the Crown, which feels weak (135), is dearest at tier 3 in every class. Way: measure what a man of each tier is worth in a fight for his gold, then set `cost`, `up` and `upkeep` by one common rule
  (tier 3 clearly cheaper than now), with differences between factions only where they are meant (the Host cheap and many). Then fit the campaign's income and the computer's buying again. Together with 135.
- [ ] **137. General bug hunt** (owner, 2026-12-27: "make three notes one note would frog eranl bug hunt ... for each you would craten an inpendent agent of cluede modeels who would serach the germa for possiblbe issues"). One independent Claude agent goes through the whole game for faults: code that can go wrong, wrong results,
  errors in the log, saves, sieges, campaign turns with every faction. It reads the code and also plays on a hidden screen (`tools/playtest.sh`).
- [ ] **138. Hunt for inconsistencies in the UI** (owner, same message: "second note for incostinceis in ui"). A second independent Claude agent looks at every screen (menu, campaign, town, battle, help, results) for the same thing shown or named in different ways, missing information, signs without meaning, text that is cut off or
  does not match the numbers. By the owner's rules: icons and numbers, no key names beside buttons, Total War habits.
- [ ] **139. Hunt for faults in playability, movement and mechanics** (owner, same message: "third in playabilty movements and mechanics"). A third independent Claude agent fights battles of whole army against whole army, sieges and campaign turns with a mouse on a hidden screen: orders that do not do what one expects, odd walking and turning,
  men who get stuck, rules that cannot be seen or do not pay.

  For 137 to 139: the three agents work independently of each other and only search, they change nothing. Each brief carries the list of open notes, so that known faults do not come back as new. Every finding comes with how to see it again (a picture, a seed or the place in the code) and how bad it is; the main session tries each one before
  it counts. Then the owner gets one list, the worst first, and what he wants done becomes notes of its own. No more than two Godot runs at once (memory).
- [ ] **140. Higher-tier troops give less strength for their gold than lower-tier ones** (owner, 2026-12-27: "aslo note the highertier troops feel weaker compared gold / strenght comperea to lowe riter units htey are tot exponsieve"). Belongs to 136. Looked up, on paper only (men squared x health x damage a second for the same gold, without armour, reach,
  charges and morale; tier 1 of the line = 100 %): tier 2 mostly 30 to 65 %, tier 3 mostly 8 to 33 %. Examples: Halberdier 19 %, Longbowman 24 %, Knight 33 %, Sun Guard 8 %, Longshot 9 %, Coil Guard 13 %, Deathless Guard 6 %. Exceptions: Cuirassier 124 %, Centaur Lancer 178 %, Stampede Lord 109 %. Two promotions make a man
  weaker by these numbers: Grenadier (0.4 of a Musketeer, his blast not counted) and Brood Rider (0.2 of a Spider Rider). Way: the target of 136 is that the same gold in a higher tier wins about evenly in a fought battle, and better where fewer men are an advantage (upkeep, places in the army); proved by battles, not by this sum.
- [ ] **141. The Coiled Throne less green, and more like snakes than lizards** (owner, 2026-12-27: "coudl aslo make them less grenn and use diffetent coudlour so they dont llok like lizards but more like snamkes for the snake faction"). Looked up: nearly all of them share the skin colours `scale`, `scale_dark` and `belly` in `tools/blender/units.py`, both greens dark; the young ones
  go on two legs with a thick tail and a blunt head, which reads as a lizard. Way: colours of real snakes by kind and rank (sand and brown bands, black with red or yellow rings, bone white, copper) with banded or diamond patterns on the back; a flat wedge-shaped head, a cobra's hood, slit eyes, fangs and a forked tongue, a longer and thinner neck,
  narrow hips; their cards, town folk and pictures in the same colours. Checked with `blender-asset-check`; first a picture of two or three colour sets for him to choose from.
- [ ] **142. The Hunting Cat becomes a sabre-toothed cat like Smilodon fatalis** (owner, 2026-12-27: "change model for the hunting cat mae llook like smilodin fatalis the saber totohed cat"). Looked up: `hunting_cat` in `tools/blender/units.py` is a slim spotted cat with a long tail, on the skeleton `cat`. Way: two long curved sabre teeth well below the jaw, a mouth
  that opens very wide, a heavy chest and thick neck, strong short forelegs with big paws, a back that falls towards lower hindquarters, a short stub of a tail; its own joints for that build (`SKELETONS.cat`). Its blow: it grips with the forelegs, throws the prey down and bites from above. Heavier and shorter than now, with its card picture.
  Whether a new name and other numbers go with it is his to say; the numbers stay until then. Checked with `blender-asset-check` and `unit-animation`.
