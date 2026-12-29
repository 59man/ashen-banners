//! The men an order goes to (BattleSim.order_units, attack) and the counts by regiment that the computer's plan asks for.
use crate::crowd::*;
use crate::data::*;
use crate::target::BAND_KEY;
use crate::unit::{NOWHERE, SimUnit};
use godot::prelude::*;
use std::collections::{BTreeSet, HashSet};

#[godot_api(secondary)]
impl Crowd {
    /// Those of `ids` who take an order of `side`: standing men of a regiment who are not on a ladder. Sorted, each once.
    #[func]
    fn own_ids(&self, side: i64, ids: Array<i64>) -> Array<i64> {
        let takes = |&id: &i64| {
            let Some(u) = usize::try_from(id).ok().and_then(|i| self.units.get(i)) else { return false };
            let u = u.bind();
            u.side == side && !u.dead && !u.routed && u.band != -1 && self.spots[id as usize].wall != 2
        };
        ids.iter_shared().filter(takes).collect::<BTreeSet<i64>>().into_iter().collect()
    }

    /// `own` and every other man on the ground of their regiments, in id order: an order moves whole regiments.
    #[func]
    fn band_members(&self, side: i64, own: Array<i64>) -> Array<i64> {
        let mine: HashSet<i64> = own.iter_shared().collect();
        let bands: HashSet<i64> = mine.iter().map(|&id| self.units[id as usize].bind().band).collect();
        let mut out = Vec::new();
        for b in bands {
            for u in self.band_of[&(side * BAND_KEY + b)].bind().men.iter_shared() {
                let u = u.bind();
                if mine.contains(&u.id) || (!u.dead && !u.routed && self.spots[u.id as usize].wall == 0) {
                    out.push(u.id);
                }
            }
        }
        out.sort_unstable();
        out.into_iter().collect()
    }

    /// Regiment to [the sum of its men's places, how many, their ids], of the men `ids`, in the order they come.
    #[func]
    fn by_band(&self, ids: Array<i64>) -> VarDictionary {
        let mut all: Vec<(i64, Vector2, Vec<i64>)> = Vec::new();
        for id in ids.iter_shared() {
            let u = self.units[id as usize].bind();
            let i = all.iter().position(|b| b.0 == u.band).unwrap_or_else(|| {
                all.push((u.band, Vector2::ZERO, Vec::new()));
                all.len() - 1
            });
            all[i].1 += u.pos;
            all[i].2.push(id);
        }
        let mut out = VarDictionary::new();
        for (b, sum, men) in all {
            let men: Array<i64> = men.into_iter().collect();
            out.set(b, &varray![sum, men.len() as i64, &men]);
        }
        out
    }

    /// Is one of `ids` on an errand of a siege: in a ladder's column, on his way up to a wall or at his post on it?
    #[func]
    fn any_errand(&self, ids: Array<i64>) -> bool {
        ids.iter_shared().any(|id| {
            let u = self.units[id as usize].bind();
            u.column >= 0 || u.wall_post || u.up_to != NOWHERE || (u.door >= 0 && u.stair <= 0.0)
        })
    }

    /// `ids` take the spacing and the bonuses of their regiment's shape and order.
    #[func]
    fn refit(&mut self, ids: Array<i64>) {
        for id in ids.iter_shared() {
            let u = self.units[id as usize].clone();
            self.reshape(u.clone());
            self.set_mods(u);
        }
    }

    /// Regiment to {ids, shots, close, blades, sum} of the men of `side` on the ground who carry both bow and blade (SideAI._blades).
    #[func]
    fn bladed(&self, side: i64) -> VarDictionary {
        struct Band {
            band: i64,
            ids: Vec<i64>,
            shots: bool,
            close: i64,
            blades: bool,
            sum: Vector2,
        }
        let has_blade = |u: &SimUnit| {
            (u.ranged || !u.bow.is_empty()) && u.melee_dmg > 0.0 && u.band >= 0 && !u.mage && !u.machine && u.cls_name != rules().hero
        };
        let mut all: Vec<Band> = Vec::new();
        for u in &self.units {
            let u = u.bind();
            if u.side != side || u.dead || u.routed || u.on_wall || !has_blade(&u) {
                continue;
            }
            let i = all.iter().position(|b| b.band == u.band).unwrap_or_else(|| {
                all.push(Band { band: u.band, ids: Vec::new(), shots: false, close: 0, blades: false, sum: Vector2::ZERO });
                all.len() - 1
            });
            let b = &mut all[i];
            b.ids.push(u.id);
            b.shots |= u.ammo != 0;
            b.close += (u.ranged && u.brawl) as i64;
            b.blades = !u.ranged;
            b.sum += u.pos;
        }
        let mut out = VarDictionary::new();
        for b in all {
            let ids: Array<i64> = b.ids.into_iter().collect();
            out.set(b.band, &vdict! { "ids" => &ids, "shots" => b.shots, "close" => b.close, "blades" => b.blades, "sum" => b.sum });
        }
        out
    }
}
