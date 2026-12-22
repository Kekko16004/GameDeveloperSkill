# From the slice to the full game

The slice proves the game is good. This phase makes it whole, up to a version that can be published. It starts only when the slice has passed, **the owner has played it and said yes**, and the owner has confirmed the size below.

## 1. Decide the size (one turn, with the owner)

Measure first: minutes of play in the slice, hours of work it took, pieces it needed. Then propose three sizes with real consequences and a recommendation:

| | Small and whole (recommended first time) | Medium | Large |
|---|---|---|---|
| Play time | 30-60 min | 2-3 h | 5 h or more |
| New places | 2-3 | 5-7 | 10+ |
| New rules | 1-2 variations of the core | 3-4 | a second system |

A shorter game that ends well beats a long one that repeats. Record `fullGame:` in `GDD.md` with what is **out**.

## 2. The curve

`.gds/design/CURVE.md`: one row per place or level, before building any of them.

| # | Place | New thing taught | Twist on the rule | Tension 1-5 | Length | Unforgettable picture | Uses again |
|---|---|---|---|---|---|---|---|

- Each new thing goes through four steps: **introduce** it safely, **develop** it, **turn** it against the player, **finish** it in a peak.
- One new thing per row, never two. Two rows that would share the same picture or the same twist are one row.
- Tension goes up in waves: after a 4 or 5 comes a 2.
- The **ending** is designed now, with the last use of the rule, not when time runs out.
- Difficulty: assistance options first, numbers second.

The owner approves the curve, not each level.

## 3. Build in batches

Batches of 2-3 places, each a small slice: greybox and play, then dressing, then [polish-loop.md](polish-loop.md) with 2 passes. The next batch starts from what the last one taught. After each batch update `CURVE.md` with the measured length and tension.

- **Reuse the system, not the picture:** same kit and rules, but each place has its own landmark, light and one piece made for it.
- Save games, settings and unlocks survive from one version to the next: a test loads an old save in every batch.
- Play the **whole** game from zero at every batch, not only the new part.

## 4. Whole

- Beginning, ending and credits (people, sources and licences from `ASSET-LEDGER.md`).
- Languages, accessibility and remapping on every new screen.
- Sound and music that change with the curve; no loop heard for more than 3 minutes without variation.
- Consistency: same words for the same things, one source for the numbers ([single-source.md](single-source.md)).
- An independent full run: total time, where the player stops, where they are lost.

## 5. Ready to publish

- Clean build on a machine or folder without the project: starts, plays to the end, saves, quits.
- Performance on the heaviest place, measured, not guessed.
- No test keys, debug text, placeholder names or missing licences: `slop_check.py` and a text search.
- Version number, icon, window title, crash behaviour, uninstall leaves only the saves.
- Store material from the real game: 5 pictures of 5 different places, 20-30 s of video that opens with the ten seconds, a text without worn-out phrases. With `game-launch-strategist` installed it takes over from here ([launch-link.md](launch-link.md)).

**Publishing is the owner's act.** Prepare everything, never press the button, never create accounts or accept terms for them.

Gate `.gds/gates/NN-full-game.md`: the curve with measured values, the full run, clean-build proof, open problems, and the honest card (who has really played it to the end).
