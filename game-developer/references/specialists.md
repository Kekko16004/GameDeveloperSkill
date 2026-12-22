# Game specialists: who does which task

The parent assigns every task of `GAME_TASKS.md` to ONE agent: a game specialist when one matches the phase, else `general-purpose`. The definitions live in `SKILL/agents/gd-*.md` (frontmatter `name`, `description`, `model`, then role, before you start, how you work, contract, deliverables) and are installed into the game project at `/game` (after the project worker) and at every `/resumegame`:

```
python SKILL/scripts/install_agents.py --project PROJECT          # copies agents/gd-*.md to PROJECT/.claude/agents/, {{SKILL}} -> this skill folder
python SKILL/scripts/install_agents.py --project PROJECT --check  # exit 1 when one is missing or out of date
```

A file the owner edited in the project is never overwritten (`--force` to replace it; the hashes are in `.claude/agents/.game-developer-agents.json`). Hosts without project agents (Kilo, OpenCode, Codex): the parent pastes the agent file's body after the contract of the prompt; same contract, same gates.

## Roster

| Agent (`subagent_type`) | Model | Phases | Writes (OWNS, typical) | Gate it must write |
|---|---|---|---|---|
| `gd-level-designer` | sonnet | greybox, world-gen, level-build, village, world-assembly, full-game | specs, its level / sublevel file, build + lint JSON | `.gds/gates/<NN>-<phase>-<name>.md`: `build:`, `lint:` (`.gds/lint/scene-lint-<level>.json`), `level:`, `scene:`, `perf:` when playable |
| `gd-gameplay-programmer` | sonnet | prototype, systems, feel-baseline, baseline items in code (input, saves, loc hooks), code fixes of iterate-gate | scripts + tests, gameplay data | `.gds/gates/<NN>-systems-<verb>.md`: `tests:`, `lua-check:`, `feel:`, `repro:`, `saves:` |
| `gd-game-ui` | sonnet | ui (tokens, variants over a real picture, build), ui-quality baseline | `.gds/ui/mocks/<screen>/`, the screen in `UI/` (NUI) or the engine UI, its Lua glue | `.gds/gates/<NN>-ui-<screen>.md`: picked variant, `web_ui:`, Play shots, focus / pad, text fit, orphans |
| `gd-audio` | sonnet | audio fetch and mix, juice (audio) | `<audio>/**`, `audio.lua`, emitters of the levels named, ledger rows | `.gds/gates/<NN>-audio-<name>.md`: sound list + licences, loudness, mix table, emitter warnings |
| `gd-character-artist` | opus | characters, hero characters (custom ones: [nmodeller.md](nmodeller.md) when D5 is `nmodeller`/`auto`) | character models, actors, animation graphs, materials, AI data named | `.gds/gates/<NN>-characters-<name>.md`: import, `animation_state`, height, walk shots, frames read |
| `gd-lookdev-lighting` | sonnet | lookdev, juice (VFX), art-review fix lists | `.gds/art/look/<name>.json`, persistent level lighting / weather (under its lock), materials, post volumes, VFX | `.gds/gates/<NN>-lookdev-<name>.md`: `applied:`, profile, before/after shots, `perf:` before -> after |
| `gd-qa-performance` | sonnet | playtest (three bots), polish (one pass at a time), playthrough, checkpoint, perf / optimization tasks, every engine bug | `.gds/perf/*.perf.json`, `.gds/captures/perf/*.ncprof`, playtest gates, `test_bug_*`, inbox files | `perf:` (profiler gate), `advisor:`, `toggles_differ:`, `playthrough:`, `repro:`, `engine_issues:` |
| `gd-concept-designer` | opus | visual-identity (three directions, `IDENTITY.md`); asset-variants (structured assets only): 3-4 dimensioned 2D versions of one important asset | `.gds/art/identity/**`, `.gds/art/IDENTITY.md`, `.gds/art/variants/<thing>/**` | `.gds/gates/03-identity.md`; `.gds/gates/<NN>-variants-<thing>.md`: page, photos looked at, versions, recommendation, missing measures; [visual-identity.md](visual-identity.md), [structured-assets.md](structured-assets.md) |
| `gd-kit-modeller` | opus | kit-build (the game's own kit), hero-asset | scripts in `Tools/`, pieces under `<meshes>`, ledger rows | `.gds/gates/07-kit-<step>.md`, `07-hero-<ID>.md`: script, `check_glb`, joints, pictures; [original-kit.md](original-kit.md) |
| `gd-reviewer` | sonnet | review (the independent check of every polish pass; checkpoint before art-review / playtest / slice, end of an iterate-gate) and variant-pick (structured assets, `variantPick: reviewer`): blind, read-only, no editor | `.gds/reviews/<name>.md` only | the review file: `reviewed:`, findings (file:line, failing case, certainty), `not_checked:`, counts; [review.md](review.md) |
| `general-purpose` | parent's | project, task-decomposition, kit-fetch, building-gen, import-art, art-review (independent judge), design-review, slice, gdd helpers | as the phase file says | as [gates.md](gates.md) says |

**Model tier by harness** (the `model:` of the agent files is the Claude Code name of the tier, not a fixed model): models, designs, drawings and the detail critic use the strong tiers (Claude Code: Opus or Sonnet; Codex: Astra or Sol; others: Sonnet or Sol, ask if unsure); the smallest tier (Haiku, Luna, Terra) only does mechanical steps ([asset-contract.md](asset-contract.md) "Accettazione").

Art review stays with a worker that did not make the art (a `general-purpose` judge). The Nucleon engine team has its own `nc-*` specialists in the engine repository: game workers never use them and never edit the engine; engine work goes through the inbox ([nucleon/core.md](nucleon/core.md) §12).

## How the parent assigns

1. `tasks.py ready --json` gives each ready task with `track`, `ed` (uses an editor), `agent` and `level` (from the `Note` tokens `agent:<name>` and `lvl:<level>`; task-decomposition writes them).
2. No `agent:` token: take the row of the phase above. Two specialists for one task (a level with its audio): split it in two tasks with disjoint OWNS.
3. The prompt is the usual one ([workers.md](workers.md): context lines + contract + the phase file); the agent file adds the role and the contract table, it never replaces the brief. `subagent_type` = the agent name, background, all ready tasks in one message.
4. Editor tasks (`ed: sì`): at most one live task per `lvl:` and at most N editor tasks at once (N = `hwdetect.py --editors`, Nucleon only; other engines 1). File-only tasks are unlimited up to `parallel.maxWorkers`.

## Rules every game specialist follows

- The contract of [workers.md](workers.md) (DECISIONI first, OWNS only, DO / DO NOT, PROGRESS, fixed report, the Stato column of `GAME_TASKS.md` is never touched).
- Evidence on disk or it did not happen: every claim in the gate has a path; screenshots and animation frames are read and described in one line.
- Numbers with their conditions: frame times with resolution, upscaler, vsync and the toggles that differ; an estimate says it is one.
- Engine bugs: a repro, then the inbox file, then its path in `engine_issues:`; never a silent workaround, never an engine patch from a game task.
- One level per editor, one editor per task, own `--pref-dir`, hidden desktop, locks per run ([nucleon/core.md](nucleon/core.md) §11).
