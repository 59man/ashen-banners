# The thorough check (note 210), started 2027-01-01

Findings only; nothing of it is built before he says so. Two independent testers play a campaign each (Humans on a small map, the Dead on a medium one, pictures and notes in
`build/playtest/521` and `522`); their reports are added here when they come.

## Old rules and code against the game (main session)

1. **Help, sieges: the dots are gone.** "A tag of one to five dots under each banner is the army's strength" and "the panel Marching on you lists each, with its dots": the map shows the number of men instead, and the panel became the "foe" button on the
   right edge (`ui/campaign_help.gd`, sieges page; `MapScreen._show_events`).
2. **Help, the town: a wrong sentence.** "A city's last place has no building of its own yet": a city has 7 places, and the Humans and the Dead have 8 buildings that want one, the Crown and the Throne 9. The player has to choose, which the help should say.
3. **The marching-foe button names only the nearest of them.** A second army on its way to another town is not told of there (the red arrows on the map show it). Read in the code, not seen in play.
4. **The strip of battles and the question before an attack give the exact chance** against an army of which scouting knows only the rough size (note 208 left that as it was). To decide: the chance by what is known?
5. **Leftover code nobody calls,** harmless: `pips_of`, `_encamp_pressed`, `_raid_pressed`, `_open_camp_here` in `ui/map_screen.gd`, `turn_report` in `campaign/campaign.gd` (tests only), `_slot_has_men` in `game/battle.gd`, `FLANK_FILES`, `FLANK_STEP`, and about ten small ones.
6. **The battle help still lists gamepad buttons** beside every key, though the game is for the desktop only.

In order: every troop can be hired, promoted to or is called by a summoner; every ability a hero can have exists; every hired troop's building exists for its faction; the help has no broken numbers.
Not checked: the sections of `docs/decisions.md` one by one against the game.
