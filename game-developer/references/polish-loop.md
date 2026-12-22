# The improvement loop: up to 8 passes, one change each

Runs on the finished slice, and again on the full game. It replaces "add polish" with a measured cycle. Budget from `GDD.md` `polishPasses` (default 8).

## First: find the part worth playing twice

Play from the start as a newcomer and write three lines in `.gds/polish/CORE.md`: the best ten seconds, the worst ten seconds, the first moment you wanted to stop. The loop exists to make more of the first and less of the other two.

## One pass

1. **Play like someone who knows nothing.** Real input, from the title, no shortcuts, no reading of the code. Capture frames at fixed moments, always the same.
2. **List** what is wrong, in the player's words ("I did not know I was hit"), not in tasks ("add vignette").
3. **Choose one.** The one that most improves the ten seconds or removes the first reason to stop. Order: broken > confusing > boring > ugly > rough.
4. **Predict:** "after this change, X will happen within Y". Without a prediction there is no pass.
5. **Save the state** (commit), change **only that**.
6. **Play again, same moments.** Compare the pictures and the numbers side by side.
7. **Keep or restore.** Better and nothing else worse: keep. The same or doubtful: restore. A change is not kept because it cost effort.
8. **Write** one line in `.gds/polish/journal.md`: `pass | problem | change | prediction | result | kept/restored | commit`. The next pass starts from the journal, so an interrupted loop resumes by itself.

A pass that only adds objects, particles or text is suspicious: first try to remove, move, enlarge, slow down or delay.

## The independent check

After every second pass, and before stopping, `gd-reviewer` receives only the build, the frames and the one page of the game. Not the journal, not the list, not your opinion. It answers:

- What is this game about, in one sentence? (It must match the one page.)
- What did you not understand?
- Which picture could come from any other game?
- The three things you would fix, each `important` or `minor`.

## When to stop

- **Early:** the check finds nothing `important` and the owner's ten seconds are there. Stop at any pass, also the second.
- **At the budget:** report what is still open, honestly.
- **Not converging:** two restored passes in a row on the same problem mean the problem is in the design. Bring it to the owner with two ways out; do not spend the third.

Tell the owner after each kept pass, in one line, what is different in the game, with before and after: `showcase.py shot --image … --before … --caption "…"`.

## Gate

`.gds/gates/NN-polish.md`: passes used, kept and restored, the journal, the last check in full, before and after of the best ten seconds, tests, lint and `perf:` not worse than before the loop.
