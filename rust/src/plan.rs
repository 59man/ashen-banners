//! What the computer counts before it plans a battle (SideAI): loops over every man, each asked for once a second and side.
use crate::crowd::*;
use crate::data::*;
use crate::nav::NavGrid;
use crate::target::key_of;
use crate::unit::{NOWHERE, SimUnit};
use crate::walk::{towards_or, within};
use godot::prelude::*;

fn place(u: &SimUnit) -> Option<Name> {
    rules().class_place.get(u.cls_name).copied()
}

/// One man's damage a second times his class weight (GameData.AI_CLASS_DPS); a mage counts his spell's `ai_dps`.
fn dps(u: &SimUnit) -> f64 {
    let r = rules();
    let all = if u.mage {
        r.spell_dps.get(name(&u.spell)).map_or(0.0, |s| s.0)
    } else {
        let barrels = if u.volley.is_empty() { 1.0 } else { (num(&u.volley, "barrels", 0.0) * r.volley_hits).max(1.0) };
        u.dmg * (barrels * if u.salvo { r.salvo_share } else { 1.0 }) / u.attack_time
    };
    let rides = u.ranged && !u.mage && place(u) == Some(r.flank); // a mounted shooter counts as the shooter he is
    all * r.class_dps.get(if rides { r.rng } else { u.cls_name }).copied().unwrap_or(1.0)
}

/// `dps` of a shot: 0 for a mage whose spell is for his own side.
fn shots(u: &SimUnit) -> f64 {
    if u.mage && rules().spell_dps.get(name(&u.spell)).is_some_and(|s| s.1) { 0.0 } else { dps(u) }
}

/// A foe of `side` in a regiment who stands and fights.
fn foe_in_band(u: &SimUnit, side: i64) -> bool {
    u.side != side && !u.dead && !u.routed && u.band >= 0 && !u.structure && !u.engine
}

#[godot_api(secondary)]
impl Crowd {
    #[func]
    fn dps(&self, u: Gd<SimUnit>) -> f64 {
        dps(&u.bind())
    }

    /// Damage a second times hit points of `side`'s standing men, engines and gates aside.
    #[func]
    fn power(&self, side: i64) -> f64 {
        let (mut all, mut hp) = (0.0, 0.0);
        for u in &self.units {
            let u = u.bind();
            if u.side == side && !u.dead && !u.routed && !u.structure && !u.engine {
                all += dps(&u);
                hp += u.hp;
            }
        }
        all * hp
    }

    /// Both sides' standing men for the field plan: how many, the sum of their places, the longest reach and the damage of their shots.
    #[func]
    fn census(&self, side: i64) -> VarDictionary {
        let r = rules();
        let (mut own_n, mut melee, mut foe_n) = (0i64, 0i64, 0i64);
        let (mut own_c, mut foe_c) = (Vector2::ZERO, Vector2::ZERO);
        let (mut own_reach, mut own_shots, mut guns, mut foe_reach, mut foe_shots) = (0.0f64, 0.0, 0.0, 0.0f64, 0.0);
        for u in &self.units {
            let u = u.bind();
            if u.dead || u.routed || u.structure || u.engine {
                continue; // engines are no line and no target of the plan (Ruling 12)
            }
            let place = place(&u); // none: a hero, who is no troop
            if u.side != side {
                foe_n += 1;
                foe_c += u.pos;
                if u.ranged && place.is_some() {
                    foe_reach = foe_reach.max(u.reach);
                    foe_shots += shots(&u);
                }
            } else if place.is_some() {
                own_n += 1;
                own_c += u.pos;
                if u.ranged {
                    let s = shots(&u);
                    own_reach = own_reach.max(u.reach);
                    own_shots += s;
                    guns += if u.powder { s } else { 0.0 };
                } else if place == Some(r.front) {
                    melee += 1; // riders alone cannot hold a line: with no infantry the side charges
                }
            }
        }
        vdict! {
            "own_n" => own_n, "own_c" => own_c, "melee" => melee, "own_reach" => own_reach, "own_shots" => own_shots, "guns" => guns,
            "foe_n" => foe_n, "foe_c" => foe_c, "foe_reach" => foe_reach, "foe_shots" => foe_shots,
        }
    }

    /// Every standing foe regiment by its band key: [sum of its men's places, how many, the place of its class, does it shoot]; called
    /// troops only with `called`.
    #[func]
    fn foe_bands(&self, side: i64, called: bool) -> VarDictionary {
        let mut all: Vec<(i64, Vector2, i64, Option<Name>, bool)> = Vec::new();
        for u in &self.units {
            let u = u.bind();
            if !foe_in_band(&u, side) || (u.summoned && !called) {
                continue;
            }
            let key = key_of(&u);
            let i = all.iter().position(|b| b.0 == key).unwrap_or_else(|| {
                all.push((key, Vector2::ZERO, 0, place(&u), u.ranged));
                all.len() - 1
            });
            all[i].1 += u.pos;
            all[i].2 += 1;
        }
        let mut out = VarDictionary::new();
        for (key, sum, n, place, ranged) in all {
            let place = place.map_or("", |p| rules().place_text(p));
            out.set(key, &varray![sum, n, place, ranged]);
        }
        out
    }

    /// Has the foe a standing regiment behind its line (shooters, mages)?
    #[func]
    fn foe_back(&self, side: i64) -> bool {
        self.units.iter().any(|u| { let u = u.bind(); foe_in_band(&u, side) && !u.summoned && place(&u) == Some(rules().back) })
    }

    /// Has the foe riders who fight hand to hand?
    #[func]
    fn foe_rides(&self, side: i64) -> bool {
        self.units.iter().any(|u| { let u = u.bind(); u.side != side && u.cls_name == rules().cav && !u.dead && !u.routed && !u.ranged })
    }

    /// How many foe regiments have a man within `r` of `at`.
    #[func]
    fn bands_near(&self, side: i64, at: Vector2, r: f64) -> i64 {
        let mut keys = std::collections::HashSet::new();
        for u in &self.units {
            let u = u.bind();
            if u.side != side && !u.dead && u.band >= 0 && u.pos.distance_to(at) as f64 <= r {
                keys.insert(key_of(&u));
            }
        }
        keys.len() as i64
    }

    /// The foe nearest `p`, a rider only when there is nobody else.
    #[func]
    fn nearest_line(&self, side: i64, p: Vector2) -> Option<Gd<SimUnit>> {
        let (mut best, mut best_d, mut rider, mut rider_d) = (None, f64::INFINITY, None, f64::INFINITY);
        for g in &self.units {
            let u = g.bind();
            if u.dead || u.side == side || u.structure || u.engine {
                continue;
            }
            let d = d2(p, u.pos);
            let (who, least) = if place(&u) == Some(rules().flank) { (&mut rider, &mut rider_d) } else { (&mut best, &mut best_d) };
            if d < *least {
                *least = d;
                *who = Some(g);
            }
        }
        best.or(rider).cloned()
    }

    /// The band key of the foe's melee riders who are fighting one of `side`'s men, the one nearest `from`; -1 with none.
    #[func]
    fn engaged_riders(&self, side: i64, from: Vector2) -> i64 {
        let r = rules();
        let (mut best, mut best_d) = (-1, f64::INFINITY);
        for u in &self.units {
            let u = u.bind();
            if u.side == side || u.dead || u.routed || u.band < 0 || u.ranged || place(&u) != Some(r.flank) {
                continue;
            }
            let Some(t) = &u.target else { continue };
            let t = t.bind();
            if t.dead || t.side != side || u.pos.distance_to(t.pos) as f64 - u.radius - t.radius > r.ai_engaged_gap {
                continue;
            }
            let d = u.pos.distance_to(from) as f64;
            if d < best_d {
                best_d = d;
                best = key_of(&u);
            }
        }
        best
    }

    /// A waypoint round the foe band nearest the straight way (SideAI._ride_round), inside `lo` to `hi`.
    #[func]
    fn ride_round(&self, side: i64, from: Vector2, to: Vector2, lo: Vector2, hi: Vector2) -> Vector2 {
        let seg = to - from;
        let len2 = d2(to, from);
        if len2 < 1.0 {
            return NOWHERE;
        }
        let on = |p: Vector2| from + seg * ((p - from).dot(seg) as f64 / len2).clamp(0.0, 1.0) as f32;
        let mut near = rules().ai_round_clear;
        let mut hit = None;
        for u in &self.units {
            let u = u.bind();
            if u.side == side || u.dead || u.routed || u.band < 0 || u.structure {
                continue;
            }
            let d = u.pos.distance_to(on(u.pos)) as f64;
            if d < near {
                near = d;
                hit = Some((u.side, u.band));
            }
        }
        let Some(hit) = hit else { return NOWHERE };
        let men: Vec<Vector2> = self.units.iter().map(|u| u.bind()).filter(|u| (u.side, u.band) == hit && !u.dead && !u.routed).map(|u| u.pos).collect();
        let c = men.iter().fold(Vector2::ZERO, |a, &p| a + p) / men.len() as f32;
        let spread = men.iter().fold(0.0, |a: f64, p| a.max(p.distance_to(c) as f64));
        let off = towards_or(c, on(c), || towards_or(Vector2::ZERO, seg, || Vector2::ZERO).orthogonal());
        within(c + off * (spread + rules().ai_round_clear) as f32, lo, hi)
    }

    /// Where the riders wait beside the foe's line (SideAI._wing_point): out of reach of its shooters, on open ground inside `lo` to `hi`, on the
    /// side with fewer foe riders, else where they are (`prev`). Vector2.INF: no such place.
    #[func]
    fn wing_point(&self, side: i64, prev: Vector2, nav: Option<Gd<NavGrid>>, lo: Vector2, hi: Vector2) -> Vector2 {
        let r = rules();
        let (mut own, mut own_n, mut reach) = (Vector2::ZERO, 0, 0.0f64);
        let (mut foot, mut all, mut shooters, mut riders) = (Vec::new(), Vec::new(), Vec::new(), Vec::new());
        for u in &self.units {
            let u = u.bind();
            if u.dead || u.routed || u.structure || u.engine {
                continue;
            }
            let place = place(&u);
            if u.side == side {
                if place.is_some() && place != Some(r.flank) {
                    own += u.pos;
                    own_n += 1;
                }
                continue;
            }
            all.push(u.pos);
            if place == Some(r.front) {
                foot.push(u.pos);
            } else if place == Some(r.flank) {
                riders.push(u.pos);
            }
            if u.ranged {
                shooters.push(u.pos);
                reach = reach.max(u.reach);
            }
        }
        if all.is_empty() || own_n == 0 {
            return NOWHERE;
        }
        let line = if foot.is_empty() { &all } else { &foot };
        let mid = line.iter().fold(Vector2::ZERO, |a, &p| a + p) / line.len() as f32;
        let from = own / own_n as f32;
        let axis = towards_or(from, mid, || Vector2::RIGHT); // from our side to theirs
        let across = axis.orthogonal();
        let (mut front, mut left, mut right) = (f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY);
        for p in line {
            front = front.min(p.dot(axis) as f64);
            left = left.min(p.dot(across) as f64);
            right = right.max(p.dot(across) as f64);
        }
        let centre = axis * front as f32 + across * (left + right) as f32 * 0.5;
        let (mut best, mut best_cav) = (NOWHERE, 0);
        for sg in [-1.0f64, 1.0] {
            let mut out = (right - left) * 0.5 + r.ai_flank_margin;
            for &f in &shooters {
                let along = ((f - centre).dot(axis) as f64).abs(); // no foe archer may reach the wing
                if along < reach {
                    out = out.max(sg * (f - centre).dot(across) as f64 + (reach * reach - along * along).sqrt());
                }
            }
            let w = within(centre + across * sg as f32 * out as f32, lo, hi);
            if self.feature_at(w).is_some() || nav.clone().is_some_and(|mut g| !g.bind_mut().line_clear(from, w)) {
                continue; // (a river between is no wing either: the riders would cross alone, ahead of the line)
            }
            if shooters.iter().any(|f| (f.distance_to(w) as f64) < reach - 0.5) {
                continue; // a wing squeezed against the edge may still be in reach
            }
            let cav = riders.iter().filter(|c| c.distance_to(w) as f64 <= r.ai_flank_foe_cav).count();
            let better = if best == NOWHERE {
                true
            } else if cav == best_cav {
                // keep the wing the riders hold (a first choice: the lower y)
                if prev != NOWHERE { w.distance_to(prev) < best.distance_to(prev) } else { w.y < best.y }
            } else {
                cav < best_cav
            };
            if better {
                best = w;
                best_cav = cav;
            }
        }
        best
    }
}
