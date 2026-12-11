//! The rules handed to the browser: one call per frame, and buffers the page reads in place.
// Adapted from mango-gamedev (MIT).

use rules::{DT, World};
use wasm_bindgen::prelude::*;

const STEP_MS: f64 = DT as f64 * 1000.0;
const MAX_STEPS_PER_FRAME: u32 = 5;

#[wasm_bindgen]
pub struct Game {
    world: World,
    owed_ms: f64,
    advanced_ms: f64,
    /// The block's 4x4 matrix, row by row with the translation last (Babylon's layout).
    matrix: Vec<f32>,
}

#[wasm_bindgen]
impl Game {
    #[wasm_bindgen(constructor)]
    pub fn new(turns_per_second: f32) -> Game {
        let mut game = Game { world: World::new(turns_per_second), owed_ms: 0.0, advanced_ms: 0.0, matrix: vec![0.0; 16] };
        game.publish();
        game
    }

    /// Runs the steps `elapsed_ms` of real time holds, at most `MAX_STEPS_PER_FRAME`, then rewrites the matrix.
    pub fn frame(&mut self, elapsed_ms: f64) {
        self.owed_ms += elapsed_ms;
        let steps = ((self.owed_ms / STEP_MS).floor() as u32).min(MAX_STEPS_PER_FRAME);
        self.owed_ms = if steps == MAX_STEPS_PER_FRAME { 0.0 } else { self.owed_ms - steps as f64 * STEP_MS };
        self.run(steps);
    }

    /// Runs the whole steps `ms` holds at once, keeping the remainder for the next call.
    pub fn advance(&mut self, ms: f64) {
        self.advanced_ms += ms;
        let steps = (self.advanced_ms / STEP_MS).floor() as u32;
        self.advanced_ms -= steps as f64 * STEP_MS;
        self.run(steps);
    }

    pub fn time(&self) -> f64 {
        self.world.time()
    }

    pub fn angle(&self) -> f32 {
        self.world.angle()
    }

    pub fn matrix_ptr(&self) -> *const f32 {
        self.matrix.as_ptr()
    }

    fn run(&mut self, steps: u32) {
        (0..steps).for_each(|_| self.world.step());
        self.publish();
    }

    fn publish(&mut self) {
        let (sin, cos) = self.world.angle().sin_cos();
        self.matrix.copy_from_slice(&[
            cos, 0.0, -sin, 0.0, //
            0.0, 1.0, 0.0, 0.0, //
            sin, 0.0, cos, 0.0, //
            0.0, 0.0, 0.0, 1.0,
        ]);
    }
}
