# Mistakes to avoid in unit animation

Read all of it before touching a clip, and go through it again before calling the motion done. Every line in the first two parts really happened here.

**How to add one:** when the owner corrects a motion, or a fault is found, add a line at once: the date, what was seen, why it happened, what to do instead.
If the same fault comes back, do not add a second line: the old one was not checked, so say in it how to check it. Take a line out only when the code makes the fault impossible.

## How it looked

| Seen | What was seen | Why | Instead |
|---|---|---|---|
| 2026-12-22 | The unit moves, its weapon stays on the same spot | Movement too small for the battle camera | The weapon arm swings at least 60 degrees or slides 0.3 m (tested in `test_unit_anim.gd`); look from 10 to 25 m |
| 2026-12-23 | Men and giants limp | The model stands with the left foot forward and the walk only added its swing to that | The gait takes the model's stance out; both steps equally long |
| 2026-12-23 | Mounts walk oddly | Horses, centaurs and hounds were modelled in mid-gallop | Model every body standing; the clip makes the gallop |
| 2026-12-23 | A thrust tears the arm off at the shoulder | The whole arm slid forward, shoulder included | The shoulder stays; reach comes from step, trunk and elbow |
| 2026-12-23 | The left hand lets go of a two-handed weapon | The weapon hung on one arm, the other had its own angles | The weapon leads and both hands follow it |
| 2026-12-23 | Lances used as swords, halberds only thrust, crossbows swung overhead | One clip shared by weapons that work differently | Ask how this weapon is really used, then choose or make the clip |
| 2026-12-23 | A flail as stiff as a club | Handle, chain and ball were one piece | What hangs has a joint of its own and lags behind the hand |
| 2026-12-23 | Javelin still in the hand after the throw, stone still in the cup, bow drawn without its string | What is loaded and what flies were not tied to the clip | Gone from the moment of release until it is loaded again; the same thing in the hand and in the air |
| 2026-12-23 | A horse's face plate floats when it falls | Built outside the part that moves | What is worn is built inside the part that carries it |
| 2026-12-23 | A blow made by the arm alone | Legs and hips had no keys | Start at the feet: step, hips, trunk, arm |
| 2026-12-28 | The dead of the Hollow Host jumped out of their graves: few steps, another figure at the end, another place (owner, note 189) | A strip of 8 pictures of a drawn skeleton, swapped for a walker who began further on | Whoever arrives is drawn as himself from the first moment and leaves from the spot where he arrived; look at the change from one clip or strip to the next |
| 2026-12-28 | A long motion stops halfway | Every key eases in and out, so a key in the middle of a rise is a halt | One key at each end of the long movement; only the limbs have keys in between |
| 2026-12-24 | Mages shot crossbow bolts | They used a shooter's clip and missile | Check clip, missile and sound together for every new shooter |

## How it was built or checked

| Seen | What happened | Instead |
|---|---|---|
| 2026-12-22 | Archers stood frozen in battle although every test and picture passed: the view held the hit back until the arrow landed, so the clip never started. The tests had posed the clip directly | One test sends the event through `view.sync`; then look at a battle, frame by frame |
| 2027-01-01 | Snakes glided along stiff for two days and no test failed: the men's second page of clips took over the number that carried their creep (found by us, in a film strip) | Before a number per man gets a new meaning, search for everybody who reads it; `test_a_snake_creeps_while_it_moves_and_while_it_strikes`. Pose a figure by hand only with `UnitRenderer.looks` |
| 2026-12-22 | Whole numbers per man over 2048 are not exact: the Compatibility renderer keeps them in half precision | Keep every packed number under 2048, or make it a value of the material |
| 2026-12-27 | The spear wall gave its bonuses, but the men stood as always: nothing in the renderer knew the formation (owner, note 132) | A rule the player orders (a formation, bracing, a stance) needs its own visible pose; check that the renderer gets to know it |

## Known traps, not yet met here

- Everything takes equally long: no blow feels heavy. Contrast makes weight.
- Even speed from pose to pose looks like a machine. Slow out of the wind-up, fast through the strike, slow into rest.
- A stretched limb: a target out of reach. Shorten the reach or move the body, never lengthen the arm.
- A knee or elbow that snaps to the other side when the limb is almost straight. Keep a little bend.
- Spider legs all stepping together, or a body that bobs with every step.
- A snake that slides as one stiff piece, or whose wave runs without the body moving forward.
- Hit-stop through `Engine.time_scale`: it stops the whole battle and fights with the 1x / 2x button.
- A man on foot never walks and shoots at once: he stops, aims, fires and reloads standing (note 188, musketeers, 2026-12-27).
