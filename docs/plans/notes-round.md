# Plan: all open notes (started 2026-12-24)

What each note asks for and what was looked up: `docs/notes.md`. This is only the order and the state. Each step ends merged on `main`
with its focused tests passing; one full self-check for each part, and one at the very end before the push to GitHub.

The notes go in his order, with two moved to the end because they depend on the others: the tutorial (21) teaches the final controls, and
prices (29) are measured once no other note changes how troops fight.

Notes he sends while the round runs are queued in the part they belong to and built when their turn comes (owner, 2026-12-24). A tick means
built on the branch `town-screen`; the merge to `main` follows the self-check of the part.

## Part 1: the town

- [x] 12a. Town screen: a painted, moving picture over the whole screen for each faction (the Beasts: a war camp), click a building to open its panel.
- [x] 12b. Siege town: walls all round, 1 / 2 / 3 gates, dense streets, main square. Navigation, wall orders, ladders and engines on any side.
  Owner, 2026-12-24: check that pathing works with walls on all sides; the siege map must be more square and larger, so that all units fit and do not crowd into the town.
- [x] 25. The square's ring and flag, on the field and on the minimap.
- [x] 12c. The computer attacks and defends several sides.
- [x] F. Three men on a ladder, faster climbing, defenders on the wall push ladders off by themselves; a ladder breaks at its third fall (2026-12-25).
- [x] 27 (built 2026-12-26). Engines stronger, gates and walls weaker; `gate_time` target. Measured after 12b, 12c and F, because all four move the same balance.
- [x] O (done 2026-12-27). A beaten army keeps 50 % after a calculated battle; calculated sieges fitted again.

## Part 2: the battle

- [x] 16. "Split by type" removed.
- [x] 17. Click on the Captain's portrait selects him, double click brings the camera.
- [x] 42, 43, 46. The Zealot's axe, the side arms on the belt.
- [x] 18, 19, 24, 40, 41, 45. The weapon as a part of its own, both hands on it, quivers and bolt cases reached properly.
- [x] 33, 34. The weapon as a part of its own, both hands on it, clips by weapon, legs, climbing (`docs/refs/weapon-animation-reference.md`).
- [x] 44. The War-Hound's spikes on its body, not in the air.
- [x] 47. The Sky Reader: one pair of antlers, rooted in his head.
- [x] 48. The Rock Thrower's horns out of the way of his stone.
- [x] 49. The Ranger's scarf round his neck, no block.
- [x] 50. The rams' push bar joined to the frame.
- [x] 51. The Pyre Marshal: a proper axe, a shield instead of the flag.
- [x] 52. The Penitent Crossbowman's axe on his belt.
- [x] 53. The Outrider's cape.
- [x] 54. The Gorehorn's axe.
- [x] 55. The Brute's loose bone below the hand removed.
- [x] 56. The Brood Chief's antlers on his head; all horned beasts checked.
- [x] 57. The Bramblehide's antlers and thorns, with 56.
- [x] 58. Shooters: no third hand in the game, in both weapon states and on the cards.
- [x] 22. Bow or blade: key R and a button; the computer uses it too.
- [x] 23. Signs of their own shape for wavering and routing, on flags and cards.
- [x] 62. Ctrl + A selects all regiments, more keys and icon buttons for each kind of troop.
- [x] 63. One click on the Captain's portrait selects him and brings the camera (17 did it with the second click).
- [x] 64. A button Clear beside Random in the quick battle's army builder, for each side.
- [x] 83 (built 2026-12-26). The army builder of the quick battle stands still while the pointer moves over the cards.
- [x] 85 (built 2026-12-26). Pointing at a troop in the army builder shows a stat panel with symbols and numbers in a fixed place, not a text below. Together with 83.
- [x] 93 (built 2026-12-26). The same stat panel on every regiment card in the campaign, with the regiment's upkeep. With 85.
- [x] 86 (built 2026-12-26). The Ribauldequin's range is seen: as a number in the panel of 85, and on the ground in battle.
- [x] 87 (built 2026-12-26). The hero is placed before a battle like any other troop.
- [x] 88 (built 2026-12-26). A switch for free fire: shooters and siege engines (not the ram) fire by themselves at what comes into range.
- [x] 89 (built 2026-12-26). The Ribauldequin drives and turns like a cart when told to shoot at a regiment.
- [x] 90 (built 2026-12-26). Selected regiments are clearly marked on the battlefield; pictures of two or three ways for him first. **Chosen: a ring under every man (2026-12-26).**
- [x] 91 (built 2026-12-26). Each building in the town explains itself: what it is for, what each level gives in numbers, what it needs.
- [x] 92 (built 2026-12-26). Centaurs and mounted shooters switch between shooting and fighting hand to hand. With 88.
- [x] 94 (built 2026-12-26). Routing by his answers (in the note): 20 s to rally, alone or faster by the hero, once a battle; attackers rout in sieges too.
- [x] 95 (built 2026-12-26). The ammunition left is seen on each shooter's card and flag.
- [x] 96 (built 2026-12-26). Every trait, skill and gear effect names whom it affects (hero, army, a kind of troop, a radius, the enemy) and when.
- [x] 97 (built 2026-12-26). A beaten horde army leaves the place: it falls back, or is gone when beaten in its camp or with too few men.
- [x] 98 (built 2026-12-26). An attack no longer eats all movement points: the winner keeps what is left, less a fixed cost (his yes, 2026-12-26). With 97.
- [x] 99 (built 2026-12-26). The Kin stand in one place and must be beaten several times (his answer, 2026-12-26; nothing about ruins). Built as part of 97; check too why the computer's horde does not move.
- [x] 100 (built 2026-12-26). No yellow square round the back button on the tutorial's victory screen.
- [x] 101 (built 2026-12-26). Neutral towns at different stages of building, by size, distance and seed, with a garrison to match.
- [x] 102 (built 2026-12-26). A right click on a gate sends foot, riders, rams and shooting engines at it, with the ram pointer, the lit gate and a red line to it.
- [x] 103 (built 2026-12-26). Shooters without ammunition keep their place until the whole regiment is out. With 92 and 95.
- [x] 104 (built 2026-12-26). The Controls tab of the Options and every pause page lie inside the screen at each interface size (tested down to 960 x 540).
- [x] 105 (built 2026-12-26). **Bug:** the sim counts every hero as ranged (reach over 5 m): hits, shields and signs; a hero who fights by hand is melee.
- [x] 106 (built 2026-12-26). Grenadier: a bigger blast (flash, fire, earth, smoke, scorch) and its own sound; harm as today.
- [x] 107 (built 2026-12-26). Horn-Caller: his buff as a steady aura, and he fights as infantry.
- [x] 108 (built 2026-12-26). Halberdiers and Pikemen: a bonus against giants.
- [x] 109 (built 2026-12-26). Fewer formations: shield wall for shields, wedge for cavalry, a new spear wall for long weapons, each with gains and costs; the rest go, loose too (his yes, 2026-12-26).
- [x] 110 (built 2026-12-26). More hero skills, some ranged, and faction spells for mage heroes (raise dead, fireball, lightning). A list for him to choose from first. With 96 and 105. **Grand Lancer: a supercharge in place of the pistol volley; spells cost only a waiting time for now; the Lamp Bearer is made (2026-12-26).**
- [x] 111 (built 2026-12-26). Proper visuals, animations and sounds for each spell and magic attack. With 110 and 106.
- [x] 112 (built 2026-12-26). A soft sound in place of the horn when units are moved before the battle.
- [x] 113 (built 2026-12-26). Reach of attacks and range of influence in two clearly different colours. With 86 and 107.
- [x] 114 (built 2026-12-26). Damage dealt and kills of a regiment in the panel under the pointer and on its card. With 85.
- [x] 115 (built 2026-12-26). **Bug:** which way troops face after a right click or a drawn line; the gold arrows and the men's marks disagree. With the bugs 102, 104, 105.
- [x] 116 (built 2026-12-26). **Bug:** troops told to go somewhere re-form first; they must set off at once. With 115.
- [x] 117 (built 2026-12-26). Town screen: buildings stand in the ground, not over it (contact edge, earth, path to the door), all four towns; a brighter night.
- [x] 118 (built 2026-12-26). Town screen: people walk between places chosen by lot and go into buildings; guards on the wall, before the gates and the keep. With 117.
- [x] 119 (built 2026-12-26). Town screen: one special scene for each faction (the Covenant worships its deity). Ideas in the note, for him to choose from first. With 118. **All five scenes approved (2026-12-26).**
- [x] 120 (built 2026-12-26). One special resource for each faction (bones, coal, meat, converts, grain for the Lantern Holds: his yes, 2026-12-26) pays for refilling regiments; clear in the top bar beside the gold.
- [x] 121 (built 2026-12-26). A switch that is off shows a clear empty box, not nothing; in the theme, for every switch. Small: with the bugs.
- [x] 122 (built 2026-12-26). **Bug:** men on the march move unnaturally. First after the merge of 115 and 116, which change the same thing: film it, measure, fix the cause.
- [x] 123 (built 2026-12-26). **Bug:** battle music and the defeat or victory music play at once: the battle music fades out first. Small: right after 122.
- [x] 124 (built 2026-12-26). A person's regiments start the battle on Hold, not on Follow; reinforcements too. Small: with 122 and 123.
- [x] 125 (built 2026-12-26). The bar of shots left (95) lies flat under the morale bar, not upright at the card's edge. Small: with 124.
- [x] 126 (built 2026-12-26). Special troops (class mage: Lamp Sisters, Gravediggers and the others) 12 to a regiment instead of 4, spells and prices balanced with `mage_check`. With 110.
- [x] 78, second half (done 2026-12-27, nobody has listened yet). Remake the 19 tracks that do not sound medieval or orchestral (no longer on hold: owner, 2026-12-26). One take at a time in the background, beside the other work.
- The owner's choices for 69, 76, 84, 90, 110 and 119 are laid out in `docs/suggestions/README.md` (2026-12-26); all answered on 2026-12-26.
- [x] 65. Charges 15 % stronger, the panel shows the real number, a landed charge has a mark and a crash.
- [x] 66 (built 2026-12-25). In a melee the whole regiment fights: idle men of a line come up too, and a regiment in a formation breaks out when it attacks; only one that holds its place in a formation keeps its ranks.
- [x] 67. The right button shows every man's place in the formation as it will stand, not only a line.
- [x] 68. One height map for the battlefield: hills as part of the land, varied fields, slopes with rules. Big: its own design and plan first.
- [x] 69 (built 2026-12-26). More units for the Briarhorn Kin (11) and the Covenant (14), about 16 like the other two; first a list for him to choose from.
- [x] 84 (built 2026-12-26). At least 15 units for every faction, in tiers for each kind of troop, and some special ones: Covenant +1, Kin +4, Crown +5 or more. One list for him together with 69. **The list is approved (2026-12-26), with the Bone Giant and the Lamp Wagon.**

## Part 3: the campaign

- [x] 26. One bridge for each road crossing, along the road, bank to bank.
- [x] 28. The Beasts refill in camp; a sign on each card with the men it gets next turn.
- [x] 30. Raiding reach 5 cells with its own number, the area shown on the map, nearest town counts.
- [x] 61. The skill `map-check` with a count of faults for both maps (`tests/map_check.gd`, `tests/battlefield_check.gd`); roads one cell wide.

## Part 4: pictures

- [x] 59. A check of whole scenes, then the four town pictures corrected. Built 2026-12-24, pictures in `docs/refs/2026-12-24_town_screen_*.jpg`. First in this part, because 20, 32 and 31 use the same check.
- [x] 60 (built 2026-12-24, table `docs/refs/2026-12-24_asset_check.md` on `town-screen`). Every asset made in Blender checked again with the skill pack, the MCP server and our own list of mistakes; faults corrected, a table for the owner. After 59, with the same check.
- [x] 20. The menu's gate.
- [x] 32. A main menu picture for each faction, one drawn by lot at each start.
- [x] 31. Victory and defeat: eight scenes, two music tracks, a short ending on the battlefield.
- [x] 70. The battle map and the campaign map look alike and get more detail. After the merge of this round; step 1 (one look) first, with before and after pictures for him; the battlefield's ground after 68.
- [x] 76 (built 2026-12-26). The new campaign screen: a hand-drawn map with its land, and faction cards with story, strong and weak sides, playstyle and heroes. A picture of the layout for him first. **His changes to the layout (2026-12-26): the faction cards scroll sideways for more factions; "How to play" covers the campaign too.**
- [x] 77. Realistic, grim, detailed skulls (three shared shapes in `tools/blender/`), then the pictures that show them drawn again.
- [x] 78, first half. Skills `game-music` and `acestep-songwriting`, the listening check and the MCP server `audio-analyzer` are installed. Remaking the tracks is put off by the owner (`docs/notes.md`).

## Part 5: last

- [x] 29 (built 2026-12-26). Prices measured at equal cost; clear cases corrected; table for the owner.
- [x] 21. Two playable lessons, battle and campaign.
- [ ] Full self-check, handoff, push to GitHub (his OK given for this one push).
- [x] 79 (built 2026-12-26). Rows of back spikes grow out of the back at their own height (`back_thorns` in `units.py`): Rock Thrower, Bramblehide, Colossus.
- [x] 82 (built 2026-12-26). Unit models in folders by faction (`assets/models/<faction>/`); one function for the path, `GameData.model_path`.

## After this round

Each is too big for a note task: a short design with his answers (in `docs/notes.md`) first, then its own plan. Order chosen by him, 2026-12-25.

- [x] 72. New faction: The Sun-Forged Crown (built 2026-12-26; numbers in `docs/decisions.md`).
- [x] 73. More varied land on the generated map: jungle, deep forest, mountains, plains. Together with 68 and 70: built 2026-12-26, numbers in `docs/decisions.md`, "The land".
- [x] 74 (built 2026-12-26). Dead bodies stay on the battlefield. Before 71, whose people eat them.
- [x] 71 (built 2026-12-26). New faction: the cannibal snake people of the jungle, with spider riders. `docs/decisions.md` "The Coiled Throne".
- [x] 75 (built 2026-12-27; his choice B). Real skeletons for all animals: horses, centaurs, hounds, the cat, boars, spiders, snakes and tails. Numbers in `docs/decisions.md`, how it works in `docs/code-map.md`.
- [x] 127. A plate for running beside the order plates: the selected regiments run or walk (today only F12 and a double right click). After 75.
- [x] 128. The sword pointer over an enemy hero, and the click on him orders the attack (a hero has no regiment, so both skip him). After 127.
- [x] 129. The range in metres in every description of a unit that shoots, casts or throws, under the name "Range". After 128.
- [x] 130. A pistol in the empty left hand of the Powder Master (model only). After 129.
- [x] 131. The paths in the town of the Kin go round the bonfire, not through it; a check of all four towns. After 130.
- [x] 132. Bracing in the spear wall gets its own motions: take the stance, hold, thrust out of it, stand up; front rank low, the ranks behind over it. After 131.
- [x] 133. The plate of the formation in force is lit, a second press ends it, and the regiment on the field shows it. With 132.
- [x] 134. The result of a battle lists every regiment with its men left and lost, not sums by troop type; quick battle and campaign. After 133.
- [x] 135. The Crown stronger, its guns first: measure in full battles what each gun really does for its price, then raise the numbers and the effect of a volley. After 134.
- [x] 136. Prices of the higher tiers down and by one rule for all factions (`cost`, `up`, `upkeep`), measured by worth in a fight for the gold. With 135.
- [x] 140. The same gold in a higher tier is worth about as much in a fight as in tier 1; today 8 to 33 % on paper at tier 3. One work with 136.
- [x] 141. The Coiled Throne in the colours and patterns of snakes, less green, heads and necks of snakes instead of lizards; colour sets to choose from first. After 140.
- [x] 142. The Hunting Cat rebuilt as a sabre-toothed cat (Smilodon fatalis): teeth, heavy forequarters, short tail, its own bite. With 141.
- [x] 137, 138, 139. Three independent Claude agents search the finished game, changing nothing: 137 bugs in general, 138 inconsistencies in the UI, 139 playability, movement and mechanics. After 136, when the known faults are gone; all 33 findings corrected, `docs/decisions.md`; the owner picked what is built.
- [x] 143 to 150 (built 2026-12-27, not heard by him yet). The owner's judgement of the battle music: pipe organs (143), Humans 2 and 3 anew (144, 145), the starts of Beasts 2 and 3 (146, 147), Beasts 1 anew, less shrill (148), the Crown with choir and slow march (149), the Dead 1 anew with an organ (150). After the 33 findings of 137 to 139, one track at a time through `tools/gpu_guard.sh`.
- [x] 151 to 156 (built 2026-12-27, not heard by him yet). The campaign music: no painful high tones (151, 152, 155), the starts of Throne 2 and Dead 3 (153, 154), a sound of its own for each faction (156), to be settled first because 143 to 150 follow from it. `campaign_music_2`, `_3`, `_throne` and `_dead_2` stay.
- [x] 157 to 162 (built 2026-12-27, not heard by him yet). Sound effects: `wind_loop`, `arrow_rain_1`, `whirl_1`, `frost_1`, `tentacles_1` anew (157 to 161); a sound of its own for every creature and machine: moving, blow or shot, voice, death or breaking (162).
- [x] 163 (built 2026-12-27). The Ranger fights with the bow: range, shots, shooting animation, a blade up close. After the 33 findings, before the music.
- [x] 164 (built 2026-12-27). Every hero type gets bonuses and weaknesses against troop classes, shown in the panels as for troops; measured with `tests/hero_check.gd`. With 163.
- [x] 165 (built 2026-12-27). Damage and kills of every unit on the result panels. After 163 and 164.
- [x] 166 (built 2026-12-27). A town without a garrison is taken after the battle for it; with the 33 findings.
- [x] 167 (built 2026-12-27). Speed: measure first (sim step, view, campaign, loading), then the biggest costs, with identical battle results. After 166.
- [x] 168 (built 2026-12-27). Low settings for a laptop: a coarser 3D picture, cheaper ground and men, measured on the small graphics chip. After 167.
- [x] 169 (built 2026-12-27). The options recommend a graphics preset and a battle size, from the graphics chip and a short test of the processor. With 168.
- [x] 170 (built 2026-12-27). The siege menu can be seen and clicked: rebuild his situation at 2560x1440 first. After the laptop test of 168.
- [x] 171 (built 2026-12-27). The tooltips of gold and the other resources list every income and every cost. After 170.
- [x] 172 (built 2026-12-27). Hiring cards show the price of a full regiment also when the gold pays for a part only. After 171; his meaning to be confirmed.
- [x] 173 (built 2026-12-27). A right click forms the regiments up properly: rebuild the picture first. After 172.
- [x] 174 (built 2026-12-27). Leaving a campaign battle calculates the rest from the men still standing. After 173.
- [x] 175 (built 2026-12-28, all 25 heroes). The hero panel anew with a 3D hero who changes with level, traits and items, also in battle.
- [x] 176 (built 2026-12-28). Side roads to neutral camps and into the wild on the generated map. After 177.
- [x] 177 (checked 2026-12-27). His save in slot 2: what the computer factions do and if they fight one another. After 174, a check only.
- [x] 178 (built 2026-12-28). The lessons button as a painted sign of its own in every main menu picture. After 176.
- [x] 179 (built 2026-12-28). Better walkers in the town, soldiers from the troop models. After 178.
- [x] 180 (built 2026-12-27). A siege seen on the map and its countdown in the list at the top left. Now: it completes 170.
- [x] 181 (built 2026-12-27). The computer factions take empty towns and fight one another more. After 180.
- 182. The rewrite in Rust: not in this round, a later session.
- [x] 183 (built 2026-12-28). Test the computer on every difficulty, campaign and battle, with numbers. Straight after 181 (he calls it a pretty big problem). Battles done 2026-12-28; campaign map: better scouting by the player's own rules (his answer, 2026-12-28), after 175.
- [x] 184 (built 2026-12-28). Riders of the Coiled Throne with a serpent body instead of legs. After 178, with the Blender work of 179.
- [x] 185 (built 2026-12-27). More different death sounds, quieter. After 183.
- [x] 186 (built 2026-12-27). Heroes hit 40 % harder. After 181, before 183 measures the computer.
- [x] 187 (built 2026-12-27). The Navigator becomes a sharpshooter with a musket. With 186.
- [x] 188 (built 2026-12-27). Musketeers stand to shoot. Next after 180/181 are merged, with 185 to 187.
- [x] 189 (built 2026-12-28). The Hollow Host's summoned dead climb out of the graveyard smoothly, in their final model from the start. After 183; battle, town or both to be confirmed.
- [x] 190 (built 2026-12-28). No error lines when the game closes: let go of the picture kept in a static variable. After 189.
- [x] 191 (built 2026-12-28). The hero's own stats in the hero panel (belongs to 175). Next after 183, before 189.
- [x] 192 (built 2026-12-28). The Captain rides a horse (belongs to 175). After 183, before the heroes of the other factions.
- [x] 193 (built 2026-12-28). Eight sounds anew: snake loop, two serpents, two dying horses, three cannons. After 192.
- [x] 194 (built 2026-12-28). Battle music 2 and 3 without stops.
- [x] 195 (built 2026-12-28). `tools/hear_new.sh` remembers what he has heard.
- [x] 196 (built 2026-12-28). Battle music: Crown 3 anew; high and loud sounds out of Crown 1, Cult 3, Dead 1 and Dead 3. Pauses in other tracks only when he names them.
- [x] 197 (built 2026-12-28). Beasts' campaign music without stops and without the long first note.
- [x] 198 (built 2026-12-29). Riders get out of a melee and stay out, also from captains, giants and special troops.
- [x] 199 (built 2026-12-29). A regiment goes on from where it fought, it does not walk back to its old place first.
- [x] 200 (closed 2026-12-30, not built). It becomes a part of a later rebalancing of all prices (`docs/plan.md`, "Possible later").
- [x] 201. More different animations, and pairs whose animations fit together.
- [x] 204 the campaign's report after a battle, redone with icons (his screenshot is described in the note).
- [x] 205 the hero moves and attacks by click, like a regiment.
- [x] 206 the Dead's riders no longer count as breaking walls: ladders or an engine for a walled town.
- [x] 207 bug: besiegers inside the town take the stairs onto the wall when ordered.
- [x] 208 a click on an enemy army shows what scouting knows of it.
- [x] 209 a horse as the icon of "select all cavalry".
- [x] 211 routing men run to the nearest edge that is free.
- [x] 212 better tiers recruited directly.
- [x] 213 a besieged town without food is dead after two turns; the computer sallies before that.
- [ ] 214 the towns' buildings checked for faults; every regiment refills in any town with a keep (2027-01-01, "continue until everything is finished").
- [ ] 210 a thorough check: old notes against the game, the interface, the campaign; two independent agents play a campaign each and report (**last of all**, when every other note here and the animations are built: owner, 2026-12-30).
