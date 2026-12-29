//! Loops over many men that the script asks for: the slots of a marching block, who still fights, the men of some classes.
use crate::band::Band;
use crate::crowd::*;
use crate::data::*;
use crate::nav::NavGrid;
use crate::unit::SimUnit;
use crate::walk::within;
use godot::prelude::*;

#[godot_api(secondary)]
impl Crowd {
    /// The slots of a band in ranks and files from its `offs` (Formations.rank_slots). `room`: where a block inside the walls keeps its
    /// slots, an empty rectangle elsewhere. Sets the band's `slack`.
    #[func]
    fn line_slots(&self, mut band: Gd<Band>, room: Rect2, nav: Option<Gd<NavGrid>>) {
        let mut band = band.bind_mut();
        let (a, f) = (band.anchor, band.facing);
        let across = f.orthogonal();
        let most = rules().rank_slack_max * rules().rank_slack_max;
        let nav = nav.as_ref().map(|g| g.bind());
        let (mut lag, mut wet) = (false, false); // wet: a slot on blocked ground (a river crossing): the band walks on, its men stream after it
        for (id, o) in band.ranks.iter_shared().zip(band.offs.as_slice()) {
            let mut man = self.units[id as usize].clone();
            let mut u = man.bind_mut();
            let mut p = within(a + across * o.x + f * o.y, u.lo, u.hi); // PLAY-11: a slot off the field is unreachable, the band would wait on it for good
            if room.size != Vector2::ZERO {
                p = within(p, room.position, room.end());
            }
            u.slot = p;
            u.rank_face = f;
            lag = lag || (u.target.is_none() && !u.routed && d2(u.pos, p) > most);
            wet = wet || nav.as_ref().is_some_and(|g| g.is_blocked(p));
        }
        band.dirty = false;
        band.slack = lag && !wet;
    }

    /// The sides with a man still fighting (not dead, routed, a gate, an engine or summoned), as the keys of a dictionary.
    #[func]
    fn fighting(&self) -> VarDictionary {
        let mut out = VarDictionary::new();
        for u in &self.units {
            let u = u.bind();
            if !u.dead && !u.structure && !u.routed && !u.engine && !u.summoned && !out.contains_key(u.side) {
                out.set(u.side, true);
                if out.len() == self.sides.len() {
                    break;
                }
            }
        }
        out
    }

    /// The dead within `r` of `at` whose body can be raised (no gate, machine, called troop, giant or hero, and not raised before), in id order.
    #[func]
    fn fallen(&self, at: Vector2, r: f64) -> Array<Gd<SimUnit>> {
        let lies = |g: &&Gd<SimUnit>| {
            let u = g.bind();
            u.dead && !(u.structure || u.machine || u.summoned || u.raised || u.giant || u.cls_name == rules().hero) && u.pos.distance_to(at) as f64 <= r
        };
        self.units.iter().filter(lies).cloned().collect()
    }

    /// Living, unrouted men of `side` of the classes `of`, in id order; those on walls and ladders only `with_wall`.
    #[func]
    fn of_classes(&self, side: i64, of: VarArray, with_wall: bool) -> Array<i64> {
        let of: Vec<Name> = of.iter_shared().map(|c| name_of(&c)).collect();
        let is = |i: usize| {
            let u = self.units[i].bind();
            u.side == side && !u.dead && !u.routed && (with_wall || self.spots[i].wall == 0) && of.contains(&u.cls_name)
        };
        (0..self.units.len()).filter(|&i| is(i)).map(|i| i as i64).collect()
    }
}
