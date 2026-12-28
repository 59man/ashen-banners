# The hero one can see (note 175): design and plan

Owner's answers (2026-12-27): every item shows on the 3D hero, traits and experience show too (something one sees, or another
animation), in the hero panel and in battle; the Humans first, so that he can judge it before the other five factions.

## Design

**One look, everywhere.** A hero's look follows from his record alone (type, level, skills, traits, worn items, wound). The panel,
the battle and the map figure draw the same look, for a person's heroes and the computer's alike.

**How it is put together.** Each hero gets one file `assets/models/<faction>/<key>_look.glb` with named pieces: `body`, one for each
slot as he starts (`weapon`, `helmet`, ...), one for each item (`weapon_oathbreaker_axe`, ...), the steps of rank and the marks.
`HeroLook.pieces(rec)` names the pieces of a record, `HeroLook.mesh(rec)` puts them together as the surfaces of one mesh. Every piece
carries the same part numbers as the troops' models, so the shader and the clips move it with no change. A hero is one figure a side,
so 10 to 15 surfaces cost nothing that can be measured.

| What changes | What one sees |
|---|---|
| Weapon | The item in his fist in place of his own: Rusted Falchion (short, notched, brown), Warden's Glaive (long shaft), Oathbreaker Axe (great head). The weapon brings its own grip and its own blow (`strike`, `thrust`, great). The Ranger keeps his bow and the Lamp Bearer the lamp: they draw the item when a foe reaches them, and wear it on the back or hip until then |
| Armour | The trunk, shoulders and shins: Boiled Leather, Mail Brigandine, Grave Plate |
| Helmet | Iron Helm, Crowned Helm, Death Mask, in place of his own headgear |
| Shield | On the left arm; on the back of a hero who needs both hands |
| Banner | On a pole on his back: Torn Standard, Blood Banner, Ashen Banner. Without one he has none (the Captain's own becomes a small pennon) |
| Trinket | On the chest or belt: Bone Charm on a cord, Lodestone in a brass ring, Raven Eye as a clasp |
| Rank, four steps (levels 1, 4, 7, 10) | Plain; a trimmed cloak and a medal; gilt edges and a trophy of the faction; a full cloak with fur and a gilded crest |
| Skills and story traits | One mark for each kind of effect (`Heroes.EFFECT_KEYS`), so a new story or skill has its mark without new work: scars for health, a whetted trophy belt for damage, a horn for morale, map cases for marches, a spyglass for sight, a purse for loot, a ration bag for upkeep, whetstones for the troops' damage, a mail collar for their armour, spurs for speed, a glowing charm for spells |
| Standing | The strongest of his kinds chooses how he stands in the panel and between fights: at ease, weapon on the shoulder, or proud with the chin up. A wounded hero leans and wears a bandage |

**The panel.** A wide parchment in place of the thin column. In the middle the hero in 3D on a stone, in the light of the main menu; he
turns when dragged and plays his blow when clicked. Three slots on each side of him (weapon, shield, trinket; helmet, armour, banner),
the pack below. On the right: name, type, level with the experience bar, what he adds up to as a symbol and a number a row, his skills,
his story traits under the title of the story they come from. Pointing at an item in the pack shows him wearing it. Dragging and clicking
items work as today.

**Not in it:** new items or rules, the small card pictures (they stay the picture of the type), the other five factions.

## Plan

- [x] 1. The Captain's pieces: `units.py` splits a hero into pieces (`m.piece(name)`), writes `<key>_look.glb`; all 18 items, four ranks, the marks. Checked by `blender-asset-check`, each piece alone and worn, from four sides.
- [x] 2. `HeroLook` (`view/hero_look.gd`) and its tests: every record of every Humans hero gives pieces that exist, one weapon, one helmet; a hero without a look file is drawn as today.
- [x] 3. In battle and on the map: `BattleSetup` hands the record over, `UnitRenderer` draws it, the weapon chooses the clip. Checked by `unit-animation` with each weapon, at play distance.
- [x] 4. The panel, with tests of clicks and drags through the viewport, and pictures at 1920x1080 and 2560x1440.
- [x] 5. **Pictures to the owner: the Captain.** Go on with 6 meanwhile.
- [x] 6. The Marshal, the Castellan, the Ranger, the Lamp Bearer.
- [x] 7. Documents, full self-check, merge (2026-12-28).
- [x] 8. Note 192: the Captain on a horse (his word on the Humans, 2026-12-28: "looks good", but the Captain mounted).
- [ ] 9. The other five factions, cleared by the same word.
