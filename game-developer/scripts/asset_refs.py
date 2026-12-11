#!/usr/bin/env python3
"""The asset reference sheet: one file that lists every model to build with its name and its reference (references/asset-refs.md).

  python asset_refs.py init PROJECT [--gdd GDD.md] [--mode director|autonomous] [--force]   build .gds/art/asset_refs.json from the GDD asset list
  python asset_refs.py render PROJECT [--mode M]           write .gds/art/ASSET_REFS.html and ASSET_REFS.md from the json
  python asset_refs.py check PROJECT                       exit 1: a model we build is `missing` with decision `pending` (director: either route; autonomous: structured), or a ref file is missing
  python asset_refs.py ask PROJECT                         the ONE batched question for the owner (director mode, only the missing ones)
  python asset_refs.py ref PROJECT ASSET --file F|--url U [--view V] [--kind K] [--source S] [--licence L]   add a reference, status follows
  python asset_refs.py set PROJECT ASSET [--decision D] [--status S] [--note TEXT]        the owner's answer for one asset
  python asset_refs.py gate PROJECT [--nn 05]              write .gds/gates/<NN>-asset-refs.md (PASS when `check` is ok)

Data: `.gds/art/asset_refs.json`, a list; each entry {asset, kind, route, refs:[{file|url, view, kind, source, licence}], status, decision, note}.
  kind: hero | vehicle | building | weapon | character | prop | kit        route: structured | classic
  ref kind: photo | drawing | scan | ai | owner | kit                       status: found | partial | missing | freehand
  decision: pending | ok | replace | owner-sends | decide-yourself
Mode (`gds_paths.py workflow`): director = write, show, ask once, wait. autonomous = write for the record, every `missing` becomes
`freehand` + `decide-yourself`, never wait. Reference photos stay local: the page links relative paths, nothing is copied or uploaded.
Standard library only."""
import argparse
import html
import json
import os
import re
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gds_paths  # noqa: E402

KINDS = ("hero", "vehicle", "building", "weapon", "character", "prop", "kit")
ROUTES = ("structured", "classic")
REF_KINDS = ("photo", "drawing", "scan", "ai", "owner", "kit")
STATUSES = ("found", "partial", "missing", "freehand")
DECISIONS = ("pending", "ok", "replace", "owner-sends", "decide-yourself")
IMPORTANT = ("hero", "vehicle", "building", "weapon", "character")     # the kinds the structured route is for
IMAGES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg")
KIT_SOURCES = ("kenney", "kaykit", "quaternius", "synty", "polypizza", "poly pizza", "polyhaven", "poly haven", "sketchfab", "cc0", "kit")
REL = os.path.join(".gds", "art")
NAMES = {"found": "trovato", "partial": "parziale", "missing": "manca", "freehand": "mano libera"}
DECISION_NAMES = {"pending": "da decidere", "ok": "va bene", "replace": "sostituire", "owner-sends": "li manda il proprietario",
                  "decide-yourself": "decide la skill"}
KIND_RULES = (  # (regex on id + role, kind), first match wins
    (r"\b(char|character|pawn|npc|enemy|player|hero_char)\b|^char_|^npc_|^enemy_", "character"),
    (r"vehicle|\bcar\b|truck|jeep|tank|boat|ship|plane|\bbike\b|^veh_", "vehicle"),
    (r"weapon|\bgun\b|rifle|pistol|sword|\baxe\b|\bbow\b|^wpn_|^weap_", "weapon"),
    (r"building|house|\binn\b|tower|shop|castle|\bhut\b|church|^bld_|^BP-(house|inn|tower|shop|castle|hut)", "building"),
    (r"\bhero\b", "hero"),
    (r"blueprint|\bkit\b|scatter|^BP-", "kit"),
)


def art_dir(project):
    return os.path.join(project, REL)


def json_path(project):
    return os.path.join(art_dir(project), "asset_refs.json")


def load(project):
    p = json_path(project)
    if not os.path.isfile(p):
        raise SystemExit("%s does not exist: run `asset_refs.py init PROJECT` first" % p)
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    return data["assets"] if isinstance(data, dict) else data


def save(project, assets):
    os.makedirs(art_dir(project), exist_ok=True)
    with open(json_path(project), "w", encoding="utf-8") as f:
        json.dump(assets, f, indent=2, ensure_ascii=False)
        f.write("\n")


def mode_of(project, override=None):
    if override:
        return override
    return gds_paths.workflow(project).get("mode", "autonomous")


def modelling_of(project):
    return gds_paths.workflow(project).get("modelling", "classic")


# ---------------------------------------------------------------- init: the GDD asset list


def find_gdd(project, given=None):
    for c in ([given] if given else []) + [os.path.join(project, "GDD.md")]:
        if c and os.path.isfile(c):
            return c
    raise SystemExit("GDD.md not found in %s (use --gdd FILE)" % project)


def gdd_rows(text):
    """The rows `id | role | source` of the `## Assets` table(s) of GDD.md (references/gdd-template.md)."""
    rows, in_sec, header = [], False, None
    for line in text.splitlines():
        if re.match(r"^#{1,6}\s", line):
            in_sec = bool(re.match(r"^#{1,6}\s+assets?\b", line, re.I))
            header = None
            continue
        if not in_sec or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) or not c for c in cells):
            continue
        if header is None:
            header = [c.lower() for c in cells]
            continue
        row = dict(zip(header, cells))
        if row.get("id"):
            rows.append(row)
    return rows


def guess_kind(asset, role):
    key = ("%s %s" % (asset, role)).strip()
    for pat, kind in KIND_RULES:
        if re.search(pat, key, re.I):
            return kind
    return "prop"


def is_kit_source(source):
    s = (source or "").lower()
    return any(k in s for k in KIT_SOURCES)


def entry_from_row(row, modelling):
    asset, role, source = row.get("id", ""), row.get("role", ""), row.get("source", "")
    kind = guess_kind(asset, role)
    refs = []
    if is_kit_source(source):                               # a kit or a CC0 model used as it is: nothing to reproduce, route classic
        route, status, decision = "classic", "found", "ok"
        refs.append({"url": "", "view": "kit", "kind": "kit", "source": source, "licence": "CC0 / see ASSET-LEDGER.md"})
    else:
        route = "structured" if (modelling == "structured" and kind in IMPORTANT) else "classic"
        status, decision = "missing", "pending"
    return {"asset": asset, "kind": kind, "route": route, "refs": refs, "status": status, "decision": decision,
            "note": ("GDD: %s" % source) if source else ""}


def init(project, gdd=None, mode=None, force=False):
    path = find_gdd(project, gdd)
    with open(path, encoding="utf-8") as f:
        rows = gdd_rows(f.read())
    if not rows:
        raise SystemExit("%s: no asset table (`## Assets` with columns id | role | source) found" % path)
    modelling = modelling_of(project)
    old = {} if force or not os.path.isfile(json_path(project)) else {e["asset"]: e for e in load(project)}
    out, seen = [], set()
    for row in rows:
        e = entry_from_row(row, modelling)
        if e["asset"] in seen:
            continue
        seen.add(e["asset"])
        out.append(old.get(e["asset"], e))                 # the owner's answers and the refs found so far are never overwritten
    out += [e for a, e in old.items() if a not in seen]  # an entry added by hand stays
    save(project, out)
    return render(project, mode)


# ---------------------------------------------------------------- the rules of the mode and the check


def apply_mode(project, assets, mode):
    """autonomous: every `missing` goes freehand + decide-yourself (never wait). Returns the entries changed."""
    changed = []
    if mode != "autonomous":
        return changed
    for e in assets:
        if e.get("status") == "missing":
            e["status"], e["decision"] = "freehand", "decide-yourself"
            e["note"] = (e.get("note", "") + " " if e.get("note") else "") + "autonomous: no reference found, freehand"
            changed.append(e["asset"])
    return changed


def ref_path(project, ref):
    f = ref.get("file")
    if not f:
        return None
    if os.path.isabs(f):
        return f
    for base in (project, art_dir(project)):
        p = os.path.normpath(os.path.join(base, f))
        if os.path.exists(p):
            return p
    return os.path.normpath(os.path.join(project, f))


def problems(project, assets, mode="director"):
    """director: every model we build ourselves with no reference and no answer fails, on either route. autonomous: only structured ones
    (the others are turned into freehand by `render`)."""
    out = []
    for e in assets:
        a = e.get("asset", "?")
        for field, allowed in (("kind", KINDS), ("route", ROUTES), ("status", STATUSES), ("decision", DECISIONS)):
            if e.get(field) not in allowed:
                out.append("%s: %s `%s` is not one of %s" % (a, field, e.get(field), "|".join(allowed)))
        if e.get("status") == "missing" and e.get("decision") == "pending" and (mode == "director" or e.get("route") == "structured"):
            out.append("%s: no reference and no decision (ask the owner, or go freehand)" % a)
        for r in e.get("refs") or []:
            if r.get("kind") not in REF_KINDS:
                out.append("%s: ref kind `%s` is not one of %s" % (a, r.get("kind"), "|".join(REF_KINDS)))
            if not (r.get("file") or r.get("url") or r.get("kind") == "kit"):
                out.append("%s: a ref has neither file nor url" % a)
            p = ref_path(project, r)
            if p and not os.path.isfile(p):
                out.append("%s: reference file missing: %s" % (a, r["file"]))
    return out


def check(project, mode=None):
    probs = problems(project, load(project), mode_of(project, mode))
    for p in probs:
        print("FAIL " + p)
    if not probs:
        print("ok")
    return 1 if probs else 0


def asking(assets):
    """Assets the owner is asked about: every model we build ourselves (either route) with no usable reference and no answer yet.
    Kits and CC0 models are their own reference (status found), so they never appear."""
    return [e for e in assets if e.get("status") == "missing" and e.get("decision") == "pending"]


def ask(project, mode=None):
    mode = mode_of(project, mode)
    assets = load(project)
    if mode == "autonomous":
        apply_mode(project, assets, mode)
        return 0                                              # never wait, never ask
    names = [e["asset"] for e in asking(assets)]
    if not names:
        return 0
    print("Per questi modelli non ho trovato riferimenti usabili: %s. Mi mandi tu foto/viste (anche fatte con un'AI, ti do il prompt) "
          "o decido io a mano libera?" % ", ".join(names))
    print("Puoi rispondere modello per modello (`asset_refs.py set PROJECT ASSET --decision owner-sends|decide-yourself`); "
          "le viste fatte con un'AI danno i dettagli, mai le proporzioni.")
    return 0


# ---------------------------------------------------------------- editing helpers


def find_entry(assets, name):
    for e in assets:
        if e["asset"] == name:
            return e
    raise SystemExit("asset `%s` is not in the sheet (`asset_refs.py init` or edit the json)" % name)


def add_ref(project, name, file=None, url=None, view="", kind="photo", source="", licence=""):
    if bool(file) == bool(url):
        raise SystemExit("give exactly one of --file / --url")
    assets = load(project)
    e = find_entry(assets, name)
    ref = {"file": file} if file else {"url": url}
    ref.update(view=view, kind=kind, source=source, licence=licence)
    e.setdefault("refs", []).append(ref)
    if e.get("status") in ("missing", "freehand"):
        e["status"] = "partial"                                # one view is not yet "found": the card says so, the worker decides
    if e.get("decision") == "pending" and kind == "owner":
        e["decision"] = "ok"
    save(project, assets)


def set_fields(project, name, decision=None, status=None, note=None):
    assets = load(project)
    e = find_entry(assets, name)
    if decision:
        e["decision"] = decision
        if decision == "decide-yourself" and e.get("status") == "missing":
            e["status"] = "freehand"
    if status:
        e["status"] = status
    if note is not None:
        e["note"] = note
    save(project, assets)


# ---------------------------------------------------------------- rendering


def md_cell(t):
    return str(t or "").replace("|", "\\|").replace("\n", " ")


def ref_label(r):
    where = r.get("file") or r.get("url") or "kit"
    bits = [r.get("view") or "", r.get("kind") or ""]
    return "%s (%s)" % (where, ", ".join(b for b in bits if b))


def render_md(project, assets, mode):
    lines = ["# Riferimenti dei modelli", "",
             "Modalita: `%s`. Generato da `asset_refs.py` da `.gds/art/asset_refs.json`; non si modifica a mano." % mode, "",
             "| Asset | Tipo | Percorso | Riferimenti | Fonte e licenza | Stato | Decisione | Nota |", "|---|---|---|---|---|---|---|---|"]
    for e in assets:
        refs = "<br>".join(md_cell(ref_label(r)) for r in e.get("refs") or []) or "-"
        src = "<br>".join(md_cell("%s; %s" % (r.get("source") or "?", r.get("licence") or "licenza da registrare"))
                          for r in e.get("refs") or []) or "-"
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            md_cell(e["asset"]), e.get("kind", ""), e.get("route", ""), refs, src, NAMES.get(e.get("status"), e.get("status")),
            DECISION_NAMES.get(e.get("decision"), e.get("decision")), md_cell(e.get("note"))))
    return "\n".join(lines) + "\n"


CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#1d2330;--mut:#667085;--line:#e3e6ec;--found:#1a7f4b;--partial:#a15c00;--missing:#b42318;--free:#475467;
--foundbg:#e6f6ee;--partialbg:#fff1d6;--missingbg:#fde8e6;--freebg:#eceff3;--acc:#2b59c3}
@media(prefers-color-scheme:dark){:root{--bg:#12151c;--card:#1b1f29;--ink:#e8ebf2;--mut:#98a2b3;--line:#2c3240;--found:#5fd49a;--partial:#f4b95a;
--missing:#ff8f85;--free:#b6bfce;--foundbg:#12301f;--partialbg:#3a2c0f;--missingbg:#3d1a17;--freebg:#262b36;--acc:#8aa9f5}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif}
main{max-width:1060px;margin:0 auto;padding:28px 18px 60px}h1{margin:0 0 4px;font-size:26px}
.sub{color:var(--mut);margin:0 0 18px}.sum{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 22px}
.badge{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12.5px;font-weight:600;white-space:nowrap}
.found{background:var(--foundbg);color:var(--found)}.partial{background:var(--partialbg);color:var(--partial)}
.missing{background:var(--missingbg);color:var(--missing)}.freehand{background:var(--freebg);color:var(--free)}
.chip{display:inline-block;padding:1px 9px;border:1px solid var(--line);border-radius:6px;font-size:12.5px;color:var(--mut)}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:0 0 14px}
.card.attn{border-color:var(--missing)}.head{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:10px}
.head h2{margin:0 auto 0 0;font-size:18px}.refs{display:flex;flex-wrap:wrap;gap:12px;margin:8px 0}
.ref{width:190px;font-size:12.5px;color:var(--mut)}.ref img{display:block;width:190px;height:130px;object-fit:contain;background:var(--bg);
border:1px solid var(--line);border-radius:8px;margin-bottom:4px}.ref b{color:var(--ink)}.ref a{color:var(--acc);word-break:break-all}
.gone{color:var(--missing);font-weight:600}.none{color:var(--mut);font-style:italic;margin:6px 0}
.dec{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:10px;padding-top:10px;border-top:1px solid var(--line)}
.dec span.l{font-size:12.5px;color:var(--mut);margin-right:4px}.opt{padding:3px 10px;border:1px solid var(--line);border-radius:6px;
font-size:12.5px;color:var(--mut)}.opt.on{background:var(--acc);border-color:var(--acc);color:#fff;font-weight:600}.note{margin:8px 0 0;color:var(--mut)}
@media print{body{background:#fff}.card{break-inside:avoid}}
"""


def thumb(project, out_dir, r):
    p = ref_path(project, r)
    label = html.escape(r.get("kind") if r.get("kind") == "kit" else "%s / %s" % (r.get("view") or "vista", r.get("kind") or ""))
    meta = "%s<br>%s" % (html.escape(r.get("source") or "fonte da registrare"), html.escape(r.get("licence") or "licenza da registrare"))
    if p is None:
        url = r.get("url") or ""
        link = '<a href="%s" rel="noopener">%s</a>' % (html.escape(url, quote=True), html.escape(url)) if url else ""
        return '<div class="ref"><b>%s</b><br>%s%s</div>' % (label, link + "<br>" if link else "", meta)
    rel = urllib.parse.quote(os.path.relpath(p, out_dir).replace(os.sep, "/"))
    if not os.path.isfile(p):
        return '<div class="ref"><b>%s</b><br><span class="gone">file mancante</span><br>%s</div>' % (label, html.escape(r["file"]))
    if p.lower().endswith(IMAGES):
        return ('<div class="ref"><a href="%s"><img src="%s" alt="%s" loading="lazy"></a><b>%s</b><br>%s</div>'
                % (rel, rel, label, label, meta))
    return '<div class="ref"><a href="%s">%s</a><br><b>%s</b><br>%s</div>' % (rel, html.escape(os.path.basename(p)), label, meta)


def render_html(project, assets, mode):
    out_dir = art_dir(project)
    counts = {s: sum(1 for e in assets if e.get("status") == s) for s in STATUSES}
    open_q, no_ref = len(asking(assets)), counts["missing"]
    cards = []
    for e in assets:
        st, dec = e.get("status", "missing"), e.get("decision", "pending")
        refs = "".join(thumb(project, out_dir, r) for r in e.get("refs") or [])
        body = '<div class="refs">%s</div>' % refs if refs else '<p class="none">Nessun riferimento ancora.</p>'
        opts = "".join('<span class="opt%s">%s</span>' % (" on" if d == dec else "", html.escape(DECISION_NAMES[d])) for d in DECISIONS)
        note = '<p class="note">%s</p>' % html.escape(e["note"]) if e.get("note") else ""
        attn = " attn" if e in asking(assets) else ""
        cards.append(
            '<section class="card%s" id="%s"><div class="head"><h2>%s</h2><span class="chip">%s</span><span class="chip">%s</span>'
            '<span class="badge %s">%s</span></div>%s<div class="dec"><span class="l">Decisione</span>%s</div>%s</section>'
            % (attn, html.escape(e["asset"], quote=True), html.escape(e["asset"]), html.escape(e.get("kind", "")),
               "percorso " + html.escape(e.get("route", "")), st, html.escape(NAMES.get(st, st)), body, opts, note))
    summary = "".join('<span class="badge %s">%s: %d</span>' % (s, NAMES[s], counts[s]) for s in STATUSES)
    ask_line = ("<p class=\"sub\"><b>%d</b> dei %d modelli senza riferimento aspettano la tua risposta.</p>" % (open_q, no_ref)) if open_q and mode == "director" else ""
    return ('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Riferimenti dei modelli</title><style>%s</style></head><body><main><h1>Riferimenti dei modelli</h1>'
            '<p class="sub">%d modelli, modalita %s. Le immagini sono file locali del progetto: non sono caricate da nessuna parte. '
            'Le viste fatte con un\'AI danno i dettagli, mai le proporzioni.</p><div class="sum">%s</div>%s%s</main></body></html>\n'
            % (CSS, len(assets), html.escape(mode), summary, ask_line, "\n".join(cards)))


def render(project, mode=None):
    mode = mode_of(project, mode)
    assets = load(project)
    changed = apply_mode(project, assets, mode)
    if changed:
        save(project, assets)
    os.makedirs(art_dir(project), exist_ok=True)
    with open(os.path.join(art_dir(project), "ASSET_REFS.html"), "w", encoding="utf-8") as f:
        f.write(render_html(project, assets, mode))
    with open(os.path.join(art_dir(project), "ASSET_REFS.md"), "w", encoding="utf-8") as f:
        f.write(render_md(project, assets, mode))
    print("%s: %d assets, mode %s%s" % (os.path.join(art_dir(project), "ASSET_REFS.html"), len(assets), mode,
                                        (", freehand by default: " + ", ".join(changed)) if changed else ""))
    return 0


def gate(project, nn="05", mode=None):
    mode = mode_of(project, mode)
    assets = load(project)
    probs = problems(project, assets, mode)
    gdir = gds_paths.write_path(project, "gates")
    os.makedirs(gdir, exist_ok=True)
    counts = ", ".join("%s %d" % (s, sum(1 for e in assets if e.get("status") == s)) for s in STATUSES)
    pend = [e["asset"] for e in assets if e.get("decision") == "pending"]
    text = ["phase: asset-refs", "status: %s" % ("PASS" if not probs else "FAIL"), "mode: %s" % mode, "assets: %d" % len(assets),
            "refs: %s" % counts, "pending: %s" % (", ".join(pend) or "none"),
            "check: %s" % ("ok" if not probs else "; ".join(probs)), "evidence:",
            "  - .gds/art/asset_refs.json", "  - .gds/art/ASSET_REFS.html", "  - .gds/art/ASSET_REFS.md"]
    p = os.path.join(gdir, "%s-asset-refs.md" % nn)
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(text) + "\n")
    print(p)
    return 1 if probs else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("project")
        p.add_argument("--mode", choices=("director", "autonomous"))
        return p
    i = common(sub.add_parser("init"))
    i.add_argument("--gdd")
    i.add_argument("--force", action="store_true")
    common(sub.add_parser("render"))
    common(sub.add_parser("check"))
    common(sub.add_parser("ask"))
    g = common(sub.add_parser("gate"))
    g.add_argument("--nn", default="05")
    r = common(sub.add_parser("ref"))
    r.add_argument("asset")
    r.add_argument("--file")
    r.add_argument("--url")
    r.add_argument("--view", default="")
    r.add_argument("--kind", default="photo", choices=REF_KINDS)
    r.add_argument("--source", default="")
    r.add_argument("--licence", default="")
    s = common(sub.add_parser("set"))
    s.add_argument("asset")
    s.add_argument("--decision", choices=DECISIONS)
    s.add_argument("--status", choices=STATUSES)
    s.add_argument("--note")
    a = ap.parse_args(argv)
    project = os.path.abspath(a.project)
    if a.cmd == "init":
        return init(project, a.gdd, a.mode, a.force)
    if a.cmd == "render":
        return render(project, a.mode)
    if a.cmd == "check":
        return check(project, a.mode)
    if a.cmd == "ask":
        return ask(project, a.mode)
    if a.cmd == "gate":
        return gate(project, a.nn, a.mode)
    if a.cmd == "ref":
        add_ref(project, a.asset, a.file, a.url, a.view, a.kind, a.source, a.licence)
        return render(project, a.mode)
    set_fields(project, a.asset, a.decision, a.status, a.note)
    return render(project, a.mode)


if __name__ == "__main__":
    sys.exit(main())
