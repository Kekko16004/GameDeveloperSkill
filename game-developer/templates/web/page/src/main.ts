// Adapted from mango-gamedev (MIT); the quality levels (quality.ts) are an addition.
import { Engine } from "@babylonjs/core/Engines/engine"
import { WebGPUEngine } from "@babylonjs/core/Engines/webgpuEngine"
import { Scene } from "@babylonjs/core/scene"
import { FreeCamera } from "@babylonjs/core/Cameras/freeCamera"
import { HemisphericLight } from "@babylonjs/core/Lights/hemisphericLight"
import { DirectionalLight } from "@babylonjs/core/Lights/directionalLight"
import { Color3, Color4 } from "@babylonjs/core/Maths/math.color"
import { Vector3 } from "@babylonjs/core/Maths/math.vector"
import { Mesh } from "@babylonjs/core/Meshes/mesh"
import "@babylonjs/core/Meshes/thinInstanceMesh"
import { CreateGround } from "@babylonjs/core/Meshes/Builders/groundBuilder"
import { StandardMaterial } from "@babylonjs/core/Materials/standardMaterial"
import "@babylonjs/core/Materials/PBR/pbrMaterial"
import { ImportMeshAsync } from "@babylonjs/core/Loading/sceneLoader"
import "@babylonjs/loaders/glTF/glTFFileLoader"
import "@babylonjs/loaders/glTF/2.0/glTFLoader"
import design from "../../design/block/block.json"
import init, { Game } from "./wasm/game_wasm.js"
import { LEVEL_NAMES, type LevelName, type Plan, type Sample, type Settings, parseQuality, qualityPlan, readStored, resolveSettings, summarize } from "./quality"
import { QualityApplier } from "./quality-apply"
import ratioFile from "./quality-ratios.json"

declare global {
  interface Window {
    __ready?: boolean
    __readyAt?: number
    __backend?: "webgpu" | "webgl2"
    __quality?: QualityState
    render_game_to_text: () => string
    advanceTime: (ms: number) => void
  }
}

// What the page tells a tool about its quality level: the choice, how it was made, and what each level cost.
interface QualityState {
  mode: "auto" | "forced"
  /** `forced` (address), `stored` (a decision from the last day on this device), `measured`, `measuring` (not decided yet). */
  source: "forced" | "stored" | "measured" | "measuring"
  /** true once the level will not change by itself. */
  done: boolean
  level: LevelName
  settings: Settings
  targetMs: number
  rejected: string[]
  /** p95 per level, measured or predicted, as the plan last saw them. */
  costs: Plan["costs"]
  /** Median / p95 / p99 of the frames measured at each level that was tried. */
  measured: Partial<Record<LevelName, ReturnType<typeof summarize>>>
  reason: string
}

const params = new URLSearchParams(location.search)
const canvas = document.getElementById("game") as HTMLCanvasElement

const createEngine = async (): Promise<{ engine: Engine | WebGPUEngine; backend: "webgpu" | "webgl2" }> => {
  if (await WebGPUEngine.IsSupportedAsync) {
    const engine = new WebGPUEngine(canvas, { antialias: true, adaptToDeviceRatio: false })
    await engine.initAsync()
    return { engine, backend: "webgpu" }
  }
  const engine = new Engine(canvas, true, { adaptToDeviceRatio: false })
  if (engine.webGLVersion < 2) throw new Error("WebGL2 is required")
  return { engine, backend: "webgl2" }
}

const [{ engine, backend }, wasm] = await Promise.all([createEngine(), init()])
const game = new Game(design.turns_per_second)

const scene = new Scene(engine)
// glTF's own frame (x right, y up, z towards the front): the loader then mirrors nothing, and merged meshes keep their faces
// the right way out.
scene.useRightHandedSystem = true
scene.clearColor = new Color4(0.11, 0.12, 0.14, 1)

const camera = new FreeCamera("camera", new Vector3(0, 3, 5), scene)
camera.minZ = 0.1
camera.setTarget(new Vector3(0, 0.5, 0))
new HemisphericLight("ambient", new Vector3(0, 1, 0), scene).intensity = 0.6
const sun = new DirectionalLight("sun", new Vector3(-0.45, -1, -0.35).normalize(), scene)
sun.intensity = 1.2

const ground = CreateGround("ground", { width: design.floor, height: design.floor }, scene)
const floor = new StandardMaterial("floor", scene)
floor.diffuseColor = new Color3(0.28, 0.3, 0.33)
floor.specularColor = Color3.Black()
ground.material = floor

// The glTF loader gives one mesh per material under a root: merge them into one mesh, ready to be instanced.
const imported = await ImportMeshAsync("./block.glb", scene)
const parts = imported.meshes.filter((m): m is Mesh => m instanceof Mesh && m.getTotalVertices() > 0)
const block = Mesh.MergeMeshes(parts, true, false, undefined, false, true)
if (!block) throw new Error("block.glb has no mesh")
block.alwaysSelectAsActiveMesh = true

// The matrix lives in wasm memory and Babylon reads it through a view, made again when the memory grows.
let memory: ArrayBufferLike | undefined
const sync = () => {
  if (wasm.memory.buffer !== memory) {
    memory = wasm.memory.buffer
    block.thinInstanceSetBuffer("matrix", new Float32Array(memory, game.matrix_ptr(), 16), 16, false)
  }
  block.thinInstanceBufferUpdated("matrix")
}

window.__backend = backend

// Quality levels (quality.ts). `?quality=low` forces one, `?with=bloom:0` changes a setting, `?target=33.3` changes the frame target;
// without a level the page loads the lightest, measures, and tries the highest that should fit.
const request = parseQuality(location.search)
const applier = new QualityApplier(engine, scene, camera, sun, [block], [ground])
const deviceKey = [backend, window.devicePixelRatio, screen.width, screen.height, navigator.hardwareConcurrency].join("/")
const storageKey = `quality:${location.pathname}`
const ratios = ratioFile.measured ? (ratioFile.ratios as Partial<Record<LevelName, number>>) : undefined
const stored = request.mode === "auto" ? readStored(localStorage.getItem(storageKey), Date.now(), deviceKey, request.targetMs) : null
const startLevel: LevelName = request.level ?? stored?.level ?? LEVEL_NAMES[0]
const quality: QualityState = {
  mode: request.mode,
  source: request.mode === "forced" ? "forced" : stored ? "stored" : "measuring",
  done: request.mode === "forced" || stored !== null,
  level: startLevel,
  settings: resolveSettings(startLevel, request.overrides),
  targetMs: request.targetMs,
  rejected: request.rejected,
  costs: stored?.costs ?? {},
  measured: {},
  reason: request.mode === "forced" ? "the address named it" : stored ? "stored decision, under a day old" : "measuring",
}
window.__quality = quality
const setLevel = (level: LevelName) => {
  quality.level = level
  quality.settings = resolveSettings(level, request.overrides)
  applier.apply(quality.settings)
}
setLevel(startLevel)

window.render_game_to_text = () =>
  JSON.stringify({
    t: Number(game.time().toFixed(4)),
    angle: Number(game.angle().toFixed(4)),
    backend,
    quality: { level: quality.level, source: quality.source, done: quality.done, targetMs: quality.targetMs },
  })
// Once a script advances the clock, real time no longer moves the game. `?clock=script` starts the page that way.
let scripted = params.get("clock") === "script"
window.advanceTime = (ms) => {
  scripted = true
  game.advance(ms)
  sync()
}

window.addEventListener("resize", () => engine.resize())
sync()
await scene.whenReadyAsync()

// Frame times (ms between frames) go to `sink` while a measure is running.
let sink: number[] | undefined
let last = performance.now()
engine.runRenderLoop(() => {
  const now = performance.now()
  // A pause (hidden tab, debugger) is not a frame time.
  if (sink && now - last < 1000) sink.push(now - last)
  game.frame(scripted ? 0 : now - last)
  last = now
  sync()
  scene.render()
})

const WARMUP_MS = 700
const MEASURE_MS = 3000
/** Lets the level settle (shaders compile, the first frames are long), then collects frame times for `MEASURE_MS`. */
const measure = async (): Promise<number[]> => {
  await new Promise((done) => setTimeout(done, WARMUP_MS))
  const frames: number[] = []
  sink = frames
  await new Promise((done) => setTimeout(done, MEASURE_MS))
  sink = undefined
  return frames
}

const decide = async () => {
  const samples: Sample[] = []
  let plan = qualityPlan(samples, request.targetMs, { ratios })
  // The plan asks for at most one sample per level.
  for (let i = 0; !plan.done && i < LEVEL_NAMES.length; i++) {
    setLevel(plan.next!)
    const frames = await measure()
    samples.push({ level: plan.next!, frames })
    quality.measured[plan.next!] = summarize(frames)
    quality.costs = plan.costs
    plan = qualityPlan(samples, request.targetMs, { ratios })
  }
  setLevel(plan.level)
  quality.costs = plan.costs
  quality.reason = plan.reason
  quality.source = "measured"
  quality.done = true
  try {
    localStorage.setItem(
      storageKey,
      JSON.stringify({ level: plan.level, at: Date.now(), targetMs: request.targetMs, deviceKey, costs: plan.costs }),
    )
  } catch {
    // Storage may be off (private mode): the decision is then made again next time.
  }
}

scene.onAfterRenderObservable.addOnce(() => {
  window.__ready = true
  window.__readyAt = performance.now()
  if (!quality.done) void decide()
})
