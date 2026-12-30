# Game feel: the answer the game gives to every action

Start when the verbs work and their movement tests are green. Before that, feel hides bugs.

## Three tiers, one function

Every event of the game belongs to one tier. All feedback goes through **one** function, `feedback(tier, position)`, so strength is tuned in one place and the accessibility switches work everywhere.

| | Light | Medium | Heavy |
|---|---|---|---|
| Examples | step, pickup, button, menu move | hit given, door, jump landing, switch | hit taken, kill, explosion, objective reached |
| Share of all events | most | some | rare: if everything is heavy, nothing is |
| Camera trauma (0-1, shake = trauma²) | 0-0.15 | 0.30-0.50 | 0.70-1.00 |
| Trauma decay per second | 1.5-2.0 | 1.2-1.6 | 0.8-1.2 |
| Hit-stop | none | 0.04-0.06 s | 0.10-0.15 s |
| Particles | 0-4 | 6-12 | 20-40 |
| Scale punch of the target | 1.03-1.05 | 1.08-1.15 | 1.20-1.30 |
| Sound | one short sound, pitch ±5% | body + detail | body + detail + low tail; other sounds duck |
| Gamepad rumble | none or 0.05 s | 0.1 s | 0.2-0.3 s |

Starting values, not laws: write the final ones in the game's data file with their origin ([single-source.md](single-source.md)).

## Order of work

1. **Anticipation, action, reaction.** For each verb write the three: what the player sees *before*, *during*, *after*. An action without a reaction is the first fix.
2. **Input kindness:** jump buffer 0.10-0.15 s, coyote time 0.08-0.12 s, attack buffer 0.15-0.20 s, generous pickup radius, hurt box smaller than the picture and hit box slightly larger.
3. **Motion curves:** fast out and slow in; no linear movement on anything the player triggered. Fall gravity 1.5-2.2 × rise gravity for a snappy jump, closer to 1 for a floaty one.
4. **Camera:** never moves twice for one cause, never rotates in shake above 1-2° in first person. Walls, soft return, look-ahead: [staging.md](staging.md) 3.
5. **Sound before particles:** a well-timed sound does more than fifty sprites. At least 3 variants for anything heard more than ten times a minute.
6. **Silence and stillness:** leave a second of calm before a heavy event and after it.

## Feel comes from this game

Take the *feeling* word of the one page and let it choose. Do not apply the same recipe to every game:

| Feeling | Means |
|---|---|
| Hunted | few heavy events, long tails, sound arrives before the picture, camera slightly late |
| Unstoppable | short hit-stop, forward camera push, chained sounds that rise in pitch |
| Clever | crisp light feedback, clear "it worked" sound, no shake |
| Tender | slow curves, soft sounds, no shake, colour shifts instead of flashes |
| Greedy | rising pickup pitch, counters that roll, magnet pull at the end |

The **signature reaction**: one effect that exists only in this game and belongs to its rule (the light bends, the ink spreads, the crowd inhales). It gets more time than all the others together.

## One event, every answer

The game says what happened once; sound, particles, camera, vibration and interface listen. Nobody measures it again.

`{name, who, where, strength 0-1, surface}`: `step`, `jump`, `land`, `hit`, `pickup`, plus the game's own. `strength` comes from the physics (fall speed, impact), not from a constant.

- **Steps come from the foot.** The clip carries its contact events (a model of ours delivers them, [nmodeller.md](nmodeller.md)); no clip event yet → the frame the foot's height reaches the ground. A timer slides away from the feet at the first change of speed.
- **Same frame.** Sound, particles, mark and pose start on the frame of the contact, the camera 1-2 frames later. Log `event, frame, strength` in every listener: one contact, one line each, one frame.
- **One owner of time.** Slow motion, pause and hit-stop go through one place with a stack, so two effects cannot leave the game slowed. Hit-stop holds the two actors only.
- **Test:** count `step` events in 5 s of walking and running against the contacts of the clip; pause during a hit-stop and resume at normal speed.

## Always

- Switches: screen shake (0 / 50 / 100%), flashes off, reduced motion, rumble off. With shake at zero every event must still read through sound, scale or colour.
- No more than 3 flashes a second, ever.
- Hit-stop freezes the two actors, not the player's input: buffered presses are kept.
- Particles inside the budget of [playtest.md](playtest.md); effects detail in [vfx.md](vfx.md), sounds in [audio-pipeline.md](audio-pipeline.md).

## Check

Film or capture the frame strip of each verb (before, contact, +0.05 s, +0.15 s, rest). In the gate, one line per verb: `verb | tier | anticipation | reaction | what is still weak`. Then turn effects off and compare: if you cannot tell the difference in two seconds of play, the feedback is not doing its job; if the game is unreadable with them on, remove half.
