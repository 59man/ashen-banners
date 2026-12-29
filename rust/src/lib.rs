//! The parts of Ashen Banners that GDScript is too slow for (docs/decisions.md, "The men's core in Rust"). Built by tools/build_rust.sh into bin/.
mod band;
mod block;
mod combat;
mod crowd;
mod data;
mod fear;
mod ground;
mod men;
mod nav;
mod orders;
mod plan;
mod ranks;
mod side;
mod siege;
mod target;
mod think;
mod unit;
mod walk;

use godot::prelude::*;

struct Ashen;

#[gdextension]
unsafe impl ExtensionLibrary for Ashen {}
