# Two rough prototypes: choose by playing

Two playable minutes for each of the two chosen ideas, before the technical interview and before any art. The question is only one: **which one do you want to play again?**

## Rules

- **Time box:** one worker per prototype, in parallel, one core rule each, 60-120 seconds of play. If the rule cannot be shown in that, the idea is too big: cut it.
- **Rough on purpose:** plain shapes, one light, three colours at most (player, danger, goal). No kit, no menu, no story text. Both at the same level of finish, or the prettier one wins for the wrong reason.
- **Feel is not optional:** input answers within a frame, the camera is right, the main action has one feedback tier from [game-feel.md](game-feel.md) and one sound. A rule judged with dead controls is judged wrong.
- **Words on screen:** before the first one, the rules of [visual-identity.md](visual-identity.md) §4 and [ui-bridge.md](ui-bridge.md) "Always"; in an engine also its section there.
- **An ending:** one win, one lose, instant restart (`R` / Start).
- **Throw-away code:** it lives in `.gds/prototypes/<a|b>/` and is never copied into the game. What survives is written: numbers that felt right (speed, jump, timings) go in `.gds/prototypes/<a|b>/NOTES.md`.

## In which engine

| Case | Build it as |
|---|---|
| The rule is about space, timing, choice, light, sound | one web page (`index.html`, Babylon.js or canvas, libraries beside it, no build step): opens with a double click |
| The rule depends on the engine (heavy physics, first person with weapons, vehicles, large worlds) **and** its bridge answers | the engine of the project, a level outside the game's own folders of levels, deleted after the choice |

A web prototype does not decide the engine of the game. Say it to the owner once.

## Before showing it

The worker plays it from the start with real input (`web_gate.py` or the engine's play test) and looks at the frames: it can be won, it can be lost, restart works, no errors in the console, the rule is met within 20 seconds without reading. A prototype that fails is fixed, not explained.

## The choice

`panel.py --ask "Which one do you want to play again?" --options "A: …|B: …|Mix: …|Neither" --images …`, with how to open each one and one line on what to look for. Record the journey: `showcase.py stage PROJECT prototype --status active|done`.

Then ask two short things: *what was the best second*, and *what annoyed you*. Those answers go literally into the one page.

- **Mix:** only if one rule can host the other's best second; write which rule is the core.
- **Neither:** normal, and cheap now. Return to [creative.md](creative.md) §2 with what was learned, at most twice; then ask the owner to describe a game they would copy and start from there.
- The owner cannot play now: record a short clip or a strip of frames of each one, say plainly that nobody has played them, and keep the choice `(provisional)`.

## PHASE prototype

You build ONE prototype. Read the idea (`IDEA=` in your context), this file and `game-feel.md`. OWNS: `.gds/prototypes/<a|b>/**`. DO NOT: touch the game's folders, add a second mechanic, polish the graphics.
Gate `.gds/gates/00-prototype-<a|b>.md`: how to open it, frames of start / rule / win / lose, `seconds_to_rule:`, `console_errors: 0`, the numbers that felt right, the weakest thing in it.
