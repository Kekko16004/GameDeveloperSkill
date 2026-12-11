// Quality levels: what each level takes away, how the address picks one, and how the page chooses on its own.
// Pure: no Babylon, no DOM, so `bun test` runs it without a browser. The drawing side is in quality-apply.ts.
// Adapted from the method of mango-gamedev (MIT): levels measured against the lightest, not guessed.

export const LEVEL_NAMES = ["minimal", "low", "medium", "high"] as const
export type LevelName = (typeof LEVEL_NAMES)[number]

export interface Settings {
  /** Share of the full texture size: 1 = as authored. Used through `scaledSize` by whatever makes or loads a texture. */
  textureScale: number
  /** Whether the sun casts shadows at all. */
  shadows: boolean
  /** 0 = none, 1 = one shadow map, 2..4 = cascaded shadow maps. */
  cascades: number
  /** Side of one shadow map in pixels. */
  shadowMap: number
  /** Bloom post process. */
  bloom: boolean
  /** The canvas is drawn at min(devicePixelRatio, this) pixels per CSS pixel. */
  maxPixelRatio: number
  /** Things marked small are not drawn beyond this distance (metres). */
  farDraw: number
}

/** Each level takes things away from `high`. Tune the numbers for the game; the structure stays. */
export const LEVELS: Record<LevelName, Settings> = {
  minimal: { textureScale: 0.25, shadows: false, cascades: 0, shadowMap: 512, bloom: false, maxPixelRatio: 1, farDraw: 25 },
  low: { textureScale: 0.5, shadows: true, cascades: 1, shadowMap: 1024, bloom: false, maxPixelRatio: 1.5, farDraw: 60 },
  medium: { textureScale: 0.75, shadows: true, cascades: 2, shadowMap: 1024, bloom: false, maxPixelRatio: 2, farDraw: 120 },
  high: { textureScale: 1, shadows: true, cascades: 4, shadowMap: 2048, bloom: true, maxPixelRatio: 3, farDraw: 250 },
}

export const SETTING_KEYS = Object.keys(LEVELS.high) as (keyof Settings)[]
const BOOLEAN_KEYS = new Set<keyof Settings>(["shadows", "bloom"])

export const DEFAULT_TARGET_MS = 16.6

export interface QualityRequest {
  /** `auto`: the page measures and chooses. `forced`: the address named a level. */
  mode: "auto" | "forced"
  level?: LevelName
  overrides: Partial<Settings>
  /** `with=` entries that were not understood (unknown key, bad value), kept so the page can print them. */
  rejected: string[]
  targetMs: number
}

/** `?quality=low|auto`, `?with=bloom:0,maxPixelRatio:1`, `?target=33.3`. */
export function parseQuality(search: string): QualityRequest {
  const params = new URLSearchParams(search)
  const asked = params.get("quality")
  const level = (LEVEL_NAMES as readonly string[]).includes(asked ?? "") ? (asked as LevelName) : undefined
  const overrides: Partial<Settings> = {}
  const rejected: string[] = []
  for (const entry of (params.get("with") ?? "").split(",").filter(Boolean)) {
    const [key, raw] = entry.split(":")
    if (!SETTING_KEYS.includes(key as keyof Settings) || raw === undefined) {
      rejected.push(entry)
      continue
    }
    const name = key as keyof Settings
    if (BOOLEAN_KEYS.has(name)) {
      if (!["0", "1", "true", "false"].includes(raw)) rejected.push(entry)
      else (overrides as Record<string, boolean>)[name] = raw === "1" || raw === "true"
      continue
    }
    const value = Number(raw)
    if (raw === "" || !Number.isFinite(value) || value < 0) rejected.push(entry)
    else (overrides as Record<string, number>)[name] = name === "cascades" ? Math.min(4, Math.round(value)) : value
  }
  const target = Number(params.get("target"))
  return {
    mode: level ? "forced" : "auto",
    level,
    overrides,
    rejected,
    targetMs: Number.isFinite(target) && target > 0 ? target : DEFAULT_TARGET_MS,
  }
}

export const resolveSettings = (level: LevelName, overrides: Partial<Settings> = {}): Settings => ({ ...LEVELS[level], ...overrides })

/** A texture edge in pixels after the level's scale, kept to a power of two and at least 16. */
export const scaledSize = (px: number, settings: Settings): number => {
  const scaled = Math.max(16, px * settings.textureScale)
  return 2 ** Math.round(Math.log2(scaled))
}

export interface Cost {
  n: number
  median: number
  p95: number
  p99: number
  max: number
}

const percentile = (sorted: number[], p: number) => sorted[Math.min(sorted.length - 1, Math.floor((p / 100) * sorted.length))]

export const summarize = (frames: number[]): Cost => {
  if (frames.length === 0) return { n: 0, median: 0, p95: 0, p99: 0, max: 0 }
  const sorted = [...frames].sort((a, b) => a - b)
  const r = (x: number) => +x.toFixed(2)
  return {
    n: sorted.length,
    median: r(percentile(sorted, 50)),
    p95: r(percentile(sorted, 95)),
    p99: r(percentile(sorted, 99)),
    max: r(sorted[sorted.length - 1]),
  }
}

/** Frame times (ms) measured at one level. */
export interface Sample {
  level: LevelName
  frames: number[]
}

/** Cost of each level next to the lightest (lightest = 1), measured with tools/measure.ts `--ratios`; empty until measured. */
export type Ratios = Partial<Record<LevelName, number>>

export interface PlanOptions {
  /** Measured ratios; without them the page climbs one level at a time and measures each. */
  ratios?: Ratios
  /** A level measured at p95 <= target * tolerance fits (a display shows 16.7 ms for a frame that took 3). */
  tolerance?: number
  /** A level predicted at <= target * margin is tried. */
  margin?: number
  /** Predictions are used only when the lightest level's p95 is below target * predictBelow: above that the frame
   *  time may be the display's refresh, not the work's, and a ratio taken from it would be wrong. */
  predictBelow?: number
  /** Samples with fewer frames than this are ignored. */
  minFrames?: number
}

export interface Plan {
  /** true: `level` is the choice. false: measure `next` and call again with its sample added. */
  done: boolean
  /** The choice when done, else the level being tried. */
  level: LevelName
  next?: LevelName
  /** `ratios` = predicted from measured ratios; `climb` = measured one level at a time. */
  method: "predict" | "climb"
  /** p95 per level: measured or predicted. */
  costs: Partial<Record<LevelName, { ms: number; measured: boolean }>>
  reason: string
}

/**
 * The decision, as a function of what has been measured so far. Call with no samples: it asks for the lightest level.
 * Add each sample the plan asks for and call again until `done`. At most `LEVEL_NAMES.length` samples are asked.
 */
export function qualityPlan(samples: Sample[], targetMs = DEFAULT_TARGET_MS, options: PlanOptions = {}): Plan {
  const { ratios, tolerance = 1.1, margin = 0.9, predictBelow = 0.7, minFrames = 20 } = options
  const lightest = LEVEL_NAMES[0]
  const measured = new Map<LevelName, number>()
  for (const s of samples) {
    const cost = summarize(s.frames)
    if (cost.n >= minFrames) measured.set(s.level, cost.p95)
  }
  const costs: Plan["costs"] = {}
  for (const [level, ms] of measured) costs[level] = { ms, measured: true }
  const fits = (level: LevelName) => (measured.get(level) ?? Infinity) <= targetMs * tolerance

  const base = measured.get(lightest)
  if (base === undefined) return { done: false, level: lightest, next: lightest, method: "climb", costs, reason: "measure the lightest level first" }
  if (!fits(lightest)) return { done: true, level: lightest, method: "climb", costs, reason: `the lightest level is over the target (${base} ms)` }

  const predicting = ratios !== undefined && base <= targetMs * predictBelow && LEVEL_NAMES.slice(1).every((l) => (ratios[l] ?? 0) > 0)
  if (!predicting) {
    // Climb: each level is measured; the first one over the target stops it.
    let best: LevelName = lightest
    for (const level of LEVEL_NAMES.slice(1)) {
      if (!measured.has(level)) {
        const reason = `${best} fits (${costs[best]?.ms} ms): try ${level}`
        return { done: false, level, next: level, method: "climb", costs, reason }
      }
      if (!fits(level)) return { done: true, level: best, method: "climb", costs, reason: `${level} is over the target (${measured.get(level)} ms)` }
      best = level
    }
    return { done: true, level: best, method: "climb", costs, reason: "every level fits" }
  }

  // Predict: cost of a level = lightest * its measured ratio, corrected by how far the highest level measured on this
  // device came out from its own prediction.
  const checked = LEVEL_NAMES.slice(1).filter((l) => measured.has(l))
  const last = checked[checked.length - 1]
  const calibration = last ? Math.min(8, Math.max(0.25, measured.get(last)! / (base * ratios[last]!))) : 1
  for (const level of LEVEL_NAMES.slice(1)) {
    if (!measured.has(level)) costs[level] = { ms: +(base * ratios[level]! * calibration).toFixed(2), measured: false }
  }
  for (const level of [...LEVEL_NAMES].slice(1).reverse()) {
    const entry = costs[level]!
    if (entry.measured) {
      if (fits(level)) return { done: true, level, method: "predict", costs, reason: `${level} measured ${entry.ms} ms, fits` }
    } else if (entry.ms <= targetMs * margin) {
      return { done: false, level, next: level, method: "predict", costs, reason: `${level} is predicted at ${entry.ms} ms: measure it` }
    }
  }
  return { done: true, level: lightest, method: "predict", costs, reason: "no higher level is predicted or measured to fit" }
}

export interface Stored {
  level: LevelName
  at: number
  targetMs: number
  deviceKey: string
  costs: Plan["costs"]
}

export const ONE_DAY_MS = 24 * 3600 * 1000

/** A stored decision is used only on the same kind of device, for the same target, within a day. */
export function readStored(raw: string | null, now: number, deviceKey: string, targetMs: number, ttlMs = ONE_DAY_MS): Stored | null {
  if (!raw) return null
  try {
    const s = JSON.parse(raw) as Stored
    if (!(LEVEL_NAMES as readonly string[]).includes(s.level)) return null
    if (s.deviceKey !== deviceKey || s.targetMs !== targetMs) return null
    if (typeof s.at !== "number" || now - s.at > ttlMs || now < s.at) return null
    return s
  } catch {
    return null
  }
}
