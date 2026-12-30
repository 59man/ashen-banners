//! One step of every man: his timers, where he goes, whom he turns to, how far he gets. What still is decided in the script (his thinking,
//! his blow, walls and stairs) is asked for: `advance` stops at that man and goes on where it stopped when it is called again.
use crate::band::Band;
use crate::combat::towards;
use crate::crowd::*;
use crate::data::*;
use crate::nav::NavGrid;
use crate::target::{BAND_KEY, CHARGE, STEP, key_of};
use crate::unit::{NOWHERE, SimUnit};
use godot::prelude::*;
use std::collections::HashSet;

pub const THINK_EVERY: i64 = 6; // steps between two thoughts (BattleSim.THINK_EVERY)
const PUSH: f32 = 3.0; // metres per second per overlapping neighbour of his side
const STOP_AT: f64 = 0.9; // he stops at reach x this from his target (BattleSim.STOP_AT)
const DRIVE_ARC: f64 = 1.05; // radians: a machine on wheels rolls while it turns up to this
const DRIVE_NEAR: f64 = 1.2; // m from its place at which it stops
const FORMATION: i64 = 1; // BattleSim.Mode
const HERO: i64 = 2;
pub const FREE: i64 = 0;

/// Where in his step the man at the cursor is.
#[derive(Clone, Copy, PartialEq, Default)]
enum Stage {
    #[default]
    Start,
    Thought,
    AtDoor,
    Struck,
}

#[derive(Default)]
pub struct Walk {
    pub siege: bool, // somebody defends a town
    pub defender: i64,
    pub morale_on: bool,
    at: usize,
    end: usize,
    stage: Stage,
    vel: Vector2, // of the man at the cursor, while he strikes
    rethink: bool,
    fresh: HashSet<i64>,
    pub nav: Vec<Option<Gd<NavGrid>>>, // for each side
}

fn unit(d: Vector2) -> Vector2 {
    towards(Vector2::ZERO, d)
}

/// The direction from one point to another, `same` when they are one.
pub fn towards_or(from: Vector2, to: Vector2, same: impl Fn() -> Vector2) -> Vector2 {
    let d = towards(from, to);
    if d == Vector2::ZERO { same() } else { d }
}

pub fn within(p: Vector2, lo: Vector2, hi: Vector2) -> Vector2 {
    let f = |x: f32, lo: f32, hi: f32| if x < lo { lo } else if x > hi { hi } else { x };
    Vector2::new(f(p.x, lo.x, hi.x), f(p.y, lo.y, hi.y))
}

fn len(v: Vector2) -> f64 {
    (v.x * v.x + v.y * v.y).sqrt() as f64
}

#[godot_api(secondary)]
impl Crowd {
    /// Makes a regiment known by its band key (BattleSim.BAND_KEY).
    #[func]
    fn add_band(&mut self, key: i64, band: Gd<Band>) {
        self.band_of.insert(key, band);
    }

    /// Starts a step of the men from id `from` to before `to`. `rethink`: everybody thinks in it; `fresh`: the men of these band keys do.
    #[func]
    #[allow(clippy::too_many_arguments)]
    fn begin(&mut self, from: i64, to: i64, rethink: bool, fresh: VarDictionary, nav: Option<Gd<NavGrid>>, own: Option<Gd<NavGrid>>, defender: i64, morale_on: bool) {
        let of = |s: usize| if s as i64 == defender && own.is_some() { own.clone() } else { nav.clone() };
        self.walk = Walk {
            at: from as usize,
            end: to as usize,
            stage: Stage::Start,
            vel: Vector2::ZERO,
            rethink,
            fresh: fresh.iter_shared().map(|(k, _)| k.to()).collect(),
            nav: (0..self.sides.len()).map(of).collect(),
            siege: defender >= 0,
            defender,
            morale_on,
        };
    }

    /// Goes on to the next man who needs the script: his id, and in `asks` what for; -1 when all are done. `foe`: after a STRIKE, whom he faces.
    #[func]
    fn advance(&mut self, foe: Option<Gd<SimUnit>>) -> i64 {
        let mut foe = foe;
        while self.walk.at < self.walk.end.min(self.units.len()) {
            let id = self.walk.at;
            let mut man = self.units[id].clone();
            if let Some(asks) = self.one(&mut man.bind_mut(), foe.take()) {
                self.asks = asks;
                return id as i64;
            }
            self.next_man();
        }
        -1
    }
}

impl Crowd {
    fn next_man(&mut self) {
        self.walk.at += 1;
        self.walk.stage = Stage::Start;
    }

    /// Asks for the last thing in this man's step: the next call goes on with the man after him.
    fn last(&mut self, asks: i64) -> Option<i64> {
        self.next_man();
        Some(asks)
    }

    /// One man's step from his stage on; None when it is done.
    fn one(&mut self, u: &mut SimUnit, foe: Option<Gd<SimUnit>>) -> Option<i64> {
        let id = u.id as usize;
        if self.walk.stage == Stage::Start {
            if u.dead || u.structure {
                return None;
            }
            u.cooldown -= STEP;
            u.rest -= STEP;
            if u.rise > 0.0 {
                u.rise -= STEP;
                u.knock = Vector2::ZERO; // the earth holds him
                return None;
            }
            let mut think = self.walk.rethink || (self.step + u.id) % THINK_EVERY == 0
                || (!self.walk.fresh.is_empty() && self.walk.fresh.contains(&(u.side * BAND_KEY + u.band)));
            if u.target.as_ref().is_some_and(|t| t.bind().dead) {
                u.target = None;
                think = true;
            }
            self.walk.stage = Stage::Thought;
            if think {
                if self.plain(u) {
                    if self.think(u) {
                        return Some(Crowd::LOST);
                    }
                } else if !self.posted(u) {
                    return Some(Crowd::THINK);
                }
            }
        }
        if self.walk.stage == Stage::Thought {
            if u.dead {
                return None; // crumbled to death in his think
            }
            if u.stair > 0.0 {
                // on the stairs: stands at the door (or its top) until they are done
                u.stair -= STEP;
                return if u.stair < STEP * 0.5 { self.last(Crowd::STAIR) } else { None }; // 90 steps of 1/30 s add up to a hair over 0
            }
            self.walk.stage = Stage::AtDoor;
            if self.spots[id].wall != 2 && self.steered(u) {
                return Some(Crowd::DOOR);
            }
        }
        if self.walk.stage == Stage::AtDoor {
            if self.spots[id].wall != 0 {
                return if self.watches(u) { None } else { self.last(Crowd::WALL) };
            }
            let (vel, strikes) = self.heads(u);
            self.walk.vel = vel;
            self.walk.stage = Stage::Struck;
            if strikes {
                return Some(Crowd::STRIKE);
            }
            let t = u.target.clone();
            return self.moves(u, t, vel);
        }
        if u.dead {
            return None; // his own blow was his death (a spear wall's points): he stays where he fell, `_die` has filed the body there
        }
        self.moves(u, foe, self.walk.vel)
    }

    /// Does the person at the keys lead this hero now (BattleSim._steered)?
    fn steered(&self, u: &SimUnit) -> bool {
        let s = self.sides[u.side as usize].bind();
        u.up_to == NOWHERE
            && (!(s.hero_auto || s.hero_sent) || s.hero_move != Vector2::ZERO)
            && s.hero.as_ref().is_some_and(|h| h.instance_id() == self.units[u.id as usize].instance_id())
            && s.controller == GString::from("human")
    }

    /// Where he wants to go, in metres a second, and whether his weapon is ready with something for it to do.
    fn heads(&mut self, u: &mut SimUnit) -> (Vector2, bool) {
        let r = rules();
        let (speed, straight) = (u.pace, u.via == NOWHERE);
        let target = u.target.clone();
        let foe = target.as_ref().map(|t| t.bind());
        let to_door = u.cls_name == r.hero && (u.up_to != NOWHERE || self.sides[u.side as usize].bind().hero_sent);
        let mut vel = Vector2::ZERO;
        if u.routed {
            vel = u.flee_dir * speed as f32 * r.rout_speed as f32;
        } else if u.mode == HERO {
            vel = self.sides[u.side as usize].bind().hero_move * speed as f32;
        } else if u.mode == FORMATION && (foe.is_none() || (u.ranged && !u.brawl) || (u.rank >= 0 && !u.brawl) || to_door) {
            // shooters and men in ranks keep their slot
            let to_slot = (if straight { u.slot } else { u.via }) - u.pos;
            let d = len(to_slot);
            // on the march he keeps on his slot step by step: with the tolerance he ran 0.3 m, stood and ran again (owner note 122)
            let near = if u.rank >= 0 && self.band(u).bind().moves { 0.001 } else { r.slot_tolerance };
            if d > near && !(u.rank >= 0 && foe.as_ref().is_some_and(|t| u.touches(t))) {
                vel = to_slot / d as f32 * speed.min(d / STEP) as f32; // never overshoots the slot
            }
        }
        let mut strikes = u.mage;
        if let Some(t) = &foe {
            let rch = if u.brawl && u.ranged { r.shooter_melee_reach } else { u.reach_now };
            let dist = u.pos.distance_to(t.pos) as f64;
            // an engine stops with the gate's edge in reach: no crowd presses it on, and a second one finds room beside it
            let stop = if u.engine { (rch + t.radius) * STOP_AT } else { (rch * STOP_AT).max(u.waits) };
            let free = u.mode != FORMATION && u.mode != HERO;
            if (dist > stop || u.blocked) && (free || (u.mode == FORMATION && (u.brawl || (!u.ranged && u.rank < 0 && !to_door)))) {
                vel = towards(u.pos, if straight { t.pos } else { u.via }) * speed as f32;
                if u.brawl && ((u.rank > 0 && u.cls_name != r.cav) || !self.band(u).bind().run) {
                    vel *= r.walk_mult as f32; // only a running band's front rank closes at a run: the men who come up behind walk in, no charge impact (riders of every rank ride in)
                }
            }
            // a mounted shooter whose foe is inside half its reach rides away from him, shooting as it goes (PLAY-07); in ranks his band keeps away (_kites)
            if u.kite > 0.0 && u.rank < 0 && dist < rch * u.kite && u.mode != HERO && !u.routed && self.band(u).bind().order == CHARGE {
                vel = towards(u.pos, t.pos) * -speed as f32; // ponytail: pinned at the arena edge it just stands; no flee-path search
            }
            let slack = if u.rank >= 0 && (!u.ranged || u.brawl) { r.slot_slack } else { 0.0 }; // a man in ranks strikes from his slot
            let near = dist <= rch + t.radius + slack;
            if u.rank >= 0 && !u.ranged && near && !t.routed {
                let mut band = self.band(u);
                let mut mine = band.bind_mut();
                mine.fight += t.pos - u.pos; // his band halts towards the fight (_march)
                mine.melee = self.step;
                let key = key_of(t);
                if u.cls_name == r.cav && u.brawl && !mine.stays && t.band >= 0 && mine.burst != key && (key == mine.target || (mine.target < 0 && mine.burst < 0)) {
                    mine.burst = key;
                    mine.over = Vector2::ZERO; // until the next _aim
                }
            }
            strikes = strikes || near || !u.hunts.is_empty();
        }
        (vel, strikes && u.cooldown <= 0.0)
    }

    /// He turns, and goes as far as the crowd, his foe, the walls and the edge let him.
    fn moves(&mut self, u: &mut SimUnit, target: Option<Gd<SimUnit>>, mut vel: Vector2) -> Option<i64> {
        let r = rules();
        let id = u.id as usize;
        let foe = target.as_ref().map(|t| { let t = t.bind(); (t.pos, t.radius) });
        let other = foe.filter(|t| t.0 != u.pos);
        if u.turn > 0.0 {
            vel = self.drives(u, other.map(|t| t.0), vel);
        } else if let Some(t) = other.filter(|_| u.rank >= 0 && !(vel != Vector2::ZERO && self.kites(u))) {
            u.facing = towards(u.pos, t.0); // in ranks he turns to his foe while he keeps his slot (no horse gallops backwards)
        } else if vel != Vector2::ZERO {
            u.facing = unit(vel);
        } else if let Some(t) = other {
            u.facing = towards(u.pos, t.0);
        }
        if vel == Vector2::ZERO && (u.rank < 0 || self.band(u).bind().order != CHARGE) {
            u.run = 0.0; // a man in the ranks of a charging band stands at his slot or at contact: his run counts until his first blow (_hit)
        }
        let mut mv = (vel + u.push * PUSH) * STEP as f32;
        if u.knock != Vector2::ZERO {
            mv = u.knock * STEP as f32; // thrown: his own steps do not count until it has faded
            u.knock *= r.knock_fade as f32;
            if d2(u.knock, Vector2::ZERO) < 1.0 {
                u.knock = Vector2::ZERO;
            }
        }
        if u.rank >= 0 {
            // in ranks he does not walk into a foe he touches: only along him or away
            let out = self.spots[id].out;
            if mv.dot(out) < 0.0 && self.band(u).bind().away == 0 {
                mv -= out * mv.dot(out); // (riders breaking off push their way out)
            }
            if let Some((at, radius)) = foe.filter(|_| !u.ranged || u.brawl) {
                // and never into the foe he fights, however his friends press (fresh every step)
                let e = u.pos - at;
                let em = u.radius + radius + FOE_MARGIN;
                if d2(e, Vector2::ZERO) < em * em && e != Vector2::ZERO {
                    let e = unit(e);
                    if mv.dot(e) < 0.0 {
                        mv -= e * mv.dot(e);
                    }
                }
            }
        }
        self.moved2 = self.moved2.max(d2(mv, Vector2::ZERO)); // clamping into the arena only shortens a move
        let mut np = within(u.pos + mv, u.lo, u.hi);
        if let Some(g) = &self.walk.nav[u.side as usize] {
            let g = g.bind();
            if g.is_blocked(np) {
                // slide along the wall: x only, then y only, else stay
                np = [Vector2::new(np.x, u.pos.y), Vector2::new(u.pos.x, np.y)].into_iter().find(|&p| !g.is_blocked(p)).unwrap_or(u.pos);
            }
        }
        let gone = u.pos.distance_to(np) as f64; // the ground he really covered this step, for the charge impact (phase E Ruling 7)
        u.pos = np;
        self.spots[id].pos = np;
        u.speed_now = gone / STEP;
        if vel != Vector2::ZERO {
            u.run += gone; // BUG-34: none when pressed against a wall
        }
        let close = |a: f32, b: f32| a as f64 - b as f64 <= 1.0;
        let edge = close(np.x, u.lo.x) || close(u.hi.x, np.x) || close(np.y, u.lo.y) || close(u.hi.y, np.y);
        if u.routed && u.flee_dir != Vector2::ZERO && edge { self.last(Crowd::FLEE) } else { None }
    }

    fn kites(&self, u: &SimUnit) -> bool {
        let band = self.band(u);
        let band = band.bind();
        band.kiting && band.order == CHARGE
    }

    /// A machine on wheels (`turn` degrees a second) rolls only the way it points (owner note 89: it slid sideways and backwards): it swings
    /// round to where it is going, slower the more it has to turn, on the spot beyond DRIVE_ARC; standing, to its target, else as its
    /// band faces. Returns how it moves, of the `vel` it wanted.
    fn drives(&self, u: &mut SimUnit, foe: Option<Vector2>, vel: Vector2) -> Vector2 {
        let mut goes = vel != Vector2::ZERO;
        if goes && !u.routed && (u.pos.distance_to(u.slot) as f64) < DRIVE_NEAR && u.mode == FORMATION && (u.engine || !self.band(u).bind().moves) {
            goes = false; // near enough: it does not circle round the last metre
        }
        let to = if goes {
            unit(vel)
        } else if let Some(at) = foe {
            towards(u.pos, at)
        } else if u.band >= 0 {
            self.band(u).bind().facing
        } else {
            u.facing
        };
        let f = u.facing;
        let off: f64 = f.to_variant().call("angle_to", &[to.to_variant()]).to(); // Godot's own: the atan2 of a new glibc would keep the library off older systems
        let by = u.turn.to_radians() * STEP;
        let (sin, cos) = { let a = off.clamp(-by, by) as f32; (a.sin(), a.cos()) };
        u.facing = Vector2::new(f.x * cos - f.y * sin, f.x * sin + f.y * cos);
        if goes { u.facing * len(vel) as f32 * (1.0 - off.abs() / DRIVE_ARC).max(0.0) as f32 } else { Vector2::ZERO }
    }
}
