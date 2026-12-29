//! Pure hit rules: who hits whom how hard. No state, no randomness.
use crate::data::*;
use crate::unit::SimUnit;
use godot::prelude::*;

pub const FRONT: i64 = 0;
pub const FLANK: i64 = 1;
pub const REAR: i64 = 2;

#[derive(GodotClass)]
#[class(no_init, base=RefCounted)]
struct Combat {}

/// The rules for the scripts. `side` is hit_side(a, t, melee) when the caller has it already (-1: worked out here); `melee`: a ranged attacker
/// that hits a foe inside its min_reach does `melee_dmg` as a melee unit (flank and rear rules, no charge).
#[godot_api]
impl Combat {
    #[constant]
    const FRONT: i64 = FRONT;
    #[constant]
    const FLANK: i64 = FLANK;
    #[constant]
    const REAR: i64 = REAR;

    #[func]
    fn hit_side(a: Gd<SimUnit>, t: Gd<SimUnit>, #[opt(default = false)] melee: bool) -> i64 {
        hit_side(&a.bind(), &t.bind(), melee)
    }

    #[func]
    fn arrival_side(a: Gd<SimUnit>, t: Gd<SimUnit>) -> i64 {
        arrival_side(&a.bind(), &t.bind())
    }

    #[func]
    fn hit_multiplier(a: Gd<SimUnit>, t: Gd<SimUnit>, #[opt(default = -1)] side: i64, #[opt(default = false)] melee: bool) -> f64 {
        hit_multiplier(&a.bind(), &t.bind(), side, melee)
    }

    #[func]
    fn downhill(a: Gd<SimUnit>) -> f64 {
        downhill(&a.bind())
    }

    #[func]
    fn charge_applies(a: Gd<SimUnit>, t: Gd<SimUnit>, #[opt(default = -1)] side: i64) -> bool {
        charge_applies(&a.bind(), &t.bind(), side)
    }

    #[func]
    fn impact_fraction(a: Gd<SimUnit>) -> f64 {
        impact_fraction(&a.bind())
    }

    #[func]
    fn impact(a: Gd<SimUnit>, t: Gd<SimUnit>, #[opt(default = -1)] side: i64) -> f64 {
        impact(&a.bind(), &t.bind(), side)
    }

    #[func]
    fn charge_extra(a: Gd<SimUnit>) -> f64 {
        charge_extra(&a.bind())
    }

    #[func]
    fn impact_weight(a: Gd<SimUnit>) -> f64 {
        impact_weight(&a.bind())
    }

    #[func]
    fn damage(a: Gd<SimUnit>, t: Gd<SimUnit>, #[opt(default = -1)] side: i64, #[opt(default = false)] melee: bool) -> f64 {
        damage(&a.bind(), &t.bind(), side, melee)
    }

    #[func]
    fn spell_damage(a: Gd<SimUnit>, t: Gd<SimUnit>, power: f64) -> f64 {
        spell_damage(&a.bind(), &t.bind(), power)
    }
}

/// Where `a`'s hit lands on `t` (GameData.FLANK_COS / REAR_COS). Always FRONT for a shot (a ranged attacker that is not
/// `melee`: its target is inside min_reach, BattleSim.hits_melee), or a structure.
pub fn hit_side(a: &SimUnit, t: &SimUnit, melee: bool) -> i64 {
    if (a.ranged && !melee) || t.structure { FRONT } else { arrival_side(a, t) }
}

/// Where `a` stands round `t`, whatever `a` does: the side an arrow from it comes in at (a `shield` guards the front only).
/// A man in ranks is judged by his band's facing (`rank_face`, phase E Ruling 6), a loose one by his own. When the two
/// regiments face each other and their men have mixed (melee at contact, `brawl`), the side comes from the two men's slots
/// (their places in their blocks), so a frontal melee stays a front fight (Total War style); a regiment that came in
/// across or behind the target's facing is judged by where its men really stand.
pub fn arrival_side(a: &SimUnit, t: &SimUnit) -> i64 {
    let r = rules();
    let mixed = (a.brawl || t.brawl) && a.rank >= 0 && t.rank >= 0 && (a.rank_face.dot(t.rank_face) as f64) < -r.flank_cos;
    let (tp, ap) = if mixed { (t.slot, a.slot) } else { (t.pos, a.pos) };
    let face = if t.rank_face != Vector2::ZERO { t.rank_face } else { t.facing };
    let d = face.dot(towards(tp, ap)) as f64;
    if d > r.flank_cos {
        FRONT
    } else if d < r.rear_cos {
        REAR
    } else {
        FLANK
    }
}

/// Vector2.direction_to of GDScript: zero when both are the same point.
pub fn towards(from: Vector2, to: Vector2) -> Vector2 {
    let d = to - from;
    let l = d.x * d.x + d.y * d.y;
    if l == 0.0 { d } else { d / l.sqrt() }
}

/// The shape of `t` when its protection counts against a hit from `side`, else the line's: a `front_only` shape protects
/// against the front arc only (GameData.SHAPES).
fn guard(a: &SimUnit, t: &SimUnit, side: i64) -> &'static Shape {
    let r = rules();
    if a.undone.contains(&t.shape_name) {
        return &r.line; // an axe that hooks the shields away, a buckler that slips under the pikes
    }
    let sh = shape(t);
    if sh.front_only && (if side >= 0 { side } else { hit_side(a, t, false) }) != FRONT { &r.line } else { sh }
}

fn shape(u: &SimUnit) -> &'static Shape {
    rules().shapes.get(u.shape_name).unwrap_or(&rules().line)
}

pub fn hit_multiplier(a: &SimUnit, t: &SimUnit, side: i64, melee: bool) -> f64 {
    let r = rules();
    let beats = |x: &SimUnit, y: &SimUnit| r.beats.get(x.cls_name).is_some_and(|b| b.contains(&y.cls_name));
    let mut m = 1.0;
    if beats(a, t) {
        m *= r.adv;
    } else if beats(t, a) {
        m *= r.disadv;
    }
    if !a.against.is_empty() {
        let vs = |n: Name| a.against.iter().find(|v| v.0 == n).map_or(1.0, |v| v.1);
        m *= vs(t.cls_name);
        if t.giant {
            m *= vs(r.giant);
        }
        if t.brace {
            m *= vs(r.brace);
        }
    }
    if t.structure {
        m *= a.gate_mult; // a sapper's blow on a gate (phase 7 Ruling 12)
    }
    if a.high > t.high {
        m *= 1.0 + r.slope_high_dmg * above(a, t, melee || !a.ranged);
    }
    if a.cls_name == r.cav {
        m *= a.ground.cav_dmg * t.ground.cav_in;
    }
    if a.ranged && !melee {
        m *= t.ground.ranged_in * t.ranged_in; // the ground's, then its own (a gate, an engine's roof)
        let mut g = 1.0;
        if t.shape_name != r.line_name {
            g = guard(a, t, side).ranged_in;
        }
        if t.shield && arrival_side(a, t) == FRONT {
            g = r.shield_ranged_in.min(g);
        }
        m *= g;
    } else {
        m *= a.ground.dmg_out; // wading
        if a.shape_name != r.line_name {
            m *= shape(a).dmg_out;
        }
        if t.shape_name != r.line_name {
            m *= guard(a, t, side).melee_in;
        }
    }
    m
}

/// How far `a` stands above `t`, 0 to 1 (GameData.SLOPE): `near`, hand to hand, by the slope between them, else by the metres.
fn above(a: &SimUnit, t: &SimUnit, near: bool) -> f64 {
    if t.structure || t.on_wall || a.on_wall {
        return 0.0;
    }
    let up = a.high - t.high;
    let k = if near { up / (a.pos.distance_to(t.pos) as f64).max(1.0) / rules().slope_steep } else { up / rules().slope_drop };
    k.clamp(0.0, 1.0)
}

/// What running downhill makes of a charge's extra, 1 on level ground and uphill.
pub fn downhill(a: &SimUnit) -> f64 {
    1.0 + rules().slope_charge * (-a.grade / rules().slope_steep).clamp(0.0, 1.0)
}

pub fn charge_applies(a: &SimUnit, t: &SimUnit, side: i64) -> bool {
    if a.ranged || a.charge <= 1.0 || a.run < rules().charge_run || a.rest > 0.0 || a.ground.no_charge {
        return false;
    }
    !t.brace || (if side >= 0 { side } else { hit_side(a, t, false) }) != FRONT // only spears stop horses (owner 2026-12-22)
}

/// The share of a full impact `a`'s last step earned (phase E Ruling 7): 0.0 at IMPACT_MIN, 1.0 at its run speed; 0.0 when it
/// cannot run fast enough for any impact.
pub fn impact_fraction(a: &SimUnit) -> f64 {
    let least = rules().impact_min;
    if a.speed <= least { 0.0 } else { ((a.speed_now - least) / (a.speed - least)).clamp(0.0, 1.0) }
}

/// The extra damage of `a`'s fresh charge blow on `t` at the speed it moved last step (phase E Ruling 7): 0.0 when
/// charge_applies is false, when the blow is no faster than IMPACT_MIN, or for a class of no impact.
pub fn impact(a: &SimUnit, t: &SimUnit, side: i64) -> f64 {
    if !charge_applies(a, t, side) {
        return 0.0;
    }
    a.dmg * rules().impact_dmg * rules().charge_might * impact_weight(a) * impact_fraction(a) * a.impact_k * a.fx_charge * downhill(a)
}

/// What a charge adds to `a`'s first blow at full speed on an unarmoured man from the front, counters aside: the unit
/// panel's number (owner note 65). 0.0 for a troop without a charge.
fn charge_extra(a: &SimUnit) -> f64 {
    if a.ranged || a.charge <= 1.0 {
        return 0.0;
    }
    a.dmg * rules().charge_might * ((a.charge - 1.0) * rules().battle_pace + rules().impact_dmg * impact_weight(a) * a.impact_k)
}

/// The weight of `a`'s impact: its troop block's own `impact`, else its class's (a hero is of no class: 0).
pub fn impact_weight(a: &SimUnit) -> f64 {
    let r = rules();
    r.unit_impact.get(a.key_name).or_else(|| r.class_impact.get(a.cls_name)).copied().unwrap_or(0.0)
}

pub fn damage(a: &SimUnit, t: &SimUnit, side: i64, melee: bool) -> f64 {
    let r = rules();
    let s = if side >= 0 { side } else { hit_side(a, t, melee) };
    let mut d = (if melee { a.melee_dmg } else { a.dmg }) * hit_multiplier(a, t, s, melee) * a.fx_dmg * t.fx_taken;
    if melee || !a.ranged {
        if s == FLANK {
            d *= r.flank_dmg;
            if t.shape_name != r.line_name {
                d *= shape(t).flank_taken; // a wedge's open sides
            }
        } else if s == REAR {
            d *= r.rear_dmg;
        }
    }
    if charge_applies(a, t, s) {
        let mut c = a.charge * a.fx_charge;
        if a.shape_name != r.line_name {
            c *= shape(a).charge_out; // a wedge hits harder
        }
        c = (c * guard(a, t, s).charge_taken).max(1.0); // a wall's front takes half of it
        d *= 1.0 + (c - 1.0) * r.battle_pace * r.charge_might * downhill(a); // the extra keeps its share of a target at the battle pace
    }
    let armour = t.armour as f64 + t.fx_armour - a.pierce as f64;
    d * (1.0 - r.armour_step * armour.max(0.0)).max(r.armour_min)
}

/// A spell's `power` on `t` from `a` (phase 7 Ruling 4): no class counter, no armour, never a flank or rear hit, but the
/// ground and the shape guard as against an arrow from the front (forest, wall-top, a shield wall), and the live effects of both.
pub fn spell_damage(a: &SimUnit, t: &SimUnit, power: f64) -> f64 {
    (if a.mage { t.fx_magic } else { 1.0 }) * power * t.ground.ranged_in * guard(a, t, -1).ranged_in * a.fx_dmg * t.fx_taken
}
