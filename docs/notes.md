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
- [ ] **170. The siege menu cannot be seen or clicked properly** ("i dont see and i cant click porperl ythe siege menu"). Look-up: not rebuilt yet. Most likely the siege part of the map's bottom panel (`ArmyPanel._siege`: turns, food, ladders, Assault, Sally out); it could also be the panel before an assault (`CampaignScene`) or the wall and ladder pickers of the army builder. First see it at his 2560x1440 with his settings, with the mouse, and ask him which one if all three work there. **His answer (2026-12-27): "the note wiht siege with them i cannot now order to assasult"**: the siege part of the map panel, the Assault order. It keeps him from playing on: the first of the open notes. Rebuilt from a copy of his autosave (turn 10, the Cult, 266 men, 2560x1440): with two ladders the real click works and every button of the battle window can be reached. With fewer the Assault button is dead and says why only on hovering; his 266 men need 4 turns for two ladders. Most likely that is it: the button should say when it will be ready ("Assault in 4 turns") and why. Not confirmed by him yet.
- [ ] **171. Pointing at gold or another resource shows in detail where it comes from and where it goes** ("when you hover under gold or other resource there shoudl be the deatil of how the gold is incoming and outoging form"). Look-up: the map bar's tooltips give sums only (gold: income and upkeep, `map_screen.gd` near 244; the store: gained, used, refilling, near 223), from `Campaign.income`, `upkeep` and `resource_income`. Wanted: one line with its number for each source (every town, building, hero bonus) and each cost (every army, garrison, refilling), on the map and in the town, with icons and numbers.
- [ ] **172. The hiring card shows the full price of a full regiment** ("whn i hire ione zealot whoi are now filled i now see the full price of zealto for full troops if i want next one"; "now" read as "not"). Look-up: a hiring card (`CityScreen`, garrison and recruits) shows the men and the price of as many as his gold pays for ("+20", 400 gold), so after one hire the next shows a small number and not what a whole regiment costs. **His wish while it was built (2026-12-27):** two buttons, "recrutct full reagimnt at the full gols cost or the part of the rtegiment which would then woudl start filling".
- [ ] **173. A right click still forms a regiment up wrongly** ("still buggy with whe nright clicking and reforming fomratin"). Picture: `docs/refs/2026-12-27_right_click_reform.png`: one selected regiment of the Cult stands in a single long rank, bent like a snake while it wheels, and the blue order line starts at its far end, not at its middle. Look-up: a plain click keeps the width of the last drag
  (`Battle._line_calls`, width 0), so a regiment once drawn out stays one rank deep, and turning so wide a line takes it round one end. Rebuild it: a wide drag, then clicks to the side and behind.
- [ ] **174. Leaving a campaign battle no longer leaves it unfought: the rest is calculated** ("in campin you can leave baattle as leave ungough change it to that you will the battle and it will autamticly calcualted the losses after the currenct losses on battgleid"). Look-up: the pause menu's "Leave unfought" (`BattleHud`, `Battle.leave`) drops the battle and the campaign takes it as not fought. Wanted: the men
  lost so far stay lost, and `AutoResolve` plays on with those who are left, for both sides; the button and its question say so. A quick battle is left as before.
- [ ] **175. The hero panel redone, with the hero as a real 3D model that changes** ("coudl you note do redo poprely the menu of the hero panel to look bettwer like coudl there real blender hero whihc could change with the traits and experecinece and aslo wit hthe newly itesm added - notthiscoudl be also be seen on baatlefiedl"). Look-up: `HeroPanel` shows a small picture, texts and gear slots;
  each of the 25 hero types has one fixed model (`tools/blender/units.py`), the item slots are weapon, armour, helmet, shield, banner and trinket (`GameData.ITEMS`). Wanted: the hero standing in the panel, his look changing with level, traits and worn items, and the same look on the battlefield. Too big for a note task: a short design with his answers first (what is seen of an item, how many steps
  of experience, all factions at once or one first), then its own plan, by the skills `blender-asset-check` and `unit-animation`.
- [ ] **176. More roads on the map, not all to towns: some lead to neutral armies one can meet** ("note more orad on map the reoad does not have to lead to other towens but to some random netraul amries neocoutners"). Look-up: the generated map joins its towns by roads only; the neutral camps (`state.camps`) stand off them. Wanted: more roads, side roads that end at a camp or run on into the
  wild, so that following one is worth it. By the skill `map-check`: count over many seeds before and after.
- [x] **177. Checked: what the enemies do in his save, slot 2** (turn 18, the Cult, normal, 13 towns). They hardly fight one another. The Kin and the Coiled Throne are already gone; the Lantern Holds and the Crown have one town and about 200 men each, the Hollow Host two towns and 459 men. Played 25 turns on with him idle: five attacks in all by the three of them (Humans on Crown, Crown on Humans, Dead on Crown, two on him),
  one town changed hands between them, and the **five unclaimed towns stayed empty for all 43 turns**. Only the Hollow Host grew (2614 men). Reported to him; if they shall take empty towns and fight one another more, that is a note of its own once he says so.
- [ ] **178. The lessons button belongs into the main menu's picture, with a plate of its own in its style** ("can you porpeley integeerate the lessons button i nthe starter screen make it for him an unuque mepaltes wich math the style of the screen"; "mepaltes" read as nameplates). Look-up: the other entries of the main menu are painted into each faction's picture (`tools/blender/menu.py`,
  `assets/ui/menu/<kind>/`, places in `places.json`); the lessons button (`game/main_menu.gd`) is a plain one laid over it. Wanted: a sign made in Blender like the others, one for each faction's street, lit when pointed at. By the skill `blender-asset-check`.
- [ ] **179. The people who move about in the town look better, perhaps with the troops' own models** ("could you also imprve the moving untios in the town is it possible or use blender asset we have fo troops in town ?"). Look-up: yes, possible: the walkers of the town screen are flat pictures made by `tools/blender/folk.py`, the town is a painted scene (`town.py`). The troops' models (`units.py`) and their
  motions exist already; they can be rendered as picture strips in the town's own angle and light, so guards and soldiers in town are the troops one really has there. By the skills `blender-asset-check` and `unit-animation`.
