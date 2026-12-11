// Measures one built web game: page weight on disk, time to ready, frame times, the graphics adapter, the quality decision, pictures.
// bun run measure.ts <dist folder> <label> [--query "clock=script"] [--runs 3] [--seconds 20] [--port 5511]
//                    [--device desktop|phone] [--cpu-throttle 4] [--ratios]
// Adapted from mango-gamedev (MIT); the phone device, the quality decision, the spread and --ratios are additions.
// --query "quality=low" (any query string) is passed to the page: ?quality=low|auto, ?with=bloom:0, ?target=33.3, ?seed=, ?clock=script.
// --device phone: a 390x844 viewport at device scale 3 with touch and a mobile user agent (the page runs at that width).
// --cpu-throttle N: Chromium slows the page's main thread N times (Emulation.setCPUThrottlingRate); it does not slow the GPU.
// --ratios: measures the four quality levels one after another and writes the ratios to put in page/src/quality-ratios.json.
// A picture is taken at both widths (desktop 1280x720 and phone 390x844) for every run.
// GPU_LUID=<low part of a card's LUID> picks one of several graphics cards on Windows; without it Chromium takes the first.
// The game must set window.__ready = true and window.__readyAt = performance.now() after its first drawn frame,
// window.__backend = "webgpu" | "webgl2", and expose window.render_game_to_text().
import { chromium } from "playwright"
import { readdirSync, statSync, readFileSync, mkdirSync, appendFileSync, writeFileSync } from "node:fs"
import { join, extname, resolve } from "node:path"
import { LEVEL_NAMES, summarize } from "../page/src/quality"

const argv = Bun.argv.slice(2)
const flag = (name: string, fallback: string) => {
  const i = argv.indexOf(`--${name}`)
  return i >= 0 ? argv[i + 1] : fallback
}
const [distArg, label] = argv
if (!distArg || !label) throw new Error("usage: bun run measure.ts <dist folder> <label> [--query q] [--runs n] [--seconds s] [--port p]")
const dist = resolve(distArg)
const query = flag("query", "")
const runs = Number(flag("runs", "3"))
const seconds = Number(flag("seconds", "20"))
const port = Number(flag("port", "5511"))
const luid = process.env.GPU_LUID
const device = flag("device", "desktop")
if (device !== "desktop" && device !== "phone") throw new Error("--device is desktop or phone")
const cpuThrottle = Number(flag("cpu-throttle", "1"))
const ratiosMode = argv.includes("--ratios")

const DESKTOP = { viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 }
const PHONE = {
  viewport: { width: 390, height: 844 },
  deviceScaleFactor: 3,
  isMobile: true,
  hasTouch: true,
  userAgent:
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
}
const forms = { desktop: DESKTOP, phone: PHONE }

const files = (dir: string): string[] =>
  readdirSync(dir).flatMap((name) => {
    const path = join(dir, name)
    return statSync(path).isDirectory() ? files(path) : [path]
  })
const weight = files(dist).reduce(
  (sum, path) => {
    const bytes = readFileSync(path)
    return { raw: sum.raw + bytes.length, gzip: sum.gzip + Bun.gzipSync(bytes).length }
  },
  { raw: 0, gzip: 0 },
)

const types: Record<string, string> = {
  ".html": "text/html",
  ".js": "text/javascript",
  ".mjs": "text/javascript",
  ".wasm": "application/wasm",
  ".glb": "model/gltf-binary",
  ".json": "application/json",
  ".css": "text/css",
  ".png": "image/png",
  ".ktx2": "image/ktx2",
}
const server = Bun.serve({
  port,
  hostname: "127.0.0.1",
  fetch(request) {
    const path = decodeURIComponent(new URL(request.url).pathname)
    const file = join(dist, path.endsWith("/") ? `${path}index.html` : path)
    if (!file.startsWith(dist)) return new Response("no", { status: 403 })
    const exists = (() => {
      try {
        return statSync(file).isFile()
      } catch {
        return false
      }
    })()
    if (!exists) return new Response("not found", { status: 404 })
    return new Response(Bun.file(file), { headers: { "content-type": types[extname(file)] ?? "application/octet-stream", "cache-control": "no-store" } })
  },
})

const out = resolve(import.meta.dir, "results")
mkdirSync(out, { recursive: true })

type Result = {
  label: string
  run: number
  query: string
  device: string
  backend: string
  adapter: string
  readyMs: number
  frames: number
  p50: number
  p95: number
  p99: number
  max: number
  bytesRaw: number
  bytesGzip: number
  quality: unknown
  state: string
  errors: string[]
}

const launch = () =>
  chromium.launch({
    headless: true,
    // The full Chromium: on Windows its headless shell lacks dxcompiler.dll, and WebGPU cannot create a device there.
    channel: "chromium",
    args: [
      "--enable-unsafe-webgpu",
      "--enable-features=WebGPU,Vulkan",
      ...(process.platform === "win32" ? ["--use-angle=d3d11"] : []),
      "--ignore-gpu-blocklist",
      "--disable-gpu-vsync",
      "--disable-frame-rate-limit",
      ...(luid ? [`--use-adapter-luid=0,${Number(luid)}`] : []),
    ],
  })

type Win = {
  __ready?: boolean
  __readyAt: number
  __backend?: string
  __quality?: { done?: boolean }
  render_game_to_text?: () => string
}

/** Loads the page in a context shaped like `form`, waits for the ready signal and for the quality decision. */
const open = async (browser: Awaited<ReturnType<typeof launch>>, form: typeof DESKTOP | typeof PHONE, q: string) => {
  const context = await browser.newContext(form)
  const page = await context.newPage()
  const errors: string[] = []
  page.on("pageerror", (e) => errors.push(String(e)))
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()))
  // A page error ends the wait at once: a load-time exception would otherwise look like a page that never gets ready.
  // Listening starts before the load, where such an exception happens.
  const failed = new Promise<never>((_, reject) => page.once("pageerror", (e) => reject(new Error(`page error: ${e}`))))
  failed.catch(() => {})
  await page.goto(`http://127.0.0.1:${port}/${q ? `?${q}` : ""}`)
  await Promise.race([page.waitForFunction(() => (window as unknown as Win).__ready === true, null, { timeout: 180_000 }), failed])
  // With ?quality=auto the page measures a few seconds at each level it tries: frames are taken after it has decided.
  await Promise.race([
    page.waitForFunction(() => {
      const quality = (window as unknown as Win).__quality
      return !quality || quality.done === true
    }, null, { timeout: 180_000 }),
    failed,
  ])
  return { context, page, errors }
}

const measureOnce = async (label: string, q: string, run: number): Promise<Result> => {
  const browser = await launch()
  try {
    const { page, context, errors } = await open(browser, forms[device], q)
    if (cpuThrottle > 1) {
      const client = await context.newCDPSession(page)
      await client.send("Emulation.setCPUThrottlingRate", { rate: cpuThrottle })
    }
    const readyMs = await page.evaluate(() => (window as unknown as Win).__readyAt)
    await page.waitForTimeout(2000)
    const frames: number[] = await page.evaluate(
      (ms) =>
        new Promise<number[]>((done) => {
          const deltas: number[] = []
          let last = performance.now()
          const end = last + ms
          const tick = (now: number) => {
            deltas.push(now - last)
            last = now
            if (now < end) requestAnimationFrame(tick)
            else done(deltas)
          }
          requestAnimationFrame(tick)
        }),
      seconds * 1000,
    )
    const cost = summarize(frames)
    const adapter = await page.evaluate(async () => {
      const gpu = (navigator as unknown as { gpu?: { requestAdapter(): Promise<{ info: { description: string; vendor: string; architecture: string } } | null> } }).gpu
      const a = await gpu?.requestAdapter()
      return a ? `${a.info.vendor} ${a.info.architecture} ${a.info.description}`.trim() : "no webgpu adapter"
    })
    const backend = await page.evaluate(() => (window as unknown as Win).__backend ?? "unknown")
    const quality = await page.evaluate(() => (window as unknown as { __quality?: unknown }).__quality ?? null)
    const state = await page.evaluate(() => {
      const f = (window as unknown as Win).render_game_to_text
      return f ? f() : "no render_game_to_text"
    })
    // The picture at the measured form factor, then at the other one (a fresh page, no throttle): both are looked at.
    await page.screenshot({ path: join(out, `${label}-${run}-${device}.png`) })
    const other = device === "phone" ? "desktop" : "phone"
    const second = await open(browser, forms[other], q)
    await second.page.screenshot({ path: join(out, `${label}-${run}-${other}.png`) })
    await second.context.close()
    const result: Result = {
      label,
      run,
      query: q,
      device: `${device}${cpuThrottle > 1 ? ` cpu x${cpuThrottle}` : ""}`,
      backend,
      adapter,
      readyMs: Math.round(readyMs),
      frames: frames.length,
      p50: cost.median,
      p95: cost.p95,
      p99: cost.p99,
      max: cost.max,
      bytesRaw: weight.raw,
      bytesGzip: weight.gzip,
      quality,
      state: state.slice(0, 300),
      errors: errors.slice(0, 5),
    }
    appendFileSync(join(out, `${label}.jsonl`), `${JSON.stringify(result)}\n`)
    console.log(JSON.stringify(result))
    return result
  } finally {
    await browser.close()
  }
}

const median = (xs: number[]) => [...xs].sort((a, b) => a - b)[Math.floor(xs.length / 2)]
const spread = (xs: number[]) => +(Math.max(...xs) - Math.min(...xs)).toFixed(2)
const span = (xs: number[]) => `${Math.min(...xs)}-${Math.max(...xs)}`

if (ratiosMode) {
  // Each level, same runs: the ratio of a level's p95 to the lightest's is what the page uses to predict (quality.ts).
  const p95 = {} as Record<(typeof LEVEL_NAMES)[number], number>
  for (const level of LEVEL_NAMES) {
    const params = new URLSearchParams(query)
    params.set("quality", level)
    const rs: Result[] = []
    for (let run = 1; run <= runs; run++) rs.push(await measureOnce(`${label}-${level}`, params.toString(), run))
    p95[level] = median(rs.map((r) => r.p95))
  }
  const base = p95[LEVEL_NAMES[0]]
  const ratios = Object.fromEntries(LEVEL_NAMES.map((l) => [l, +(p95[l] / base).toFixed(3)]))
  const file = {
    about: `Measured by tools/measure.ts --ratios (${label}, ${runs} runs of ${seconds} s, p95). Needs a machine whose frame time is not tied to the display.`,
    measured: true,
    ratios,
  }
  writeFileSync(join(out, `${label}-ratios.json`), `${JSON.stringify(file, null, 2)}\n`)
  console.log(`\np95 per level (ms): ${JSON.stringify(p95)}\nwritten to ${join(out, `${label}-ratios.json`)}: copy it to page/src/quality-ratios.json`)
  if (base > 8) console.log(`note: the lightest level takes ${base} ms: it may be tied to the display, and the ratios then understate the heavier levels`)
  server.stop(true)
  process.exit(0)
}

const results: Result[] = []
for (let run = 1; run <= runs; run++) results.push(await measureOnce(label, query, run))
server.stop(true)

const last = results[results.length - 1]
console.log(
  `\n${label} ${query} | ${results[0].device} | ${results[0].backend} | ${results[0].adapter}\n` +
    `weight ${(weight.raw / 1e6).toFixed(2)} MB raw, ${(weight.gzip / 1e6).toFixed(2)} MB gzip\n` +
    `ready ms   median ${median(results.map((r) => r.readyMs))} (runs ${span(results.map((r) => r.readyMs))})\n` +
    `frame p50  median ${median(results.map((r) => r.p50))} ms (runs ${span(results.map((r) => r.p50))})\n` +
    `frame p99  median ${median(results.map((r) => r.p99))} ms (runs ${span(results.map((r) => r.p99))})`,
)
const q = last.quality as { level?: string; source?: string; reason?: string; targetMs?: number; costs?: Record<string, { ms: number; measured: boolean }> } | null
if (q)
  console.log(
    `quality    ${q.level} (${q.source}, target ${q.targetMs} ms): ${q.reason}\n` +
      `           cost per level: ${Object.entries(q.costs ?? {})
        .map(([l, c]) => `${l} ${c.ms} ms${c.measured ? "" : " (predicted)"}`)
        .join(", ")}`,
  )
else console.log("quality    the page exposes no window.__quality")
const p50Spread = spread(results.map((r) => r.p50))
const p99Spread = spread(results.map((r) => r.p99))
console.log(
  `spread     p50 ${p50Spread} ms, p99 ${p99Spread} ms over ${results.length} run(s)\n` +
    `regression threshold = the spread of the runs: a later change counts only when p50 or p99 moves by more than this, in the same\n` +
    `conditions (same device, flags, throttle, query). ${results.length < 3 ? "With fewer than 3 runs the spread says little: run --runs 3 or more." : ""}`,
)
if (results.every((r) => Math.abs(r.p50 - 16.67) < 0.7 || Math.abs(r.p50 - 33.3) < 1.2))
  console.log("note       p50 sits on a display refresh interval: the frame time may be the display's, not the work's (vsync)")
