# GDD Interview — thorough, adaptive, in blocks

**The interview is where quality is decided.** Every later worker reads only `GDD.md`: anything vague here becomes a guess later (cubes, wrong camera, wrong mood). So:

- **Ask a lot.** Group questions in blocks of 5-10 so the user answers in few turns, but never skip a topic because it "seems obvious".
- **Adaptive.** If the user's pitch already answers something, show it as *inferred* for confirmation instead of asking again. If an answer is vague ("un gioco figo", "normale"), ask a follow-up with 2-4 concrete options and a recommendation.
- **Offer defaults.** Every question has a recommended answer; "ok consigliati" locks the defaults for a whole block.
- **Follow-ups are mandatory when**: the genre is unknown, the style is ambiguous (toon vs low-poly vs realistic), the world type is unclear, the win/fail is missing, or the scope is bigger than a slice.
- Write answers to `GDD.md` as you go (`status: draft`). No engine, Blender, Voxel or UI work until `status: locked`.
- **Ask in one turn per block** (the whole block at once, defaults shown): the user answers 5-10 questions per message, the interview is 4-6 turns, not 30.

## Q0 — Engine and content folder (always the very first questions, the user decides)

0. **Engine**: `nucleon` (proposed FIRST: the skill's default engine, owner decision 2026-11-30) | `unity` | `unreal` | `godot` | `web` (Babylon.js + Rust/WebAssembly, [web-loop.md](web-loop.md)) ([engines.md](engines.md)). Say in one line each what it means for *this* pitch (facts, not a pick); `config.json` `engines.preferred` only orders the others. The answer is final: style, genre and hardware never change it; a known limit is said once and the user decides. Write `engine:` to `GDD.md` and `DECISIONI.md` at once.
0b. **Content folder** (MANDATORY, every engine, same turn as Q0): "(a) I work directly in your project's existing folders (no `Game` folder: I adapt to the folders you already have, or lay out the standard ones there if it is empty), or (b) I create my own `Game` folder (Nucleon `Content/Game`, Unity `Assets/Game`, Unreal `Content/Game`, Godot `res://Game`) for everything I make?" An old project with a `_Game` folder gets (b) proposed with **(c) keep `_Game`** as an extra option. Record it at once: `python SKILL/scripts/gds_paths.py content PROJECT --set project|game|legacy --engine <Q0>` (writes `.gds/project.json` `contentRoot` + `layout`; [project-attach.md](project-attach.md) "content root") and a line in `DECISIONI.md`. Asked at every `/game`; at `/resumegame` only when `gds_paths.py content PROJECT` answers `"ask": true`. Before the project folder exists, ask it anyway and record it in the project phase.
0c. **Mode** (EVERY project, same turn as Q0; the recommended answer first): `autonomous` (**recommended**: today's continuous, parallel flow; it shows things at the gates) | `director` (you approve every visible step: shapes, look, movement, fun; work that does not wait for an answer keeps running). Say what each means for *this* pitch. Details: [workflow-modes.md](workflow-modes.md).
0d. **Gameplay first** (EVERY project, same turn): `yes` (**recommended**: the first playable stretch uses rough shapes only; no advanced model enters the game until that stretch is fun; art may be prepared in parallel but is not integrated before the gate; at EVERY fun gate I ask whether you play it or I playtest it with a focus group) | `no` (art and gameplay advance together, as before).
Record 0c and 0d at once: `GDD.md` (`mode:`, `gameplayFirst:`), a line each in `DECISIONI.md`, `python SKILL/scripts/gds_paths.py workflow PROJECT --mode … --gameplay-first …`.

## Block A — The game

1. **One-liner + references**: premise in one sentence + 2-3 named reference games (and *what* to take from each: feel, look, loop).
2. **Genre** (row of [genres.md](genres.md)); hybrid → primary + secondary.
3. **Core loop (30 s)** and **session loop (10 min)**: what the player repeats; what makes a session end well.
4. **Player verbs** (short list: move, jump, interact, attack, dash, build...). For each: key/button and how it should *feel* (snappy, heavy, floaty).
5. **Win / fail** conditions and what happens after (retry, checkpoint, run over).
6. **Slice scope**: 1 world/level, 1 enemy or obstacle type, 1 clear objective, expected play time (5-15 min).
7. **Progression in the slice**: none | upgrades | inventory/crafting | XP. Save/load needed?
8. **Enemies / NPCs**: types, behaviour (patrol, chase, ranged, stealth), count on screen. Dialogue?

## Block B — Look & world

9. **Style** (row of [styles.md](styles.md)): `lowpoly` | `toon` | `stylized` | `voxel` | `realistic` | `2d-pixel`. Show 1 reference image per option if the user hesitates. The style never changes the engine chosen at Q0 ([engines.md](engines.md) "Style is independent of the engine").
10. **World type** (decides the build phase, [world-gen.md](world-gen.md) + [environments.md](environments.md)): open terrain | island | village/town | city streets | dungeon | cave | interior | space/sci-fi base | voxel world | arena | 2D levels. Size (small 100 m / medium 300 m / large 500 m+) and **one landmark** the player can navigate by.
11. **Mood & time of day** → lookdev preset ([lookdev.md](lookdev.md)): day, sunset, night, torch-lit, overcast, pastel, sci-fi cold; weather (fog, rain, snow) if any (Nucleon: the engine's weather system, `ncli weather`, [nucleon-loop.md](nucleon-loop.md) §5).
12. **Palette**: 4-6 hex colours + 1 dominant material (wood, stone, metal, plastic, neon). Offer 3 palettes if the user has none.
13. **Camera**: first-person | third-person | top-down | isometric | side (2D). FOV/distance feel.

## Block C — Presentation

14. **UI screens** (built with designer, the user picks among 3-4 variants for EACH screen): Main Menu, HUD (vitals, objective text, prompt `[E]`, minimap?), Pause, Game Over / Victory, plus inventory/crafting/dialogue if the loop needs them. Tone of UI (diegetic, minimal, chunky, elegant).
    **Route for the variants** (ask only when an image-generation tool is reachable: Canva `generate-image` and other claude.ai connectors are often deferred, so run ToolSearch `generate-image` first; none → `direct` without asking): `concept` (**image-first for EVERY screen**: concept images from designer's detailed per-screen prompts, one image per direction — and for per-role screens such as a HUD of 3-4 roles, a separate round per role with 3-4 directions each, never all roles in one image — shown in Variant Studio as **image-only** rounds; only the chosen image is rebuilt in HTML, then transpiled) | `direct` (HTML variants from the prompts, the usual way) | `both` (concept for Main Menu/HUD, direct for the rest). If the owner says to use the image tool (e.g. "usa Canva"), that means `concept` for **all** screens: no HTML variants before the image pick. May use credits of that service. → `ui-route` in the GDD and DECISIONI.md.
15. **Audio**: ambience loop, music mood (calm, tense, epic), SFX for each verb; voice lines no/yes (TTS).
16. **Game feel extras**: hit-stop, camera shake, particles on every action, screen effects (vignette on damage). Default: yes to all, subtle.

## Block D — Production (mandatory, decides tools and cost)

17. **Tool stack** ([tool-stack.md](tool-stack.md)) for the engine of Q0: confirm the stack table once; no renegotiation per prop.
18. **Parallelism** (default from `config.json` `parallel.maxWorkers`, 6): how many workers at once on this machine (RAM/CPU; the editor itself is always one driver at a time). The run is always continuous: workers chain without stopping, memory on disk ([workers.md](workers.md) "Scheduler").
19. **Who makes the 3D assets**: `agent-full` | `user-provided` (agent writes `art/ASSET_MANIFEST.md`) | `hybrid`.
19b. **3D model backend** (only when Q19 is `agent-full` or `hybrid`; the owner chooses, say what each means for *this* pitch): `blender` (headless procedural scripts, today's default: [hero-procedural.md](hero-procedural.md)) | `nmodeller` (the headless `nmodeller` CLI: stateful sessions, native Nucleon export `.ncactor/.ncinterior/.ncmat` and `--profile nucleon`, `check-glb`: [nmodeller.md](nmodeller.md)) | `auto` (**recommended**: per asset, by the capability matrix: NModeller for rigid hero props, kits and characters of a body it can sculpt/rig, Blender where NModeller lacks the feature: hair strands, cloth simulation, IK, shape keys, cinematic renders). The answer is final like Q0; a known gap of the chosen tool is said once and the owner decides. Hero assets, characters, reference matches, a chosen art style and modular kits go through the **master-modeller** skill whenever it is installed ([nmodeller.md](nmodeller.md) "Quando si carica master-modeller"). Record it at once: `modelBackend:` in `GDD.md`, `models:` in `## Tool stack`, a line in `DECISIONI.md`, and `python SKILL/scripts/gds_paths.py backend PROJECT --set blender|nmodeller|auto` (`.gds/project.json`). Asked at every `/game`; at `/resumegame` only when `gds_paths.py backend PROJECT` answers `"ask": true`.
19c. **Modelling** (EVERY project; asked with Q19b): `structured` (**recommended** when there are important assets: hero, vehicles, buildings, weapons, characters; each goes through job and calculation, a design as data in Python with tests and origin labels, a real reference, dimensioned 2D drawings by script, 2D variants, the 3D built by script from the design, then materials and engine; minor props stay classic) | `classic` (today's simpler route for every asset). Works with either backend of Q19b ([structured-assets.md](structured-assets.md); modelling detail in master-modeller's `references/techniques/structured-design.md`). Record: `GDD.md` `modelling:`, and a `DECISIONI.md` line that contains exactly `route: structured` or `route: classic` (master-modeller reads it), plus `gds_paths.py workflow PROJECT --modelling …`.
19d. **2D variants of important assets** (only when 19c is `structured`; forced to `owner` when Q0c is `director`): `reviewer` (**recommended**: three variants by the concept designer, a blind reviewer picks one) | `owner` (you pick from a gallery, in the one grouped question). Record `variantPick:` and `gds_paths.py workflow PROJECT --variant-pick …`.
20. **Generative 3D tier + budget** ([gen3d.md](gen3d.md)): `none` (default) | `local` (Modly; offered only when the detected hardware is eligible, see Hardware below) | `meshy` | `tripo` | `hyper3d`; `gen3dBudgetCredits`, `gen3dMaxAssets`.
21. **Asset sources**: Asset Store free packs yes/no (Synty Starter, Cartoon FX Free); Fab/Megascans (`fab.enabled`, realistic only); user's own library path.
22. **Target platform & performance**: PC only | + WebGL | + mobile; target FPS (60 default).
23. **Look extras**: toon shader yes/no, outline yes/no, HDRI sky name or none, post intensity (subtle / strong).

**Hardware is never a question.** The owner does not want to be asked for the graphics card. The skill detects GPU + VRAM itself, once (`scripts/hwdetect.py`, run by the doctor; Windows and Linux; cached outside the skill), and uses it silently in two places only: whether `local` gen3d may be offered (Q20) and the quality/look defaults ([styles.md](styles.md) "Hardware gate"). It is not a GDD field. An older GDD that still has `gpu:` / `vram:` stays valid and those values override the detection. Measuring the real frame time stays mandatory ([playtest.md](playtest.md) "Budget di performance").

## Block E — Quality baseline (asked, with recommended defaults)

Detail and the "why" of each item: [quality-baseline.md](quality-baseline.md). Ask the whole block in one turn; "ok consigliati" takes every default. Tell the user first, as a statement (not a question): *"Always included: key remapping (keyboard + pad, restore defaults), text size, reduced motion, scene fades ≤ 0.5 s that can be skipped, hover/focus on every button."* Every "no" below goes into `DECISIONI.md` and is not proposed again.

24. **Accessibility extras** — which of these? High contrast · One-hand preset · Colour-blind symbols (icon next to every colour state) · Hold/toggle for held inputs · Relax/assist mode (e.g. no fail timer). *Recommended: all five; one-hand only if the core verb needs both hands at once; relax mode for skill-heavy or timed games.* Follow-up if relax = yes: what does it remove (timer, fail, damage)?
25. **Notifications** — short (icon + 2-3 words; full sentence only the first time) and one at a time? *Recommended: yes + yes.* Alternative: full sentences always (story-heavy games).
26. **Shared numbers** — numbers shown on several screens (score, money, quota): one source of truth + an automatic consistency check? *Recommended: yes* (cheap now, painful later).
27. **Onboarding** — (a) tutorial of ≤ 4 steps on the core verb, (b) first-time hints at the first real occasion, (c) dense screens (shop, upgrades, inventory) that reveal items gradually. *Recommended: a + b + c.* Follow-up: which verb is the tutorial about, and which verb must stay available from the start?
28. **Languages** — how many and which, at the slice/beta? *Recommended: EN + your language now, string table ready for more; 8+ (EN, ES, FR, DE, PT-BR, RU, ZH, JA, + AR/KO) if selling worldwide on Steam.* Any CJK or Arabic → font fallback + RTL tasks are added. Strings are never hard-coded either way.
29. **Playtest kit** — opt-in local telemetry CSV per level, a demo/fresh-profile build that never touches your saves, a tester README with 10 questions? *Recommended: yes to all three* when real testers are planned. Follow-up: how will testers send files back (email, Discord, form)?
30. **Store capture** — will the game be sold or shown on a store page? If yes: an Editor-only capture tool (HUD full / minimal / none, prompts hidden, fixed seeds, store-size screenshots + GIF frames). *Recommended: yes if sold; no for a jam/private prototype.*

After the lock, if `game-launch-strategist` is installed: offer the **idea and GDD review** once ([launch-link.md](launch-link.md) §10). Offered, not forced. It asks the owner how much the GDD may change (touch-ups / structure / everything open) and what is untouchable, then judges the idea with real market data and proposes changes up to that level, radical ones included when allowed. Accepted proposals: the parent applies them to `GDD.md` (status back to `draft`, recap of the changes only, owner's ok, `locked` again), one `DECISIONI.md` row each with `fonte: launch/gdd-review.md P-GDD-n`, then the project phase.

## Lock

- Recap as a table: **Declared** vs **Inferred** (inferred rows in bold so the user can correct them). Block E rows show the ESSENTIAL items as "always". **Pending user choices are collected here too**: anything later phases would stop for (asset manifest, Asset Store packs) is asked now, so the run after the lock needs the user only for the UI variant picks.
- For `user-provided`/`hybrid`: preview the asset manifest.
- Correction → update and show the recap again. Approved → `status: locked`, then the project phase.

`GDD.md` must contain: `mode`, `gameplayFirst`, `modelling`, `variantPick`, `genre`, `style`, `engine`, `world`, `worldSize`, `camera`, `lookdev`, `palette`, `verbs`, `win`, `fail`, `enemies`, `ui`, `parallel`, `assets`, `gen3d`, `gen3dBudgetCredits`, `gen3dMaxAssets`, `assetStore`, `fab`, `platform`, `toon`, `outline`, `hdri`, `a11y`, `notifications`, `sharedNumbers`, `onboarding`, `languages`, `playtestKit`, `storeCapture`, `sold`.

At lock the parent writes every owner choice that closes a topic (languages, platforms, Block E "no"s, style) into `DECISIONI.md` with the date.
