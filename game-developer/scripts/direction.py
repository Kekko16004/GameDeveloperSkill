#!/usr/bin/env python3
"""direction.py: who decides what in this game, what is still open, and whether production may start.

The user is the game designer. Every new project starts GUIDED: the skill interviews, the designer decides. Only an explicit
delegation ("fai tu per il pelo", "fai tu per tutto il gioco") moves a choice to the skill, and only inside its scope.
State: PROJECT/.gds/direction.json, one per project (a new project is guided again). Read by tasks.py, which does not hand out or
start a row whose decision is open, and by master-modeller, so only one of the two skills asks. master-modeller working alone keeps
it in .mm/direction.json (init --home .mm). The same file is shipped in both skills.

  python direction.py --project DIR init [--kind game|character|asset|animation|look|fix] [--home .gds|.mm]
  python direction.py --project DIR status [--json]                     mode, open questions, topics still missing, brief
  python direction.py --project DIR ask --topics T[,T] --question TEXT [--deeper WHY]  -> Q-001 (sending a question is not an answer)
  python direction.py --project DIR answer Q-001 --text TEXT --source TEXT [--topics T,T] [--simulated]
  python direction.py --project DIR said --topics T --text TEXT --source TEXT [--simulated]    what the designer said unasked
  python direction.py --project DIR show [--topics T,T]                 every decision in words, to resume or to write the page
  python direction.py --project DIR decide --topics T --text TEXT --why TEXT [--touches T,T]    only inside a delegation
  python direction.py --project DIR exclude --topics T --source TEXT    not part of this game
  python direction.py --project DIR trial --topics T --experiment TEXT --criterion TEXT         to be settled by a prototype
  python direction.py --project DIR reopen --topics T --why TEXT
  python direction.py --project DIR delegate --scope all|T[,T] --quote "the designer's words" [--interpreted WHY]
  python direction.py --project DIR revoke [--scope T,T]                with a scope, what the skill had chosen there opens again
  python direction.py --project DIR reserve --topics T --quote TEXT     "this one is mine": wins over any wider delegation
  (every command that writes the designer's words takes --simulated: test data, and the project says so)
  python direction.py --project DIR brief propose|approve|change|confirm [--quote TEXT] [--source TEXT] [--simulated] [--interpreted WHY]
                                                                        confirm: a yes to what changed after the approval, nothing stops
  python direction.py --project DIR gate [--topics T,T] [--before-brief]   exit 0 = go, 2 = wait (with the reason)

Topics may have parts: `characters.fur` is inside `characters`. Exit codes: 0 done, 2 refused or waiting. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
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
    "character": {
        "function": "che parte ha e dove si vede", "personality": "chi è", "face": "volto", "body": "corpo e silhouette", "fur": "pelo, capelli o pelle",
        "costume": "costume e oggetti", "movement": "movimento ed espressioni", "materials": "materiali", "references": "riferimenti",
        "camera": "distanza della camera", "acceptance": "come si giudica"},
    "asset": {
        "function": "a cosa serve", "personality": "personalità", "shape": "forma e silhouette", "materials": "materiali",
        "references": "riferimenti", "camera": "distanza della camera", "movement": "movimento", "acceptance": "come si giudica"},
    "animation": {"intention": "intenzione", "movement": "movimento e peso", "contacts": "contatti ed eventi", "camera": "camera",
                  "acceptance": "come si giudica"},
    "look": {"mood": "atmosfera", "light": "luce", "camera": "camera", "acceptance": "come si giudica"},
    "fix": {},                     # a technical correction inside an approved design: nothing to interview
}

OURS = ("performance",)         # technique: the skill proposes it in the brief, the designer only says if something must change
# The parts of a wide topic. «On the rooftops» settles that there are rooftops, not which ones nor at what hour: what nobody asked is a hint in
# `status`, not a gate. When every part is settled the topic is.
PARTS = {"characters": ("species", "personality", "face", "fur", "costume"), "places": ("where", "time", "paths"),
         "look": ("style", "light", "materials"), "controls": ("actions", "feel", "help")}

# The words of a delegation. The parent understands the sentence; this only refuses the two mistakes that cost the designer control:
# a negated sentence and a quoted example.
_TU = re.compile(r"\b(?:(?:fai|fare|faccia|scegli|scegliere|scelga|decidi|decidere|decida|pensaci)\s+(?:\w+\s+){0,2}?|vedi\s+)tu\b"
                 r"|\b(?:you\s+(?:choose|decide)|(?:choose|decide)\s+(?:\w+\s+){0,2}?(?:for\s+me|yourself))\b|\bcarta\s+bianca\b", re.I)
_NEG = re.compile(r"\b(?:non|senza|mai|nemmeno|don'?t|not|never|without)\b", re.I)
_QUOTED = re.compile(r"«[^»]*»|“[^”]*”|„[^“”]*[“”]|‹[^›]*›|\"[^\"]*\"|‘[^’]*’|(?<!\w)'[^'\n]{2,80}'(?!\w)|`[^`]*`|^[ \t]*>.*$", re.M)
_IDIOM = re.compile(r"\bnon\s+(?:lo\s+)?(?:so|saprei)\b|\bnon\s+ho\s+preferenz\w+|\bnon\s+(?:mi|m'|ci)\s*(?:importa|interessa|cambia)\b", re.I)
_IF = re.compile(r"\b(?:se|quando|qualora|cosa|come|quale|if|what|whether)\b", re.I)
_PART = re.compile(r"\bper\s+(?:il|la|lo|l'|i|gli|le)\s*(?!resto\b|tutto\b|gioco\b|rest\b)\w+|\b(?:solo|soltanto|tranne|eccetto|a\s+parte|only|except)\b", re.I)
_REFUSAL = re.compile(r"^\W*(?:no|non|nope|not|aspetta|wait)\b|\bnon\s+(?:mi\s+)?(?:va|convince|piace|approvo|ci\s+siamo)\b|\b(?:ma|però|tranne|eccetto|correggi|cambia|da\s+cambiare|but|except|change)\b", re.I)

_UNSURE = re.compile(r"\b(?:non\s+(?:lo\s+)?(?:so|saprei)|non\s+(?:ho|sono)\s+(?:ancora\s+)?(?:deciso|sicur[oa])|sono\s+indecis[oa]|(?:i\s+)?(?:don'?t|do\s+not)\s+know|(?:i'?m\s+)?not\s+sure)\b", re.I)
# putting it off is not choosing: «ci penso», «vediamo», «dipende» alone; «decidiamo dopo il salto» or «dipende dalla luce» say something
_LATER = re.compile(r"^\W*(?:(?:e|ma|boh|mah|beh|per\s+ora|adesso|forse|magari)\s+)*(?:(?:ci|ti|vi)\s+(?:devo\s+|voglio\s+)?(?:penso|pensare|pensiamo|ripenso|ragiono)(?:\s+su)?|"
                    r"(?:devo|dobbiamo|fammi|fammici|lasciami|lasciamici)\s+pensar\w*(?:\s+su)?|(?:vediamo|vedremo|dipende|vedo)|(?:lo\s+)?(?:decid\w+|vediamo|vedremo|scegli\w+)|"
                    r"che\s+ne\s+so|it\s+depends|(?:let\s+me|i'?ll|we'?ll)\s+(?:think(?:\s+about\s+it)?|see|decide))"
                    r"(?:\s+(?:un\s+(?:attimo|po'?)|dopo|poi|più\s+(?:tardi|avanti)|domani|insieme|later|tomorrow))*\W*$", re.I)
_BETWEEN = re.compile(r"\s*(?:ancora\s+|bene\s+)?(?:se|quale|quali|che|cosa|come|dove|quanto|quando|chi|if|which|what|how|where|whether)\b", re.I)
_EMPTY = re.compile(r"\b(?:b+o+h+|bho|mah|beh|uh+m*|m{2,}|eh|non\s+ne\s+ho\s+idea|(?:nessun|no)a?\s+idea|non\s+ci\s+ho\s+(?:mai\s+|ancora\s+)?pensato|non\s+ho\s+preferenz\w+|"
                    r"(?:è|e'|per\s+me\s+è)\s+(?:uguale|lo\s+stesso|indifferente)|fa\s+lo\s+stesso|indifferente|come\s+vuoi|dimmi\s+tu|tu\s+che\s+(?:dici|ne\s+pensi)|"
                    r"(?:tu\s+)?(?:che\s+)?(?:cosa\s+)?(?:mi\s+consigli|consigliami)|whatever|dunno|forse|magari|sinceramente|onestamente|davvero|dire|ancora|per\s+ora|adesso|proprio|maybe|yet|i)\b", re.I)


def says_nothing(text: str) -> bool:
    """«Non lo so», «boh», «ci penso», «non so se di giorno o di notte»: words, but no choice in them. One thing said beside them is an answer."""
    later = False
    for part in re.split(r"[.,;:!?…\n]|\s+(?:ma|però|but)\s+", text or ""):
        if _LATER.match(part):
            later = True
            continue
        doubt = _UNSURE.search(part)
        if doubt and _BETWEEN.match(part[doubt.end():]):
            part = part[:doubt.start()]
        if re.search(r"\w", _EMPTY.sub(" ", _UNSURE.sub(" ", part))):
            return False
    return bool(later or _UNSURE.search(text or "") or _EMPTY.search(text or ""))


def reads_as_delegation(text: str) -> str:
    """'yes' | 'negated' | 'quoted' (only as an example) | 'conditional' (a question or an "if") | 'absent'."""
    plain = _QUOTED.sub(lambda m: " " * len(m.group()), text or "")
    hits = list(_TU.finditer(plain))
    if not hits:
        return "quoted" if _TU.search(text or "") else "absent"
    verdicts = []
    for m in hits:
        clause = _IDIOM.sub(" ", re.split(r"[.,;:!?\n]", plain[:m.start()])[-1])
        asked = re.match(r"[^.,;:!\n]{0,40}\?", plain[m.end():])
        verdicts.append("negated" if _NEG.search(clause) else "conditional" if asked or _IF.search(clause) else "yes")
    return next((v for v in ("yes", "negated", "conditional") if v in verdicts))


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
    rel = os.path.relpath(p, os.path.abspath(project)).replace(os.sep, "/")
    back = (f"rimetti {rel}.bak (l'ultima versione buona) o quella di git" if os.path.exists(p + ".bak")
            else "rimetti la versione di git; se non c'è, spostalo da parte, rifai `init` e riscrivi le scelte da DECISIONI.md con `said`")
    try:
        with open(p, encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise Refused(f"{rel} è rovinato ({e}). Le decisioni non si indovinano: {back}")
    schema = data.get("schema") if isinstance(data, dict) else None
    if isinstance(schema, str) and re.fullmatch(r"gds\.direction/\d+", schema) and int(schema.rpartition("/")[2]) > int(SCHEMA.rpartition("/")[2]):
        raise Refused(f"{rel} è stato scritto da una versione più nuova della skill ({schema}, qui {SCHEMA}): aggiorna la skill, non toccare il file")
    wrong = [] if isinstance(data, dict) and schema == SCHEMA else ["schema"]
    if not wrong:
        wrong = [k for k, t in (("kind", str), ("delegations", list), ("questions", list), ("topics", dict), ("brief", dict)) if not isinstance(data.get(k), t)]
        wrong += ["kind"] if not wrong and data["kind"] not in TOPICS else []
        wrong += [f"topics.{t}" for t, v in (data.get("topics") or {}).items() if not isinstance(v, dict) or "status" not in v] if not wrong else []
        wrong += ["questions"] if not wrong and not all(isinstance(q, dict) and {"id", "topics", "question", "status"} <= set(q) for q in data["questions"]) else []
        wrong += ["delegations"] if not wrong and not all(isinstance(d, dict) and isinstance(d.get("scope"), list) for d in data["delegations"]) else []
        wrong += ["brief.status"] if not wrong and data["brief"].get("status") not in ("draft", "proposed", "approved") else []
    if wrong:
        raise Refused(f"{rel} è rovinato (campo mancante o sbagliato: {', '.join(wrong)}). Le decisioni non si indovinano: {back}")
    return data


def save(project: str, state: dict, home: str | None = None) -> None:
    p = found(project) or os.path.join(os.path.abspath(project), home or HOMES[0], "direction.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".direction-", suffix=".json", dir=os.path.dirname(p))
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
        f.write("\n")
    if os.path.exists(p):                                  # the state just read was valid: keep it one step back
        shutil.copyfile(p, p + ".bak")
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
    """The narrower word wins: "the jump is mine" stands inside "you do the controls", and "you do the tail key" inside "the controls are mine"."""
    def narrowest(names):
        return max((0 if n == "all" else len(n) for n in names if covers(n, topic)), default=-1)
    return narrowest(scopes(state)) > narrowest(reserved(state))


def may_decide(state: dict, topic: str) -> bool:
    """A delegation, or the technique: that is always ours, and it is shown in the brief."""
    return is_delegated(state, topic) or (topic.split(".")[0] in OURS and not any(covers(r, topic) for r in reserved(state)))


def decided_by_designer(state: dict, topic: str) -> dict | None:
    """The line where the designer settled this topic (its own, or its parent's), or None."""
    while topic:
        row = state["topics"].get(topic)
        if row:
            return row if row["status"] in ("confirmed", "excluded") else None
        topic = topic.rpartition(".")[0]
    return None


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
    parts = [state["topics"].get(f"{topic}.{p}", {}).get("status") for p in PARTS.get(topic, ())]
    return "confirmed" if parts and all(p in RESOLVED for p in parts) else "missing"


def to_deepen(state: dict) -> list[str]:
    """Parts of a wide topic the designer only mentioned. An answer to a question about places, look or controls has gone deep already;
    the protagonist needs every part. What is delegated or not in the game is never on this list."""
    out = []
    for t, parts in PARTS.items():
        row = state["topics"].get(t) if state["kind"] == "game" else None
        if row and row["status"] == "confirmed" and (t == "characters" or not row.get("question")):
            out += [f"{t}.{p}" for p in parts if f"{t}.{p}" not in state["topics"] and not is_delegated(state, f"{t}.{p}")]
    return out


def missing(state: dict) -> list[str]:
    """Topics of this kind of job that nobody settled. A trial counts as covered: it carries its experiment and its criterion."""
    return [t for t in TOPICS.get(state["kind"], {}) if status_of(state, t) not in RESOLVED + ("trial",)]


def put(state: dict, topic: str, **values) -> None:
    """Change one topic and keep what it was before. Words added to a choice of the designer do not hide the first ones."""
    old = state["topics"].get(topic)
    if old and old["status"] == values["status"] == "confirmed" and old.get("text") != values.get("text"):
        values["earlier"] = old.get("earlier", []) + [old["text"]]
    if old and values["status"] == "trial":                # an experiment on their words does not replace them
        values.update({k: old[k] for k in ("text", "source", "earlier") if old.get(k) and k not in values})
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
def ask(state, topics, question, deeper=None):
    topics = known(state, topics)
    done = {t: row["text"] for t in topics for row in [state["topics"].get(t)] if row and row["status"] == "confirmed"}
    if done and not (deeper or "").strip():
        raise Refused("già deciso: " + "; ".join(f"{t} = «{v}»" for t, v in done.items()) + ". Non si richiede: per andare più a fondo --deeper PERCHÉ, per cambiare `reopen`")
    mine = [t for t in topics if is_delegated(state, t)]
    if len(mine) == len(topics):
        raise Refused(f"{', '.join(mine)}: delegato alla skill. Decidi e scrivi il perché (decide), non richiederlo")
    q = {"id": f"Q-{len(state['questions']) + 1:03d}", "topics": topics, "question": question, "status": "open", "asked": now()}
    state["questions"].append(q)
    return q


def needs_a_choice(text):
    if says_nothing(text):
        raise Refused(f"«{text}» non è una scelta: resta aperta. Proponi la strada che consigli e una diversa, con ciò che cambia giocando, e chiedi quale; "
                      "se preferisce provarle `trial`, se lascia a te `delegate` con le sue parole")


def answer(state, qid, text, source, topics=None, simulated=False):
    q = next((x for x in state["questions"] if x["id"] == qid.upper()), None)
    if q is None:
        raise Refused(f"{qid}: domanda sconosciuta")
    if not (text or "").strip() or not (source or "").strip():
        raise Refused("una risposta ha le parole del designer (--text) e da dove arrivano (--source)")
    if q["status"] != "open":
        raise Refused(f"{q['id']} ha già la sua risposta («{q.get('answer', '')}»): per cambiarla `reopen --topics {','.join(q['topics'])}` e una domanda nuova")
    if reads_as_delegation(text) == "yes" and len(re.findall(r"\w+", text)) <= 6:
        raise Refused(f"«{text}» è una delega, non una risposta: `delegate --scope {','.join(q['topics'])} --quote \"{text}\"`, poi `decide`")
    needs_a_choice(text)
    settled = known(state, topics) if topics else list(q["topics"])
    changed = [t for t in settled if t in state["topics"]]
    rest = [t for t in q["topics"] if not any(covers(s, t) for s in settled)]
    if rest:                                               # half an answer: the other half stays open, with the words already given
        q.setdefault("partial", []).append({"topics": settled, "text": text, "at": now()})
        q["topics"] = rest
    else:
        q.update(status="answered", answer=text, source=source, answered=now(), **({"simulated": True} if simulated else {}))
    for t in settled:
        put(state, t, status="confirmed", text=text, source=source, question=q["id"], **({"simulated": True} if simulated else {}))
    if changed:
        touch_brief(state, changed)
    return {"settled": settled, "stillOpen": rest}


def said(state, topics, text, source, simulated=False):
    """Something the designer said without being asked: a first message, a remark. It is theirs, also inside a delegation."""
    if not (text or "").strip() or not (source or "").strip():
        raise Refused("servono le parole del designer (--text) e da dove arrivano (--source)")
    needs_a_choice(text)
    changed = [t for t in known(state, topics) if t in state["topics"]]
    for t in topics:
        put(state, t, status="confirmed", text=text, source=source, **({"simulated": True} if simulated else {}))
    if changed:
        touch_brief(state, changed)
    close_settled(state)
    return {"settled": topics}


def close_settled(state):
    """Close the questions that have nothing left to ask."""
    for q in state["questions"]:
        if q["status"] == "open" and all(status_of_line(state, t) in RESOLVED + ("trial",) for t in q["topics"]):
            q["status"] = "closed"


def decide(state, topics, text, why, touches=()):
    topics = known(state, topics)
    outside = [t for t in topics if not may_decide(state, t)]
    if outside:
        raise Refused(f"{', '.join(outside)}: è una scelta del designer, non delegata. Chiedi (ask) e aspetta la risposta")
    theirs = [f"{t} («{row.get('text') or 'escluso'}»)" for t in topics for row in [decided_by_designer(state, t)] if row and t in state["topics"]]
    if theirs:
        raise Refused(f"l'ha già deciso il designer: {', '.join(theirs)}. Una delega non riscrive le sue parole: per cambiarle `reopen`, e solo se lo chiede")
    linked = [t for t in touches if not is_delegated(state, t) and status_of(state, t) not in RESOLVED]
    if linked:
        raise Refused(f"questa scelta condiziona {', '.join(linked)}, che è del designer: spiega il legame e chiedi solo quello")
    if not (why or "").strip():
        raise Refused("una scelta delegata ha il suo perché (--why)")
    for t in topics:
        put(state, t, status="delegated", text=text, why=why, **({"touches": list(touches)} if touches else {}))
    close_settled(state)
    touch_brief(state, topics)


def settle(state, topics, status, **values):
    for t in known(state, topics):
        put(state, t, status=status, **values)
    close_settled(state)
    touch_brief(state, topics)


def born_of(state, topics) -> list[str]:
    """What the skill chose because of these topics (decide --touches): when they change, those choices are looked at again."""
    return [t for t, row in state["topics"].items() if row["status"] == "delegated" and t not in topics
            and any(covers(a, b) or covers(b, a) for a in row.get("touches", []) for b in topics)]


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
    if verdict in ("absent", "conditional") and not (interpreted or "").strip():
        raise Refused("nessuna delega esplicita in quelle parole" + (": è una domanda o un «se»" if verdict == "conditional" else "")
                      + ". Se il senso è chiaro lo stesso, scrivi perché con --interpreted")
    if "all" in scope and not (interpreted or "").strip():
        said_there = [quote[m.start():].split(".")[0] for m in _TU.finditer(quote)]
        if said_there and all(_PART.search(x) for x in said_there):
            raise Refused(f"«{quote}» lascia solo una parte: usa --scope con quel tema; ciò che tiene per sé si scrive con `reserve`")
    d = {"id": f"DEL-{len(state['delegations']) + 1:02d}", "scope": scope, "quote": quote, "at": now()}
    if verdict != "yes":
        d["interpreted"] = interpreted
    state["delegations"].append(d)
    state["reserved"] = [r for r in reserved(state) if r not in scope]      # only naming that very part gives it away: a wider word never does
    for q in state["questions"]:                           # a question they left to us is no longer theirs to answer
        if q["status"] == "open":
            left = [t for t in q["topics"] if not is_delegated(state, t)]
            q["delegated"] = q.get("delegated", []) + [t for t in q["topics"] if t not in left]
            q.update(topics=left) if left else q.update(status="delegated")
    return d


def reserve(state, topics, quote):
    """"I decide this one": written also when nothing is delegated yet, so a later "you do the rest" does not take it."""
    if not (quote or "").strip():
        raise Refused("servono le parole con cui il designer lo tiene per sé (--quote)")
    state["reserved"] = sorted(set(reserved(state)) | set(known(state, topics)))
    end_delegation(state, topics)
    return {"reserved": state["reserved"], "reopened": hand_back(state, topics)}


def end_delegation(state, taken):
    """What was delegated inside these topics no longer is. The words of the delegation stay in the file, with what it covered."""
    for d in state["delegations"]:
        left = [x for x in d["scope"] if not any(covers(s, x) for s in taken)]
        if not d.get("revoked") and left != d["scope"]:
            d.setdefault("gave", d["scope"])
            d["scope"] = left or d["scope"]
            if not left:
                d["revoked"] = now()


def hand_back(state, scope):
    """What the skill had chosen in a part the designer takes back is a proposal again, not a decision."""
    back = [t for t, row in state["topics"].items() if row["status"] == "delegated" and any(covers(s, t) for s in scope)]
    for t in back:
        put(state, t, status="open", why="il designer lo decide", proposal=state["topics"][t].get("text"))
    if back:
        touch_brief(state, back)
    return back


def revoke(state, scope=None):
    """Without a scope every delegation ends and what was chosen stays. With one, that part goes back to the designer and opens again."""
    if not scope:
        for d in state["delegations"]:
            d.setdefault("revoked", now())
        state["reserved"] = []
        return
    known(state, scope)
    end_delegation(state, scope)
    state["reserved"] = sorted(set(reserved(state)) | {s for s in scope if any(covers(x, s) for x in scopes(state))})
    hand_back(state, scope)


def page_of(project):
    """The hash of "The game in one page" of GDD.md: the page the designer says yes to. None when it is not written yet."""
    try:
        with open(os.path.join(project, "GDD.md"), encoding="utf-8-sig") as f:
            part = re.search(r"^## The game in one page\s*\n(.*?)(?=^## |\Z)", f.read(), re.M | re.S)
    except OSError:
        return None
    return hashlib.sha256(part.group(1).strip().encode()).hexdigest()[:16] if part and part.group(1).strip() else None


def rewritten(state, page) -> bool:
    """The page the designer said yes to now says something else, and no topic was reopened to explain it. A page the skill was left to write is its own.
    A project approved before `seen` existed has nothing to compare."""
    b = state["brief"]
    return b["status"] == "approved" and b.get("by") == "designer" and bool(b.get("seen")) and page != b["seen"] and not b.get("changed")


def is_their_choice(state, quote) -> bool:
    """«Lo misuro io, ma con un tocco solo» is the answer that settled a changed topic: its «ma» describes the choice, it does not refuse it."""
    def plain(t):
        return " ".join(re.findall(r"\w+", (t or "").lower()))
    settled = [state["topics"].get(t, {}) for t in state["brief"].get("changed", [])]
    said_so = plain(re.sub(r"^\W*(?:sì|si|ok|va\s+bene|perfetto|yes)\b", "", quote or "", flags=re.I))
    return bool(said_so) and any(row.get("status") == "confirmed" and plain(row.get("text")) == said_so for row in settled)


def simulated(state) -> bool:
    """Is any word in here test data? Then the whole project is a trial, and nobody may read it as what a person wants."""
    return bool(state.get("simulated") or any(x.get("simulated") for x in [*state["topics"].values(), *state["delegations"], *state["questions"]]))


def brief(state, action, quote=None, source=None, fake=False, page=None, interpreted=None):
    b = state["brief"]
    if action in ("approve", "confirm") and mode(state) != "full" and _REFUSAL.search(quote or "") and not (interpreted or "").strip() \
            and not (action == "confirm" and is_their_choice(state, quote)):
        raise Refused(f"«{quote}» non è un sì pieno: `brief change` e la domanda sul punto da cambiare. Se lo è davvero, scrivi perché con --interpreted")
    if action == "confirm":
        if b["status"] != "approved" or not (b.get("changed") or rewritten(state, page)):
            raise Refused("non c'è nulla da confermare: serve un progetto approvato con dei temi cambiati dopo")
        waiting = [t for t in b.get("changed", []) if status_of(state, t) not in RESOLVED]
        if waiting:
            raise Refused("ancora aperti: " + ", ".join(waiting))
        if mode(state) != "full" and (not (quote or "").strip() or not (source or "").strip()):
            raise Refused("la conferma è del designer: servono le sue parole (--quote) e da dove arrivano (--source)")
        b.setdefault("confirmed", []).append({"topics": b.pop("changed", []), "quote": quote, "source": source, "at": now()})
        b["revision"] += 1
        if page:
            b["seen"] = page
    elif action == "propose":
        if b["status"] == "approved":
            raise Refused("il progetto è già approvato e riproporlo fermerebbe tutto. Per ciò che è cambiato: `brief confirm`; per rifarlo: `brief change`")
        gaps = missing(state)
        if gaps:
            raise Refused("il brief non è completo, mancano: " + ", ".join(gaps))
        b.update(status="proposed", revision=b["revision"] + 1, proposed=now(), page=page)
        if state["kind"] == "game" and page is None:
            b["warning"] = "GDD.md non ha ancora «The game in one page»: il designer deve vedere la pagina prima di dire sì"
        else:
            b.pop("warning", None)
    elif action == "change":
        if not (quote or "").strip():
            raise Refused("che cosa va cambiato? Scrivi le parole del designer con --quote")
        b.update(status="draft", note=quote)
    else:
        if b["status"] != "proposed":
            raise Refused("prima si mostra il brief completo (brief propose), poi si approva")
        gaps = missing(state)
        if gaps:
            raise Refused("dopo la proposta si sono riaperti: " + ", ".join(gaps))
        if state["kind"] == "game" and not (page and b.get("page")):
            raise Refused("nessuno può dire sì a una pagina che non c'è: scrivi «The game in one page» in GDD.md, rifai `brief propose`, mostragliela, poi si approva")
        if b.get("page") and page != b["page"]:
            raise Refused("la pagina di GDD.md è cambiata dopo che gliel'hai mostrata: `brief change`, mostrala di nuovo, poi si approva")
        if mode(state) == "full":
            b.update(status="approved", by="delegation", at=now())
        elif not (quote or "").strip() or not (source or "").strip():
            raise Refused("l'approvazione è del designer: servono le sue parole (--quote) e da dove arrivano (--source)")
        else:
            b.update(status="approved", by="designer", quote=quote, source=source, at=now())
        b["seen"] = page
        b.pop("changed", None)
        if fake or simulated(state):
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
    if not before_brief and rewritten(state, page_of(project)):
        return {"ok": False, "reason": "la pagina di GDD.md non è più quella a cui il designer ha detto sì: rimettila com'era, oppure mostragliela e `brief confirm --quote`", "topics": [], "mode": mode(state)}
    return {"ok": True, "reason": "", "topics": [], "mode": mode(state)}


def overview(state: dict) -> dict:
    names = TOPICS.get(state["kind"], {})
    return {"mode": mode(state), "kind": state["kind"], "delegated": scopes(state), "reserved": reserved(state),
            "open": [dict({k: q[k] for k in ("id", "topics", "question")}, **({"partial": q["partial"]} if q.get("partial") else {}))
                     for q in state["questions"] if q["status"] == "open"],
            "deepen": to_deepen(state), "simulated": simulated(state),
            "missing": missing(state), "trials": [t for t, v in state["topics"].items() if v["status"] == "trial"],
            "settled": sum(status_of(state, t) in RESOLVED for t in names), "of": len(names), "brief": state["brief"]}


def text_of(state: dict) -> str:
    o, names = overview(state), TOPICS.get(state["kind"], {})
    word = {"guided": "guidata: decide il designer", "partial": "delega parziale: " + ", ".join("tutto" if d == "all" else d for d in o["delegated"]), "full": "delega completa"}
    lines = [f"direzione {word[o['mode']]} · temi {o['settled']}/{o['of']} · brief {o['brief']['status']}" + (" · dati simulati, non parole di una persona" if o["simulated"] else "")]
    if o["reserved"]:
        lines.append("  tenuti dal designer: " + ", ".join(r + (" (deve ancora decidere)" if status_of(state, r) not in RESOLVED + ("trial",) else "") for r in o["reserved"]))
    for q in o["open"]:
        half = "; ".join(f"«{p['text']}»" for p in q.get("partial", []))
        lines.append(f"  aspetta risposta {q['id']}: {q['question']}" + (f" (ha già detto {half}; manca {', '.join(names.get(t, t) for t in q['topics'])})" if half else ""))
    if o["missing"]:
        lines.append("  ancora da definire: " + ", ".join(names.get(t, t) for t in o["missing"]))
    if o["deepen"]:
        lines.append("  detto solo in generale, da approfondire: " + ", ".join(o["deepen"]))
    if o["brief"].get("changed"):
        lines.append("  cambiati dopo l'approvazione, da rivedere (brief confirm): " + ", ".join(o["brief"]["changed"]))
    return "\n".join(lines)


def show_of(state: dict, only=()) -> str:
    """The decisions in words, one line each, with who took them: enough to resume or to write the page."""
    who = {"confirmed": "designer", "delegated": "skill", "excluded": "escluso", "trial": "da provare", "open": "aperto"}
    lines = []
    for t, row in state["topics"].items():
        if only and not any(covers(s, t) or covers(t, s) for s in only):
            continue
        said_so = [*row.get("earlier", []), row.get("text")]
        if row["status"] == "trial":
            said_so.append(f"prova: {row.get('experiment')} → {row.get('criterion')}")
        text = " · ".join(x for x in said_so if x) or row.get("proposal") or row.get("source") or ""
        lines.append(f"{t} [{who[row['status']]}] {text}" + (f" (perché: {row['why']})" if row.get("why") else ""))
    return "\n".join(lines) or "nessuna decisione ancora"


def main(argv=None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--kind", choices=sorted(TOPICS), help="game when not said")
    i.add_argument("--home", choices=HOMES, default=HOMES[0], help=".mm for a 3D job outside a game project")
    sub.add_parser("status").add_argument("--json", action="store_true")
    flags = {"ask": ("topics", "question"), "answer": ("text", "source"), "decide": ("topics", "text", "why"),
             "exclude": ("topics", "source"), "trial": ("topics", "experiment", "criterion"), "reopen": ("topics", "why"),
             "delegate": ("scope", "quote"), "said": ("topics", "text", "source"), "reserve": ("topics", "quote")}
    fake = "test data, not real words of the designer"
    for name, needed in flags.items():
        s = sub.add_parser(name)
        if name == "answer":
            s.add_argument("id")
            s.add_argument("--topics")
        for f in needed:
            s.add_argument("--" + f, required=True)
        if name not in ("ask", "decide", "reopen"):        # these three are ours: no words of the designer in them
            s.add_argument("--simulated", action="store_true", help=fake)
        if name == "ask":
            s.add_argument("--deeper", help="why a settled topic is asked again")
        if name == "decide":
            s.add_argument("--touches", default="")
        if name == "delegate":
            s.add_argument("--interpreted")
    s = sub.add_parser("revoke")
    s.add_argument("--scope")
    s.add_argument("--simulated", action="store_true", help=fake)
    sub.add_parser("show").add_argument("--topics")
    b = sub.add_parser("brief")
    b.add_argument("action", choices=("propose", "approve", "change", "confirm"))
    b.add_argument("--interpreted")
    b.add_argument("--quote")
    b.add_argument("--source")
    b.add_argument("--simulated", action="store_true", help=fake)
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
                state = new_state(a.kind or "game")
                save(a.project, state, a.home)
            elif a.kind and a.kind != state["kind"]:
                raise Refused(f"questo progetto è già «{state['kind']}»" + (": una correzione che non cambia il progetto si fa e basta, senza init" if a.kind == "fix"
                              else f": per un lavoro «{a.kind}» separato usa un'altra cartella"))
            print(json.dumps(dict(overview(state), ok=True), ensure_ascii=False))
            return 0
        if state is None:
            raise Refused(f"manca {REL}: prima `direction.py --project DIR init`")
        if a.cmd == "status":
            print(json.dumps(overview(state), ensure_ascii=False) if a.json else text_of(state))
            return 0
        if a.cmd == "show":
            print(show_of(state, split(a.topics)))
            return 0
        out = {}
        mark = {"simulated": True} if getattr(a, "simulated", False) else {}
        if a.cmd == "ask":
            out = ask(state, split(a.topics), a.question, a.deeper)
        elif a.cmd == "said":
            out = said(state, split(a.topics), a.text, a.source, a.simulated)
        elif a.cmd == "reserve":
            out = reserve(state, split(a.topics), a.quote)
        elif a.cmd == "answer":
            out = answer(state, a.id, a.text, a.source, split(a.topics) or None, a.simulated)
        elif a.cmd == "decide":
            decide(state, split(a.topics), a.text, a.why, split(a.touches))
        elif a.cmd == "exclude":
            settle(state, split(a.topics), "excluded", source=a.source, **mark)
        elif a.cmd == "trial":
            settle(state, split(a.topics), "trial", experiment=a.experiment, criterion=a.criterion, **mark)
        elif a.cmd == "reopen":
            reopen(state, split(a.topics), a.why)
        elif a.cmd == "delegate":
            out = delegate(state, split(a.scope), a.quote, a.interpreted)
            out.update(mark)
            out = dict(out, **({"stillTheirs": reserved(state)} if reserved(state) else {}))
        elif a.cmd == "revoke":
            revoke(state, split(a.scope))
        else:
            out = brief(state, a.action, a.quote, a.source, a.simulated, page_of(a.project), a.interpreted)
        again = born_of(state, split(getattr(a, "topics", None)) or out.get("settled", [])) if a.cmd in ("reopen", "said", "answer") else []
        if again:
            out = dict(out, lookAgain=again)
        if mark:                                           # what is kept or taken back is a list of topics: the project itself remembers
            state["simulated"] = True
        save(a.project, state)
        o = overview(state)
        if o["deepen"] and (a.cmd == "said" or a.cmd == "brief" and a.action == "propose"):
            out = dict(out, deepen=o["deepen"])
        print(json.dumps(dict(out, ok=True, mode=o["mode"], missing=len(o["missing"]), waiting=[q["id"] for q in o["open"]]),
                         ensure_ascii=False))
        return 0
    except Refused as e:
        print(json.dumps({"ok": False, "reason": str(e)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
