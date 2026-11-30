#!/usr/bin/env python3
"""tasks_guard.py: host hook that stops an agent which edited the Stato of GAME_TASKS.md by hand.

Claude Code runs it after Edit / Write / MultiEdit (PostToolUse, installed by the game-developer installer in
~/.claude/settings.json). It reads the hook JSON on stdin and acts only when the edited file is a GAME_TASKS.md:
if tasks.py's stamp says a Stato changed outside tasks.py, it prints what and how to fix it on stderr and exits 2,
which Claude Code shows to the agent. Any other host can call it the same way (JSON on stdin with
tool_input.file_path) or simply run `tasks.py verify`.

Never breaks the host: bad input, a missing file or any error -> exit 0 silently.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def edited_path(event: dict) -> str:
    ti = event.get("tool_input") or event.get("toolInput") or {}
    if not isinstance(ti, dict):
        return ""
    for key in ("file_path", "path", "filePath", "notebook_path"):
        v = ti.get(key)
        if isinstance(v, str) and v:
            return v
    return ""


def message(found: list[dict], project: str) -> str:
    rows = "; ".join(f"{m['id']}: {m['stamp'] or '(riga nuova)'} → {m['now'] or '(riga tolta)'}" for m in found)
    tasks = os.path.join(HERE, "tasks.py")
    return (f"GAME_TASKS.md: lo Stato è stato cambiato a mano ({rows}). Lo Stato si cambia SOLO con tasks.py "
            f"(start / done / block / reopen), così registro, pannello e spunte restano allineati. "
            f"Rimetti lo Stato com'era e usa: python \"{tasks}\" --project \"{project}\" done|start|block ID. "
            f"Se il cambio era voluto e verificato: python \"{tasks}\" --project \"{project}\" adopt")


def main() -> int:
    try:
        raw = sys.stdin.read()
        event = json.loads(raw) if raw.strip() else {}
        path = edited_path(event if isinstance(event, dict) else {})
        if os.path.basename(path) != "GAME_TASKS.md":
            return 0
        if not os.path.isabs(path):
            path = os.path.join(str(event.get("cwd") or os.getcwd()), path)
        project = os.path.dirname(os.path.abspath(path))
        if os.path.basename(project) == ".gds":   # .gds/GAME_TASKS.md: the project is the folder above
            project = os.path.dirname(project)
        sys.path.insert(0, HERE)
        import tasks
        found = tasks.manual_changes(project)
    except Exception:  # noqa: BLE001 - a guard must never break the host
        return 0
    if not found:
        return 0
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    print(message(found, project), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
