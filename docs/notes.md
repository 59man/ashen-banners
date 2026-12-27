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
- [ ] **168. Playable on the owner's laptop at low settings** ("i want so even my lapton could run on low setting on managle fps count"; he means a manageable frame rate; the desktop barely holds 60). Look-up: HP EliteBook 845 G8, Ryzen 5 PRO 5650U with its built-in graphics. The desktop's Radeon 610M (weaker graphics) is the stand-in: 1000 men, 1920x1080, Low 45, Medium 22, High 20 frames a second.
- [ ] **169. The options recommend graphics and unit size for this computer** ("aslo in settingabsed on cimputershardware recomend setting of graphic inuts sieze for the user"). Look-up: the presets are `Settings.QUALITY`, the size `Settings.battle_size` (`GameData.BATTLE_SIZES`); the graphics chip is known by name (`Settings.weak_chip`, note 168), the processor has to be measured, since it is what limits the frame rate. With 168.
