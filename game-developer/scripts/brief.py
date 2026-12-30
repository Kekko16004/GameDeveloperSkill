#!/usr/bin/env python3
"""One file per job: everything its worker needs and nothing else.

  python scripts/brief.py --project PROJECT TASK-021 TASK-034       writes .gds/briefs/<TASK>.md, prints {task, phase, agent, prompt, tokens}
  python scripts/brief.py --project PROJECT TASK-021 --red "lint: 2 floating (prop_barrel_3 +0.12)"     run again after a failed gate
  python scripts/brief.py --project PROJECT TASK-021 --resume       after a crash: the worker starts from its PROGRESS file
  python scripts/brief.py --project PROJECT --phase review --id review-3 --do "…" --owns .gds/reviews/3.md     a job without a row

The parent gives the printed `prompt` to the agent and nothing else. The file holds the context lines (folders, engine, paths, filled in
from the project), the row of GAME_TASKS.md, the contract, the phase's own page and the sections of the guides config/phases.json lists
for that phase and engine, so a worker opens one file and never searches. Standard library only.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import context_budget as cb  # noqa: E402
import gds_paths as gp  # noqa: E402
import tasks as tk  # noqa: E402

BEFORE_BRIEF = ("gdd", "prototype", "review", "design-review")     # the only jobs that may start while the designer is still deciding

PATH = re.compile(r"[\w<>.*$/-]+/[\w<>.*$/-]*|[\w-]+\.(?:md|json|csv|forma|glb|lua|cs|rs|ts)\b")


def manifest():
    with open(os.path.join(cb.SKILL, "config", "phases.json"), encoding="utf-8") as f:
        return json.load(f)


LINK = re.compile(r"\[([^\]]*)\]\(([^)\s#]+)(#[^)\s]*)?\)")


def absolute_links(text, entry):
    """A guide's links are relative to the guide; in the brief they name the file from SKILL."""
    base = os.path.dirname(entry.split("#")[0])

    def one(m):
        label, target = m.group(1), m.group(2)
        if re.match(r"[a-z]+:", target) or target.startswith("<") or "{{" in target:
            return m.group(0)
        path = os.path.normpath(os.path.join(base, target)).replace(os.sep, "/")
        path = path[3:] if path.startswith("../") else path                     # docs/ is copied beside the skill's own folders
        return f"`SKILL/{path}`" if label.strip("`") == os.path.basename(target) or label.endswith(".md") else f"{label} (`SKILL/{path}`)"
    return LINK.sub(one, text)


def phase_of(m, track, note):
    """The phase a row belongs to: `phase:` in its note, then the phase named by the column, then the short track name."""
    named = re.search(r"\bphase:([\w-]+)", note or "")
    if named:
        name = named.group(1)
    else:
        name = (track or "").strip().strip("`").lower()
        name = m["tracks"].get(name, name)
    base = "baseline-item" if name.startswith("baseline") else "juice" if name.startswith("juice-") else name
    return base if base in m["phases"] else ""


def frontmatter(project, key):
    p = os.path.join(project, "GDD.md")
    if not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8", errors="replace") as f:
        hit = re.search(rf"^{key}:\s*([^#\n]+)", f.read(), re.M)
    return hit.group(1).strip().strip("\"'") if hit else ""


def context(project, task, phase, engine):
    folders = "; ".join(f"{k}={v}" for k, v in gp.content_root(project, engine)["layout"].items())
    work = lambda rel: gp.read_path(project, rel)
    rows = [("PROJECT", project), ("FOLDERS", folders), ("SKILL", cb.SKILL), ("ENGINE", engine),
            ("PHASE", f"{phase} ({task})"), ("DECISIONI", os.path.join(project, "DECISIONI.md") + "  <- per primo"),
            ("GDD", os.path.join(project, "GDD.md") + '  <- "The game in one page"'), ("IDENTITY", work("art/IDENTITY.md")),
            ("CONTEXT", work("GAME_CONTEXT.md")), ("PROGRESS", gp.write_path(project, f".gds/progress/{phase}-{task}.md", make_dirs=False))]
    return "\n".join(f"{k}={v}" for k, v in rows)


def rules_text():
    """The numbered contract, without the template of the context (already filled in above)."""
    text = cb.load("references/worker-contract.md#Contratto")
    return absolute_links(text[text.index("1. **"):], "references/worker-contract.md")


def compose(project, m, task, phase, engine, row, a):
    spec = m["phases"][phase]
    owns = list(a.owns) or [x.strip().strip("`") for x in re.split(r",\s*(?![^`]*`(?:[^`]*`[^`]*`)*[^`]*$)", row.get("spec", "")) if x.strip()]
    do = [row["name"]] if row.get("name") else []
    do += a.do
    part = [f"# {task} · {phase}", "", "Questo file è tutto il brief. Leggilo una volta, poi lavora: altre guide solo se una riga qui sotto le nomina e ti servono davvero.", ""]
    if a.red:
        part += ["**GATE ROSSO:** " + a.red, "Correggi questo, poi rifai le prove del gate.", ""]
    if a.resume:
        part += ["**RIPRENDI da PROGRESS:** leggilo per primo e riparti dal \"Prossimo passo\". I passi fatti restano fatti.", ""]
    part += ["```", context(project, task, phase, engine), "OWNS=" + ("; ".join(owns) or "il tuo gate e il tuo PROGRESS"), "```", "", "**DO**"]
    part += [f"{i}. {d}" for i, d in enumerate(do, 1)] or ["1. Quello che chiede la pagina della fase."]
    if row.get("evidence"):
        part += ["", "**Prove attese:** " + row["evidence"]]
    if row.get("note"):
        part += ["", "**Note del registro:** " + row["note"]]
    part += ["", "**DO NOT:** altre fasi, file vicini, «già che ci sono», bilanciamento non chiesto, la colonna Stato di GAME_TASKS.md." + "".join(" " + d.rstrip(".") + "." for d in a.dont),
             "", "**REPORT:** il formato di `SKILL/templates/worker-report.md`, anche come ultima parte del gate.", "", "## Contratto", "", rules_text()]
    if a.with_agent and spec.get("agent"):
        with open(os.path.join(cb.SKILL, "agents", spec["agent"] + ".md"), encoding="utf-8") as f:
            part += ["", "## Il tuo ruolo", "", f.read().split("---", 2)[2].strip().replace("{{SKILL}}", cb.SKILL)]
    for entry in cb.phase_entries(m, phase, engine):
        if "worker-contract.md" in entry:
            continue
        text = cb.load(entry, engine)
        if text is None:
            raise SystemExit(f"{entry}: manca (config/phases.json)")
        part += ["", f"<!-- {entry} -->", absolute_links(text.strip(), entry)]
    more = spec.get("engineOptional", {}).get(engine, [])
    if more:
        part += ["", "**Solo se il gioco ne ha bisogno:** " + ", ".join(f"`SKILL/{x}`" for x in more)]
    return "\n".join(part) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("tasks", nargs="*")
    ap.add_argument("--phase", help="when the row does not say it, or for a job without a row")
    ap.add_argument("--id", help="name of a job without a row")
    ap.add_argument("--engine")
    ap.add_argument("--do", action="append", default=[])
    ap.add_argument("--owns", action="append", default=[])
    ap.add_argument("--dont", action="append", default=[])
    ap.add_argument("--red")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--with-agent", action="store_true", help="hosts without named agents: the role goes into the file")
    a = ap.parse_args(argv)
    project = os.path.abspath(a.project)
    if not a.tasks and not (a.phase and a.id):
        ap.error("a TASK, or --phase with --id")
    m = manifest()
    engine = (a.engine or frontmatter(project, "engine") or gp.detect_engine(project) or "nucleon").split()[0].lower()
    if engine not in m["engine"]:
        raise SystemExit(f"engine: {engine} non è fra {', '.join(m['engine'])}")
    reg = tk.registry(project) if a.tasks else None
    out = []
    for token in a.tasks or [a.id]:
        if reg:
            tid = reg.find(token)
            why = reg.hold(tid)
            if why:
                raise SystemExit(f"{tid} aspetta il designer: {why}")
            cells, head = reg.cells(tid), reg.cols
            row = {k: reg.get(tid, k) for k in ("name", "evidence", "note", "track")}
            spec_col = head["name"] + 1                      # `Spec / File` follows the description in every registry
            row["spec"] = cells[spec_col] if spec_col < len(cells) and spec_col != head.get("evidence") else ""
        else:
            tid, row = token, {"name": "", "evidence": "", "note": "", "track": "", "spec": ""}
            try:
                g = tk.dr.gate(project, [], before_brief=a.phase in BEFORE_BRIEF)
            except tk.dr.Refused as e:
                raise SystemExit(f"{tid} non parte: {e}")
            if not g["ok"]:
                raise SystemExit(f"{tid} aspetta il designer: {g['reason']}")
        phase = a.phase or phase_of(m, row["track"], row["note"])
        if phase not in m["phases"]:
            raise SystemExit(f"{tid}: fase sconosciuta «{row['track']}»: scrivi `phase:<fase>` in Note o passa --phase ({', '.join(m['phases'])})")
        text = compose(project, m, tid, phase, engine, row, a)
        path = gp.write_path(project, f".gds/briefs/{tid}.md")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        agent = re.search(r"\bagent:([\w.-]+)", row["note"])
        out.append({"task": tid, "phase": phase, "agent": agent.group(1) if agent else m["phases"][phase].get("agent", "general-purpose"),
                    "tokens": len(text) // 4, "prompt": f"Leggi per intero {path} ed esegui quel lavoro fino al report. È tutto il tuo brief."})
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
