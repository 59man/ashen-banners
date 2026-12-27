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
- [ ] **137. General bug hunt** (owner, 2026-12-27: "make three notes one note would frog eranl bug hunt ... for each you would craten an inpendent agent of cluede modeels who would serach the germa for possiblbe issues"). One independent Claude agent goes through the whole game for faults: code that can go wrong, wrong results,
  errors in the log, saves, sieges, campaign turns with every faction. It reads the code and also plays on a hidden screen (`tools/playtest.sh`).
- [ ] **138. Hunt for inconsistencies in the UI** (owner, same message: "second note for incostinceis in ui"). A second independent Claude agent looks at every screen (menu, campaign, town, battle, help, results) for the same thing shown or named in different ways, missing information, signs without meaning, text that is cut off or
  does not match the numbers. By the owner's rules: icons and numbers, no key names beside buttons, Total War habits.
- [ ] **139. Hunt for faults in playability, movement and mechanics** (owner, same message: "third in playabilty movements and mechanics"). A third independent Claude agent fights battles of whole army against whole army, sieges and campaign turns with a mouse on a hidden screen: orders that do not do what one expects, odd walking and turning,
  men who get stuck, rules that cannot be seen or do not pay.

  For 137 to 139: the three agents work independently of each other and only search, they change nothing. Each brief carries the list of open notes, so that known faults do not come back as new. Every finding comes with how to see it again (a picture, a seed or the place in the code) and how bad it is; the main session tries each one before
  it counts. Then the owner gets one list, the worst first, and what he wants done becomes notes of its own. No more than two Godot runs at once (memory).
  **All three have searched (2026-12-27); the checked list is `docs/hunt-2026-12-27.md`. The owner wants all 33 corrected; begun on branch `hunt-33`, see the handoff in `tasks/todo.md`.**
  Seen while building 75, for 138 to judge: a dark round patch on the ground under very big single troops (Great Serpent, Temple Ape), harder than any shadow; `main` had it before.

Added 2026-12-27, the owner has listened to the battle music (all of it work for the skill `game-music`; what he did not name stays):

- [ ] **143. Pipe organs in the music** ("genral - try implemeting Pipe organs into the music"). Look-up: only `battle_music_dead_2`, `campaign_music_dead_2`, `campaign_music_cult_3` and `battle_music_cult_2` ask for an organ today.
- [ ] **144. Battle music 2: "weird osund sometines like electric flute".** Look-up: `battle_music_2` (the Humans' set, scored 0.75), ordered with trumpets, horns and strings, no flute: the generator added it.
- [ ] **145. Battle music 3: "weird backround music sound weird change it".** Look-up: `battle_music_3` (0.80), make it anew.
- [ ] **146. Battle music Beasts 2: "change weird start expoecialy for beast - just 30 strat".** Look-up: `battle_music_beasts_2` (0.84); taken as: the first 30 s are wrong, the rest is good. Cut or replace the start only.
- [ ] **147. Battle music Beasts 3: "weird 40 seonds start thne its better".** Look-up: `battle_music_beasts_3` (0.85); the same for its first 40 s.
- [ ] **148. Battle music Beasts: "uncofotomaberle music like high deciabl or the osund does not osund righ t".** Look-up: `battle_music_beasts` (0.87); ordered with "violins swirl furiously high above" and bellowing brass. Measure loudness, clipping and shrill highs, then make it anew without them.
- [ ] **149. Music for the Crown in the manner of Vangelis** ("for music crow could try simmilar to vangelis", https://www.youtube.com/watch?v=WYeDsa4Tw0c, "Conquest of Paradise"). Look-up: "crow" taken as the Crown (conquistadors, which fits that piece). The manner only: slow marching pulse,
  men's choir in unison, broad simple melody that grows; our own melody, no name of a composer or work in the order.
- [ ] **150. Battle music of the Dead: "battle music dead aslo wierd / wrong".** Look-up: taken as `battle_music_dead`, the first of the three (0.73, the lowest score of the Dead's battle set; tubas and trombones over low strings). Make it anew, with a pipe organ (143); check Dead 2 and 3 for the same fault.

Added 2026-12-27, the owner on the campaign music:

- **Keep, he calls them great:** `campaign_music_2`, `campaign_music_3`, `campaign_music_throne`, `campaign_music_dead_2`.
- [ ] **151. High sounds that hurt the ears in the campaign music** ("capain music expect beast and crown cult  high pitches soundds whic are uncoiftiabmle"). All campaign music except that of the Beasts and the Crown is to be checked for it, the Cult included (his answer: "yes"). To be measured track by track; the four
  great ones stay as they are.
- [ ] **152. `campaign_music`: "some weird high pithcing or simmilar uncoftomable for ears".** Make it anew without shrill tones.
- [ ] **153. `campaign_music_throne_2`: "first 20 weird loud flute or similalr remove that ap[rt".** Cut the first 20 s off, with a soft new start; the rest stays.
- [ ] **154. `campaign_music_dead_3`: "at start almost cut off taht it not to hear it the music should be constatn in here - first 20 second proble".** The first 20 s are nearly silent: cut them or bring them to the loudness of the rest, and keep the whole track even.
- [ ] **155. `campaign_music_cult`: "at 20 s mark it has some high pitch sound".** Look at the spectrogram round 0:20 and remove the sound, or make the track anew.
- [ ] **156. The factions must sound different from one another** ("generaly the music all sound to simmilart faction to faction", "make the music generaly more diverese between factions"). For campaign and battle: the Beasts "something more tribal like drums"; the Crown like "Conquest of Paradise" (149); the Dead pipe organs (143, 150). His answer for the other three:
  the Humans "medival music flutes lyras and what alerady is" (flutes and lyres beside the present orchestra; soft flutes, he dislikes loud shrill ones: 144, 153); the Cult "cahnts music praisng the creatures from the debts so cathullu like"
  (chanting that praises the creatures of the deep, cosmic horror; our own words and creatures, no names from the books); the Throne "mysteriosu fations of snake hybrods" (mysterious, a people of snake hybrids; `campaign_music_throne`, which he calls great, is the measure). Likely cause: nearly every order says "played by a live symphony orchestra" with horns, trombones and timpani. The rule in the skill against drum words has to be tried again for the Beasts: hand drums, frame drums and log drums, no modern drum kit.

Added 2026-12-27, the owner on the sound effects:

- [ ] **157. `wind_loop`: "needs to bec hanges to osund like the wind sound".** Look-up: it was ordered as storm wind with heavy rain and is only 5 s long; `wind.ogg` (steady wind over open land, 20 s) is the other wind in the game. Taken as: it must sound like real wind, as `wind.ogg` does, without the rain in it.
- [ ] **158. `arrow_rain_1`: "change sound like clown flute not rain of arrows".** Look-up: mixed from 60 arrow hits and a generated whistle at the start; the whistle is most likely the flute. Many short hisses of arrows in the air, then the hits.
- [ ] **159. `whirl_1`: "sound aslo weird need to be changed".** Look-up: 1.1 s, ordered as a great sword swung in a circle, then metal hits.
- [ ] **160. `frost_1`: "changed to osund more like ice forst".** Look-up: 1.9 s of cold wind and glassy crackle; more cracking ice, less wind.
- [ ] **161. `tentacles_1`: "does nto osund kike tentacltels hitting".** Look-up: ordered as tentacles that burst out of the earth; there is no blow in it. Heavy wet slaps and lashes against bodies and ground.
- [ ] **162. More moving sounds on the battlefield** ("fro battflieds more sound like moving machinery cannos and also moving spiders and snakes"). Look-up: only horses have a sound for moving (`hooves_loop`). New loops, heard near such troops while they move: machines (creaking wood, wheels, chains; the Boiler Wagon with steam), guns
  on their carriages, spiders (many quick hard legs), snakes (scales sliding over earth and grass, a hiss). His answer: "shots too there should be soun for every creature machoine": the shots of the guns anew as well, and a sound of its own for every creature
  and every machine. Look-up: men, spiders, snakes, apes, giants and machines share the weapon sounds (`BattleAudio.CLIPS`), one death groan (`death`) and one shot pool per kind of gun (`musket`, `volley`, `blast`, `catapult`); no creature has a voice. First a list
  from `GameData.UNITS`: for each creature a voice, a blow, a death and its movement; for each machine its movement, its shot or blow and its breaking.

Added 2026-12-27, evening:

- [ ] **163. The Ranger does not shoot** ("note ranger is not ranged doens not have shooting bow"). Look-up: the hero `ranger` (Humans, `GameData.UNITS`) is a melee hero, `reach` 6 m and no shots; its model carries a tall bow and two quivers (`units.py`), and only the skill `aimed_shot` shoots. It needs a real bow attack with a range, shots and the shooting animation, and a blade for close fights.
- [ ] **164. Heroes too have bonuses and weaknesses in attack** ("hroes should have alos bonuses and devif s for attacks"). Look-up: `GameData.BEATS` (x1.65 against the class one beats, less the other way) has no entry for the class `hero`, so a hero's panel shows no "Dmg vs" rows, unlike the troops'. Read as: each hero type strong against some classes and weak against others by its weapon and mount, shown with the same signs and numbers. With 163.
- [ ] **165. Damage and kills on the victory and defeat screen of a battle** ("on victory deafet battel screen for battle the shoul;d also be seein damge and killed stats for the inots"). Look-up: the battle counts both for each regiment already (`BattleSim.tally`, shown in the regiment's panel during the battle), but `BattleResult.regiments` does not carry them and the cards (`UnitCard.of_result`) show only men left and lost. For every unit, heroes too, on both result panels (quick battle and campaign); a calculated battle has no such numbers.
- [ ] **166. Bug: a settlement without troops goes to battle, and after it the town still belongs to the enemy** ("bug whne they are no trops in settlemnt it goes to battle and then the twon stay on eememy"). Look-up: the same place as finding 2 of the 33 (`Campaign._walk`: a battle on a town's square), so it is corrected together with it on `hunt-33`.
