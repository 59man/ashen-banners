//! What a man thinks every few steps: the ground under him, how fast and how far he is, whom he fights, his share of his regiment's morale.
//! `Crowd.advance` thinks for a plain man of a field battle by itself (`plain`); heroes, engines, runners and every man of a siege ask the script
//! (BattleSim._think), which uses the same pieces.
use crate::band::Band;
use crate::crowd::*;
use crate::data::*;
use crate::ground::Ground as Land;
use crate::side::SimSide;
use crate::target::{BAND_KEY, CHARGE, holds};
use crate::unit::{NOWHERE, SimUnit};
use crate::walk::FREE;
use crate::walk::THINK_EVERY;
use godot::prelude::*;
use std::cell::OnceCell;

const FORMATION: i64 = 1;
const OUTLINE: usize = 96; // TerrainShape.STEPS

struct Feature {
    pos: Vector2,
    r2: f64,
    edge: Vec<f32>, // TerrainShape.outline
    kind: Name,
}

#[derive(Default)]
pub struct Field {
    land: Option<Gd<RefCounted>>, // BattleLand
    baked: OnceCell<Land>,        // its heights, asked for when the first man stands on them
    features: Vec<Feature>,
    high_of: Vec<f64>, // per side, `foe_high`
    high_next: f64,
}

fn far(a: Vector2, b: Vector2) -> f64 {
    a.distance_to(b) as f64
}

#[godot_api(secondary)]
impl Crowd {
    /// The land of the battle and its terrain features with the outline of each.
    #[func]
    fn set_ground(&mut self, land: Gd<RefCounted>, terrain: Array<VarDictionary>, edges: VarArray) {
        self.field.land = Some(land);
        self.field.baked = OnceCell::new();
        self.field.features = terrain
            .iter_shared()
            .zip(edges.iter_shared())
            .map(|(f, edge)| {
                let r = num(&f, "r", 0.0);
                Feature { pos: f.at("pos").to(), r2: r * r, edge: edge.to::<PackedFloat32Array>().to_vec(), kind: name(&text(&f, "kind")) }
            })
            .collect();
    }

    #[func]
    fn add_side(&mut self, side: Gd<SimSide>) {
        self.sides.push(side);
    }

    /// The terrain feature `p` lies in, "" for open ground.
    #[func]
    fn terrain_at(&self, p: Vector2) -> GString {
        self.feature_at(p).map(|k| rules().terrain.get(k).map_or_else(|| "ford".into(), |t| t.kind.clone())).unwrap_or_default()
    }

    /// The ground under `u`: its terrain, its height and how it rises the way he goes.
    #[func]
    fn stand(&self, mut u: Gd<SimUnit>) {
        self.stands(&mut u.bind_mut());
    }

    /// (no note)
    #[func]
    pub fn set_mods(&mut self, mut u: Gd<SimUnit>) {
        self.fit(&mut u.bind_mut());
    }

    /// The shape `u` stands in: its band's when its class takes it, else "line" (always "line" on the wall-top).
    #[func]
    pub fn reshape(&self, mut u: Gd<SimUnit>) {
        self.shape(&mut u.bind_mut());
    }

    /// No foe within calm_r of `u`.
    #[func]
    fn calm(&self, u: Gd<SimUnit>) -> bool {
        self.is_calm(&u.bind())
    }

    /// Orders for a man of a regiment that is in ranks or not charging: he keeps his slot, fights whom he may from there or breaks out to fight
    /// (`brawl`), and faces `idle` when he stands there with nothing to fight.
    #[func]
    fn in_ranks(&self, mut u: Gd<SimUnit>, idle: Vector2) {
        self.ranks(&mut u.bind_mut(), idle);
    }

    /// What `u` adds at his think to his regiment's next morale step.
    #[func]
    fn count_morale(&self, u: Gd<SimUnit>) {
        self.feels(&u.bind());
    }
}

impl Crowd {
    pub fn feature_at(&self, p: Vector2) -> Option<Name> {
        let inside = |f: &&Feature| {
            let d = d2(p, f.pos);
            if d >= f.r2 {
                return false;
            }
            let angle: f64 = (p - f.pos).to_variant().call("angle", &[]).to(); // Godot's own, see walk.rs
            let x = (angle / std::f64::consts::TAU).rem_euclid(1.0) * OUTLINE as f64;
            let i = x as usize % OUTLINE;
            let (a, b) = (f.edge[i] as f64, f.edge[(i + 1) % OUTLINE] as f64);
            let e = a + (b - a) * (x - x.floor());
            d < e * e
        };
        self.field.features.iter().find(inside).map(|f| f.kind)
    }

    fn stands(&self, u: &mut SimUnit) {
        let kind = self.feature_at(u.pos);
        match kind.and_then(|k| rules().terrain.get(k)) {
            Some(t) => {
                u.terrain = t.kind.clone();
                u.mods = t.mods.clone();
                u.ground = t.ground.clone();
            }
            None => {
                u.terrain = kind.map(|_| self.terrain_at(u.pos)).unwrap_or_default();
                u.mods = rules().open_ground.clone();
                u.ground = Default::default();
            }
        }
        let way = if u.routed { u.flee_dir } else { u.facing };
        let Some(land) = &self.field.land else { return };
        let baked = self.field.baked.get_or_init(|| Land::read(&land.clone().call("baked", &[]).to()));
        let at = baked.lean(u.pos, way).unwrap_or_else(|| land.clone().call("stand", &[u.pos.to_variant(), way.to_variant()]).to());
        u.high = at.x as f64;
        u.grade = at.y as f64;
    }

    /// The mean height of every other side's men, for a shooter who has no target yet: counted anew once a second.
    fn foe_high(&mut self, u: &SimUnit) -> f64 {
        let n = self.sides.len();
        if self.time >= self.field.high_next {
            self.field.high_next = self.time + 1.0;
            let mut sum = vec![0f32; n];
            let mut men = vec![0i64; n];
            for (i, o) in self.units.iter().enumerate() {
                let mut add = |o: &SimUnit| {
                    if !o.dead && !o.structure && !o.on_wall {
                        sum[o.side as usize] = (sum[o.side as usize] as f64 + o.high) as f32;
                        men[o.side as usize] += 1;
                    }
                };
                if i as i64 == u.id { add(u) } else { add(&o.bind()) } // he himself is held by the caller
            }
            self.field.high_of = (0..n)
                .map(|i| {
                    let others = || (0..n).filter(move |&k| k != i);
                    let all = others().fold(0.0, |a, k| a + sum[k] as f64);
                    (all / others().map(|k| men[k]).sum::<i64>().max(1) as f64) as f32 as f64
                })
                .collect();
        }
        self.field.high_of.get(u.side as usize).copied().unwrap_or(0.0)
    }

    fn fit(&mut self, u: &mut SimUnit) {
        let r = rules();
        let mut speed = u.speed;
        if !u.sure_foot {
            speed = speed * u.ground.speed * if u.cls_name == r.cav { u.ground.cav_speed } else { 1.0 };
        }
        if u.shape_name != r.line_name {
            speed *= r.shapes.get(u.shape_name).map_or(1.0, |s| s.speed);
        }
        if u.grade != 0.0 {
            let k = (u.grade / r.slope_steep).clamp(-1.0, 1.0);
            speed *= 1.0 - k * if k > 0.0 { r.slope_uphill } else { r.slope_downhill };
        }
        u.pace = speed * u.fx_speed;
        u.high_range = 1.0;
        if u.ranged && u.high > 0.0 && !u.on_wall {
            let foe = u.target.as_ref().map(|t| { let t = t.bind(); (t.high, t.structure || t.on_wall) });
            if !foe.is_some_and(|f| f.1) {
                let under = match foe { Some(f) => f.0, None => self.foe_high(u) };
                u.high_range += r.slope_range * ((u.high - under) / r.slope_drop).clamp(0.0, 1.0);
            }
        }
        u.reach_now = u.reach * if u.ranged { u.ground.range } else { 1.0 } * u.high_range * u.fx_reach;
        if u.ammo == 0 && u.ranged {
            u.reach_now = u.min_reach; // out of arrows: only the blow of a man at min_reach is left (PLAY-07)
        }
    }

    fn shape(&self, u: &mut SimUnit) {
        let r = rules();
        let mut want = (r.line_name, None);
        if u.band != -1 && !u.on_wall { // the wall-top has its own guard (WALL_TOP); shapes do not stack on it
            let band = self.band(u);
            let band = band.bind();
            let n = band.shape_name;
            let takes = || r.shapes.get(n).is_some_and(|s| s.classes.contains(&u.cls_name)) || r.unit_forms.get(u.key_name).is_some_and(|f| f.contains(&n));
            if n != r.line_name && takes() {
                want = (n, Some(band.shape.clone()));
            }
        }
        if u.shape_name != want.0 {
            u.set_shape(want.1.unwrap_or_else(|| "line".into()));
        }
    }

    fn is_calm(&self, u: &SimUnit) -> bool {
        let r = rules().calm_r;
        if u.target.as_ref().is_some_and(|t| d2(u.pos, t.bind().pos) <= r * r) {
            return false;
        }
        !self.any_foe(u, u.pos, r).is_some_and(|f| d2(u.pos, f.bind().pos) <= r * r)
    }

    fn ranks(&self, u: &mut SimUnit, idle: Vector2) {
        let r = rules();
        u.mode = FORMATION;
        if u.rank >= 0 {
            // he strikes from his slot (rank_foe), or breaks out to fight (brawl)
            let band = self.band(u);
            u.target = self.rank_foe(u, band.clone());
            u.brawl = u.target.is_some() && !holds(u, &band.bind());
            if u.brawl && u.ranged {
                // a shooter leaves his slot only for a foe too near to shoot at; a mage and a mounted shooter never do
                let t = u.target.clone().unwrap();
                let t = t.bind();
                u.brawl = !u.mage && u.kite <= 0.0 && self.stabs(u, &t) && far(u.slot, t.pos) <= r.melee_engage_r + t.radius;
            }
            if u.brawl && u.rank > 0 && u.cls_name != r.cav {
                u.run = 0.0; // a man who comes up from behind the front rank brings no charge (Combat.impact): the charge was the front's
            }
        } else {
            let lim = u.reach_now.max(r.hold_engage);
            // a melee man fighting a foe in his reach keeps it: a newcomer at his flank or rear is not met (shooters take the nearest)
            let keeps = !u.ranged && u.target.as_ref().is_some_and(|t| {
                let t = t.bind();
                !t.dead && !t.routed && far(u.pos, t.pos) <= u.reach_now + t.radius && d2(u.slot, t.pos) <= lim * lim
            });
            if !keeps {
                u.target = self.foe_by(u, u.slot, lim).filter(|t| d2(u.slot, t.bind().pos) <= lim * lim);
            }
        }
        if u.turn == 0.0 && u.target.is_none() && far(u.pos, u.slot) <= r.slot_tolerance {
            u.facing = idle; // at his slot with nothing to fight: faces the way his formation does
        }
    }

    fn feels(&self, u: &SimUnit) {
        let r = rules();
        let mut band = self.band(u);
        let mut bd = band.bind_mut();
        bd.seen += 1;
        if self.near_foes as f64 >= r.outnumber_min && self.near_foes as f64 >= r.outnumber_ratio * self.near_friends as f64 {
            bd.hard += u.fx_morale;
        }
        if bd.morale < bd.max_morale {
            if !bd.hot && !self.is_calm(u) {
                bd.hot = true;
            }
            let hero = self.sides[u.side as usize].bind().hero.clone();
            if hero.is_some_and(|h| { let h = h.bind(); !h.dead && d2(u.pos, h.pos) <= r.hero_aura_radius * r.hero_aura_radius }) {
                bd.aura += 1;
            }
        }
    }

    /// May the core think for him alone? Not on a siege errand, not for a hero, an engine, a runner, one who is crumbling, or a loose mage or empty shooter.
    pub fn plain(&self, u: &SimUnit) -> bool {
        u.band >= 0
            && (!self.walk.siege || self.no_errand(u))
            && !(u.routed || u.engine || u.crumbling || u.went_down || u.stair > 0.0 || u.on_wall)
            && u.cls_name != rules().hero
            && u.up_to == NOWHERE
            && u.column < 0
            && self.time >= u.duel_until
            && (u.rank >= 0 || self.band(u).bind().order != CHARGE || !(u.mage || (u.ranged && u.ammo == 0)))
    }

    /// The whole think of such a man. True for a besieger who finds no way to a foe: the script sends him to a ladder or the gate.
    pub fn think(&mut self, u: &mut SimUnit) -> bool {
        u.brawl = false;
        self.stands(u);
        self.shape(u);
        self.fit(u);
        let (order, facing, free) = { let b = self.band(u); let b = b.bind(); (b.order, b.facing, b.free) };
        if u.rank >= 0 || order != CHARGE {
            self.ranks(u, facing);
        } else {
            u.mode = FREE;
            u.target = self.foe_by(u, u.pos, f64::INFINITY);
        }
        if u.ranged && !u.mage && !free && order != CHARGE && u.target.as_ref().is_some_and(|t| !self.stabs(u, &t.bind())) {
            u.target = None; // he holds his fire
        }
        u.waits = 0.0;
        u.push = self.push_of(u);
        if self.walk.morale_on && u.max_morale > 0.0 && (self.step + u.id) % THINK_EVERY == 0 {
            self.feels(u);
        }
        if let Some(mut nav) = self.walk.nav[u.side as usize].clone() {
            let to = if u.mode == FORMATION && (u.target.is_none() || u.ranged) { Some(u.slot) } else { u.target.as_ref().map(|t| t.bind().pos) };
            let way = to.map(|to| (to, nav.bind_mut().waypoint(u.pos, to)));
            u.via = way.map_or(NOWHERE, |(to, w)| if w == to { NOWHERE } else { w });
            if self.walk.siege && u.side != self.walk.defender && !u.ranged {
                let cut = u.target.as_ref().is_some_and(|t| way == Some((t.bind().pos, NOWHERE)));
                return cut || (u.target.is_none() && u.mode == FREE);
            }
        }
        false
    }

    pub fn band(&self, u: &SimUnit) -> Gd<Band> {
        self.band_of[&(u.side * BAND_KEY + u.band)].clone()
    }
}
