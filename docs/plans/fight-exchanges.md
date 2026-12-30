# Plan: men answer each other's blows (note 201)

Design of 2026-12-30. He said "ok lets start with B" and added the kills (below). Part 1 is built (2026-12-30, on `main`); the clips of parts 2 and 3 are shown to him as they are made.

## What he wants

"When two units go against each other, or multiple against one, it should be more synchronized: the unit is responding to the enemy's attacks and the attacker to the defender's", for every kind of unit; attacks and defences each with motions of their own; more
different motions if possible. He chose fighters who visibly take turns (option 2, 2026-12-30: "ok lets start with B").

He added (2026-12-30): "there could be also like finishing animations, meaning when one unit kills another it would be seen as an animation" (spelling mended).

**Not wanted:** new rules of battle; a killer who is held fast by his finishing move while others strike him; men who stand idle and wait for their turn while blows rain on them.

## Approaches

1. Only the timing: the target answers when the weapon arrives. Small, but a crowd stays a jumble.
2. **Chosen: the view shows the blows as exchanges.** The simulation stays as it is, the view picks which blows it shows as a swing with an answer. Price: not every calculated blow is seen as a swing.
3. Blocks and dodges as rules of the simulation. Changes every battle, all troops would have to be balanced anew.

## How it is now

- The simulation does a blow in one instant. `MenView.play` (`rust/src/men.rs`) starts the attacker's swing and the target's answer together; the weapon arrives 0.24 to 0.56 s later (`land` in `GameData.ANIM`).
- A man in his own swing does not answer (32 to 43 % of the blows). The answer hangs on his shield, not on the blow.
- A man strikes every 0.8 s and is struck every 0.10 to 0.13 s; nearly half are struck by three or more within 3 s.

## Part 1: timing and turns, every kind of unit

- **The answer waits for the blow:** flinch, block, red flash and fall start when the weapon lands. Arrows keep their own way (`_held_deaths`).
- **Turns:** a man shows one answer at a time. The blow of the foe he looks at goes first, then the others in the order they come. An attacker whose target is busy with another blow shows a threat (weapon up, a short feint) instead of a full swing; until part 2 that is `guard`.
- **His own swing:** struck before his weapon has landed, he breaks off and answers; struck after it, he answers out of the swing.
- **Nobody waits long:** no man goes without a swing for more than two of his own blows, so a crowd never looks idle.
- The sound of a blow stays with the swing that is seen (`struck`).

**Built:** `MenView.exchange`, `land` and `answer` in `rust/src/men.rs`; `tools/duel_film.sh [other checkout]` films staged fights, before above after. Measured in battles through the real renderer: 98 % of the blows shown get their answer in the frame they land;
53 to 60 % of the calculated blows are seen as swings, the others as a threat; from swing to swing 1.0 s (median), 2.6 to 2.8 s (one in ten waits longer).
Frame rate old and new back to back: no loss on either chip (`docs/perf/fps.tsv`, `before fight turns`, `fight turns`). Self-check 2180 passed.

## Part 2: defences and reactions

- New clips for men: parry with a blade, parry with a shaft, dodge, stagger, bounce back (the attacker whose blow was stopped), threat. For riders, beasts and giants a shorter list: stagger, bounce back.
- **The answer fits the blow:** a shield blocks, a blade parries, light troops dodge; a giant's club, an axe or a charge staggers whoever it hits; a hard hit is seen as one, a scratch is parried. Chosen from the damage and the two weapons, in the view only.

- **A kill is seen as one:** the killing blow is a finishing blow of its own, and the victim falls as that blow would fell him, the two clips made as a pair. First pairs: run through and pulled off the blade; cut down across the body; struck to his knees, then over;
  for giants a man thrown aside, for beasts one pulled down, for riders one ridden down. For every kind of unit, not only heroes.
  - Measured in four battles, 996 kills in melee: all within reach of the weapon, the killer's next blow comes 0.75 s later (median; a quarter within 0.53 to 0.73 s), and he is struck 0.1 to 0.7 times in the second after it. So a finishing blow lasts 0.8 s at most, and he
    breaks off its end when he is struck. The victim is out of the battle already and may take his time.
  - When many fall at once (up to 39 in one second under a charge) the plain falls serve too, so that no crowd falls in step.
- **Note 202, heads and limbs cut off:** one of the finishing blows, for blades and axes only and not for every kill; the models of men need the head as a part of its own. He decided (2026-12-30): about 1 in 10 kills, swords and axes only, and a switch in the options.
- **Note 203, giants:** a man who strikes at a giant strikes up at him or at his legs, and dives aside from his blow instead of blocking it; two giants who fight each other push, grapple and stagger under blows of their own size, and a felled giant falls slowly. Which clip is played depends on the sizes of the two (`rig`), in the view only.

**Built (2026-12-30), the defences and the giants:** 13 clips for men and 3 for giants, who have a page of their own now (ids 129 to 191). `UnitRenderer._defence` says what a man can do (shield, blade or shaft, step aside), `MenView.answer` what the blow leaves him: a blow from
the side or behind only a flinch, one of an axe, a great weapon, a charge or a giant a stagger that throws him 0.35 to 0.9 m back and lets him return (`shove`). Every other stopped blow throws its man back (`rebound`). Men strike up at giants and get down under their blows;
giants stamp at men and shove and stagger each other. 96 to 97 % of the blows shown are answered as they land. Riders and beasts keep the flinches they had. 
**Built (2026-12-30), the kills (notes 201 and 202):** five finishing blows (`finish`, `finish_2`, `finish_spear`, `finish_pole`, `finish_great`), each names the fall it leaves (`fells`): run through, cut down, struck to the knees; ridden down or struck by a giant he is thrown (`die_thrown`). `MenView.fell` decides when the blow lands.
One kill in ten (`CUT_SHARE`) by a sword or an axe (`CUTTERS`) takes off the head, or in one of four the left arm; the piece flies and stays where it lies (`Piece`, drawn as the man's own model with the rest hidden, `cut_off` in `unit_anim.gdshaderinc`). A Ghoul keeps his bent head (`NO_NECK`). Switch: options, "Heads and limbs cut off" (`Settings.gore`).
Men have a second page of clips now (ids 193 to 255, 53 free), told by a bit of the number that turns the wheels of engines. A giant falls at about half the speed. Self-check 2184 passed. Frame rate: no loss on the small chip (56 and 38 against 56 and 39); **the big card is still to be measured, old and new back to back, when he is not playing, and only then is the branch `notes-201` merged into `main`.**

## Part 3: more attacks

- 30 kinds on foot share `strike`, `strike_2` and `strike_3`. Own swings for: claws (Ghouls and the like), sword and shield, two-handed weapons, heroes.

## The limit on clips

A model can use 63 clips, because the graphics card gets the clip's number in 6 bits (every number per man must stay under 2048 in the Compatibility renderer). All models with the rig `man` and `giant` share one page of 63 today: 59 are taken, **4 are free**.
Riders, beasts and engines share the other: 29 taken, 34 free.

- Giants get a page of their own (`GameData.clip_page`): men then have 12 free, enough for the defences of part 2; its finishing blows and falls (about 6 for men) take the rest, or the split below comes sooner.
- For part 3 the men are split over pages by weapon; a page holds copies of the clips they share. A page costs 0.8 MB on the graphics card, and ten fit in one texture (630 clips). The page is set per material, so drawing gets no slower by it.

## Checks, after each part

- **Same battles:** `test_classes.gd` and `test_effects.gd` keep their fingerprints. Looks only.
- **In step, measured in four battles:** at least 90 % of the swings shown get their answer within 0.05 s of the landing (today none does by design); nobody shown idle while in reach of a foe for more than 2 s.
- **Frame rate:** `field 2000` and `all troops 2000` on both chips, old and new back to back: at most 5 % slower.
- The skill `unit-animation` before anything is called good. For him to judge: moving pictures of one against one and three against one, before and after.

## My calls, his to correct

The order of the parts; looks decide between block, parry and dodge, not the rules; finishing blows without a standstill, for all; heroes get the same exchanges as everybody, with own swings in part 3.
