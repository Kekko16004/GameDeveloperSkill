# The interview: long on the game, short on the machinery

Two parts, with the prototypes in between. The owner answers about the game; you answer about the technique and they confirm.

| When | What | Turns |
|---|---|---|
| Before anything | **Creative interview** and three ideas: [creative.md](creative.md) §1-2 | 2-4 |
| Then | Two prototypes, the choice: [prototype.md](prototype.md) | 1 |
| Now | **The world** (below) | 1-2 |
| Now | **The decisions of the owner** (below) | 1 |
| Now | **The technical sheet**, already filled in | 1 |

Rules: one message per block; every question has 2-4 concrete options drawn from this game and a recommended one; what the owner already said is shown as understood, not asked again; a vague answer gets one follow-up with examples. Ask with the client's question tool when it exists. Write `GDD.md` as you go with `status: draft`.

## The world

1. **The place**: where the slice happens, in one sentence a painter could use. One landmark visible from almost everywhere.
2. **Who the player is**: body, clothes, how they move, what they carry. Seen or not (first person)?
3. **Who or what opposes them**: 1-2 types; what each one *wants*, how the player reads it before it acts.
4. **How it starts, how it ends**: the first ten seconds, the win, the loss, what happens after.
5. **The verbs** (max 4) from the prototype, with the word for how each one feels.
6. **Light and weather**: hour, mood, what is hidden in the dark.
7. **Sound**: what the place sounds like when nobody moves; music present, rare or none; voices.
8. **Words**: how much text, who speaks, which tone. Languages at release.
9. **For whom**: who would love it, how long a session lasts, where they play.

## The decisions of the owner

All in one message. Recommended first.

| # | Question | Options | Record |
|---|---|---|---|
| D1 | How much do you want to be involved? | key moments · every visible step · almost nothing | `involvement: key\|all\|low`; `mode: autonomous` for key and low, `director` for all |
| D2 | Engine | Nucleon · Unity · Web (opens in a browser). Unreal and Godot only if asked for, called experimental | `engine:` ([engines.md](engines.md)); say in one line what each means for this game; their answer is final |
| D3 | Where do I save? | show the **exact tree** from `gds_paths.py content PROJECT --engine E`, then "like this, or tell me your folders" | see below |
| D4 | Who makes the objects? | original kit · free kit · mixed · you give them to me | `kit:`, `assets:` ([original-kit.md](original-kit.md)) |
| D5 | Which tool makes them? | automatic · NModeller · Blender | `modelBackend:` with `gds_paths.py backend PROJECT --set …` ([nmodeller.md](nmodeller.md)). Not asked for a free kit without important models |
| D6 | Playable before beautiful? | yes · together | `gameplayFirst:` ([workflow-modes.md](workflow-modes.md)) |
| D7 | Can I spend on outside services? | no · yes, up to an amount | `gen3d:`, `gen3dBudgetCredits:`; `none` without an explicit yes |

**D3 in detail.** The game always lives in the project's own folders. There is no question about a `Game` folder and none is created; only an old project that already has `Game` or `_Game` may keep it (`"ask": true`). Folders named by the owner win:

```sh
python SKILL/scripts/gds_paths.py content PROJECT --set project --engine nucleon --folder levels=Content/Maps --folder meshes=Content/Art
```

If a folder is refused (the engine would not load it), say why in one sentence and propose the nearest valid one.

## The technical sheet: "I would do it this way"

Do not ask these one by one. Fill them all in for **this** game, show one table with a reason of few words, and ask only: *"All right, or do you want to change something?"*

| Field | How to choose |
|---|---|
| `genre`, `camera`, `verbs` | from the prototype and [genres.md](genres.md) |
| `style` | row of [styles.md](styles.md) nearest to the look wanted; it is a technique, the identity comes later |
| `world`, `worldSize` | from the place; the smallest size that holds the ten seconds |
| `platform`, `targetFps` | PC at 60 unless the owner said otherwise |
| `win`, `fail`, `enemies`, `progression`, `save` | from the world block |
| `modelling` | `classic`; `structured` for objects whose numbers the game reads: moving parts, seats, doors, vehicles ([workflow-modes.md](workflow-modes.md)) |
| `variantPick` | `owner` with involvement `all`, else `reviewer` |
| `ui` | screens the loop needs, no others |
| `a11y`, `onboarding`, `notifications`, `sharedNumbers` | all the recommended values of [quality-baseline.md](quality-baseline.md) |
| `languages` | the owner's and English, texts in a table from the first day |
| `playtestKit`, `storeCapture`, `sold` | yes if it will be sold or tested by strangers |
| `parallel`, `polishPasses` | `config.json`, 8 |
| `assetStore`, `fab`, `toon`, `outline`, `hdri` | no, unless the direction needs it |

Hardware is never asked: `hwdetect.py` finds it.

## Lock

1. One page to confirm: the game in one page ([creative.md](creative.md) §3), the decisions, the technical sheet. What you decided alone is marked `(provisional)`.
2. Corrections → show only what changed. Approval → `status: locked`; every choice becomes a line in `DECISIONI.md`.
3. Right after: the visual direction ([visual-identity.md](visual-identity.md) §1), while the project is being created.
4. With `game-launch-strategist` installed, offer once the review of the idea with market data ([launch-link.md](launch-link.md) §10).

No engine, model or interface work before the lock; the prototypes are the only exception.

`GDD.md` contains: `mode`, `involvement`, `gameplayFirst`, `modelling`, `variantPick`, `kit`, `modelBackend`, `genre`, `style`, `engine`, `world`, `worldSize`, `camera`, `lookdev`, `palette`, `verbs`, `win`, `fail`, `enemies`, `ui`, `parallel`, `assets`, `gen3d`, `gen3dBudgetCredits`, `gen3dMaxAssets`, `assetStore`, `fab`, `platform`, `targetFps`, `toon`, `outline`, `hdri`, `a11y`, `notifications`, `sharedNumbers`, `onboarding`, `languages`, `playtestKit`, `storeCapture`, `sold`, `polishPasses`. `palette` and `lookdev` are filled in by the visual direction. An older `GDD.md` without the new fields stays valid: missing means the recommended value, and `involvement` follows `mode`.
