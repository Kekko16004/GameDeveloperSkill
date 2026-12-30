# Panel: the owner's local view of the game

`scripts/panel.py` serves one page on 127.0.0.1 with five sections: The game (first screen), Choices, Pictures, The plan, Details (tabs: Tasks, Checks, Performance, Time, Log, Launch). Italian or English, from the browser. Standard library only, any game and any engine. Every value is read from the project; a section with no data says so; nothing is invented. The server binds no other address and does not accept another `Host`, unless started with `--lan` (see "Phone").

## Showcase: the first screen

The owner sees the game first, not the registry: the latest shot full width with the next choice on it, the journey of the game as an illustrated map with one storyboard frame per stage, what is running, the time left, before and now, the models. `scripts/showcase.py` records it in `.gds/showcase.json`; the parent calls it as part of the work, never as an extra step to ask about:

```sh
python scripts/showcase.py map   PROJECT island|night|desert|space|city     # once, when the setting of the game is known
python scripts/showcase.py stage PROJECT idea|prototype|slice|full|publish --status active|done|skipped --text "..." --image .gds/screenshots/x.png
python scripts/showcase.py shot  PROJECT --image .gds/screenshots/x.png --caption "..." [--before .gds/screenshots/old.png]   # after every visible step
python scripts/showcase.py asset PROJECT lantern --name "Lantern" --status working|review|approved|redo --image .gds/screenshots/lantern.png
```

- **Map.** Horror and gothic: `night`. Western, ruins, post-apocalypse: `desert`. Science fiction: `space`. Modern, crime, racing: `city`. Anything else: `island`.
- **Words.** Captions, texts and names are for the owner: their language, what changed in the game, no file names, no engine terms.
- **Models.** `review` puts the picture among the choices with Approve and Redo; the answer comes back as an `asset` command and `--drain` writes `approved` or `redo` with the note. Use `review` only when the owner asked to approve models (the control level of the interview); otherwise go from `working` to `approved` after the asset gate.
- **No record** (an old project): the newest image that is not a menu or a test is the shot, an older image with the same name is the "before", and the journey is deduced from the registry (the prototype reads "not done in this project").
- Pictures must be inside `.gds/screenshots`, `.gds/captures` or `.gds/screens`: the script refuses any other path.

## What it reads

| Section | Source | How it is labelled |
|---|---|---|
| Counters | tasks, gates, `.git/logs/HEAD` (git is never run), watched file times | counts; "changed since the last commit" and "changed in 24 h" are file times |
| Running now | `[/]`/`[~]` rows, plus open rows with a `.gds/progress/` note | age = progress file change, "not a live signal" |
| To run again, Checks | gates whose status is FAIL and not superseded (see "Superseded gates"), `[!]` rows, the newest lint JSON of each scene and root in `.gds/lint` that still has `issues > 0` (or `status: FAIL`) | file and file time |
| Today | done tasks, gates, images (grouped by prefix), commits, all changed since local midnight | "file changed" for tasks, gates and images |
| Tasks, Next, Done | `GAME_TASKS.md` rows, columns found by header name (Fase/Track = track) | `[/]` or `[~]` is running; an open row with a `.gds/progress/` note is "inferred" |
| All tasks (table) | same rows | filter by state, track, text; sort; group by track with done/total |
| Progress by track | the track column | done / total, running, blocked, to do |
| Needs you | `[WAIT-USER]` or a note saying the owner picks or decides | inferred from registry notes |
| Gates (table) | `.gds/gates/*.md`: first word of `status:` (or `esito:`), `date:`, items under `risks:` | as written; "no status" when there is none; a FAIL replaced by a newer PASS keeps its row with the badge "FAIL, superseded by NAME" |
| Decisions (table) | `DECISIONI.md`: `- ` lines or table rows that start with a date | date and source as written, newest first |
| The plan | `GDD.md` (front matter + `##` sections, bullets and `key: value` lines), `DECISIONI.md` rows dated after the lock, `.gds/design/*.md` (title + first line), `GAME_CONTEXT.md`, every task not done | badge "GDD" or "decision DATE"; a GDD line is "superseded" only when a later decision starts with the same label (`Timer: ...`); other decisions are grouped by that label when two or more share it |
| Engine gaps | `engine_issues:` lines | as written |
| Pictures | `screenshots`, `captures`, `.gds/screens` (newest 2000 sent, total shown) | type guessed from file names, task inferred from progress notes |
| Performance | `GPU x ms / CPU y ms` in gates and progress notes, bench JSON in `docs`, target from `GDD.md` | source file and its time; a warning when the CPU figure sits on a display refresh |
| Launch | `launch/` and the installed `game-launch-strategist` skill; the idea review from `launch/_raw/gdd_review.json` (proposals accepted / refused / to decide); the verdict from `launch/status.json`; open 🤖 / 👤 lines of `launch/TODO.md` | real state or "not started"; "provisional" when the verdict says so |
| Choices | models to review, registry questions, `.gds/questions.json` (`--ask`), open `P-wNN-n` lines of `launch/TODO.md` without `ok del proprietario`, review proposals still `da_decidere`; "Run again" for `[!]` rows and FAIL gates not superseded | as written; one place, with the answer buttons |
| Time left | `Durata` of finished rows: median per track (overall when the track has fewer than 3), a running task counts half, blocked ones left out, divided by GDD `parallel` (3 when absent) | "[estimate]", shown only with 3 or more durations; the server sends minutes, the browser adds its clock |
| Timeline | `.gds/tasks-journal.jsonl` (written by `tasks.py`), else `Inizio` + `Durata` of rows when the registry changed today | last 24 h; rows are worker slots, not worker names |
| Before / after | images with the same name after the prefix: the oldest next to the newest | file times |
| Hand edits | `tasks.manual_changes`: Stato changed in `GAME_TASKS.md` without `tasks.py` | an alert above the task table |

## Page behaviour

- **Theme and language**: dark by default, light with the button at the bottom; Italian when the browser is Italian, else English, with a button to switch. Both saved in the browser's `localStorage` (per port) and applied in `<head>` before the CSS, so no flash. Every state has an icon and a word, never colour alone (done ✓, running ◐, to do ○, blocked ⚠, to be tested ◆).
- **Auto-update**: every 15 s the page asks `GET /api/sig`, a hash of file times and sizes (no file is opened, about 0.02 s). Only when it changed does it load `/api/state` (ETag, 304 when unchanged). A check that finds nothing moves the next one to 60 s; a change brings it back to 15 s. "Pause" and "Refresh" at the bottom of the page; filters, scroll, focus and a half-written answer survive an update.
- **Notifications** (opt-in button, browser Notification API): when a new choice waits for the owner, a task becomes done or a gate becomes FAIL, compared with the previous state seen in that tab.
- **Pictures**: newest first, search and filter by type, lazy thumbnails, and a full-screen viewer (arrow keys, Esc).
- **Source links**: gate titles, design docs and the decision log open as plain text through `GET /file?p=...`.

## Routes

| Route | What |
|---|---|
| `GET /` | the page (CSP: no outside request) |
| `GET /api/state` | the whole state as JSON |
| `GET /api/sig` | `{"signature"}` for the cheap poll; header `X-Panel-Project` (hash of the project folder) for `--ensure` |
| `GET /img?p=` | an image inside a media folder |
| `GET /file?p=` | read only, `text/plain` with `CSP: sandbox`; allow-list: `GDD.md`, `DECISIONI.md`, `GAME_CONTEXT.md`, `GAME_TASKS.md`, `.md` directly in `.gds/gates`, `.gds/progress`, `docs/design`, `.json` directly in `.gds/lint` |
| `GET /launch/STATUS.html`, `/launch/REPORT.html` | sandboxed launch pages |
| `POST /api/command` | the only write: token + listening + a request the page offers |

## How the parent runs it

**Automatic, never asked.** The parent starts the panel by itself, with no `/panel` needed: at `/game` as soon as the project folder is known (the GDD interview writes `GDD.md` there), at every `/resumegame`, after the project worker, and whenever a call finds it down. The owner gets the URL once, in one line.

```sh
python scripts/panel.py --project PROJECT --ensure --open   # idempotent: starts it in the background only if this project's panel
                                                            # is not answering, opens the browser only when it starts, touches the heartbeat
python scripts/panel.py --project PROJECT --stop            # only if the owner asks
python scripts/panel.py --project PROJECT            # foreground server; prints the URL, first free port from 8765 (or --port N)
python scripts/panel.py --project PROJECT --heartbeat        # touch .gds/panel-listening once, at every step
python scripts/panel.py --project PROJECT --heartbeat 600    # or every 30 s for 600 s, then exit: for long waits
python scripts/panel.py --project PROJECT --drain            # print the waiting commands, one JSON per line, and empty the queue
```

- **Background start.** `--ensure` launches a detached server (no console window on Windows, its own session elsewhere) that records `{pid, port, url}` in `.gds/panel.json` and logs to `.gds/panel.log`. A record is trusted only while its port answers `/api/sig` with this project's id (`X-Panel-Project`, a hash of the folder): a stale record, a reused port or another project's panel is never taken for ours, and `--stop` never kills a pid that does not answer for this project.
- **Ticks show up by themselves.** The parent changes task states only with `scripts/tasks.py` (`start` / `done` / `block`), which rewrites the row and "Stato Globale" atomically; the page checks the signature every 15 s and reloads the state when it changed.
- **Listening.** The buttons work only while `.gds/panel-listening` is younger than 2 minutes. Without a heartbeat the panel is view-only and says so. A long wait with no heartbeat also shows view-only, so start a bounded `--heartbeat SECONDS` before one. The page notices a change of listening state at its next check (60-120 s).
- **Drain at every step**, and before reporting to the owner.
- **Commands.** `{"id", "ts", "type": "answer", "task", "question", "text"}` is the owner's answer: record it in `DECISIONI.md` and act on it. `{"id", "ts", "type": "market_check"}` asks for the idea and GDD review of `game-launch-strategist` ([launch-link.md](launch-link.md) §10), which writes only in `launch/`; the accepted proposals are applied to `GDD.md` by the parent.
- **More commands** (the queue adds its own `id` and `ts` to each):
  - `{"type": "ask_answer", "question_id", "question", "task", "text"}`: the answer to a question put with `--ask`. Record it in `DECISIONI.md` and act on it; `--drain` marks the question answered, so it leaves the page.
  - `{"type": "asset", "asset", "name", "decision": "approve"|"redo", "note"}`: the owner judged a model. `--drain` has already updated the showcase; on `redo` give the note to a new asset worker, then `showcase.py asset ... --status review` again.
  - `{"type": "approve", "proposal": "P-wNN-n", "decision": "yes"|"no", "text", "note"}`: the owner's decision on a focus group proposal. Yes: a line in `DECISIONI.md` with `ok del proprietario AAAA-MM-GG` and the id, which is what makes it work ([launch-link.md](launch-link.md) §5); no: a line with the note, and the proposal does not become work.
  - `{"type": "gdd_decide", "proposal": "P-GDD-n", "status": "accettata"|"rifiutata", "title", "note"}`: the owner's decision on an idea and GDD review proposal. Hand it to `game-launch-strategist`, which records it with `gdd_review.py decide` (the developer does not run launch scripts); an accepted one is then applied to `GDD.md` like the others (§10). The server refuses to accept one above the level the owner chose.
  - `{"type": "rerun", "kind": "task"|"gate", "ref", "title", "note"}`: run a blocked task or the task behind a FAIL gate again. `tasks.py reopen ID`, then a new worker whose contract carries the note as "what to change this time".
- **Asking without stopping.** `--ask "QUESTION" [--options "a|b"] [--images "p1|p2"] [--id Q-x] [--task NNN]` puts a question in "Choices" (`.gds/questions.json`) and returns at once: the parent keeps working on what does not depend on it and reads the answer at the next `--drain`. Use it instead of stopping the whole session for one choice. A question about the design goes into the record first (`direction.py ask`) and carries its number here (`--id Q-007`); when `--drain` brings the answer, `direction.py answer Q-007 --text "…" --source "panel, DATE"`: an answer left only in the panel is still an open question. A visual choice always carries `--images`, one picture per option.
- **Phone.** `--ensure --lan` (or `--lan` in the foreground) also listens on the home network. Off the computer every request needs the secret in the link (`/?k=...`, then an HttpOnly cookie); without it the answer is 403. `--ensure` prints the phone link once and the bottom of the page shows it. Off by default: use it only when the owner asks.
- **Nothing runs by itself.** The server never executes a command. It writes only `.gds/panel-commands.jsonl`, only while listening, and accepts only what the page currently offers: a question the registry or `--ask` asks, an open proposal, a model to review, a blocked task or a FAIL gate, a market check that is actually available. Every text from the project reaches the page as JSON and is escaped by one helper before the single render.
- **Cost.** One state build on a project with 174 tasks, 177 gates, 210 progress notes and 1150 images takes about 0.2 s (file reads are cached by time and size); the signature about 0.02 s.
- Add `.gds/` to the game's `.gitignore`.

## Extending it

A new reader goes in `panel.py` as a function of the project folder, joins `build_state`, and gets a fixture test in `scripts/tests/test_panel.py`. If it reads a new folder, add that folder to `signature()` too, or the page will not notice its changes.

## Superseded gates

A FAIL gate is left out of "To run again" and out of the FAIL counters (it is counted as "superseded" instead) when a newer PASS gate exists with the same key. It stays in the Gates table, still FAIL as written, with the badge "FAIL, superseded by NAME" and its own filter chip. The notification for a gate that becomes FAIL ignores superseded ones too.

- **Key** (`gate_base` in `panel.py`): file name without `.md`, lower case, then the revision marks are taken off: a date (`-2026-10-31`, `_20261031`), the letter right after a number (`fix22b` and `08b-x` give `fix22`, `08-x`), then trailing `-b`, `-2` to `-9`, `-v2`, `-redo`, `-fix`, `-fixed`, `-rerun`, `-retry`, `-bis`, `-new`, repeatedly (`15-art-review-2` gives `15-art-review`). A name is never stripped to nothing or to digits only.
- **Not linked**: zero-padded numbers (`checkpoint-04` and `checkpoint-05`), `-a` (so `plan-a` and `plan-b` differ: `plan-b` has key `plan`), any other different word (`perf` and `perf-audio`).
- **Newer**: the `date:` written in the gate, else the day of the file time; the same day falls back to the file time. A PASS that is older is not a successor.
- **Explicit link**: a line starting with `supersedes:` or `supera:` followed by gate names in a PASS gate replaces the named FAIL gates, whatever the names (still only if the PASS is newer).
- Only PASS replaces a FAIL: a newer PARTIAL leaves the FAIL as an alert.
