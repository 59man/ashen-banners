# The Coiled Throne (owner note 71): design and plan

Started 2026-12-26. What he asked for and answered: `docs/notes.md`, note 71. Lines marked (owner) are his; the rest are proposals and first numbers, to be tuned by measuring.
He asked for all notes to be finished before he playtests, so this is built without waiting; he can change any of it afterwards.

## Design

**Who they are.** A cannibal people from the depths of the jungle, mostly snake hybrids (owner), an invented people with invented names. Common troops and spider riders have legs, a snake's head, scales and a tail; elites and
heroes have a snake's lower body (owner). Their towns are real towns with stepped stone pyramids (owner). Colours: jade, dark green scales, bone, dried blood, a little gold. Grim, not colourful.

**How they play.** Quick, lightly armoured, poisonous; they get stronger where men have fallen and wear a foe down. Weak against armour in the open, against fire and in a siege without their beasts.

**Being cannibals does three things (owner):**
- **They eat the fallen in battle and heal.** Data `feeds = { heal, time }` in a troop's block. A hurt man with no foe in reach eats a body beside him; each body (not machines, bones or what was called from below) feeds one. The body is gone (note 74).
- **Captives are their food on the campaign map:** their resource in place of grain, from won battles and taken towns, a few from raids of their own towns. It pays for refilling and their beasts, as note 120 does for the others.
- **They cause fear.** The Hollow Host frightens by standing near (`fear`); these frighten by eating: every meal takes morale from the living foes within 10 m (`GameData.FEAST_FEAR`). So the fear grows with the dead on the field.

**Poison:** effect `poisoned` (hurts on, slower), carried by darts, spitters and spiders through `inflicts` (built with notes 69 and 84).

| Place | Troops (key), by tier | Job |
|---|---|---|
| Foot | Fangling (`fangling`), Scaleguard (`scaleguard`), Coil Guard (`coil_guard`, snake body) | toothed club; shield and spear, braces; elite with a great blade |
| Foot | Flayer (`flayer`) | two hooked knives, eats fastest |
| Shooters | Dartman (`dartman`), Venom Spitter (`venom_spitter`), Coil Archer (`coil_archer`, snake body) | poison darts; short spit that ignores armour; far and hard |
| Riders | Spider Rider (`spider_rider`), Brood Rider (`brood_rider`) | not slowed by woods and marsh; web that holds a foe |
| Beasts | Hunting Cat (`hunting_cat`), Great Serpent (`great_serpent`), Temple Ape (`temple_ape`) | quick pack; giant snake that poisons; gorilla that sweeps |
| Mages | Blood Priestess (`blood_priestess`), Dream Speaker (`dream_speaker`) | heals her own by the fallen's blood; blinds and slows foes |
| Siege | Ape Ram (`ape_ram`), Idol Thrower (`idol_thrower`) | gate; walls and towers |

Heroes: the Coiled Queen (war, snake body), the Brood Mother's Rider (on a spider), the First Priestess (spells, snake body), the Beast Caller (beasts).

**Movement until note 75:** stiff parts as all others. Two new rigs: `snake` (a wave from head to tail in the shader, the man's arms above it) and `spider` (eight legs in two groups of four).

## Plan

- [ ] 1. The rules in the sim: `feeds`, `FEAST_FEAR`, `poisoned`, ground that does not slow; tests.
- [ ] 2. The rigs `snake` and `spider`: parts, shader, clips; film strips.
- [ ] 3. The troops: data, models, icons, cards (skills `blender-asset-check`, `unit-animation`).
- [ ] 4. The faction block, four heroes, rivals, quick battle, army builder: playable in battle.
- [ ] 5. Campaign: home, start, computer, buildings, captives, help pages.
- [ ] 6. Pictures: city kit, town screen with a scene, menu, victory and defeat; music.
- [ ] 7. Balance against each faction, prices, calculated battles; then the round's full self-check.
