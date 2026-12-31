# The interview: the user is the game designer

Help them discover their game; do not fill in a form for them. Go on, turn after turn, until one real session can be told from start to end. State and rules: `python SKILL/scripts/direction.py --project PROJECT …` (`DIR` below). The scheduler obeys it: no production row starts before the brief is approved. A refusal of `DIR` says what to do instead.

## Who decides

- **Guided**: every new project, also after a long first message or one with pictures. `DIR init`; no menu of modes, start from their idea.
- **Partial**, "fai tu per il pelo": `DIR delegate --scope characters.fur --quote "their words"`, decide that and write why (`DIR decide`); interview on the rest. If your choice touches one of theirs, explain the link and ask only that.
- **Full**, "fai tu per tutto il gioco": `--scope all`. No routine questions; still study the genre, weigh alternatives, write the brief with the reasons.
- "Fai tu per il pelo. Sul salto voglio decidere io." is two commands: `delegate`, and `DIR reserve --topics controls.jump --quote …` (only the part they named), which survives any wider "fai tu".
- A quote, a negation, a question, silence or a preselected option delegate nothing. They can take a part back at any time: `DIR revoke --scope controls`; your choice there becomes a proposal.
- **What they say unasked**, the first message above all, is theirs also inside a delegation: `DIR said --topics places.rooftops --text "playable on the rooftops" --source "first message"`, one call per thing. Record on the part what is said only in part ("expressive up close" is `characters.face`): the topic stays open. Never invent a question to record it.
- A technical fix inside an approved design needs no interview and no `init`; if it changes the design, ask. A job outside a game: `init --kind character|asset|animation|look`.

## One turn

1. **Ask with the host's question tool** (Claude Code `AskUserQuestion`; Codex `request_user_input`; check it in this session), else in chat. Only one skill asks: master-modeller reads the same state.
2. **2-3 linked questions**, one when the next depends on the answer, with room for their own words. Never the whole list; no fixed total.
3. `DIR ask --topics emotion,pacing --question "…"` gives `Q-007`, then wait: a question sent is not an answer.
4. `DIR answer Q-007 --text "their words" --source "chat DATE"` (`--topics` if it covers only a part: the rest stays open), then `GDD.md` and `DECISIONI.md`. "I don't know": advise one way and show another, or `DIR trial`. "Your choice": `DIR delegate`. Going deeper on a settled topic: `ask … --deeper "why"`.
5. **Say in one line what changed in the design**, and go deeper on the most important thing they just said: the next topic comes from the answer.

**Listening.** Keep apart what is untouchable, preferred, an example, a doubt. "It must feel heavy": heavy where? Offer what one can perceive: a long braking distance, the thud of the steps. Name a contradiction kindly and reopen only its consequences (`DIR reopen --topics … --why …`).

**A protagonist seen up close** needs more than a name: species or nature (already in the first turn: [creative.md](creative.md) §1), who they are, face, coat, clothes, in this order. `DIR status` lists as "da approfondire" what was said only in general, also of places, look and controls: ask it, or propose it in the page. **An opening close-up**: what must be understood before they move, and when does the player take control?

**The market.** Once genre, audience and platform are clear, look up 3-5 close games, one recent and one of comparable size (stores, gameplay, reviews), with source and date: what people love, where they get stuck, what nobody does. Fact, opinion and guess stay apart; no sales estimates, no rule from one review. Cannot search? Say so and call your suggestions guesses to be tried.

**Proposals.** Only findings that change a decision, tied to their priority, with gain, cost, risk and a quick way to try; one of them original. Say which you prefer and why; if they keep their idea, keep it. Ask on the part itself (`exploration.collectibles`), so a no is `DIR exclude` on that part and closes it; it comes back only with new evidence.

**Answers branch.** "Rooftops, agile, but I fear falls will frustrate." Ask what to reward most (the exact jump, an unbroken run, hidden ways) and what is fair to lose. *"Only time"* → an automatic ledge grab, or a lower path to climb back from, which leaves control to the player and costs more level work. *"Hard jumps"* → precision, distances, fast restart: the single jump again, or a short sequence? Different answers must lead to different plans and tests.

## What the brief must cover

`DIR status --json` lists the topics still missing; the order follows the talk and one answer can settle several.

- **Small game, short interview.** Under ten minutes of play, `progression`, `pacing`, `exploration`, `interface`, `accessibility`, `sound` need no turn unless they matter to this idea: write them in the page as consequences, "proposed by me", ask for them together and record the yes (`DIR said --topics … --text "yes to: …"`).
- Not in this game: `DIR exclude --topics story --source "…"`, never skipped in silence. Only a prototype can tell: `DIR trial --topics controls --experiment "…" --criterion "…"`; dependent work waits.
- Opening questions and three ideas: [creative.md](creative.md). Two short prototypes: [prototype.md](prototype.md); they choose which, in the areas they kept.

## The practical choices

One at a time, when the talk reaches them. Recommended first:

| Choice | Options | Record |
|---|---|---|
| Engine | Nucleon · Unity · Web; Unreal, Godot only if asked for, experimental | `engine:` ([engines.md](engines.md)) |
| `resources.folders` | the exact tree of `gds_paths.py content PROJECT --engine E`, or their folders | `… content PROJECT --set project --engine E --folder levels=Content/Maps`; refused → say why, propose the nearest |
| `resources.kit` | original kit · free kit · mixed · theirs | `kit:`, `assets:` ([original-kit.md](original-kit.md)) |
| `prototype.gameplay-first` | playable before beautiful · together | `gameplayFirst:` ([workflow-modes.md](workflow-modes.md)) |
| Outside services | no · yes, up to an amount | `gen3d:`, `gen3dBudgetCredits:`; `none` without an explicit yes |

Not asked: hardware (`hwdetect.py`) and the modelling tool, **NucleonModeller** ([nmodeller.md](nmodeller.md)): what it cannot do is said and solved in the engine or cut with them, never moved to another program. The game lives in the project's own folders, no `Game` folder (an old project keeps its own).

## The technical sheet: "I would do it this way"

Technique is ours. Fill the fields of [gdd-template.md](gdd-template.md) for **this** game, show one table with a short reason each, ask only what should change. Performance: `DIR decide --topics performance …`, also when guided. From their answers: `genre`, `camera`, `verbs`, `win`, `fail`, `enemies`, `save`. Nearest row of [styles.md](styles.md) for `style`; the smallest `worldSize` that holds the ten seconds; PC at 60 unless they said otherwise; `variantPick: owner` where the look is theirs; [quality-baseline.md](quality-baseline.md) in full; their language and English; `modelling: structured` only for objects whose numbers the game reads (doors, vehicles).

## Closing

Complete = you can tell one session to the end, what is made first and how it is judged, with no contradiction.

1. Write the page ([creative.md](creative.md) §3; `DIR show` prints every decision), then `DIR brief propose`. Show the page: confirmed, delegated with the reason, excluded, to be tried; then the technical sheet.
2. Ask with the tool: **approve, correct a point, or go deeper?** A yes with a "but" is a correction (`DIR brief change`), only on its topics.
3. Their yes: `DIR brief approve --quote "their words" --source "chat …"`, `GDD.md` `status: locked`. Full delegation: the same without a quote; show the page with "tell me what to change" and go on. Later a changed topic (`DIR reopen`) holds only its own rows; the new yes is `DIR brief confirm --quote …`, never a new proposal of the whole.
4. Then the visual direction ([visual-identity.md](visual-identity.md) §1). With `game-launch-strategist`, offer its review once ([launch-link.md](launch-link.md) §10).

**Never invent an answer, an approval or a play session**; test data carries `--simulated` in every command. Meanwhile research and comparisons may run (rows `pre:brief`); rows shaped by an answer carry `needs:TOPIC`. **In production** ask again, in the areas they kept, on the protagonist's silhouette and movement, at the first playable stretch, and before any change of design.

**Resume:** `DIR status`, `DIR show`, then the open question; nothing answered is asked again. `mode:` is `director` when guided or partial, `autonomous` with a full delegation; a field missing in an older `GDD.md` means the recommended value.
