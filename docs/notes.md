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

- [ ] **78. Music: he has to listen.** 21 weak tracks were made anew and five for the Coiled Throne added (2026-12-27); every line in `assets/sounds/SOURCES.txt` says "not yet heard by the owner". What he does not like is remade with the skill `game-music`.
- [ ] **137. General bug hunt** (owner, 2026-12-27: "make three notes one note would frog eranl bug hunt ... for each you would craten an inpendent agent of cluede modeels who would serach the germa for possiblbe issues"). One independent Claude agent goes through the whole game for faults: code that can go wrong, wrong results,
  errors in the log, saves, sieges, campaign turns with every faction. It reads the code and also plays on a hidden screen (`tools/playtest.sh`).
- [ ] **138. Hunt for inconsistencies in the UI** (owner, same message: "second note for incostinceis in ui"). A second independent Claude agent looks at every screen (menu, campaign, town, battle, help, results) for the same thing shown or named in different ways, missing information, signs without meaning, text that is cut off or
  does not match the numbers. By the owner's rules: icons and numbers, no key names beside buttons, Total War habits.
- [ ] **139. Hunt for faults in playability, movement and mechanics** (owner, same message: "third in playabilty movements and mechanics"). A third independent Claude agent fights battles of whole army against whole army, sieges and campaign turns with a mouse on a hidden screen: orders that do not do what one expects, odd walking and turning,
  men who get stuck, rules that cannot be seen or do not pay.

  For 137 to 139: the three agents work independently of each other and only search, they change nothing. Each brief carries the list of open notes, so that known faults do not come back as new. Every finding comes with how to see it again (a picture, a seed or the place in the code) and how bad it is; the main session tries each one before
  it counts. Then the owner gets one list, the worst first, and what he wants done becomes notes of its own. No more than two Godot runs at once (memory).
  Seen while building 75, for 138 to judge: a dark round patch on the ground under very big single troops (Great Serpent, Temple Ape), harder than any shadow; `main` had it before.
- [ ] **141. The Coiled Throne less green, and more like snakes than lizards** (owner, 2026-12-27: "coudl aslo make them less grenn and use diffetent coudlour so they dont llok like lizards but more like snamkes for the snake faction"). Looked up: nearly all of them share the skin colours `scale`, `scale_dark` and `belly` in `tools/blender/units.py`, both greens dark; the young ones
  go on two legs with a thick tail and a blunt head, which reads as a lizard. Way: colours of real snakes by kind and rank (sand and brown bands, black with red or yellow rings, bone white, copper) with banded or diamond patterns on the back; a flat wedge-shaped head, a cobra's hood, slit eyes, fangs and a forked tongue, a longer and thinner neck,
  narrow hips; their cards, town folk and pictures in the same colours. Checked with `blender-asset-check`; first a picture of two or three colour sets for him to choose from.
- [ ] **142. The Hunting Cat becomes a sabre-toothed cat like Smilodon fatalis** (owner, 2026-12-27: "change model for the hunting cat mae llook like smilodin fatalis the saber totohed cat"). Looked up: `hunting_cat` in `tools/blender/units.py` is a slim spotted cat with a long tail, on the skeleton `cat`. Way: two long curved sabre teeth well below the jaw, a mouth
  that opens very wide, a heavy chest and thick neck, strong short forelegs with big paws, a back that falls towards lower hindquarters, a short stub of a tail; its own joints for that build (`SKELETONS.cat`). Its blow: it grips with the forelegs, throws the prey down and bites from above. Heavier and shorter than now, with its card picture.
  Whether a new name and other numbers go with it is his to say; the numbers stay until then. Checked with `blender-asset-check` and `unit-animation`.
