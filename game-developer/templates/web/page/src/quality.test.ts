import { describe, expect, test } from "bun:test"
import {
  LEVELS,
  LEVEL_NAMES,
  ONE_DAY_MS,
  type LevelName,
  type Sample,
  parseQuality,
  qualityPlan,
  readStored,
  resolveSettings,
  scaledSize,
  summarize,
} from "./quality"

const frames = (ms: number, n = 60) => Array.from({ length: n }, () => ms)
const sample = (level: LevelName, ms: number): Sample => ({ level, frames: frames(ms) })

describe("levels", () => {
  test("each level takes something away from the one above", () => {
    for (let i = 1; i < LEVEL_NAMES.length; i++) {
      const lower = LEVELS[LEVEL_NAMES[i - 1]]
      const upper = LEVELS[LEVEL_NAMES[i]]
      expect(lower.textureScale).toBeLessThanOrEqual(upper.textureScale)
      expect(lower.cascades).toBeLessThanOrEqual(upper.cascades)
      expect(lower.maxPixelRatio).toBeLessThanOrEqual(upper.maxPixelRatio)
      expect(lower.farDraw).toBeLessThanOrEqual(upper.farDraw)
    }
  })

  test("a texture edge keeps to a power of two", () => {
    expect(scaledSize(2048, LEVELS.high)).toBe(2048)
    expect(scaledSize(2048, LEVELS.low)).toBe(1024)
    expect(scaledSize(2048, LEVELS.minimal)).toBe(512)
    expect(scaledSize(32, LEVELS.minimal)).toBe(16)
  })
})

describe("the address", () => {
  test("no parameter is auto", () => {
    expect(parseQuality("").mode).toBe("auto")
    expect(parseQuality("?quality=auto").mode).toBe("auto")
    expect(parseQuality("?quality=nonsense").mode).toBe("auto")
  })

  test("a level forces it", () => {
    const q = parseQuality("?quality=low")
    expect(q.mode).toBe("forced")
    expect(q.level).toBe("low")
  })

  test("with changes one setting and says what it did not understand", () => {
    const q = parseQuality("?quality=high&with=bloom:0,maxPixelRatio:1.25,cascades:9,shadows:true,colour:3,bloom")
    expect(q.overrides).toEqual({ bloom: false, maxPixelRatio: 1.25, cascades: 4, shadows: true })
    expect(q.rejected).toEqual(["colour:3", "bloom"])
    expect(resolveSettings("high", q.overrides).bloom).toBe(false)
    expect(resolveSettings("high", q.overrides).farDraw).toBe(LEVELS.high.farDraw)
  })

  test("the target is 16.6 ms unless given", () => {
    expect(parseQuality("").targetMs).toBe(16.6)
    expect(parseQuality("?target=33.3").targetMs).toBe(33.3)
    expect(parseQuality("?target=-1").targetMs).toBe(16.6)
  })
})

describe("summarize", () => {
  test("median and percentiles", () => {
    const c = summarize([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    expect(c.n).toBe(10)
    expect(c.median).toBe(6)
    expect(c.max).toBe(10)
    expect(summarize([]).n).toBe(0)
  })
})

describe("qualityPlan, climbing (no ratios)", () => {
  test("starts with the lightest", () => {
    const p = qualityPlan([])
    expect(p).toMatchObject({ done: false, next: "minimal" })
  })

  test("a sample with too few frames does not count", () => {
    const p = qualityPlan([{ level: "minimal", frames: [5, 5, 5] }])
    expect(p.next).toBe("minimal")
  })

  test("a lightest level over the target is the answer", () => {
    const p = qualityPlan([sample("minimal", 40)])
    expect(p).toMatchObject({ done: true, level: "minimal" })
  })

  test("goes up while it fits and stops at the first level over", () => {
    let p = qualityPlan([sample("minimal", 16.7)])
    expect(p).toMatchObject({ done: false, next: "low", method: "climb" })
    p = qualityPlan([sample("minimal", 16.7), sample("low", 16.8)])
    expect(p.next).toBe("medium")
    p = qualityPlan([sample("minimal", 16.7), sample("low", 16.8), sample("medium", 25)])
    expect(p).toMatchObject({ done: true, level: "low" })
    expect(p.costs.medium).toEqual({ ms: 25, measured: true })
  })

  test("every level fitting gives the highest", () => {
    const all = LEVEL_NAMES.map((l) => sample(l, 8))
    expect(qualityPlan(all)).toMatchObject({ done: true, level: "high" })
  })

  test("the target changes the answer", () => {
    const s = [sample("minimal", 30), sample("low", 31), sample("medium", 50)]
    expect(qualityPlan(s, 33.3)).toMatchObject({ done: true, level: "low" })
    expect(qualityPlan(s, 16.6)).toMatchObject({ done: true, level: "minimal" })
  })
})

describe("qualityPlan, predicting from measured ratios", () => {
  const ratios = { minimal: 1, low: 1.5, medium: 2.5, high: 4 }

  test("tries the highest level predicted to fit, not every level", () => {
    // lightest 4 ms: high predicted 16 ms (over margin 0.9 * 16.6 = 14.9), medium 10 ms fits
    const p = qualityPlan([sample("minimal", 4)], 16.6, { ratios })
    expect(p).toMatchObject({ done: false, next: "medium", method: "predict" })
    expect(p.costs.medium).toEqual({ ms: 10, measured: false })
    expect(p.costs.high?.ms).toBe(16)
  })

  test("keeps the level once its measure confirms the prediction", () => {
    const p = qualityPlan([sample("minimal", 4), sample("medium", 10.5)], 16.6, { ratios })
    expect(p).toMatchObject({ done: true, level: "medium" })
  })

  test("a prediction that fails on the device falls back, corrected by what was measured", () => {
    // medium came out 20 ms, double its prediction: low is then predicted 4 * 1.5 * 2 = 12 ms and is tried
    let p = qualityPlan([sample("minimal", 4), sample("medium", 20)], 16.6, { ratios })
    expect(p).toMatchObject({ done: false, next: "low" })
    expect(p.costs.low?.ms).toBe(12)
    p = qualityPlan([sample("minimal", 4), sample("medium", 20), sample("low", 13)], 16.6, { ratios })
    expect(p).toMatchObject({ done: true, level: "low" })
  })

  test("the lightest alone predicted to fit everything still measures the highest before keeping it", () => {
    const p = qualityPlan([sample("minimal", 1)], 16.6, { ratios })
    expect(p).toMatchObject({ done: false, next: "high" })
    expect(qualityPlan([sample("minimal", 1), sample("high", 4.2)], 16.6, { ratios })).toMatchObject({ done: true, level: "high" })
  })

  test("a lightest level near the target is probably the display's refresh: it climbs, it does not predict", () => {
    const p = qualityPlan([sample("minimal", 16.7)], 16.6, { ratios })
    expect(p).toMatchObject({ done: false, next: "low", method: "climb" })
  })

  test("incomplete ratios are not used", () => {
    const p = qualityPlan([sample("minimal", 4)], 16.6, { ratios: { low: 1.5 } })
    expect(p).toMatchObject({ next: "low", method: "climb" })
  })

  test("it always ends within as many samples as there are levels", () => {
    const device = (ms: Record<LevelName, number>) => {
      const samples: Sample[] = []
      for (let i = 0; i <= LEVEL_NAMES.length; i++) {
        const p = qualityPlan(samples, 16.6, { ratios })
        if (p.done) return { p, asked: samples.length }
        samples.push(sample(p.next!, ms[p.next!]))
      }
      throw new Error("no end")
    }
    for (const ms of [
      { minimal: 3, low: 5, medium: 9, high: 30 },
      { minimal: 12, low: 30, medium: 60, high: 90 },
      { minimal: 2, low: 2, medium: 2, high: 2 },
      { minimal: 4, low: 40, medium: 40, high: 40 },
    ]) {
      const { p, asked } = device(ms)
      expect(asked).toBeLessThanOrEqual(LEVEL_NAMES.length)
      expect(p.done).toBe(true)
    }
  })
})

describe("the stored decision", () => {
  const now = 1_000_000_000
  const stored = (extra = {}) =>
    JSON.stringify({ level: "medium", at: now - 1000, targetMs: 16.6, deviceKey: "phone", costs: {}, ...extra })

  test("is used on the same device, target and within a day", () => {
    expect(readStored(stored(), now, "phone", 16.6)?.level).toBe("medium")
  })

  test("is not used on another device, another target, after a day, or when broken", () => {
    expect(readStored(stored(), now, "desktop", 16.6)).toBeNull()
    expect(readStored(stored(), now, "phone", 33.3)).toBeNull()
    expect(readStored(stored({ at: now - ONE_DAY_MS - 1 }), now, "phone", 16.6)).toBeNull()
    expect(readStored(stored({ at: now + 5000 }), now, "phone", 16.6)).toBeNull()
    expect(readStored(stored({ level: "ultra" }), now, "phone", 16.6)).toBeNull()
    expect(readStored("{not json", now, "phone", 16.6)).toBeNull()
    expect(readStored(null, now, "phone", 16.6)).toBeNull()
  })
})
