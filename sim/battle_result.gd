class_name BattleResult
extends RefCounted
## What comes out of a battle. survivors / losses: one Dictionary per side, unit key to count.

var winner := -1
var duration := 0.0
var survivors: Array[Dictionary] = []
var losses: Array[Dictionary] = []
## Phase E: per side, campaign regiment id to men lost (BattleSetup side `regiments`' ids). Empty when the maker gives
## none: Campaign.apply_result then spreads the per-key losses (Regiments.losses_of).
var regiment_losses: Array[Dictionary] = []
## Per side, one {key, men, lost, rid (its regiment in the campaign, -1 none), damage, kills} for each regiment that took part, and for each lone man such as the hero (BattleSim.result only): the cards of the
## result panel after a quick battle (owner note 134).
var regiments: Array[Array] = []
var gate_hp := -1.0 # the siege gate's hit points left (0 = broken); -1 = the battle had no gate
## Phase 8 Part 2: per side, the men raised in the battle (BattleSim `raise`) still living at the end. Campaign.apply_result
## adds the winner's to its first army as a regiment of its faction's `raise_key`; AutoResolve estimates them.
var raised: Array[int] = []
