# The idea: from "a game about X" to something only this game does

Run by the parent, with the owner, before any technical question. Speak the owner's language, in plain words. Everything here ends in one page: `GDD.md` section `## The game in one page`.

A finished game that looks like a hundred others is a failure of this phase, not of the art. The later phases can only protect what is decided here.

## 1. Listen first

Take the owner's pitch as it is and give back three lines: what you understood, what already sounds like *theirs*, what is still generic. Then open the interview ([gdd-interview.md](gdd-interview.md) "One turn"): two or three of these at a time, the next ones chosen from the answer, each with 2-4 concrete options drawn from **their** pitch and room for their own words:

Their topics in `direction.py`: 1 `first-seconds`, 2 `emotion`, 3 `difference`, 4 `identity.taste`, 5 `identity.never`, 6 `story.roots`. Numbers 1-3 are always asked (not in a full delegation), 5 before the brief; 4 and 6 only when the talk needs them, one thing at a time ("one game you love, and what in it"), never as a list to fill in. **The first turn is always the same:** the moment, the feeling, and what the protagonist is (`characters.species`) when they are seen up close and it was not said; the twist comes the turn after, because it grows out of the moment.

1. **The moment.** "Describe ten seconds you would send to a friend as a video. What happens?" This is the most important answer in the whole project.
2. **The feeling.** One word for the player during play (hunted, clever, unstoppable, tender, greedy), and one for after quitting.
3. **The twist.** "What does the player do here that they do not do in the games it resembles?" If the answer is a setting ("but in space"), ask again: a setting is not a twist, a rule is.
4. **Taste.** Three things they love (games, films, places, objects, music) and what exactly in each. One game they find boring in this genre, and why.
5. **Never.** What must not be in this game, even if it is normal for the genre.
6. **Whose story.** Something from their own life, city, job or language that could enter the game. Real detail is the cheapest originality there is.

Follow up on every vague answer with examples they can perceive. "Decide yourself" delegates **that** choice only: `direction.py delegate --scope TOPIC --quote "…"`, then decide and write why.

## 2. Three strong ideas (one turn)

**They already have a rule of their own** (a first message that says who, where, what one does and how it fails): do not offer three other games. Offer up to three ways to make *their* rule matter more ("the wind can be seen, can push the jump, can carry the sound"), inside the game they described, in the same turn as the next question. The tests below still hold.

**The choice was left to you:** weigh the three in the brief (rule, why yes, why no), take one, go on; the prototypes become the first playable stretch.

**They put the prototypes off:** `DIR trial` on the topic the prototype would settle, with its experiment and criterion, and the interview goes on.

Otherwise, from the answers write **three** directions of the same wish. They must differ in the **core rule**, not in setting or colours. For each:

- **Name** (working title) and one sentence: *You are … and you must … but …*
- **The rule nobody expects**: one mechanic, stated as a rule a player could read.
- **Ten seconds of play**, moment by moment.
- **Why someone plays it twice.**
- **What could kill it** (honest: "it is confusing for the first minute", "needs very good animation").
- One picture: a rough sketch, a found reference or a generated concept if an image tool is available; never a claim without something to look at. No image tool and no reference at hand: say it once and describe one frame of play in two sentences.

### Tests an idea must pass before the owner sees it

| Test | Fails when |
|---|---|
| Swap | replace the title with a famous game of the genre and the description is still true |
| Verb | the twist is a noun (a world, a hero, a style) and not something the player does |
| First minute | the twist cannot appear in the first 60 seconds of play |
| Subtraction | removing the twist leaves the same game |
| Consequence | the twist changes neither level design, nor enemies, nor the interface |
| Reach | the ten seconds need more than the slice can hold (count: verbs ≤ 4, enemy types ≤ 2, one place) |

An idea that fails is rewritten, not presented with an excuse. Check that the closest existing games are named: search the web once per idea when it is available, and tell the owner the nearest two and the difference.

Worn-out material is allowed only when bent into something specific: amnesiac hero, chosen one, crystals or shards to collect, corrupted forest, generic medieval village, neon cyberpunk alley, "ancient evil awakens", roguelite deck-builder with no reason for the cards.

The owner picks **two** to try (`panel.py --ask` with `--images`), or mixes them. Those two go to [prototype.md](prototype.md).

## 3. The game in one page

After the prototypes, one page that every worker reads first. Nothing vague, nothing longer:

```markdown
## The game in one page
- **In the owner's words:** "…" (literal quote)
- **One sentence:** You are … and you must … but …
- **The rule that makes it ours:** …
- **The ten seconds:** …
- **Feeling while playing / after:** … / …
- **Hooks (max 3):** what makes a stranger stop scrolling
- **What the slice contains (max 7 things):** …
- **Not in this game:** …
- **Stop condition:** if … is still not fun after …, we change it or drop it
- **Provisional:** what I decided for the owner and they can still change
```

Rules for the page: every feature must serve the ten seconds or the rule; a feature that serves neither goes to `## Later`. `DECISIONI.md` gets one line per choice, with the date and `fonte: proprietario` or `fonte: provvisoria`.

## 4. Protect it

- Every task that builds content names the line of the page it serves (`serve:` in the notes of `GAME_TASKS.md`).
- [polish-loop.md](polish-loop.md) asks at every pass whether the ten seconds are still there.
- A request that contradicts the page is brought to the owner as a choice, never merged in silence.
