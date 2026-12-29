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
- [ ] **157 to 162. Sound effects: he has to listen** (`tools/hear_new.sh`; `docs/decisions.md`, "Sounds of their own"). What he does not like is remade.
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
- [ ] **182. The core of the men's fight in Rust: started 2026-12-29, plan `docs/plans/rust-core.md`** (same message). `docs/decisions.md` "Speed" has the measurements, `tasks/todo.md` the advice.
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
- [ ] **199. Odd movement, or a formation that sorts itself anew** ("still some weird movement or formation resorting", same message)
  Look-up: men get their places in the ranks from `Formations.assign` and `Formations.rank_slots`. He names no troop or moment; it stands beside 198, so riders after a melee are looked at first, then regiments that turn, lose men or halt.
  **Measured 2026-12-29 (six presets), not built yet.** Regiments hardly ever deal out their places anew (only at a turn of more than 100 degrees, 6 times in all). What moves is the men in a melee under Charge: they walk 2.5 m/s (foot) and
  5.4 m/s (riders) on the spot and turn back 3 to 7 times a second, although they touch their foe already. 80 to 89 % of them are shoved by their own neighbours at a full 3 m/s however little they overlap (`Crowd::push_of`, `PUSH`), and
  half want to step in closer (`STOP_AT`). Tried and taken out again: a shove as strong as the overlap is deep; standing still at contact; both. Both together bring foot from 2.5 to 1.3 m/s, but the men stand deeper in one another
  (mean overlap 0.20 to 0.29, 0.31 to 0.47 of them deep) and riders stay at 5 m/s, so theirs has another cause. Next: find the riders' cause, then change how a crowd presses as a whole; it changes the results of all battles, so the balance is measured again after it.
  **His answer (2026-12-29): "it was for some ghouls units when and it was doen by ai it was probalbly several order movement comands"**: regiments of Ghouls led by the computer, several orders to move one after the other.
- [ ] **200. The Undead cost the wrong gold in quick battles, compared with the other factions** ("the indead are unbalaced gold cost in qtukc battles comrpared to otheres factiosn", same message)
  Look-up: a quick battle pays `Campaign.unit_value` (hire and promotions) for every man (`ArmyBuilder.price`). In armies of equal gold the Dead scored +.30, +.45 and -.26 at tiers 1, 2 and 3 on 2026-12-27 (0 is even; `docs/decisions.md`, "Guns that fell a man"):
  too cheap at tiers 1 and 2, too dear at tier 3; they were left strong on purpose then. Read as: bring them level. In the campaign they pay in bones as well, so the price in the quick battle may have to be its own. Measure with `tests/army_check.gd`.
  **Cause found 2026-12-29:** a troop of the Dead costs the same gold in both, but in the campaign bones on top (`Campaign.bone_price`: Ghoul 3 gold and 1 bone, Bone Giant 90 gold and 220 bones); their gold prices were cut to about a third for that. `ArmyBuilder.price`
  and `regiment_price` count only the gold. To do: the quick battle adds what the bones are worth in gold; the campaign stays as it is. Find the worth of a bone with `tests/army_check.gd` at the three tiers.
- [ ] **201. More different animations, and animations that fit together between two men who fight each other** ("animatiosn more aniamtons divesity and synchornzoed aniamtion beetwen units who are fighting againts each otehr", 2026-12-29; "this will take probaly a bg task": large work of its own)
  Look-up: blows, blocks, flinches and deaths have several versions each already (`alts` in `GameData.ANIM`), and the poses are worked out in Rust. The renderer answers a hit: the attacker strikes and the target flinches or blocks (`UnitRenderer`, from the sim's events).
  Nothing pairs two men beyond that: no blow that is met by the fitting parry, no duel, no finishing blow with its own fall. Needs a plan first, with questions to him (which fights: all men, or heroes and big creatures first; may a pair stand still for a finishing blow; are his examples Total War's matched fights).
  Looks only, by the skill `unit-animation`; measure the frame rate before and after.
