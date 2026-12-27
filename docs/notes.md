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
- [ ] **175. The hero panel redone, with the hero as a real 3D model that changes** ("coudl you note do redo poprely the menu of the hero panel to look bettwer like coudl there real blender hero whihc could change with the traits and experecinece and aslo wit hthe newly itesm added - notthiscoudl be also be seen on baatlefiedl"). Look-up: `HeroPanel` shows a small picture, texts and gear slots;
  each of the 25 hero types has one fixed model (`tools/blender/units.py`), the item slots are weapon, armour, helmet, shield, banner and trinket (`GameData.ITEMS`). Wanted: the hero standing in the panel, his look changing with level, traits and worn items, and the same look on the battlefield. Too big for a note task: a short design with his answers first (what is seen of an item, how many steps
  of experience, all factions at once or one first), then its own plan, by the skills `blender-asset-check` and `unit-animation`.
  His answers, 2026-12-27: **every** item shows on the 3D hero, not only the big ones, and traits and experience also show, by something one sees or by other animations ("3d evetyrihng even there could something visible or differnent animations with the added traits and experince about hero"). Start with one faction so he can judge it.
- [ ] **176. More roads on the map, not all to towns: some lead to neutral armies one can meet** ("note more orad on map the reoad does not have to lead to other towens but to some random netraul amries neocoutners"). Look-up: the generated map joins its towns by roads only; the neutral camps (`state.camps`) stand off them. Wanted: more roads, side roads that end at a camp or run on into the
  wild, so that following one is worth it. By the skill `map-check`: count over many seeds before and after.
- [x] **177. Checked: what the enemies do in his save, slot 2** (turn 18, the Cult, normal, 13 towns). They hardly fight one another. The Kin and the Coiled Throne are already gone; the Lantern Holds and the Crown have one town and about 200 men each, the Hollow Host two towns and 459 men. Played 25 turns on with him idle: five attacks in all by the three of them (Humans on Crown, Crown on Humans, Dead on Crown, two on him),
  one town changed hands between them, and the **five unclaimed towns stayed empty for all 43 turns**. Only the Hollow Host grew (2614 men). Reported to him; if they shall take empty towns and fight one another more, that is a note of its own once he says so.
- [ ] **178. The lessons button belongs into the main menu's picture, with a plate of its own in its style** ("can you porpeley integeerate the lessons button i nthe starter screen make it for him an unuque mepaltes wich math the style of the screen"; "mepaltes" read as nameplates). Look-up: the other entries of the main menu are painted into each faction's picture (`tools/blender/menu.py`,
  `assets/ui/menu/<kind>/`, places in `places.json`); the lessons button (`game/main_menu.gd`) is a plain one laid over it. Wanted: a sign made in Blender like the others, one for each faction's street, lit when pointed at. By the skill `blender-asset-check`.
- [ ] **179. The people who move about in the town look better, perhaps with the troops' own models** ("could you also imprve the moving untios in the town is it possible or use blender asset we have fo troops in town ?"). Look-up: yes, possible: the walkers of the town screen are flat pictures made by `tools/blender/folk.py`, the town is a painted scene (`town.py`). The troops' models (`units.py`) and their
  motions exist already; they can be rendered as picture strips in the town's own angle and light, so guards and soldiers in town are the troops one really has there. By the skills `blender-asset-check` and `unit-animation`.
- [ ] **180. A siege is seen on the campaign map** ("the prbolem with thew button siege i found that it is in legft upper corner but i did not see how long the ladders will take to build wihic is issue also in the map there is no visualwil view that the town is bessieg and that the heor is beeseiegin can you dchange and make bessing be views on map cmpain"). Look-up: the list at the
  top left (`RealmRibbon`) shows "Storm <town>" only once the assault is possible; while the ladders are built it says nothing. On the map a besieged town looks like any other. Wanted: the siege and its countdown in the list from the first turn, and on the map a siege one can see: a camp and works round the town, the besieging hero before it, a sign with the turns.
- [ ] **181. The computer's factions take empty towns and fight one another more** (his yes to the question from note 177, 2026-12-27: "yes do everything except the rewrites in urst that just keep as noted for future sesisons"). Look-up: note 177; first find out why five unclaimed towns stayed empty for 43 turns in his save. Same rules as for him, no knowledge through the fog.
- [ ] **182. The core of the men's fight in Rust: only noted, for a later session** (same message). `docs/decisions.md` "Speed" has the measurements, `tasks/todo.md` the advice.
- [ ] **183. Test the computer's skill on every difficulty, fully, once 181 is fixed** ("make note to then fully test the competen of ai on every difficulty that it works this is pretty big problem"). Look-up: levels in `CampaignData.AI_LEVELS` (easy, normal, hard) and what they change in battle (`SideAI.knobs`). To measure over many maps, every faction and every level: towns known, taken and lost, attacks, gold left lying, armies without men, men in the field, and whether
  hard beats normal and normal beats easy; the same for field battles and sieges. Nothing counts as working without its numbers.
- [ ] **184. The riders of the snake people have a serpent's lower body, no legs** ("aslo for spieder riders and other cretures for the crown riding cretures they still have legs they shoudl be changer to have the lower seprent boddy as other uniti in faction"). Look-up: he says "crown"; the snake people are the Coiled Throne. `tools/blender/units.py`: `spider_rider`, `brood_rider`, and the mounted `coiled_queen` to check, with every other rider of
  that faction. The tail winds round the saddle and hangs down the side. Skills `blender-asset-check` and `unit-animation`; rebuild with `tools/build_units.sh`, card pictures too.
- [ ] **185. More and different death sounds, and quieter** ("differne death sounds we need them more than on aslo more queiter / not so loud"). Look-up: every human soldier dies with the same single file, `death.ogg`, up to four times a second (`BattleAudio.CALL_GAP.death` 0.25 s); most creatures have one cry, a few two. Wanted: eight or more different cries of men (young, old, short, choked), women's for the troops that are women, more for the creatures, all quieter than the blows; made with `tools/make_sfx.py` through `tools/gpu_guard.sh`.
- [ ] **186. Every hero's basic damage up by 30 to 50 %** ("also make base hero stronger at least by 30 to 50 percent mean there basic damges"). Look-up: `dmg` in every hero's block (`GameData.UNITS`, `cls` hero), all factions alike so the heroes stay level with one another; the calculated battles (`AUTO_*`) and `tests/hero_check.gd` measured again. Plan: 40 %.
- [ ] **187. The Crown's Navigator becomes a sharpshooter with a musket** ("navigator change him to hsarsjjopet musketter who has musket as his weapon crwon"). Look-up: hero `navigator` in `GameData.UNITS`, his skills in `HEROES`/`SKILLS`, his model `units.py` `navigator`, card picture, stories that name him. He shoots a musket (few, hard, far shots, as the Ranger's bow since note 143 to 169: `ranger` 150 damage every 1.2 s), new name "Sharpshooter", hat and long coat, no sextant;
  aiming, firing and reloading motions exist for the musketeers. The key `navigator` stays, so saves load. Skills `blender-asset-check`, `unit-animation`.
- [ ] **188. Musketeers must not walk and shoot at the same time** ("muskterrs are moving and shooting with is oncoret"). Wanted: they stop, aim, fire, and reload standing; walking they neither fire nor reload with the feet still. To check for every shooter on foot (bows, crossbows, slings, muskets) in the rules (`BattleSim`) and in the drawn motion.
