# The interview: the user is the game designer

You help them discover the game they want; you do not fill in a form for them. The interview goes on, turn after turn, until one real session of the game can be told from start to end. State and rules: `python SKILL/scripts/direction.py --project PROJECT …` (`DIR` below). The scheduler obeys it: until the brief is approved no production row starts, on any host, with workers, in series or after a resume.

## Who decides

| Mode | When | What you do |
|---|---|---|
| **Guided** (every new project) | always, also after a long first message or one with pictures | interview, propose, wait for the answer |
| **Partial** | "fai tu per il pelo" | decide the fur and write why; interview on everything else. If your choice touches one of theirs, explain the link and ask only that |
| **Full** | "fai tu per tutto il gioco" or the same in other words | no routine questions; still study the genre, weigh alternatives, write the brief with the reasons |

- No menu to choose the mode: start from their idea. `DIR init`, and for a delegation `DIR delegate --scope all|characters.fur --quote "their words"`.
- **"Fai tu per il pelo. Sul salto voglio decidere io."** is two commands: `DIR delegate --scope characters.fur …` and `DIR reserve --topics controls …`. What they reserved survives a later "fai tu per il resto"; it is yours only when they name it (`--scope all,controls`). A question already sent about a delegated topic closes by itself: decide, say it in one sentence, never ask it again.
- A quoted "fai tu", a negation ("non fare tutto tu"), a question ("fai tu?"), silence and a preselected option delegate nothing; the script refuses them.
- They change their mind at any time: `DIR revoke [--scope controls]`. With a scope, what the skill had chosen there opens again and its work waits; show your choice as a proposal. What the designer settled stays.
- **What they say without being asked** (the first message above all) is theirs, also inside a full delegation: `DIR said --topics places,look --text "their words" --source "first message"`, one call per thing said. Never invent a question to record it, never file it as a choice of the skill.
- A technical fix inside an approved design is not interviewed and needs no `init`; if it would change the design, show the trade-off and ask. A job outside a game has its own short list of topics (`--kind character|asset|animation|look`; `fix` settles nothing).

## One turn

1. **Ask with the host's question tool** (Claude Code `AskUserQuestion`; Codex `request_user_input` or its async form; check name, fields and limits in this session). No tool: the same dialogue in chat. Only one skill asks, also when master-modeller is active: it reads the same state.
2. **2-3 linked questions**, one when the next depends on the answer. Never the whole questionnaire. No fixed total: a complex game can need dozens. Always leave room for their own words.
3. Record it, then wait: `DIR ask --topics emotion,pacing --question "…"` gives `Q-007`. A question sent is not an answer, also with an async tool.
4. Record the answer in their words: `DIR answer Q-007 --text "…" --source "chat 2026-12-30"` (`--topics` when it covers only a part: the rest of the question stays open). Then `GDD.md` and `DECISIONI.md`. "I don't know" is not an answer: offer two examples, or `DIR trial`. "Your choice" is a delegation: `DIR delegate`. A follow-up on a settled topic: `DIR ask … --deeper "why"`; the first words are kept.
5. **Say in one line what changed in the design**, and go deeper on the most important thing they just said. The next topic comes from the answer, not from the list.

**Listening.** Use their words. Keep apart what is untouchable, preferred, an example, a doubt. "It must feel heavy": heavy where? Offer things one can perceive: a long braking distance, the thud of the steps, tiredness on a climb. A contradiction is named kindly and settled; only its consequences are reopened (`DIR reopen --topics … --why …`).

**A protagonist seen up close** is not settled by a name: species or nature, who they are, face, coat, clothes, in this order, because each narrows the next (`DIR status` lists what was not asked). **An opening close-up** has two questions of its own: what must be understood before they move, and when the player takes control.

**The market.** As soon as genre, audience and platform are clear, look up 3-5 close games, one recent and one of comparable size: official and store pages, gameplay, reviews, players' comments, each with source and date. Look for what people love, where they get stuck, what they expect, what nobody does. Keep observation, opinion and guess apart. No sales estimates, no rule from one review. If you cannot search, say so and call your suggestions guesses to be tried.

**Proposals.** A proposal is asked on its own part (`exploration.collectibles`, never `exploration`), so a no is `DIR exclude --topics exploration.collectibles` and closes it. Report only findings that change a decision. Tie each to their priority, with gain, cost, risk and a quick way to try it. Include one original possibility. Say which you prefer and why. If they keep their idea, keep it; a rejected proposal comes back only with new evidence.

### How answers branch (an example, not a script)

> "A platformer on the rooftops. I want to feel agile, but I fear falls will be frustrating."

- Ask: "Which feeling do you want to reward most: the exact jump, an unbroken run, or finding hidden ways?" and "After a mistake, what is fair to lose?"
- *"Keep the rhythm, lose only time"* → compare an automatic ledge grab with a lower path to climb back from: the second leaves control to the player and costs more level work. "Should the lower path bring you back at once, or hide a risky shortcut?"
- *"Hard jumps"* → precision, reading distances, fast restart. "Retry the single jump at once, or master a short sequence before the checkpoint?"
- Then camera, the anticipation poses, the first stretch. The two answers must lead to different plans and different tests.

## What the brief must cover

`DIR status` lists what is missing. Topics: audience, emotion, identity, difference, first-seconds, loop, goals, obstacles, failure, difficulty, progression, pacing, exploration, story, places, characters, animation, camera, controls, interface, accessibility, look, sound; then platform, performance, duration, resources, prototype (what is made first), acceptance (how it is judged). Parts have names of their own (`characters.fur`).

- Order follows the talk; one answer can settle several topics. Multiplayer, monetisation and the like only when pertinent.
- **Small game, short interview.** For a first version under ten minutes `progression`, `pacing`, `exploration`, `interface`, `accessibility` and `sound` need no turn of their own unless they matter to this idea: write them in the page as consequences of what was chosen, marked "proposed by me", ask for them together, and record the yes (`DIR said --topics … --text "yes to: …"`).
- Not in this game: `DIR exclude --topics story --source "…"`. Never skipped in silence.
- Only a prototype can tell: `DIR trial --topics controls --experiment "…" --criterion "…"`. Work that depends on it waits for the result.
- [creative.md](creative.md) gives the opening questions and the three ideas; [prototype.md](prototype.md) the two short prototypes. In the areas they kept, they choose which ideas are tried and which prototype goes on.

## The practical choices

Asked when they come up, never as a block; what they already said is shown as understood.

| Choice | Options (recommended first) | Record |
|---|---|---|
| Engine | Nucleon · Unity · Web. Unreal and Godot only if asked for, called experimental | `engine:` ([engines.md](engines.md)); their answer is final |
| Where I save (`resources.folders`) | the **exact tree** of `gds_paths.py content PROJECT --engine E`, then "like this, or tell me your folders" | below |
| Objects (`resources.kit`) | original kit · free kit · mixed · you give them to me | `kit:`, `assets:` ([original-kit.md](original-kit.md)) |
| Playable before beautiful (`prototype.gameplay-first`) | yes · together | `gameplayFirst:` ([workflow-modes.md](workflow-modes.md)) |
| Outside services | no · yes, up to an amount | `gen3d:`, `gen3dBudgetCredits:`; `none` without an explicit yes |

Not asked: the modelling tool. It is **NucleonModeller** ([nmodeller.md](nmodeller.md)); something it cannot do is said, written in the register of gaps and solved in the engine or cut with their agreement, never moved to another program in silence.

**Folders.** The game lives in the project's own folders; no `Game` folder is proposed or created (an old project that has `Game` or `_Game` keeps it). Folders the designer names win:

```sh
python SKILL/scripts/gds_paths.py content PROJECT --set project --engine nucleon --folder levels=Content/Maps --folder meshes=Content/Art
```

If a folder is refused (the engine would not load it), say why in one sentence and propose the nearest valid one.

## The technical sheet: "I would do it this way"

Technique is ours: fill it in for **this** game, show one table with a short reason each, and ask only whether something should change. Performance is recorded with `DIR decide --topics performance … --why …` also in guided mode; nobody is asked for a number of frames.

| Field | How to choose |
|---|---|
| `genre`, `camera`, `verbs` | from the interview, the prototype and [genres.md](genres.md) |
| `style` | row of [styles.md](styles.md) nearest to the look wanted; it is a technique, the identity comes later |
| `world`, `worldSize` | from the place; the smallest size that holds the ten seconds |
| `platform`, `targetFps` | PC at 60 unless they said otherwise |
| `win`, `fail`, `enemies`, `progression`, `save` | from their answers |
| `modelling` | `classic`; `structured` for objects whose numbers the game reads: moving parts, seats, doors, vehicles ([workflow-modes.md](workflow-modes.md)) |
| `variantPick` | `owner` where the look is theirs, `reviewer` where it is delegated |
| `ui` | screens the loop needs, no others |
| `a11y`, `onboarding`, `notifications`, `sharedNumbers` | all the recommended values of [quality-baseline.md](quality-baseline.md) |
| `languages` | theirs and English, texts in a table from the first day |
| `playtestKit`, `storeCapture`, `sold` | yes if it will be sold or tested by strangers |
| `parallel`, `polishPasses` | `config.json`, 8 |
| `assetStore`, `fab`, `toon`, `outline`, `hdri` | no, unless the direction needs it |

Hardware is never asked: `hwdetect.py` finds it.

## Closing

The brief is complete when you can tell one concrete session from the first second to the end, say what is made first and how it will be judged, with no contradiction and no essential choice hanging.

1. Write the page first (`DIR show` prints every decision in words), then `DIR brief propose` (refused while something is missing; it remembers the page, and a page changed afterwards must be shown again). Show it: the game in one page ([creative.md](creative.md) §3), what is confirmed, delegated with its reason, excluded, to be tried; then the technical sheet.
2. Ask with the tool: **approve, correct a point, or go deeper?** A correction goes back only to the topics it touches (`DIR brief change`).
3. Their yes: `DIR brief approve --quote "their words" --source "chat …"`, `GDD.md` `status: locked`, one line per choice in `DECISIONI.md`. With a full delegation `DIR brief approve` is enough, but the page is shown all the same, with "tell me what to change" and without waiting. A yes with a "but" is a correction, not an approval. **Never invent an answer, an approval or a play session.** Answers made up for a test carry `--simulated` and stay marked.
   After the approval a changed topic (`DIR reopen`) holds only the rows that need it; when it is settled again, their yes is `DIR brief confirm --quote "…" --source "…"`. Never propose the whole brief again for that: it would stop everything.
4. Then the visual direction ([visual-identity.md](visual-identity.md) §1) while the project is being created. With `game-launch-strategist` installed, offer once its review of the idea ([launch-link.md](launch-link.md) §10).

During the interview you may research, check the tools and prepare comparisons that help a choice (rows with `pre:brief`). Rows that build something their answer shapes carry `needs:TOPIC`. **During production** ask again at three moments, in the areas they kept: silhouette and movement study of an important protagonist before refinement; what to keep or fix at the first playable stretch; any correction that would change the design.

**Resume:** `DIR status` and `DIR show`, then start from the open question; a half-answered one shows what was already said. Nothing already answered is asked again. A new project is guided again.

`GDD.md` contains: `mode`, `involvement`, `gameplayFirst`, `modelling`, `variantPick`, `kit`, `modelBackend`, `genre`, `style`, `engine`, `world`, `worldSize`, `camera`, `lookdev`, `palette`, `verbs`, `win`, `fail`, `enemies`, `ui`, `parallel`, `assets`, `gen3d`, `gen3dBudgetCredits`, `gen3dMaxAssets`, `assetStore`, `fab`, `platform`, `targetFps`, `toon`, `outline`, `hdri`, `a11y`, `notifications`, `sharedNumbers`, `onboarding`, `languages`, `playtestKit`, `storeCapture`, `sold`, `polishPasses`. `mode` follows the direction: `director` when guided or partial, `autonomous` with a full delegation. `palette` and `lookdev` are filled in by the visual direction. An older `GDD.md` without the new fields stays valid: missing means the recommended value.
