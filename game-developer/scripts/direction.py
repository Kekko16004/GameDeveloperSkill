#!/usr/bin/env python3
"""direction.py: who decides what in this game, what is still open, and whether production may start.

The user is the game designer. Every new project starts GUIDED: the skill interviews, the designer decides. Only an explicit
delegation ("fai tu per il pelo", "fai tu per tutto il gioco") moves a choice to the skill, and only inside its scope.
State: PROJECT/.gds/direction.json, one per project (a new project is guided again). Read by tasks.py, which does not hand out or
start a row whose decision is open, and by master-modeller, so only one of the two skills asks. master-modeller working alone keeps
it in .mm/direction.json (init --home .mm). The same file is shipped in both skills.

  python direction.py --project DIR init [--kind game|asset|animation|look|fix] [--home .gds|.mm]
  python direction.py --project DIR status [--json]                     mode, open questions, topics still missing, brief
  python direction.py --project DIR ask --topics T[,T] --question TEXT  -> Q-001 (sending a question is not an answer)
  python direction.py --project DIR answer Q-001 --text TEXT --source TEXT [--topics T,T] [--simulated]
  python direction.py --project DIR decide --topics T --text TEXT --why TEXT [--touches T,T]    only inside a delegation
  python direction.py --project DIR exclude --topics T --source TEXT    not part of this game
  python direction.py --project DIR trial --topics T --experiment TEXT --criterion TEXT         to be settled by a prototype
  python direction.py --project DIR reopen --topics T --why TEXT
  python direction.py --project DIR delegate --scope all|T[,T] --quote "the designer's words" [--interpreted WHY]
  python direction.py --project DIR revoke [--scope T,T]
  python direction.py --project DIR brief propose|approve|change [--quote TEXT] [--source TEXT] [--simulated]
  python direction.py --project DIR gate [--topics T,T] [--before-brief]   exit 0 = go, 2 = wait (with the reason)

Topics may have parts: `characters.fur` is inside `characters`. Exit codes: 0 done, 2 refused or waiting. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile

SCHEMA = "gds.direction/1"
REL = os.path.join(".gds", "direction.json")
HOMES = (".gds", ".mm")        # the game's own decisions first; .mm only for a 3D job outside a game project
RESOLVED = ("confirmed", "delegated", "excluded")

# What a brief must settle before production, by kind of job. A topic may be excluded, never skipped in silence.
TOPICS = {
    "game": {
        "audience": "a chi è rivolto", "emotion": "cosa deve provare chi gioca", "identity": "cosa lo rende riconoscibile",
        "difference": "cosa fa di diverso dai giochi affini", "first-seconds": "azioni dei primi secondi", "loop": "ciclo di gioco",
        "goals": "obiettivi", "obstacles": "ostacoli e avversari", "failure": "fallimento e ripartenza", "difficulty": "difficoltà",
        "progression": "progressione", "pacing": "ritmo", "exploration": "esplorazione", "story": "trama e testi", "places": "ambienti",
        "characters": "personaggi", "animation": "animazioni", "camera": "telecamera", "controls": "controlli",
        "interface": "interfaccia", "accessibility": "accessibilità", "look": "estetica", "sound": "suono",
        "platform": "piattaforme e motore", "performance": "prestazioni", "duration": "durata", "resources": "risorse e vincoli",
        "prototype": "cosa si realizza per primo", "acceptance": "come si giudica il risultato"},
    "asset": {
        "function": "a cosa serve", "personality": "personalità", "shape": "forma e silhouette", "materials": "materiali",
        "references": "riferimenti", "camera": "distanza della camera", "movement": "movimento", "acceptance": "come si giudica"},
    "animation": {"intention": "intenzione", "movement": "movimento e peso", "contacts": "contatti ed eventi", "camera": "camera",
                  "acceptance": "come si giudica"},
    "look": {"mood": "atmosfera", "light": "luce", "camera": "camera", "acceptance": "come si giudica"},
    "fix": {},                     # a technical correction inside an approved design: nothing to interview
}

# The words of a delegation. The parent understands the sentence; this only refuses the two mistakes that cost the designer control:
# a negated sentence and a quoted example.
_TU = re.compile(r"\b(?:fai|fare|faccia|scegli|scegliere|scelga|decidi|decidere|decida|pensaci|vedi)\s+(?:\w+\s+){0,2}?tu\b"
                 r"|\b(?:you\s+(?:choose|decide)|(?:choose|decide)\s+(?:\w+\s+){0,2}?(?:for\s+me|yourself))\b|\bcarta\s+bianca\b", re.I)
_NEG = re.compile(r"\b(?:non|senza|mai|nemmeno|don'?t|not|never|without)\b", re.I)
_QUOTED = re.compile(r"«[^»]*»|“[^”]*”|\"[^\"]*\"|‘[^’]*’|`[^`]*`")


def reads_as_delegation(text: str) -> str:
    """'yes' | 'negated' | 'quoted' (only as an example) | 'absent'."""
    plain = _QUOTED.sub(lambda m: " " * len(m.group()), text or "")
    hits = list(_TU.finditer(plain))
    if not hits:
        return "quoted" if _TU.search(text or "") else "absent"
    for m in hits:
        clause = re.split(r"[.,;:!?\n]", plain[:m.start()])[-1]
        if not _NEG.search(clause):
            return "yes"
    return "negated"


class Refused(Exception):
    """The action would take a decision away from the designer, or claims something that did not happen."""


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def found(project: str) -> str | None:
    """The direction file of this project, or None."""
    for home in HOMES:
        p = os.path.join(os.path.abspath(project), home, "direction.json")
        if os.path.exists(p):
            return p
    return None


def path_of(project: str) -> str:
    return found(project) or os.path.join(os.path.abspath(project), REL)


def new_state(kind: str = "game") -> dict:
    return {"schema": SCHEMA, "kind": kind, "created": now(), "delegations": [], "questions": [], "topics": {},
            "brief": {"status": "draft", "revision": 0}}


def load(project: str) -> dict | None:
    """None when the project has no direction file. A damaged file raises: it is never read as 'everything is allowed'."""
    p = path_of(project)
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise Refused(f"{REL} non è leggibile ({e}): ripristinalo da git, le decisioni non si indovinano")
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise Refused(f"{REL}: schema {data.get('schema') if isinstance(data, dict) else None!r}, atteso {SCHEMA!r}")
    return data


def save(project: str, state: dict, home: str | None = None) -> None:
    p = found(project) or os.path.join(os.path.abspath(project), home or HOMES[0], "direction.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".direction-", suffix=".json", dir=os.path.dirname(p))
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, p)


def split(text) -> list[str]:
    return [t.strip().lower() for t in re.split(r"[,\s]+", text or "") if t.strip()]


def covers(scope: str, topic: str) -> bool:
    return scope == "all" or topic == scope or topic.startswith(scope + ".")


def scopes(state: dict) -> list[str]:
    return [s for d in state["delegations"] if not d.get("revoked") for s in d["scope"]]


def reserved(state: dict) -> list[str]:
    """Topics the designer kept or took back after a delegation: they win over a wider scope."""
    return state.get("reserved", [])


def words(state: dict, topic: str) -> str | None:
    """The words that settled a topic: its own line, else its parent's."""
    while topic:
        if topic in state["topics"]:
            return state["topics"][topic].get("text")
        topic = topic.rpartition(".")[0]
    return None


def is_delegated(state: dict, topic: str) -> bool:
    if any(covers(r, topic) for r in reserved(state)):
        return False
    return any(covers(s, topic) for s in scopes(state))


def mode(state: dict) -> str:
    s = scopes(state)
    if "all" in s and not reserved(state):
        return "full"
    return "partial" if s else "guided"


def status_of(state: dict, topic: str) -> str:
    """The state of a topic: its own line, else its parent's. An open question on it always wins."""
    if any(q["status"] == "open" and any(covers(t, topic) or covers(topic, t) for t in q["topics"]) for q in state["questions"]):
        return "open"
    probe = topic
    while probe:
        if probe in state["topics"]:
            return state["topics"][probe]["status"]
        probe = probe.rpartition(".")[0]
    return "missing"


def missing(state: dict) -> list[str]:
    """Topics of this kind of job that nobody settled. A trial counts as covered: it carries its experiment and its criterion."""
    return [t for t in TOPICS.get(state["kind"], {}) if status_of(state, t) not in RESOLVED + ("trial",)]


def put(state: dict, topic: str, **values) -> None:
    """Change one topic and keep what it was before."""
    old = state["topics"].get(topic)
    history = (old.pop("history", []) + [old]) if old else []
    state["topics"][topic] = dict(values, at=now(), **({"history": history} if history else {}))


def known(state: dict, topics: list[str]) -> list[str]:
    if not topics:
        raise Refused("serve almeno un tema (--topics)")
    names = TOPICS.get(state["kind"], {})
    bad = [t for t in topics if names and t.split(".")[0] not in names]
    if bad:
        raise Refused(f"temi sconosciuti per «{state['kind']}»: {', '.join(bad)}. Validi: {', '.join(names)}")
    return topics


def touch_brief(state: dict, topics: list[str]) -> None:
    """A settled topic that changes after the approval is written on the brief, so its consequences are looked at and nothing else."""
    b = state["brief"]
    if b["status"] == "approved":
        b["changed"] = sorted(set(b.get("changed", [])) | set(topics))
    elif b["status"] == "proposed":
        b["status"] = "draft"


# ---------------------------------------------------------------------------------------------------- actions
def ask(state, topics, question):
    topics = known(state, topics)
    mine = [t for t in topics if is_delegated(state, t)]
    if len(mine) == len(topics):
        raise Refused(f"{', '.join(mine)}: delegato alla skill. Decidi e scrivi il perché (decide), non richiederlo")
    q = {"id": f"Q-{len(state['questions']) + 1:03d}", "topics": topics, "question": question, "status": "open", "asked": now()}
    state["questions"].append(q)
    return q


def answer(state, qid, text, source, topics=None, simulated=False):
    q = next((x for x in state["questions"] if x["id"] == qid.upper()), None)
    if q is None:
        raise Refused(f"{qid}: domanda sconosciuta")
    if not (text or "").strip() or not (source or "").strip():
        raise Refused("una risposta ha le parole del designer (--text) e da dove arrivano (--source)")
    settled = known(state, topics) if topics else q["topics"]
    changed = [t for t in settled if t in state["topics"]]
    q.update(status="answered", answer=text, source=source, answered=now(), **({"simulated": True} if simulated else {}))
    for t in settled:
        put(state, t, status="confirmed", text=text, source=source, question=q["id"], **({"simulated": True} if simulated else {}))
    if changed:
        touch_brief(state, changed)
    left = [t for t in q["topics"] if t not in settled and status_of(state, t) not in RESOLVED]
    return {"settled": settled, "stillOpen": left}


def decide(state, topics, text, why, touches=()):
    topics = known(state, topics)
    outside = [t for t in topics if not is_delegated(state, t)]
    if outside:
        raise Refused(f"{', '.join(outside)}: è una scelta del designer, non delegata. Chiedi (ask) e aspetta la risposta")
    linked = [t for t in touches if not is_delegated(state, t) and status_of(state, t) not in RESOLVED]
    if linked:
        raise Refused(f"questa scelta condiziona {', '.join(linked)}, che è del designer: spiega il legame e chiedi solo quello")
    if not (why or "").strip():
        raise Refused("una scelta delegata ha il suo perché (--why)")
    for t in topics:
        put(state, t, status="delegated", text=text, why=why)
    touch_brief(state, topics)


def settle(state, topics, status, **values):
    for t in known(state, topics):
        put(state, t, status=status, **values)
    for q in state["questions"]:
        if q["status"] == "open" and all(status_of_line(state, t) in RESOLVED + ("trial",) for t in q["topics"]):
            q["status"] = "closed"
    touch_brief(state, topics)


def status_of_line(state, topic):
    return state["topics"].get(topic, {}).get("status", "missing")


def reopen(state, topics, why):
    for t in known(state, topics):
        put(state, t, status="open", why=why)
    touch_brief(state, topics)


def delegate(state, scope, quote, interpreted=None):
    if scope != ["all"]:
        known(state, scope)
    verdict = reads_as_delegation(quote)
    if verdict == "negated":
        raise Refused(f"«{quote}» nega la delega: il designer tiene il controllo")
    if verdict == "quoted":
        raise Refused("«fai tu» compare solo come citazione o esempio: non è una delega")
    if verdict == "absent" and not (interpreted or "").strip():
        raise Refused("nessuna delega esplicita in quelle parole. Se il senso è chiaro lo stesso, scrivi perché con --interpreted")
    d = {"id": f"DEL-{len(state['delegations']) + 1:02d}", "scope": scope, "quote": quote, "at": now()}
    if verdict == "absent":
        d["interpreted"] = interpreted
    state["delegations"].append(d)
    state["reserved"] = [r for r in reserved(state) if not any(covers(s, r) for s in scope)]
    return d


def revoke(state, scope=None):
    """Without a scope every delegation ends. With one, only that part goes back to the designer; what was already chosen stays."""
    if not scope:
        for d in state["delegations"]:
            d.setdefault("revoked", now())
        state["reserved"] = []
        return
    known(state, scope)
    for d in state["delegations"]:
        if not d.get("revoked") and all(any(covers(s, x) for s in scope) for x in d["scope"]):
            d["revoked"] = now()
    state["reserved"] = sorted(set(reserved(state)) | {s for s in scope if any(covers(x, s) for x in scopes(state))})


def brief(state, action, quote=None, source=None, simulated=False):
    b = state["brief"]
    if action == "propose":
        gaps = missing(state)
        if gaps:
            raise Refused("il brief non è completo, mancano: " + ", ".join(gaps))
        b.update(status="proposed", revision=b["revision"] + 1, proposed=now())
    elif action == "change":
        b.update(status="draft", note=quote or "")
    else:
        if b["status"] != "proposed":
            raise Refused("prima si mostra il brief completo (brief propose), poi si approva")
        gaps = missing(state)
        if gaps:
            raise Refused("dopo la proposta si sono riaperti: " + ", ".join(gaps))
        if mode(state) == "full":
            b.update(status="approved", by="delegation", at=now())
        elif not (quote or "").strip() or not (source or "").strip():
            raise Refused("l'approvazione è del designer: servono le sue parole (--quote) e da dove arrivano (--source)")
        else:
            b.update(status="approved", by="designer", quote=quote, source=source, at=now())
        fake = simulated or any(v.get("simulated") for v in state["topics"].values())
        b.pop("changed", None)
        if fake:
            b["simulated"] = True
    return b


def gdd_status(project: str) -> str | None:
    """`status:` of GDD.md: draft | locked | ... None when there is no GDD or it does not say."""
    try:
        with open(os.path.join(project, "GDD.md"), encoding="utf-8-sig") as f:
            found = re.search(r"^\W*status\W*:\W*([A-Za-z]+)", f.read(20000), re.M)
    except OSError:
        return None
    return found.group(1).lower() if found else None


def gate(project: str, topics=(), before_brief=False, state=None) -> dict:
    """May work that depends on TOPICS start? {"ok", "reason", "topics", "mode"}.
    before_brief: research, tool checks, comparisons and the prototypes the designer chose; only their own topics must be settled.
    A project made before this file existed keeps working, unless its own GDD says it is still a draft."""
    if state is None:
        state = load(project)
    if state is None:
        if gdd_status(project) == "draft" and not before_brief:
            return {"ok": False, "reason": "GDD.md è ancora una bozza: il designer non l'ha approvata", "topics": [], "mode": "guided"}
        return {"ok": True, "reason": "progetto senza direction.json: valgono le scelte già scritte", "topics": [], "mode": "legacy"}
    waiting = [t for t in topics if status_of(state, t) not in RESOLVED]
    if waiting:
        return {"ok": False, "reason": "decisione aperta: " + ", ".join(waiting), "topics": waiting, "mode": mode(state)}
    if not before_brief and state["kind"] != "fix" and state["brief"]["status"] != "approved":
        return {"ok": False, "reason": "brief non ancora approvato", "topics": [], "mode": mode(state)}
    return {"ok": True, "reason": "", "topics": [], "mode": mode(state)}


def overview(state: dict) -> dict:
    names = TOPICS.get(state["kind"], {})
    return {"mode": mode(state), "kind": state["kind"], "delegated": scopes(state), "reserved": reserved(state),
            "open": [{k: q[k] for k in ("id", "topics", "question")} for q in state["questions"] if q["status"] == "open"],
            "missing": missing(state), "trials": [t for t, v in state["topics"].items() if v["status"] == "trial"],
            "settled": sum(status_of(state, t) in RESOLVED for t in names), "of": len(names), "brief": state["brief"]}


def text_of(state: dict) -> str:
    o, names = overview(state), TOPICS.get(state["kind"], {})
    word = {"guided": "guidata: decide il designer", "partial": "delega parziale: " + ", ".join(o["delegated"]), "full": "delega completa"}
    lines = [f"direzione {word[o['mode']]} · temi {o['settled']}/{o['of']} · brief {o['brief']['status']}"]
    lines += [f"  aspetta risposta {q['id']}: {q['question']}" for q in o["open"]]
    if o["missing"]:
        lines.append("  ancora da definire: " + ", ".join(names.get(t, t) for t in o["missing"]))
    if o["brief"].get("changed"):
        lines.append("  cambiati dopo l'approvazione, da rivedere: " + ", ".join(o["brief"]["changed"]))
    return "\n".join(lines)


def main(argv=None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--kind", choices=sorted(TOPICS), default="game")
    i.add_argument("--home", choices=HOMES, default=HOMES[0], help=".mm for a 3D job outside a game project")
    sub.add_parser("status").add_argument("--json", action="store_true")
    flags = {"ask": ("topics", "question"), "answer": ("text", "source"), "decide": ("topics", "text", "why"),
             "exclude": ("topics", "source"), "trial": ("topics", "experiment", "criterion"), "reopen": ("topics", "why"),
             "delegate": ("scope", "quote")}
    for name, needed in flags.items():
        s = sub.add_parser(name)
        if name == "answer":
            s.add_argument("id")
            s.add_argument("--topics")
            s.add_argument("--simulated", action="store_true", help="test data, not a real answer of the designer")
        for f in needed:
            s.add_argument("--" + f, required=True)
        if name == "decide":
            s.add_argument("--touches", default="")
        if name == "delegate":
            s.add_argument("--interpreted")
    sub.add_parser("revoke").add_argument("--scope")
    b = sub.add_parser("brief")
    b.add_argument("action", choices=("propose", "approve", "change"))
    b.add_argument("--quote")
    b.add_argument("--source")
    b.add_argument("--simulated", action="store_true")
    g = sub.add_parser("gate")
    g.add_argument("--topics", default="")
    g.add_argument("--before-brief", action="store_true")
    a = ap.parse_args(argv)
    try:
        state = load(a.project)
        if a.cmd == "gate":
            out = gate(a.project, split(a.topics), a.before_brief, state)
            print(json.dumps(out, ensure_ascii=False))
            return 0 if out["ok"] else 2
        if a.cmd == "init":
            if state is None:
                state = new_state(a.kind)
                save(a.project, state, a.home)
            print(json.dumps(dict(overview(state), ok=True), ensure_ascii=False))
            return 0
        if state is None:
            raise Refused(f"manca {REL}: prima `direction.py --project DIR init`")
        if a.cmd == "status":
            print(json.dumps(overview(state), ensure_ascii=False) if a.json else text_of(state))
            return 0
        out = {}
        if a.cmd == "ask":
            out = ask(state, split(a.topics), a.question)
        elif a.cmd == "answer":
            out = answer(state, a.id, a.text, a.source, split(a.topics) or None, a.simulated)
        elif a.cmd == "decide":
            decide(state, split(a.topics), a.text, a.why, split(a.touches))
        elif a.cmd == "exclude":
            settle(state, split(a.topics), "excluded", source=a.source)
        elif a.cmd == "trial":
            settle(state, split(a.topics), "trial", experiment=a.experiment, criterion=a.criterion)
        elif a.cmd == "reopen":
            reopen(state, split(a.topics), a.why)
        elif a.cmd == "delegate":
            out = delegate(state, split(a.scope), a.quote, a.interpreted)
        elif a.cmd == "revoke":
            revoke(state, split(a.scope))
        else:
            out = brief(state, a.action, a.quote, a.source, a.simulated)
        save(a.project, state)
        o = overview(state)
        print(json.dumps(dict(out, ok=True, mode=o["mode"], missing=len(o["missing"]), waiting=[q["id"] for q in o["open"]]),
                         ensure_ascii=False))
        return 0
    except Refused as e:
        print(json.dumps({"ok": False, "reason": str(e)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
