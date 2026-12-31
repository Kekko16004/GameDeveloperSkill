#!/usr/bin/env python3
"""Twelve rendering techniques, each proved by one A/B pair drawn by the player, in an isolated project. One JSON line per command.

  python render_check.py --dir OUT init [--size 640x360] [--from PROJECT --plan PLAN.json]   the built-in roof, or a copy of a game
  python render_check.py --dir OUT run [--only 04,06] [--engine ENGINE_ROOT]                 A, B, A again (noise), sequence, extras
  python render_check.py --dir OUT judge 04 --state verificato --note "what the pictures show" --limit "..." [--gap ID] [--effective "..."]
  python render_check.py --dir OUT report                                                    Verifica_rendering_12.md and tavola_01-12.png
  python render_check.py --dir OUT check                                                     exit 1 with the first useful case
  python render_check.py plan > PLAN.json                                                    the twelve cases, to adapt to a game

Same level, camera, exposure, clock (1/30 s a frame), seed and frame on both sides: B differs only by what the case names. The proof is not
what was asked but what the player says it did (Lighting.getStats, Water.getStats, the state of each material, the settings and objects
of its own dump). States: verificato, parziale, non supportato, non verificato. `run` never writes a state: a person or an agent looks at the
pictures and uses `judge`. A software renderer gives pictures, never a cost: N/D. The engine is read only. Standard library only.
"""
import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import statistics
import struct
import subprocess
import sys
import unicodedata
import zlib

import render_scene as scene

SCHEMA = "gds.rendering/1"
STATE = "verifica.json"
REPORT = "Verifica_rendering_12.md"
BOARD = "tavola_01-12.png"
STATES = ("verificato", "parziale", "non supportato", "non verificato")
IDS = ["%02d" % i for i in range(1, 13)]
MOVING = ("06", "07", "09", "10", "11")       # these need a sequence too: one picture cannot show them
COLUMNS = ("N.", "Tecnica", "Scena e istante", "Controllo", "Metodo richiesto", "Metodo effettivo", "Prove", "Giudizio visivo", "Costo ms",
           "Limite", "Gap", "Stato")
SQUARE, SEEN = 8, 0.01                         # a verified pair differs, to the eye, on at least this share of the picture
READY, SETTLE = 6, 40                          # frames before the clock of a case starts, then frames with everything still (fur, gloss and bounced light
                                               # build up over them: at 25 a coat still misses 5 % of its light)
NOT_COPIED = {".git", ".gds", ".nucleon", "Saved", "launch", "node_modules"}


class Bad(Exception):
    """A refusal with the first useful case."""


# ---------------------------------------------------------------- pictures

def read_png(path):
    """(width, height, rgb bytes) of an 8 bit PNG."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise Bad("%s non è un PNG" % os.path.basename(path))
    at, idat = 8, []
    while at < len(data):
        n, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + n]
        at += 12 + n
        if kind == b"IHDR":
            w, h, bits, color, _, _, lace = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat.append(body)
    if bits != 8 or color not in (0, 2, 6) or lace:
        raise Bad("%s: PNG non gestito (bit %d, tipo %d)" % (os.path.basename(path), bits, color))
    raw, ch = zlib.decompress(b"".join(idat)), {0: 1, 2: 3, 6: 4}[color]
    row, prev, rows = w * ch, bytearray(w * ch), []
    for y in range(h):
        k, line = raw[y * (row + 1)], bytearray(raw[y * (row + 1) + 1:(y + 1) * (row + 1)])
        if k == 1:
            for i in range(ch, row):
                line[i] = (line[i] + line[i - ch]) & 255
        elif k == 2:
            line = bytearray((a + b) & 255 for a, b in zip(line, prev))
        elif k == 3:
            for i in range(row):
                line[i] = (line[i] + ((line[i - ch] if i >= ch else 0) + prev[i]) // 2) & 255
        elif k == 4:
            for i in range(row):
                a, c = (line[i - ch], prev[i - ch]) if i >= ch else (0, 0)
                b = prev[i]
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        rows.append(line)
    flat = b"".join(rows)
    if ch == 3:
        return w, h, flat
    out = bytearray(w * h * 3)
    for c in range(3):
        out[c::3] = flat[c if ch == 4 else 0::ch]
    return w, h, bytes(out)


def write_png(path, w, h, rgb):
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    raw = b"".join(b"\0" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) +
                chunk(b"IEND", b""))


def compare(a, b, out=None):
    """{mean, share, visible}: the mean difference (0..255), the share of pixels that moved by more than 6 levels in a channel, and the share of
    the picture where a person sees it: squares of 8 x 8 whose average colour moved by more than 8 levels (grain averages out, a change stays).
    out: the map of the differences, four times stronger, dark where nothing changed."""
    (wa, ha, pa), (wb, hb, pb) = read_png(a), read_png(b)
    if (wa, ha) != (wb, hb):
        raise Bad("le due immagini hanno misure diverse: %dx%d e %dx%d" % (wa, ha, wb, hb))
    d = [y - x for x, y in zip(pa, pb)]
    top = [max(abs(d[i]), abs(d[i + 1]), abs(d[i + 2])) for i in range(0, len(d), 3)]
    if out:
        ramp = [(min(255, 14 + 5 * t), min(255, 15 + 2 * t), min(255, 20 + max(0, 2 * t - 90))) for t in range(256)]
        write_png(out, wa, ha, bytes(c for t in top for c in ramp[t]))
    n, seen = 0, 0
    for y in range(0, ha, SQUARE):
        for x in range(0, wa, SQUARE):
            w, h = min(SQUARE, wa - x), min(SQUARE, ha - y)
            rows = [d[((y + k) * wa + x) * 3:((y + k) * wa + x + w) * 3] for k in range(h)]
            n += 1
            seen += any(abs(sum(sum(row[c::3]) for row in rows)) > 8 * w * h for c in range(3))
    return {"mean": round(sum(map(abs, d)) / len(d), 4), "share": round(sum(1 for t in top if t > 6) / len(top), 5), "visible": round(seen / n, 4)}


def spread(path):
    """How many grey levels the picture uses: an empty or black frame has almost none."""
    _, _, p = read_png(path)
    return len({p[i] >> 2 for i in range(1, len(p), 33)})


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def lettering(ImageFont):
    """(font of a size, text as that font can write it). Pillow's own font has no accented letter: it draws an empty box."""
    for name in ("DejaVuSans.ttf", "LiberationSans-Regular.ttf", "arial.ttf", "Arial.ttf"):
        try:
            ImageFont.truetype(name, 20)
            return lambda size: ImageFont.truetype(name, size), lambda t: t
        except OSError:
            continue
    return ImageFont.load_default, lambda t: re.sub("[\u0300-\u036f]", "'", unicodedata.normalize("NFD", t))


def board(cases, out, cell=480):
    """One picture to read it all: per technique its name and state, what to look at, then A, B and the map of the difference.
    cases = [(id, name, state, look, share a person sees or None, [a.png, b.png, map.png] or None)]"""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise Bad("la tavola vuole Pillow: python -m pip install pillow")
    first = next((p for *_, p in cases if p), None)
    if not first:
        raise Bad("nessuna coppia da montare: prima `run`")
    with Image.open(first[0]) as im:
        ch = round(cell * im.height / im.width)
    gap, top, edge = 8, 74, 28
    wide = 3 * cell + 2 * gap
    img = Image.new("RGB", (2 * wide + 3 * edge, 6 * (ch + top + edge) + edge), (20, 21, 24))
    draw = ImageDraw.Draw(img)
    font, text = lettering(ImageFont)
    big, small = font(26), font(17)
    tone = {"verificato": (126, 200, 130), "parziale": (236, 190, 96)}
    for n, (cid, name, state, look, seen, paths) in enumerate(cases):
        x0, y0 = edge + (n % 2) * (wide + edge), edge + (n // 2) * (ch + top + edge)
        draw.text((x0, y0), text("%s  %s" % (cid, name)), font=big, fill=(244, 240, 232))
        draw.text((x0 + wide, y0 + 6), state, font=small, fill=tone.get(state, (226, 120, 104)), anchor="ra")
        draw.text((x0, y0 + 38), text("Guarda: %s" % look), font=small, fill=(186, 188, 194))
        for k, label in enumerate(("A  spento", "B  acceso", "differenza x4" + (", si vede sul %.0f%%" % (100 * seen) if seen is not None else ""))):
            x, y = x0 + k * (cell + gap), y0 + top
            if not paths:
                draw.rectangle((x, y, x + cell, y + ch), fill=(32, 33, 37))
                continue
            with Image.open(paths[k]) as im:
                img.paste(im.convert("RGB").resize((cell, ch), Image.LANCZOS), (x, y))
            draw.text((x + 10, y + ch - 28), label, font=small, fill=(255, 255, 255), stroke_width=2, stroke_fill=(20, 21, 24))
    img.save(out)


# ---------------------------------------------------------------- the driver inside the player

DRIVER = r"""-- written by render_check.py: applies one side of one case, then photographs it at fixed frames
local C = @CONFIG@
pcall(hideWatermark) pcall(hideFramerate)
local json = require("nc.json")
local facts_file = assert(io.open(C.out .. "/" .. C.facts, "w"))   -- a console line is cut at 4 KB: the facts go to a file
local function say(t) facts_file:write(json.encode(t), "\n") facts_file:flush() end
local function fail(m) say({error = tostring(m)}) exit() end
CreateThread(function()
  local game, waited = require("nc.game"), 0
  while not game.scene do waited = waited + 1 Wait(0) end
  local scene = game.scene
  local function ent(name)
    local o = scene:find(name)      -- the engine object; water, fog and decals answer with a table {water = id}
    if not o then error("l'oggetto '" .. name .. "' non è nel livello") end
    return {object = o, water = type(o) == "table" and rawget(o, "water") or nil}
  end
  local mats = {}
  local ok, err = xpcall(function()
    Lighting.set(C.base)
    Lighting.set(C.lighting)
    for _, name in ipairs(C.hide) do
      local e = ent(name)
      if e.water then Water.set(e.water, {visible = false})
      elseif not pcall(function() e.object:hide() end) then e.object:setVisible(false) end   -- an unknown method raises here
    end
    for name, file in pairs(C.materials) do
      local o = ent(name).object
      local done, why = o:setMaterial(0, file)
      if not done then error("materiale " .. file .. " su " .. name .. ": " .. tostring(why)) end
      mats[name] = {o, file:match("([^/]+)%.%w+$")}
    end
    -- the engine draws a glow sprite on every lamp before the scene, so a wall cuts it into a hard disc on the sky
    for _, name in ipairs(C.noGlow) do ent(name).object:setSize(0) end
    for name, keys in pairs(C.water) do Water.set(ent(name).water, keys) end
  end, debug.traceback)
  if not ok then return fail(err) end
  -- where a track is at frame f: straight lines between its keys, eased at both ends of the track by its own keys
  local function at(keys, f)
    for i = 1, #keys do
      local k, n = keys[i], keys[i + 1]
      if not n or f <= k.f then return k.p end
      if f < n.f then
        local t, p = (f - k.f) / (n.f - k.f), {}
        for c = 1, #k.p do p[c] = k.p[c] + (n.p[c] - k.p[c]) * t end
        return p
      end
    end
  end
  local function pose(f)
    local c = at(C.moves.camera or {{f = 0, p = C.camera}}, f)
    setPerspective(C.fov, 0.1, 400, "engine")
    getCamera():setPosition(c[1], c[2], c[3])
    getCamera():pointTo(c[4], c[5], c[6])
    for name, keys in pairs(C.moves) do
      if name ~= "camera" then local p = at(keys, f) ent(name).object:setPosition(p[1], p[2], p[3]) end
    end
  end
  -- the level's own camera is written in scene:update, so ours goes right after it: the moment the engine's NC_GAME_CAMERA uses
  local frame, update = 0, scene.update
  scene.update = function(...)
    update(...)
    pose(frame)
  end
  -- one contact, one moment: rings on the water, heavy drops, fine spray and mist start in the same frame with one strength
  local function splash(s)
    local k, p = s.strength, s.p
    local function burst(capacity, count, set)
      local e = ParticleEmitter(capacity)
      e:set(set)
      e:setPaused(false)
      addObject(e)
      e:burstAt(math.max(1, math.floor(count * k + 0.5)), p[1], p[2] + 0.01, p[3])
    end
    if Water and Water.splash then Water.splash(p[1], p[2], p[3], k, 0.25) end
    burst(64, 30, {rate = 0, seed = 11, life = {0.40, 0.70}, shape = "disc", shapeSize = 0.13, sizeStart = 0.026, sizeEnd = 0.012, sizeVar = 0.5,
      speed = 2.1 * math.sqrt(k), speedVar = 0.5, direction = {0, 1, 0}, spread = 42, gravity = {0, -9.81, 0}, drag = 0.2, lit = 0.6, intensity = 1.6, align = "velocity", stretch = 0.012,
      colorStart = {0.80, 0.90, 1, 0.95}, colorMid = {0.72, 0.84, 0.95, 0.8}, colorEnd = {0.6, 0.75, 0.9, 0}})
    burst(256, 120, {rate = 0, seed = 12, life = {0.25, 0.60}, shape = "disc", shapeSize = 0.18, sizeStart = 0.009, sizeEnd = 0.004, sizeVar = 0.5,
      speed = 2.4 * math.sqrt(k), speedVar = 0.9, direction = {0, 1, 0}, spread = 58, gravity = {0, -9.81, 0}, drag = 1.2, lit = 0.6, intensity = 1.8, align = "velocity", stretch = 0.010,
      colorStart = {0.85, 0.93, 1, 0.9}, colorMid = {0.8, 0.9, 1, 0.6}, colorEnd = {0.7, 0.85, 1, 0}})
    burst(32, 12, {rate = 0, seed = 13, life = {0.5, 0.9}, shape = "disc", shapeSize = 0.15, sizeStart = 0.08, sizeEnd = 0.26, speed = 0.6 * k, speedVar = 0.3, direction = {0, 1, 0},
      spread = 75, gravity = {0, -0.6, 0}, drag = 2.5, lit = 0.9, soft = 0.1, colorStart = {0.75, 0.82, 0.9, 0.10}, colorMid = {0.72, 0.8, 0.9, 0.05},
      colorEnd = {0.7, 0.8, 0.9, 0}})
  end
  local function facts()
    local s = {}
    for k, v in pairs(Lighting.getStats()) do if type(v) ~= "table" then s[k] = v end end
    if Water and Water.getStats then for k, v in pairs(Water.getStats()) do s["water." .. k] = v end end
    for name, m in pairs(mats) do s["material:" .. name] = m[1]:getMaterialState(0) == "ready" and m[2] or m[1]:getMaterialState(0) end
    for key in pairs(C.switches) do                       -- the value that is running, not the one that was asked
      local e = FeatureToggles and FeatureToggles.explain and FeatureToggles.explain(key)
      s["switch:" .. key] = e and e.effective or false
      if not e then s["switch:" .. key] = "sconosciuto" end
    end
    if Graphics then
      if Graphics.getQuality then s.quality = Graphics.getQuality() end
      if Graphics.getRenderProfile then s.renderProfile = Graphics.getRenderProfile() end
    end
    return s
  end
  local quiet = 0
  for i = 1, C.ready do
    local a = type(Async) == "table" and Async.getStats and Async.getStats() or {}
    local busy = (a.pending or 0) + (a.loading or 0) + (a.ready or 0) + (a.warming or 0)
    quiet = busy == 0 and quiet + 1 or 0
    Wait(0)
  end
  if quiet < 2 then return fail("scena non pronta al fotogramma " .. C.ready .. ": il caricamento non è finito, alza --ready") end
  if Lighting.cameraCut then Lighting.cameraCut() end
  for i = 1, C.settle do Wait(0) end
  local wanted, last = {}, 0
  for f, file in pairs(C.shots) do f = math.tointeger(tonumber(f)) wanted[f] = file last = math.max(last, f) end
  local done, bad = pcall(function()
    for f = 0, last do
      frame = f
      if C.splash and C.splash.f == f then splash(C.splash) end
      Wait(0)
      if wanted[f] then
        local w, h = getDimension()
        getScreenshot(0, 0, 8, 8)
        getScreenshot(0, 0, w, h):saveAsPng(C.out .. "/" .. wanted[f])
        local s = facts()
        s.frame = f
        say({shot = wanted[f], stats = s})
        if f == C.main and Parity and Parity.dump then Parity.dump(C.out .. "/" .. C.dump, C.dump) end
      end
    end
    if C.time > 0 then
      local ms = {}
      for i = 1, C.time do Wait(0) ms[i] = Graphics.getFrameMs() end
      say({ms = ms})
    end
  end)
  if not done then return fail(bad) end
  say({done = true})
  exit()
end)
"""


def variant(case, side):
    return {"a": case.get("a", {}), "b": case.get("b", {})}.get(side, (case.get("extra") or {}).get(side, {}))


def switches_of(plan, case, side):
    """Engine switches (NC_*) of one side: the board's, then the case's, then this side's own change."""
    return dict(plan.get("switches", {}), **{**case.get("switches", {}), **variant(case, side).get("switches", {})})


def expect_of(plan, case, side):
    """What the player must confirm: the declared path and every declared switch."""
    return dict({"switch:" + k: bool(v) for k, v in switches_of(plan, case, side).items()}, **case["expect"].get(side, {}))


def side_config(plan, case, side, work, tag, main_only=False, timed=0):
    """What one run of the player does: the shared base, this side's one change, the frames to photograph."""
    v = variant(case, side)
    main = case.get("main", 0)
    shots = {main: "%s_%s.png" % (case["id"], tag)}
    s = case.get("series")
    if s and not main_only:
        for i in range(s["count"]):
            shots.setdefault(i * s["stride"], "%s_%s_f%02d.png" % (case["id"], tag, i * s["stride"]))
    cam = case["camera"]
    folder = plan.get("materials", "Content/Materials")
    return {"base": dict(plan["base"], **case.get("base", {})), "lighting": v.get("lighting", {}), "hide": [n for n in case.get("hide", []) if n not in v.get("show", [])],
            "materials": {k: m if "/" in m else "%s/%s.ncmat" % (folder, m) for k, m in v.get("materials", {}).items()},
            "water": v.get("water", {}), "splash": v.get("splash"), "camera": cam[:6], "fov": cam[6], "moves": case.get("moves", {}),
            "ready": plan.get("ready", READY), "settle": plan.get("settle", SETTLE), "main": main, "shots": {str(k): n for k, n in sorted(shots.items())},
            "out": work, "dump": "%s_%s.dump" % (case["id"], tag), "facts": "%s_%s.jsonl" % (case["id"], tag), "time": timed,
            "noGlow": plan.get("noGlow", []), "switches": switches_of(plan, case, side)}


def stop(job):
    """Our own player and the shell that started it, when it is still there: a timeout must not leave it drawing in the background."""
    if job.poll() is not None:
        return
    if os.name == "nt":
        job.kill()
    else:
        os.killpg(job.pid, signal.SIGKILL)
    job.wait()


def play(engine, project, cfg, size, log, timeout, prefix=()):
    """One run of the real player. -> {"shots": {file: stats}, "ms": [...], "renderer": text}"""
    runner = os.path.join(engine, "tools", "build", "linux-player.sh")
    if not os.path.isfile(runner):
        raise Bad("nessun player: %s non esiste (--engine o NUCLEON_ROOT)" % runner)
    with open(os.path.join(project, "Content", "Scripts", "verifica_rendering.lua"), "w", encoding="utf-8") as f:
        f.write(DRIVER.replace("@CONFIG@", scene.lua(cfg)))
    first = os.path.join(cfg["out"], cfg["shots"][str(cfg["main"])])
    for n in list(cfg["shots"].values()) + [cfg["dump"], cfg["facts"]]:   # an old picture must never stand in for a run that failed
        if os.path.exists(os.path.join(cfg["out"], n)):
            os.remove(os.path.join(cfg["out"], n))
    with open(log, "w", encoding="utf-8") as out:
        env = dict(os.environ, NC_BATCH_WINDOW_SIZE=size, **{k: str(int(v)) for k, v in cfg.get("switches", {}).items()})
        job = subprocess.Popen([*prefix, "sh", runner, "shot", project, first, "5000"], stdout=out, stderr=subprocess.STDOUT, env=env, start_new_session=os.name != "nt")
        try:
            code = job.wait(timeout)
        except subprocess.TimeoutExpired:
            raise Bad("il player non ha finito in %d s (%s)" % (timeout, log))
        finally:
            stop(job)
    with open(log, encoding="utf-8", errors="replace") as f:
        text = f.read()
    res = {"shots": {}, "ms": [], "renderer": "", "done": False}
    m = re.search(r"software rasterizer: (.+?) draws on", text)
    res["renderer"], res["software"] = (m.group(1), True) if m else ((re.search(r"GPU ([^;]+?) \(vendor", text) or [None, "sconosciuta"])[1], False)
    facts = os.path.join(cfg["out"], cfg["facts"])
    if os.path.isfile(facts):
        with open(facts, encoding="utf-8") as f:
            lines = [json.loads(line) for line in f if line.strip()]
        for d in lines:
            if d.get("error"):
                raise Bad("%s (%s)" % (d["error"].splitlines()[0], log))
            if "shot" in d:
                res["shots"][d["shot"]] = d["stats"]
            res["ms"] = d.get("ms", res["ms"])
            res["done"] = res["done"] or bool(d.get("done"))
    if code or not res["done"]:
        raise Bad("il player si è fermato prima della fine, codice %d (%s)" % (code, log))
    lost = [n for n in cfg["shots"].values() if n not in res["shots"] or not os.path.isfile(os.path.join(cfg["out"], n))]
    if lost:
        raise Bad("manca %s (%s)" % (lost[0], log))
    return res


# ---------------------------------------------------------------- what the player really did

def matches(want, got):
    if isinstance(want, str) and want.startswith(">"):
        return isinstance(got, (int, float)) and not isinstance(got, bool) and got > float(want[1:])
    return got == want


def path_check(expect, stats):
    """[] when the player used the declared path, else one line per difference."""
    return ["%s = %s, dichiarato %s" % (k, json.dumps(stats.get(k)), json.dumps(w)) for k, w in sorted(expect.items()) if not matches(w, stats.get(k))]


def read_dump(path):
    """{line identity: value} of the engine's own dump: settings, objects with their materials, lights, water aside."""
    out, count = {}, {}
    if not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            cells = line.rstrip("\n").split("\t")
            d = dict(c.split("=", 1) for c in cells[1:] if "=" in c)
            if cells[0] == "setting":
                out["setting " + d["key"]] = d["value"]
            elif cells[0] in ("object", "light"):
                name = "%s %s" % (cells[0], os.path.basename(d.get("file", d.get("kind", "")).split("|")[0]) or "luce")
                count[name] = count.get(name, 0) + 1
                for k, v in d.items():
                    if k not in ("textures", "lod"):
                        out["%s#%d %s" % (name, count[name], k)] = v
    return out


def allowed(case):
    """What the pair may change, read from the case itself."""
    keys = set()
    alias = {"environment": ["environmentFile"], "lut": ["lutFile"], "whiteTemp": ["whiteTemp"]}
    prefix = {"ssao": "ssao", "volumetricFog": "fog", "motionBlur": "motionBlur", "dof": "dof", "ssr": "ssr", "softShadows": "softShadow"}
    for side in ("a", "b"):
        for k in case.get(side, {}).get("lighting", {}):
            keys.update("setting " + x for x in [k] + alias.get(k, []))
            if k in prefix:
                keys.add("setting %s*" % prefix[k])
    return keys


def isolation(case, a, b):
    """The differences between the two dumps that the case did not declare. A particle emitter or a water body is not a setting."""
    ok, mats = allowed(case), any(case.get(s, {}).get("materials") for s in ("a", "b"))
    out = []
    for k in sorted(set(a) | set(b)):
        if a.get(k) == b.get(k):
            continue
        if k in ok or any(o.endswith("*") and k.startswith(o[:-1]) for o in ok):
            continue
        if (mats and k.endswith(" materials")) or (case.get("b", {}).get("splash") and k.startswith("object") and "Particle" in k):
            continue
        out.append("%s: %s | %s" % (k, a.get(k), b.get(k)))
    return out


# ---------------------------------------------------------------- state on disk

def load(d):
    p = os.path.join(d, STATE)
    if not os.path.isfile(p):
        raise Bad("%s non esiste: prima `init`" % p)
    with open(p, encoding="utf-8") as f:
        s = json.load(f)
    if s.get("schema") != SCHEMA:
        raise Bad("schema %s, atteso %s" % (s.get("schema"), SCHEMA))
    return s


def save(d, s):
    tmp = os.path.join(d, STATE + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, os.path.join(d, STATE))


def builtin_plan():
    return {"level": scene.LEVEL, "noGlow": scene.LAMPS, "base": scene.BASE, "switches": scene.SWITCHES, "cases": scene.CASES}


def check_plan(plan):
    for k in ("level", "base", "cases"):
        if k not in plan:
            raise Bad("piano: manca `%s`" % k)
    ids = [c.get("id") for c in plan["cases"]]
    if sorted(ids) != IDS:
        raise Bad("piano: servono i dodici casi 01-12, una volta ciascuno; ci sono %s" % ids)
    for c in plan["cases"]:
        for k in ("name", "asked", "look", "camera", "expect"):
            if not c.get(k):
                raise Bad("piano, caso %s: manca `%s`" % (c["id"], k))
        if len(c["camera"]) != 7:
            raise Bad("piano, caso %s: camera = x, y, z, punto guardato x, y, z, campo visivo" % c["id"])
        if not c["expect"].get("b"):
            raise Bad("piano, caso %s: `expect.b` dice che cosa deve dichiarare il player col contributo acceso" % c["id"])
        if c.get("a", {}) == c.get("b", {}):
            raise Bad("piano, caso %s: A e B sono uguali" % c["id"])
        bad = [k for side in ["a", "b", *(c.get("extra") or {})] for k, v in switches_of(plan, c, side).items() if not re.fullmatch(r"NC_[A-Z0-9_]+", k) or v not in (0, 1)]
        if bad:
            raise Bad("piano, caso %s: interruttore %s: nome NC_... e valore 0 o 1" % (c["id"], bad[0]))
        if c["id"] in MOVING and not c.get("series"):
            raise Bad("piano, caso %s: serve anche una sequenza (`series`)" % c["id"])
    return plan


def init(a):
    d = os.path.abspath(a.dir)
    if os.path.exists(os.path.join(d, STATE)) and not a.again:
        raise Bad("%s esiste già (--again per rifare il progetto; i giudizi si perdono)" % os.path.join(d, STATE))
    if not re.fullmatch(r"\d{3,4}x\d{3,4}", a.size):
        raise Bad("--size LARGHEZZAxALTEZZA")
    if bool(a.source) != bool(a.plan):
        raise Bad("--from e --plan vanno insieme: un altro gioco ha il suo livello e i suoi oggetti")
    project = os.path.join(d, "progetto")
    os.makedirs(os.path.join(d, "foto"), exist_ok=True)
    if a.source:
        with open(a.plan, encoding="utf-8") as f:
            plan = check_plan(json.load(f))
        if not os.path.isfile(os.path.join(a.source, *plan["level"].split("/"))):
            raise Bad("il livello %s non è in %s" % (plan["level"], a.source))
        shutil.copytree(a.source, project, ignore=lambda _, names: [n for n in names if n in NOT_COPIED], dirs_exist_ok=True)
        os.makedirs(os.path.join(project, "Content", "Scripts"), exist_ok=True)
    else:
        plan = check_plan(builtin_plan())
        scene.write(project)
        with open(os.path.join(project, "project.ncproject"), "w", encoding="utf-8") as f:
            f.write("return %s\n" % scene.lua({"version": 1, "name": "Verifica rendering", "startupLevel": plan["level"], "pauseMenu": False,
                                              "window": {"width": 1280, "height": 720, "vsync": False},
                                              "graphics": {"api": "opengl", "lighting": "modern", "quality": a.quality, "globalIllumination": "none",
                                                           "reflections": "none"}}))
    with open(os.path.join(project, "main.lua"), "w", encoding="utf-8") as f:
        f.write('require("nc.game").run("%s")\n' % plan["level"])
    s = {"schema": SCHEMA, "size": a.size, "plan": plan, "level_sha256": sha(os.path.join(project, *plan["level"].split("/"))), "engine": {}, "cases": {}}
    save(d, s)
    return {"ok": True, "project": project, "cases": 12, "size": a.size}


def revision(engine):
    try:
        return subprocess.run(["git", "-C", engine, "rev-parse", "--short=12", "HEAD"], capture_output=True, text=True).stdout.strip() or "N/D"
    except OSError:
        return "N/D"


def cost(a_ms, b_ms, software):
    """The price of the contribution, from the frame times of the two runs: median and p95, never one number."""
    if software or len(a_ms) < 60 or len(b_ms) < 60:
        return "N/D"
    p95 = lambda v: sorted(v)[int(0.95 * (len(v) - 1))]
    return {"median_ms": round(statistics.median(b_ms) - statistics.median(a_ms), 3), "p95_ms": round(p95(b_ms) - p95(a_ms), 3), "frames": len(b_ms)}


def repeat(d, row, case, player, plan, photos):
    """A once more, in a run of its own: the noise of a pair already drawn. (A second round inside the same run is not a repeat: the history of
    the antialiasing goes on, and it measured 2.0 where two runs differ by 0.)"""
    if not (row or {}).get("main"):
        raise Bad("%s non ha ancora la coppia: `run --only %s`" % (case["id"], case["id"]))
    first = os.path.join(photos, row["main"]["A"])
    if not os.path.isfile(first) or sha(first) != row["files"]["A"][row["main"]["A"]]:
        raise Bad("%s non è più la foto della prova: `run --only %s`" % (row["main"]["A"], case["id"]))
    cfg = side_config(plan, case, "a", photos, "A2", main_only=True)
    player(cfg)
    name = cfg["shots"][str(cfg["main"])]
    return {"noise": compare(first, os.path.join(photos, name)), "files": dict(row["files"], A2={name: sha(os.path.join(photos, name))}), "main": dict(row["main"], A2=name)}


def run(a):
    d = os.path.abspath(a.dir)
    s = load(d)
    engine = a.engine or os.environ.get("NUCLEON_ROOT") or ""
    project, photos, logs = os.path.join(d, "progetto"), os.path.join(d, "foto"), os.path.join(d, "log")
    os.makedirs(logs, exist_ok=True)
    prefix = shlex.split(a.prefix or os.environ.get("GDS_PLAYER_PREFIX", ""))
    only = [x.strip().zfill(2) for x in a.only.split(",")] if a.only else IDS
    if a.ready:
        s["plan"]["ready"] = a.ready
        save(d, s)
    done, failed = [], []
    for case in (c for c in s["plan"]["cases"] if c["id"] in only):
        cid = case["id"]
        try:
            if a.repeat:
                noise = repeat(d, s["cases"].get(cid), case, lambda cfg: play(engine, project, cfg, s["size"], os.path.join(logs, "%s_A2.txt" % cid), a.timeout, prefix), s["plan"], photos)
                s = load(d)
                s["cases"][cid].update(noise)
                done.append({"id": cid, "diff": s["cases"][cid]["diff"]["mean"], "noise": noise["noise"]["mean"]})
                save(d, s)
                continue
            res = {}
            sides = [("a", "A"), ("b", "B"), ("a", "A2")] + ([] if a.no_extra else [(n, n) for n in (case.get("extra") or {})])
            for side, tag in sides:
                cfg = side_config(s["plan"], case, side, photos, tag, main_only=tag != "B", timed=a.time if tag in "AB" else 0)
                res[tag] = play(engine, project, cfg, s["size"], os.path.join(logs, "%s_%s.txt" % (cid, tag)), a.timeout, prefix)
                res[tag]["files"] = {n: sha(os.path.join(photos, n)) for n in cfg["shots"].values()}
                res[tag]["main"] = cfg["shots"][str(cfg["main"])]
                res[tag]["dump"] = read_dump(os.path.join(photos, cfg["dump"]))
            at = lambda t: os.path.join(photos, res[t]["main"])
            for t in ("A", "B"):
                if spread(at(t)) < 4:
                    raise Bad("%s è quasi di un solo colore: la scena non si vede" % res[t]["main"])
            stats = {t: res[t]["shots"][res[t]["main"]] for t in ("A", "B")}
            row = {"diff": compare(at("A"), at("B"), os.path.join(photos, "%s_diff.png" % cid)), "noise": compare(at("A"), at("A2")),
                   "path": {t.lower(): path_check(expect_of(s["plan"], case, t.lower()), stats[t]) for t in ("A", "B")},
                   "isolation": isolation(case, res["A"]["dump"], res["B"]["dump"])[:12],
                   "stats": {t.lower(): {k: v for k, v in sorted(stats[t].items()) if k in case["expect"].get("a", {}) or k in case["expect"]["b"] or k.startswith("switch:") or
                                         k in ("quality", "renderProfile", "frame", "renderWidth", "renderHeight", "drawCalls", "exposure")} for t in ("A", "B")},
                   "files": dict({t: res[t]["files"] for t in res}, mappa={"%s_diff.png" % cid: sha(os.path.join(photos, "%s_diff.png" % cid))}), "main": {t: res[t]["main"] for t in res},
                   "cost": cost(res["A"]["ms"], res["B"]["ms"], res["B"]["software"])}
            s = load(d)                                                  # drawing takes minutes: what was judged meanwhile must not be lost
            old = s["cases"].get(cid, {})
            if old.get("verdict") and old.get("files") == row["files"]:
                row["verdict"] = old["verdict"]                       # the same pictures keep their judgement, new ones lose it
            s["cases"][cid] = row
            s["engine"] = {"revision": revision(engine), "renderer": res["B"]["renderer"], "software": res["B"]["software"],
                           "quality": stats["B"].get("quality"), "profile": stats["B"].get("renderProfile")}
            trouble = row["path"]["a"] + row["path"]["b"] + (["non isolato: " + row["isolation"][0]] if row["isolation"] else [])
            done.append({"id": cid, "diff": row["diff"]["mean"], "visible": row["diff"]["visible"], "noise": row["noise"]["mean"], **({"attention": trouble} if trouble else {})})
        except Bad as e:
            s = load(d)
            if not a.repeat:                                             # a repeat that failed takes nothing away from the pair
                s["cases"][cid] = {"error": str(e)}
            failed.append({"id": cid, "error": str(e)})
        save(d, s)
    return {"ok": not failed, "done": done, **({"failed": failed} if failed else {}), "next": "guarda ogni immagine in %s, poi `judge`" % photos}


# ---------------------------------------------------------------- judgement, report, completeness

def trouble_of(d, case, row):
    """Why this case cannot be called verified; [] when it can."""
    if not row or row.get("error") or not row.get("main"):            # judged before it was drawn counts as never drawn
        return [(row or {}).get("error") or "mai eseguito: `run --only %s`" % case["id"]]
    out = []
    for tag, files in row["files"].items():
        for n, h in files.items():
            p = os.path.join(d, "foto", n)
            if not os.path.isfile(p):
                out.append("manca la prova %s" % n)
            elif sha(p) != h:
                out.append("%s non è più l'immagine disegnata dal player" % n)
    if out:
        return out
    if row["files"]["A"][row["main"]["A"]] == row["files"]["B"][row["main"]["B"]] or row["diff"]["mean"] == 0:
        out.append("A e B sono la stessa immagine")
    elif row["diff"]["mean"] <= 2 * row["noise"]["mean"] or row["diff"]["share"] < 0.001:
        out.append("A e B differiscono quanto due prove uguali: %.4f contro %.4f di rumore, %.2f%% dei pixel" %
                   (row["diff"]["mean"], row["noise"]["mean"], 100 * row["diff"]["share"]))
    elif row["diff"]["visible"] < SEEN:
        out.append("la differenza si misura ma non si vede: solo il %.1f%% dell'immagine cambia a occhio, ne serve l'%d%%; avvicina la camera o scegli il punto in cui la "
                   "tecnica conta" % (100 * row["diff"]["visible"], 100 * SEEN))
    out += ["percorso diverso dal dichiarato (%s): %s" % (t.upper(), x) for t in ("a", "b") for x in row["path"][t]]
    out += ["non cambia solo il contributo: " + x for x in row["isolation"][:1]]
    if case["id"] in MOVING and len([n for n in row["files"]["B"] if "_f" in n]) < 3:
        out.append("manca la sequenza")
    return out


def judge(a):
    d = os.path.abspath(a.dir)
    s = load(d)
    case = next((c for c in s["plan"]["cases"] if c["id"] == a.id.zfill(2)), None)
    if not case:
        raise Bad("caso %s inesistente" % a.id)
    row = s["cases"].get(case["id"])
    if a.state == "verificato":
        t = trouble_of(d, case, row)
        if t:
            raise Bad("%s non può essere «verificato»: %s" % (case["id"], t[0]))
    if len(a.note.split()) < 6:
        raise Bad("--note: che cosa si vede in A, che cosa in B, almeno una frase")
    if a.state != "verificato" and not a.limit:
        raise Bad("--limit: perché non è «verificato»")
    s["cases"].setdefault(case["id"], {})["verdict"] = {"state": a.state, "note": a.note, "limit": a.limit or "nessuno osservato in questa scena",
                                                        "gap": a.gap or "", "effective": a.effective or "", "by": a.by}
    save(d, s)
    return {"ok": True, "id": case["id"], "state": a.state}


def effective(case, row):
    if row and (row.get("verdict") or {}).get("effective"):
        return row["verdict"]["effective"]
    if not (row or {}).get("stats"):
        return "N/D"
    return ", ".join("%s=%s" % (k, json.dumps(row["stats"]["b"].get(k), ensure_ascii=False)) for k in sorted(case["expect"]["b"]))


def report_rows(s):
    cell = lambda t: re.sub(r"\s+", " ", str(t)).replace("|", "/").strip() or "N/D"
    rows = []
    for case in s["plan"]["cases"]:
        row = s["cases"].get(case["id"]) or {}
        v = row.get("verdict") or {}
        c = row.get("cost", "N/D")
        proof = "N/D"
        if row.get("main"):
            proof = "`foto/%s` · `foto/%s` · mappa `foto/%s_diff.png` · si vede sul %.1f%% dell'immagine, media %.2f/255, rumore %.2f" % (
                row["main"]["A"], row["main"]["B"], case["id"], 100 * row["diff"]["visible"], row["diff"]["mean"], row["noise"]["mean"])
            seq = [n for n in row["files"]["B"] if "_f" in n]
            proof += " · sequenza di %d" % (len(seq) + 1) if seq else ""
        change = []
        for side in ("a", "b"):
            x = case.get(side, {})
            change.append(side.upper() + ": " + (", ".join("%s = %s" % (k, json.dumps(w, ensure_ascii=False)) for part in ("lighting", "materials", "water", "switches")
                                                           for k, w in x.get(part, {}).items()) + ("schizzo forza %s" % x["splash"]["strength"] if x.get("splash") else "") or "spento"))
        shared = {k: w for k, w in switches_of(s["plan"], case, "b").items() if k not in case.get("b", {}).get("switches", {})}
        if shared:
            change.append("in A e B: " + ", ".join("%s = %d" % x for x in sorted(shared.items())))
        rows.append([case["id"], case["name"], "%s, fotogramma %d" % (os.path.basename(s["plan"]["level"]), case.get("main", 0)), "; ".join(change), case["asked"],
                     effective(case, row), proof, v.get("note") or row.get("error") or "N/D",
                     "N/D" if isinstance(c, str) else "%+.2f mediana, %+.2f p95" % (c["median_ms"], c["p95_ms"]), v.get("limit") or "N/D", v.get("gap") or "-",
                     v.get("state") or "non verificato"])
    return [[cell(x) for x in r] for r in rows]


def report(a):
    d = os.path.abspath(a.dir)
    s = load(d)
    rows, e = report_rows(s), s.get("engine") or {}
    states = [r[-1] for r in rows]
    head = ["# Verifica rendering 12", "",
            "Scena `%s` (sha256 %s), %s, clock fisso 1/30 s, camera ed esposizione bloccate. Motore %s, %s, qualità %s, profilo %s." % (
                s["plan"]["level"], s["level_sha256"][:12], s["size"], e.get("revision", "N/D"), e.get("renderer", "N/D"), e.get("quality", "N/D"), e.get("profile", "N/D")),
            "Costo: %s" % ("N/D, la scheda è simulata dal processore e i suoi tempi non dicono niente di una vera." if e.get("software", True) else
                           "differenza B - A del tempo di fotogramma, vsync spento, stesso percorso, dopo il riscaldamento."),
            "Provate %d su 12; %s." % (sum(1 for r in s["cases"].values() if r.get("main")), ", ".join("%s %d" % (x, states.count(x)) for x in STATES)),
            "Tavola: `%s`." % BOARD, "", "| %s |" % " | ".join(COLUMNS), "|%s|" % "|".join("---" for _ in COLUMNS)]
    with open(os.path.join(d, REPORT), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(head + ["| %s |" % " | ".join(r) for r in rows]) + "\n")
    cells = []
    for case, state in zip(s["plan"]["cases"], states):
        row = s["cases"].get(case["id"]) or {}
        m = row.get("main")
        cells.append((case["id"], case["name"], state, case["look"], row["diff"]["visible"] if m else None,
                      [os.path.join(d, "foto", n) for n in (m["A"], m["B"], "%s_diff.png" % case["id"])] if m else None))
    board(cells, os.path.join(d, BOARD))
    return {"ok": True, "report": os.path.join(d, REPORT), "board": os.path.join(d, BOARD), "states": {x: states.count(x) for x in STATES}}


def check(a):
    """Completeness of the report as it is on disk: exactly twelve rows, and every claim stands on what the player drew."""
    d = os.path.abspath(a.dir)
    s = load(d)
    p = os.path.join(d, REPORT)
    if not os.path.isfile(p):
        raise Bad("manca %s: `report`" % REPORT)
    with open(p, encoding="utf-8") as f:
        rows = [[c.strip() for c in l.strip().strip("|").split(" | ")] for l in f if re.match(r"\|\s*\d+\s*\|", l)]
    ids = [r[0] for r in rows]
    if ids != IDS:
        lost = [i for i in IDS if i not in ids]
        raise Bad("servono esattamente dodici righe 01-12: %s" % ("manca %s" % ", ".join(lost) if lost else "trovate %s" % ids))
    problems = []
    for r, fresh in zip(rows, report_rows(s)):
        case = next(c for c in s["plan"]["cases"] if c["id"] == r[0])
        row = s["cases"].get(r[0]) or {}
        if len(r) != len(COLUMNS):
            problems.append("%s: %d colonne invece di %d" % (r[0], len(r), len(COLUMNS)))
        elif r[-1] not in STATES:
            problems.append("%s: stato «%s» sconosciuto" % (r[0], r[-1]))
        elif r != fresh:
            problems.append("%s: la riga non corrisponde alle prove (%s): rifai `report`" % (r[0], next(COLUMNS[i] for i in range(len(r)) if r[i] != fresh[i])))
        elif r[-1] == "verificato":
            problems += ["%s «verificato» senza prova: %s" % (r[0], t) for t in trouble_of(d, case, row)]
            if not (row.get("verdict") or {}).get("note"):
                problems.append("%s «verificato» senza un giudizio di chi ha guardato" % r[0])
        elif r[-1] != "non verificato" and not (row.get("verdict") or {}).get("limit"):
            problems.append("%s «%s» senza il motivo" % (r[0], r[-1]))
    if not os.path.isfile(os.path.join(d, BOARD)):
        problems.append("manca %s" % BOARD)
    if problems:
        raise Bad("%s%s" % (problems[0], " (e altri %d)" % (len(problems) - 1) if len(problems) > 1 else ""))
    return {"ok": True, "rows": 12, "states": {x: [r[-1] for r in rows].count(x) for x in STATES}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", help="where the isolated project, the pictures and the report live")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--size", default="960x540")
    i.add_argument("--quality", default="High")
    i.add_argument("--from", dest="source", metavar="PROJECT")
    i.add_argument("--plan")
    i.add_argument("--again", action="store_true")
    r = sub.add_parser("run")
    r.add_argument("--only")
    r.add_argument("--engine")
    r.add_argument("--no-extra", action="store_true", help="only the pair and its sequence, without the case's extra pictures")
    r.add_argument("--repeat", action="store_true", help="only A once more, to measure the noise of a pair already drawn; its judgement stays")
    r.add_argument("--prefix", help="command put before the player at every single run, for a machine shared by several agents (a queue, nice); also GDS_PLAYER_PREFIX")
    r.add_argument("--time", type=int, default=0, metavar="FRAMES", help="frame times to take after the pictures (300 or more, on a real card)")
    r.add_argument("--timeout", type=int, default=600)
    r.add_argument("--ready", type=int, help="frames before the clock starts, when the models of a game need longer")
    j = sub.add_parser("judge")
    j.add_argument("id")
    j.add_argument("--state", required=True, choices=STATES)
    j.add_argument("--note", required=True)
    j.add_argument("--limit")
    j.add_argument("--gap")
    j.add_argument("--effective")
    j.add_argument("--by", default="agente")
    for n in ("report", "check", "plan"):
        sub.add_parser(n)
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        print(json.dumps(builtin_plan(), ensure_ascii=False, indent=1))
        return 0
    if not a.dir:
        ap.error("--dir")
    if a.cmd == "run" and hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))       # leave through `finally`, so that the player goes too
    try:
        out = {"init": init, "run": run, "judge": judge, "report": report, "check": check}[a.cmd](a)
    except (Bad, OSError, ValueError, KeyError) as e:
        out = {"ok": False, "error": "%s: %s" % (type(e).__name__, e) if not isinstance(e, Bad) else str(e)}
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
