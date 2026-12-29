//! The fear that the Dead spread (BattleSim._fear_step).
use crate::crowd::*;
use crate::data::*;
use crate::target::BAND_KEY;
use godot::prelude::*;

const ROUTING: i64 = 2; // BattleSim.Morale
const SHATTERED: i64 = 3;

struct Block {
    key: i64,
    side: i64,
    unit: Name,
    men: Vec<Vector2>,
    c: Vector2,
    rad: f64,
}

/// Does a man of `a` stand within the root of `r2` of a man of `b`?
fn within(a: &[Vector2], b: &[Vector2], r2: f64) -> bool {
    a.iter().any(|&p| b.iter().any(|&q| d2(p, q) <= r2))
}

#[godot_api(secondary)]
impl Crowd {
    /// Band key to the fear a second its men feel now: a fearsome foe band or hero counts once when one of its men stands within FEAR_RADIUS of
    /// one of theirs, however many do. A pass over the bands' middles comes first, man against man only where they are near.
    #[func]
    fn fears(&self) -> VarDictionary {
        let r = rules();
        let mut all: Vec<Block> = Vec::new();
        let mut at = std::collections::HashMap::new();
        for u in &self.units {
            let u = u.bind();
            if u.dead || u.band < 0 {
                continue;
            }
            let key = u.side * BAND_KEY + u.band;
            let i = *at.entry(key).or_insert_with(|| {
                all.push(Block { key, side: u.side, unit: u.key_name, men: Vec::new(), c: Vector2::ZERO, rad: 0.0 });
                all.len() - 1
            });
            all[i].c += u.pos;
            all[i].men.push(u.pos);
        }
        for b in &mut all {
            b.c /= b.men.len() as f32;
            b.rad = b.men.iter().fold(0.0, |a: f64, p| a.max(p.distance_to(b.c) as f64));
        }
        let mut out = VarDictionary::new();
        let fear = |unit: Name| r.unit_fear.get(unit).copied().unwrap_or(0.0);
        let mut spread = |key: i64, side: i64, c: Vector2, rad: f64, men: &[Vector2], fear: f64| {
            for t in all.iter().filter(|t| t.key != key && t.side != side) {
                if c.distance_to(t.c) as f64 > r.fear_radius + rad + t.rad || r.unit_fearless.get(t.unit).is_some() {
                    continue;
                }
                let runs = { let b = self.band_of[&t.key].bind(); b.max_morale <= 0.0 || b.state == ROUTING || b.state == SHATTERED };
                if !runs && within(men, &t.men, r.fear_radius * r.fear_radius) {
                    let had = out.get(t.key).map_or(0.0, |v| number(&v));
                    out.set(t.key, had + fear);
                }
            }
        };
        for b in all.iter().filter(|b| fear(b.unit) > 0.0) {
            spread(b.key, b.side, b.c, b.rad, &b.men, fear(b.unit));
        }
        for s in &self.sides {
            let s = s.bind();
            let Some(h) = &s.hero else { continue }; // a hero is in no band
            let h = h.bind();
            if !h.dead && fear(h.key_name) > 0.0 {
                spread(-1 - h.id, s.index, h.pos, 0.0, &[h.pos], fear(h.key_name));
            }
        }
        out
    }
}
