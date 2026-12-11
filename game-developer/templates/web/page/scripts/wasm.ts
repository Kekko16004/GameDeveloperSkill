// Adapted from mango-gamedev (MIT).
// Builds the rules for the browser: cargo (release), wasm-bindgen glue into src/wasm/, wasm-opt when installed.
import { existsSync, mkdirSync } from "node:fs"
import { join, resolve } from "node:path"

const root = resolve(import.meta.dir, "..")
const target = join(root, "target")
const out = join(root, "src", "wasm")
const env = { ...process.env, CARGO_TARGET_DIR: target }

const run = (cmd: string[], cwd = root) => {
  const result = Bun.spawnSync(cmd, { cwd, env, stdout: "inherit", stderr: "inherit" })
  if (result.exitCode !== 0) throw new Error(`${cmd.join(" ")} exited with ${result.exitCode}`)
}

run(["cargo", "build", "--release", "--target", "wasm32-unknown-unknown"], join(root, "wasm"))
mkdirSync(out, { recursive: true })
const built = join(target, "wasm32-unknown-unknown", "release", "game_wasm.wasm")
run(["wasm-bindgen", "--target", "web", "--out-dir", out, "--out-name", "game_wasm", built])

const wasmOpt = Bun.which("wasm-opt")
const wasm = join(out, "game_wasm_bg.wasm")
if (wasmOpt) run([wasmOpt, "-O3", wasm, "-o", wasm])
else console.log("wasm-opt not found: skipped")

if (!existsSync(join(root, "public", "block.glb")))
  throw new Error("public/block.glb is missing: build it from the design with models/make_block.py (Blender) or models/make_block_plain.py (no Blender), see README")
