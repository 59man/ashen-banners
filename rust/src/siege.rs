//! The town of a siege, and the men in it and before it whom the core can think for.
use crate::combat::towards;
use crate::crowd::*;
use crate::data::*;
use crate::ground::inside;
use crate::target::CHARGE;
use crate::unit::SimUnit;
use crate::walk::FREE;
use godot::prelude::*;

const OUT: [Vector2; 4] = [Vector2::LEFT, Vector2::UP, Vector2::RIGHT, Vector2::DOWN]; // CityLayouts.OUT

#[derive(Default)]
pub struct Town {
    rects: Vec<Rect2>, // inside the walls, then the gateways and the breaches; none in a field battle
    feet: Vec<Vector2>, // of the ladders
    gated: bool,
    breached: bool,
}

impl Town {
    pub fn holds(&self, p: Vector2) -> bool {
        inside(&self.rects, p)
    }

    /// From the town out over the wall nearest `p` (CityLayouts.side_at).
    fn out(&self, p: Vector2) -> Vector2 {
        if !self.gated {
            return Vector2::ZERO;
        }
        let (a, b, x, y) = (self.rects[0].position, self.rects[0].end(), p.x as f64, p.y as f64);
        let d = [a.x as f64 - x, a.y as f64 - y, x - b.x as f64, y - b.y as f64];
        OUT[(1..4).fold(0, |best, s| if d[s] > d[best] { s } else { best })]
    }
}

#[godot_api(secondary)]
impl Crowd {
    /// `rects`: inside the walls, the gateways, the breaches. `feet`: of the ladders. `gated`: has the town a gate, whole or broken?
    #[func]
    fn set_town(&mut self, rects: Array<Rect2>, feet: PackedVector2Array, gated: bool, breached: bool) {
        self.town = Town { rects: rects.iter_shared().collect(), feet: feet.to_vec(), gated, breached };
    }

    #[func]
    fn in_town(&self, p: Vector2) -> bool {
        self.town.holds(p)
    }

    #[func]
    fn out_at(&self, p: Vector2) -> Vector2 {
        self.town.out(p)
    }
}

impl Crowd {
    /// Has this man of a siege, on the ground, nothing to do with a ladder or a gate he was sent at?
    pub fn no_errand(&self, u: &SimUnit) -> bool {
        if u.picked || u.ladder >= 0 || self.spots[u.id as usize].wall != 0 {
            return false;
        }
        let r = rules();
        let near = |f: &Vector2| d2(u.pos, *f) <= r.ladder_r * r.ladder_r;
        u.side == self.walk.defender
            || !((!u.no_climb && r.class_climbs.get(u.cls_name).is_some() && self.town.feet.iter().any(near)) || r.class_gate.get(u.cls_name).is_some())
    }

    /// The whole think of a shooter at his place on the wall; false for anyone else.
    pub fn posted(&self, u: &mut SimUnit) -> bool {
        let shoots = u.ranged && u.band >= 0 && u.cls_name != rules().hero;
        let stays = !(u.routed || u.picked || self.town.breached) && u.stair <= 0.0 && u.ladder < 0 && (u.side != self.walk.defender || u.wall_post);
        if !(shoots && stays && self.spots[u.id as usize].wall == 1) {
            return false;
        }
        u.brawl = false;
        u.mode = FREE;
        let fires = { let b = self.band(u); let b = b.bind(); b.free || b.order == CHARGE };
        u.target = if fires { self.foe_by(u, u.pos, u.reach_now + CELL) } else { None };
        true
    }

    /// The whole step of a shooter who stands at his place on the wall and has no shot ready; false for anyone else.
    pub fn watches(&self, u: &mut SimUnit) -> bool {
        if self.spots[u.id as usize].wall != 1 || !u.ranged || u.mage || u.mode != FREE || u.pos.distance_to(u.slot) as f64 > rules().slot_tolerance {
            return false;
        }
        let Some(t) = u.target.clone() else {
            if u.side == self.walk.defender && self.town.gated {
                u.facing = self.town.out(u.pos); // no foe: he looks out over the wall
            }
            return true;
        };
        let t = t.bind();
        if u.cooldown <= 0.0 && u.pos.distance_to(t.pos) as f64 <= u.reach_now + t.radius {
            return false;
        }
        if t.pos != u.pos {
            u.facing = towards(u.pos, t.pos);
        }
        true
    }
}
