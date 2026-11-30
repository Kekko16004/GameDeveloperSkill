#!/usr/bin/env python3
"""nc_sync: keep the skill's Nucleon tool reference in step with the engine, offline (standard library only).

  python nc_sync.py                 write references/nucleon/tools.generated.md (+ data/nucleon-tools.generated.json)
  python nc_sync.py --check         the coverage check (exit 1 when the generated file is older than docs/editor/MCP.md or lacks a tool)
  python nc_sync.py --check --strict   also exit 1 for every tool or CLI command without a friendly ncli path
  python nc_sync.py --root D:/Nucleon --out FILE --text|--json --quiet

`ncli sync` runs the same thing (`ncli sync --live` builds the file from the running editor's tools/list instead of the sources); the
skill's installer and update script run it after every install, so the reference follows the engine without anybody editing it.

Sources, in this order of authority (all read-only, nothing under the engine checkout is changed):
  editor/src/**/*.cpp     the registrations: `Tool t; t.name = "x"; t.description = ...; t.inputSchema = object({{"arg", str("...")}, ...}, {"required"})`;
                          names, categories, argument names, types, enums, descriptions and the required list are read from them
  docs/editor/MCP.md      the curated one-line "What it does" of each tool (table rows of "## Tools") and every tool named anywhere in the page
  docs/editor/CLI.md      the agent commands of NucleonEditor (-level, -toggles, -ncprof ...) with their examples
  editor/src/app/agent_cli.cpp  kCommands, the list of agent commands
The live editor's tools/list is more exact than the sources (it is what runs): use `ncli tools NAME` for one tool, `ncli sync --live`
to rebuild the file from it. The static parse is best effort (argument types and enums are read from the C++ builders; a tool that
builds its schema in code another way shows "arguments: see tool_help" instead of guessing).

The header of the generated file records the engine commit, the sha256 of MCP.md, CLI.md and the registrations, and the time. `--check`
compares them with the checkout, so it says "stale" when the engine moved, not only when a file's date did.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import nc_tools  # noqa: E402

DEFAULT_ROOT = "D:/Nucleon"
OUT_MD = os.path.join(SKILL, "references", "nucleon", "tools.generated.md")
OUT_JSON = os.path.join(HERE, "data", "nucleon-tools.generated.json")

# CLI agent command (NucleonEditor first argument) -> the ncli way to the same thing. Commands without an entry have no friendly path:
# they are reachable as `ncli exe raw -- <command> ...` (the editor's own command line, one JSON line) and from MCP through `ncli tool`.
CLI_FRIENDLY = {
    "-new-project": "ncli exe new-project", "-mcp-call": "ncli tool NAME --args JSON", "-mcp-script": "ncli batch FILE", "-mcp-tools": "ncli tools [--grep]",
    "-toggles": "ncli toggles", "-ncprof": "ncli profile", "-worldgen": "ncli worldgen", "-perf": "ncli perf",
}
CATEGORY_ORDER = ["core", "level", "entity", "asset", "authoring", "gameplay", "world", "2d", "build", "play", "docs", "locks", "other"]
AREA_TITLE = {
    "core": "Core (state, commands, log, documents)", "level": "Level (scene, checks, lighting)", "entity": "Entities", "asset": "Assets",
    "authoring": "Authoring (projects, prefabs, components, graphs, sequences)", "gameplay": "Gameplay (input, game data, saves, streaming)",
    "world": "World (terrain, water, vegetation, procedural world)", "2d": "2D (sprites, tilemaps, 2D lights and physics)", "build": "Build, bake, package, render", "play": "Play, profiling and measurement",
    "docs": "Docs and help", "locks": "Locks (multi-user)", "other": "Other",
}


# ------------------------------------------------------------------------------------------------------------ C++ reading
def strip_comments(src):
    """Source without // and /* */ comments, string literals untouched (a comment may hold a quote)."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == '"':
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1])
            i = j + 1
        elif c == "'" and i + 2 < n:
            j = i + 1
            while j < n and src[j] != "'":
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1])
            i = j + 1
        elif src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


_ESC = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\", "'": "'", "0": ""}


def literals(text):
    """The string literals of a C++ expression, unescaped and concatenated ("a" "b" + std::string("c") -> abc)."""
    out, i, n = [], 0, len(text)
    while i < n:
        if text[i] == '"':
            j, buf = i + 1, []
            while j < n and text[j] != '"':
                if text[j] == "\\" and j + 1 < n:
                    buf.append(_ESC.get(text[j + 1], text[j + 1]))
                    j += 2
                else:
                    buf.append(text[j])
                    j += 1
            out.append("".join(buf))
            i = j + 1
        else:
            i += 1
    return "".join(out)


def statement(text, start):
    """The text from `start` to the next `;` outside strings and brackets."""
    depth, i, n = 0, start, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            i += 1
            while i < n and text[i] != '"':
                i += 2 if text[i] == "\\" else 1
        elif c in "({[":
            depth += 1
        elif c in ")}]":
            depth -= 1
        elif c == ";" and depth <= 0:
            return text[start:i]
        i += 1
    return text[start:]


def matching(text, open_at):
    """Index of the bracket that closes the one at open_at (strings skipped)."""
    pairs = {"(": ")", "{": "}", "[": "]"}
    stack, i, n = [], open_at, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            i += 1
            while i < n and text[i] != '"':
                i += 2 if text[i] == "\\" else 1
        elif c in pairs:
            stack.append(pairs[c])
        elif c in ")}]":
            if stack:
                stack.pop()
            if not stack:
                return i
        i += 1
    return n - 1


def split_top(text):
    """Split on commas that are outside strings and brackets."""
    parts, depth, cur, i, n = [], 0, [], 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            cur.append(text[i:j + 1])
            i = j + 1
            continue
        if c in "({[":
            depth += 1
        elif c in ")}]":
            depth -= 1
        if c == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
        i += 1
    if "".join(cur).strip():
        parts.append("".join(cur).strip())
    return parts


def prop_schema(expr):
    """One property builder -> a JSON Schema dict. expr is `str("...")`, `integer(...)`, `stringEnum({"a","b"},"...")`, `vec3(...)` or a raw json."""
    expr = expr.strip()
    m = re.match(r"(?:schema::)?(str|integer|number|boolean|vec3|stringEnum)\s*\(", expr)
    if m:
        kind, open_at = m.group(1), m.end() - 1
        inner = expr[open_at + 1:matching(expr, open_at)]
        if kind == "stringEnum":
            args = split_top(inner)
            values = re.findall(r'"((?:[^"\\]|\\.)*)"', args[0]) if args else []
            return {"type": "string", "enum": values, "description": literals(args[1]) if len(args) > 1 else ""}
        desc = literals(inner)
        if kind == "vec3":
            return {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3, "description": desc}
        return {"type": {"str": "string"}.get(kind, kind), "description": desc}
    # a raw json: {{"type","array"},{"items",{{"type","integer"}}},{"description","..."}} (or "object", "string", ...)
    t = re.search(r'\{\s*"type"\s*,\s*"(\w+)"\s*\}', expr)
    d = re.search(r'\{\s*"description"\s*,\s*((?:"(?:[^"\\]|\\.)*"\s*)+)\}', expr)
    schema = {"type": t.group(1) if t else None, "description": literals(d.group(1)) if d else ""}
    enum = re.search(r'\{\s*"enum"\s*,\s*\{(.*?)\}\s*\}', expr, re.S)
    if enum:
        schema["enum"] = re.findall(r'"((?:[^"\\]|\\.)*)"', enum.group(1))
    if schema["type"] is None:
        schema.pop("type")
    return schema


def parse_schema(stmt):
    """`object({{"a", str("..")}, {"b", integer("..")}}, {"a"})` -> {"type": "object", "properties": {...}, "required": [...]}. None when it is not that shape."""
    m = re.search(r"\bobject\s*\(", stmt)
    if not m:
        return None
    open_at = m.end() - 1
    inner = stmt[open_at + 1:matching(stmt, open_at)]
    args = split_top(inner)
    if not args:
        return None
    first = args[0].strip()
    if first.startswith("json::object"):
        return {"type": "object", "properties": {}}
    if not first.startswith("{"):
        return None   # the properties come from a variable or a function: leave them to tool_help
    body = first[1:matching(first, 0)]
    props = {}
    for entry in split_top(body):
        entry = entry.strip()
        if not entry.startswith("{"):
            continue
        parts = split_top(entry[1:matching(entry, 0)])
        nm = re.match(r'^"([A-Za-z0-9_]+)"$', parts[0]) if parts else None
        if nm and len(parts) >= 2:
            props[nm.group(1)] = prop_schema(",".join(parts[1:]))
    schema = {"type": "object", "properties": props}
    if len(args) > 1:
        req = re.findall(r'"([A-Za-z0-9_]+)"', args[1])
        if req:
            schema["required"] = req
    return schema


def parse_cpp_tools(text, path=""):
    """[{name, title, category, description, inputSchema, source}] of one source file."""
    src = strip_comments(text)
    var_names = set(re.findall(r"\bTool\s+(\w+)\s*(?:;|=|\{)", src)) or {"t"}
    var_rx = "|".join(sorted(map(re.escape, var_names), key=len, reverse=True))
    hits = list(re.finditer(r'\b(%s)\.name\s*=\s*"([a-z][a-z0-9_]*)"' % var_rx, src))
    tools = []
    for i, m in enumerate(hits):
        var, name = m.group(1), m.group(2)
        start = max(src.rfind("Tool %s" % var, 0, m.start()), 0)
        end = hits[i + 1].start() if i + 1 < len(hits) else len(src)
        nxt = src.find("Tool %s" % var, m.end(), end)
        if nxt > 0:
            end = nxt
        block = src[start:end]

        def field(attr):
            fm = re.search(r"\b%s\.%s\s*=\s*" % (re.escape(var), attr), block)
            return statement(block, fm.end()) if fm else None
        desc, title, cat, schema_stmt = field("description"), field("title"), field("category"), field("inputSchema")
        tools.append({"name": name, "title": literals(title) if title else "", "category": literals(cat) if cat else "",
                      "description": re.sub(r"\s+", " ", literals(desc)).strip() if desc else "",
                      "inputSchema": parse_schema(schema_stmt) if schema_stmt else None, "source": path, "var": var})
    return tools


def parse_category_map(text):
    """mcp_tools.cpp keeps {"tool","category"} pairs for the tools that do not set their own."""
    out = {}
    for m in re.finditer(r'\{"([a-z][a-z0-9_]*)","(core|level|entity|asset|authoring|gameplay|world|build|play|docs|locks)"\}', text):
        out[m.group(1)] = m.group(2)
    return out


# ------------------------------------------------------------------------------------------------------------ the checkout
def sha(*texts):
    h = hashlib.sha256()
    for t in texts:
        h.update(t.encode("utf-8", "replace") if isinstance(t, str) else t)
    return h.hexdigest()


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def git_info(root):
    def git(*a):
        try:
            r = subprocess.run(["git", "-C", root] + list(a), capture_output=True, text=True, timeout=20)
            return r.stdout.strip() if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            return ""
    commit = git("rev-parse", "HEAD")
    last = git("log", "-1", "--format=%h", "--", "docs/editor/MCP.md")
    return {"commit": commit, "short": commit[:9], "mcp_md_commit": last,
            "subject": git("log", "-1", "--format=%s")[:100]}


def load_sources(root):
    mcp_md = os.path.join(root, "docs", "editor", "MCP.md")
    cli_md = os.path.join(root, "docs", "editor", "CLI.md")
    if not os.path.isfile(mcp_md):
        raise SystemExit("nc_sync: %s not found (--root, NUCLEON_ROOT or config.json paths.nucleonSource)" % mcp_md)
    files = sorted(glob.glob(os.path.join(root, "editor", "src", "**", "*.cpp"), recursive=True))
    tools, reg_texts, cat_map = {}, [], {}
    for p in files:
        text = read(p)
        if os.path.basename(p) == "mcp_tools.cpp":   # the {"tool","category"} pairs of the tools that do not set their own
            cat_map = parse_category_map(strip_comments(text))
        if "Tool " not in text or ".name" not in text:
            continue
        found = parse_cpp_tools(text, os.path.relpath(p, root).replace("\\", "/"))
        if not found:
            continue
        reg_texts.append("%s\n%s" % (os.path.relpath(p, root), text))
        for t in found:
            tools.setdefault(t["name"], t)
    for name, t in tools.items():
        t["category"] = t["category"] or cat_map.get(name, "")
    agent = os.path.join(root, "editor", "src", "app", "agent_cli.cpp")
    commands = []
    if os.path.isfile(agent):
        m = re.search(r"kCommands\[\]\s*=\s*\{(.*?)nullptr\}", read(agent), re.S)
        commands = [c for c in re.findall(r'"(-[a-z-]+)"', m.group(1)) if c != "--version"] if m else []
    return {"root": root, "tools": tools, "mcp_md": read(mcp_md), "cli_md": read(cli_md) if os.path.isfile(cli_md) else "",
            "commands": commands, "src_sha": sha(*sorted(reg_texts)), "mcp_md_path": mcp_md, "cli_md_path": cli_md}


def md_rows(mcp_md):
    """{tool: (purpose, section)} from the table rows of MCP.md (the first cell names one tool or several: `a` / `b`)."""
    rows, section = {}, ""
    for line in mcp_md.splitlines():
        h = re.match(r"^#{2,4}\s+(.*)", line)
        if h:
            section = h.group(1).strip()
            continue
        if not line.startswith("|") or line.startswith("|--") or line.startswith("| Tool"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|", 1)]
        if len(cells) < 2:
            continue
        names = re.findall(r"`([a-z][a-z0-9_]*)`", cells[0])
        for n in names:
            rows.setdefault(n, (cells[1], section))
    return rows


def md_mentions(mcp_md, candidates):
    words = set(re.findall(r"[A-Za-z0-9_]+", mcp_md))
    return {c for c in candidates if c in words}


def md_prose(mcp_md, name):
    """The `**name**` paragraph of a prose section (feature_toggles, profile_read ...), first sentences: used when there is no table row."""
    m = re.search(r"\*\*`%s`\*\*[^\n]*?[:.]\s*(.+?)(?:\n\n|$)" % re.escape(name), mcp_md, re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


# ------------------------------------------------------------------------------------------------------ the friendly paths
def friendly_paths(ncli_text, tool_names, extra=None):
    """{tool: [ncli subcommand]} by a static scan of ncli.py: which `cmd_*` functions (directly, or through a helper they call) call the tool."""
    funcs = {}
    for m in re.finditer(r"^def (\w+)\(", ncli_text, re.M):
        funcs[m.group(1)] = m.start()
    order = sorted(funcs.items(), key=lambda kv: kv[1])
    bodies = {}
    for i, (name, pos) in enumerate(order):
        end = order[i + 1][1] if i + 1 < len(order) else len(ncli_text)
        bodies[name] = ncli_text[pos:end]
    names = set(tool_names)
    direct = {}
    for fn, body in bodies.items():
        for rx in (r'\.call\(\s*"([a-z][a-z0-9_]*)"', r'\.batch\(\s*\[\s*\(\s*"([a-z][a-z0-9_]*)"', r'\(\s*"([a-z][a-z0-9_]*)"\s*,\s*\{',
                   r'"tool"\s*:\s*"([a-z][a-z0-9_]*)"'):
            for tm in re.finditer(rx, body):
                if tm.groups() and tm.group(1) in names:
                    direct.setdefault(fn, set()).add(tm.group(1))
        if "list_entities(" in body and fn != "list_entities":
            direct.setdefault(fn, set()).add("scene_list")
    generic = {"cmd_call", "cmd_tool", "cmd_batch", "cmd_tools", "cmd_tools_check"}
    cmd_funcs = {f for f in bodies if f.startswith("cmd_") and f not in generic}
    own, via = {}, {}
    for fn, tls in direct.items():
        if fn in cmd_funcs:
            for t in tls:
                own.setdefault(t, set()).add(fn[4:].replace("_", "-"))
        else:   # a helper (list_entities, capture ...): the commands that call it
            for c in cmd_funcs:
                if re.search(r"\b%s\(" % re.escape(fn), bodies[c]):
                    for t in tls:
                        via.setdefault(t, set()).add(c[4:].replace("_", "-"))
    for cmd, text in (extra or {}).items():   # a command whose work is in another module (perf-gate: nc_gate.py)
        for tm in re.finditer(r'\.call\(\s*"([a-z][a-z0-9_]*)"', text):
            if tm.group(1) in names:
                own.setdefault(tm.group(1), set()).add(cmd)
    out = {t: sorted(v) for t, v in via.items() if len(v) <= 3}   # a tool every command uses (editor_state) is not "its" command
    out.update({t: sorted(v) for t, v in own.items()})
    return out


def read_ncli(path=None):
    """(ncli.py text, {command: text of the module that does its work}) of the scripts folder."""
    path = path or os.path.join(HERE, "ncli.py")
    extra = {}
    gate = os.path.join(os.path.dirname(path), "nc_gate.py")
    if os.path.isfile(gate):
        extra["perf-gate"] = read(gate)
    return read(path), extra


# ----------------------------------------------------------------------------------------------------------- rendering
def short(text, limit):
    text = re.sub(r"\s+", " ", (text or "").replace("|", "/")).strip()
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def args_line(schema):
    if not schema:
        return "see `ncli tools NAME` (the schema is read from the editor)"
    props = schema.get("properties") or {}
    if not props:
        return "none"
    req = set(schema.get("required") or [])
    bits = []
    for k, p in props.items():
        t = p.get("type", "any")
        if p.get("enum"):
            vals = p["enum"]
            t = "enum " + "|".join(str(v) for v in vals[:12]) + ("|…" if len(vals) > 12 else "")
        elif t == "array" and p.get("minItems") == 3:
            t = "vec3"
        d = short(p.get("description", ""), 80)
        bits.append("`%s%s` (%s)%s" % (k, "*" if k in req else "", t, ": " + d if d else ""))
    return "; ".join(bits)


def tool_example(name, schema, friendly):
    args = nc_tools.example_args(schema) if schema else {}
    line = "ncli tool %s --args '%s'" % (name, json.dumps(args, separators=(",", ":"), ensure_ascii=False)) if args else "ncli tool %s" % name
    return line


def normalize(src, ncli_text, extra=None):
    """The list of tool entries the renderer and the check use, merged from the registrations, the MCP.md rows and the ncli scan."""
    rows = md_rows(src["mcp_md"])
    fr = friendly_paths(ncli_text, set(src["tools"]) | set(rows), extra)
    entries = {}
    for name, t in src["tools"].items():
        purpose, section = rows.get(name, ("", ""))
        entries[name] = {"name": name, "category": t["category"] or "other", "title": t["title"], "purpose": purpose or t["description"] or md_prose(src["mcp_md"], name),
                         "inputSchema": t["inputSchema"], "description": t["description"], "source": t["source"], "section": section, "registered": True,
                         "friendly": fr.get(name, [])}
    for name, (purpose, section) in rows.items():
        if name not in entries:   # named in the table, no registration found (an alias, or a tool another file registers a different way)
            entries[name] = {"name": name, "category": "other", "title": "", "purpose": purpose, "inputSchema": None, "description": "", "source": "",
                             "section": section, "registered": False, "friendly": fr.get(name, [])}
    return entries


def render_md(entries, src, meta, live=False):
    by_cat = {}
    for e in entries.values():
        by_cat.setdefault(e["category"] if e["category"] in CATEGORY_ORDER else "other", []).append(e)
    head = {"generator": "scripts/nc_sync.py", "generated": meta["generated"], "tools": len(entries), "mcp_md_sha256": meta.get("mcp_md_sha256", ""),
            "cli_md_sha256": meta.get("cli_md_sha256", ""), "src_sha256": meta.get("src_sha256", ""), "nucleon_commit": meta.get("commit", ""),
            "mcp_md_commit": meta.get("mcp_md_commit", ""), "source": "live editor" if live else "sources"}
    L = ["<!-- nc_sync: %s -->" % json.dumps(head, separators=(",", ":")),
         "# Nucleon MCP tools and CLI commands (generated: do not edit)", "",
         "Generated by `scripts/nc_sync.py` (`ncli sync`) from %s. %d tools. %s" % (
             "the running editor's tools/list" if live else "the engine sources and docs (`docs/editor/MCP.md`, `docs/editor/CLI.md`, `editor/src/mcp`)", len(entries),
             ("Engine commit `%s`%s, MCP.md last changed in `%s`." % (meta.get("short", "?"), " (%s)" % meta["subject"] if meta.get("subject") else "", meta.get("mcp_md_commit") or "?")) if not live else
             "No engine commit: the live editor does not report one."),
         "Written %s. If this file is older than the engine, run `ncli sync` (or `python scripts/nc_sync.py`); `python scripts/nc_sync.py --check` says whether it is stale." % meta["generated"], "",
         "How to use it: every tool below works today as `ncli tool NAME --args JSON|@file` (arguments are checked against the live schema first; `ncli tools NAME` prints the live",
         "schema and an example). A friendly subcommand, where one exists, is named on the example line. `*` marks a required argument.",
         "Units: meters, rotation [pitch, roll, yaw] degrees, **Z up** (docs/engine/COORDINATES.md); `run_lua` is the exception (engine space, **Y up**).", ""]
    L += ["## Index (then grep the heading of the tool you need: ### `name`)", ""]
    L += ["- **%s** (%d): %s" % (AREA_TITLE[c], len(by_cat[c]), ", ".join(e["name"] for e in sorted(by_cat[c], key=lambda x: x["name"]))) for c in CATEGORY_ORDER if c in by_cat] + [""]
    for c in CATEGORY_ORDER:
        if c not in by_cat:
            continue
        L += ["## %s" % AREA_TITLE[c], ""]
        for e in sorted(by_cat[c], key=lambda x: x["name"]):
            L.append("### `%s`" % e["name"])
            L.append("- Purpose: %s" % (short(e["purpose"], 360) or "(no description found: `ncli tools %s`)" % e["name"]))
            L.append("- Arguments: %s" % args_line(e["inputSchema"]))
            note = nc_tools.coordinate_note(e)
            if note:
                L.append("- Coordinates: %s" % note)
            L.append("- Example: `%s`" % tool_example(e["name"], e["inputSchema"], e["friendly"]))
            if e["friendly"]:
                L.append("- Friendly: %s" % ", ".join("`ncli %s`" % f for f in e["friendly"]))
            if not e["registered"]:
                L.append("- Note: named in MCP.md, no registration found in editor/src: check `ncli tools %s` before relying on it." % e["name"])
            L.append("")
    if src.get("commands"):
        L += ["## NucleonEditor agent commands (docs/editor/CLI.md)", "",
              "One-shot commands of the editor binary (`NucleonEditor <command> ...`). Pure ones need no window; bridged ones start an unattended editor. From ncli: `ncli exe raw -- <command> ...`,",
              "or the friendly path in the table. Exit codes: 0 ok, 1 failure, 2 usage, 3 no report.", "", "| Command | ncli | Example from CLI.md |", "|---|---|---|"]
        for c in src["commands"]:
            ex = next((ln.strip() for ln in src["cli_md"].splitlines() if re.match(r"\s*NucleonEditor\s+%s(\s|$)" % re.escape(c), ln)), "")
            L.append("| `%s` | %s | %s |" % (c, ("`%s`" % CLI_FRIENDLY[c]) if c in CLI_FRIENDLY else "`ncli exe raw -- %s ...`" % c, ("`%s`" % short(ex.split("#")[0].strip(), 150)) if ex else ""))
        L.append("")
    return "\n".join(L) + "\n"


def build_json(entries, meta):
    return {"version": 1, "meta": meta, "tools": {n: {"category": e["category"], "required": (e["inputSchema"] or {}).get("required", []),
                                                         "fields": sorted((e["inputSchema"] or {}).get("properties", {})), "friendly": e["friendly"],
                                                         "registered": e["registered"]} for n, e in sorted(entries.items())}}


# ------------------------------------------------------------------------------------------------------------- commands
def generate(root, out_md=OUT_MD, out_json=OUT_JSON, ncli_path=None):
    src = load_sources(root)
    ncli_text, extra = read_ncli(ncli_path)
    entries = normalize(src, ncli_text, extra)
    git = git_info(root)
    meta = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "mcp_md_sha256": sha(src["mcp_md"]), "cli_md_sha256": sha(src["cli_md"]), "src_sha256": src["src_sha"],
            **git, "tools": len(entries)}
    md = render_md(entries, src, meta)
    os.makedirs(os.path.dirname(out_md), exist_ok=True)
    with open(out_md, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    if out_json:
        os.makedirs(os.path.dirname(out_json), exist_ok=True)
        with open(out_json, "w", encoding="utf-8", newline="\n") as f:
            json.dump(build_json(entries, meta), f, indent=1, ensure_ascii=False)
            f.write("\n")
    return {"written": out_md, "tools": len(entries), "registered": sum(1 for e in entries.values() if e["registered"]),
            "md_rows": len(md_rows(src["mcp_md"])), "commands": len(src["commands"]), "commit": git["short"]}


def generate_live(catalog, out_md=OUT_MD, out_json=OUT_JSON, ncli_path=None):
    """The same file from the running editor's tools/list: exact descriptions and schemas, no engine checkout needed."""
    ncli_text, extra = read_ncli(ncli_path)
    fr = friendly_paths(ncli_text, set(catalog["tools"]), extra)
    entries = {}
    for name, t in catalog["tools"].items():
        entries[name] = {"name": name, "category": (t.get("_meta") or {}).get("nucleon/category") or "other", "title": t.get("title", ""),
                         "purpose": nc_tools.first_sentence(t.get("description", ""), 420), "inputSchema": t.get("inputSchema"),
                         "description": t.get("description", ""), "source": "", "section": "", "registered": True, "friendly": fr.get(name, [])}
    meta = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "fingerprint": catalog.get("fingerprint"), "tools": len(entries)}
    md = render_md(entries, {"commands": []}, meta, live=True)
    os.makedirs(os.path.dirname(out_md), exist_ok=True)
    with open(out_md, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    if out_json:
        os.makedirs(os.path.dirname(out_json), exist_ok=True)
        with open(out_json, "w", encoding="utf-8", newline="\n") as f:
            json.dump(build_json(entries, meta), f, indent=1, ensure_ascii=False)
            f.write("\n")
    return {"written": out_md, "tools": len(entries), "source": "live editor"}


def read_header(md_path):
    try:
        first = open(md_path, encoding="utf-8").readline()
    except OSError:
        return None
    m = re.match(r"<!-- nc_sync: (\{.*\}) -->", first)
    try:
        return json.loads(m.group(1)) if m else None
    except ValueError:
        return None


def engine_coverage(root):
    """The engine side's own check (tools/verify/mcp_coverage.py): run as it is, its problems are returned."""
    script = os.path.join(root, "tools", "verify", "mcp_coverage.py")
    if not os.path.isfile(script):
        return None
    try:
        r = subprocess.run([sys.executable, "-I", script, "--root", root, "--json"], capture_output=True, text=True, timeout=120)
        data = json.loads(r.stdout)
        return {"tools": data.get("tools"), "commands": data.get("commands"), "problems": data.get("problems", [])}
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        return {"error": str(e)}


def check(root, out_md=OUT_MD, ncli_path=None, strict=False):
    """The coverage check. Returns (report, exit_code)."""
    src = load_sources(root)
    ncli_text, extra = read_ncli(ncli_path)
    entries = normalize(src, ncli_text, extra)
    head = read_header(out_md)
    problems = []
    now_sha = {"mcp_md_sha256": sha(src["mcp_md"]), "cli_md_sha256": sha(src["cli_md"]), "src_sha256": src["src_sha"]}
    stale = []
    if not os.path.isfile(out_md) or head is None:
        stale.append("the generated file is missing or has no header: run `ncli sync`")
    else:
        for k, v in now_sha.items():
            if head.get(k) != v:
                stale.append("%s changed since the file was generated" % k.replace("_sha256", ""))
        try:
            if os.path.getmtime(out_md) < os.path.getmtime(src["mcp_md_path"]) and not stale:
                stale.append("the generated file is older than docs/editor/MCP.md")
        except OSError:
            pass
    generated = set(re.findall(r"^### `([a-z0-9_]+)`", read(out_md), re.M)) if os.path.isfile(out_md) else set()
    missing_ref = sorted(set(entries) - generated)
    no_friendly = sorted(n for n, e in entries.items() if not e["friendly"])
    cli_gaps = [c for c in src["commands"] if c not in CLI_FRIENDLY]
    cli_missing = [c for c in src["commands"] if os.path.isfile(out_md) and ("| `%s` |" % c) not in read(out_md)]
    md_only = sorted(n for n, e in entries.items() if not e["registered"])
    mentioned = md_mentions(src["mcp_md"], set(src["tools"]))
    not_in_md = sorted(set(src["tools"]) - mentioned)
    engine = engine_coverage(root)
    report = {"stale": stale, "generated": head and head.get("generated"), "tools": len(entries), "registered": len(src["tools"]),
              "mcp_md_table_rows": len(md_rows(src["mcp_md"])), "tools_in_mcp_md_text": len(mentioned),
              "missing_reference_entry": missing_ref, "cli_commands_missing_reference": cli_missing,
              "no_friendly_ncli_path": {"count": len(no_friendly), "tools": no_friendly,
                                        "note": "all of them work through `ncli tool NAME --args JSON`; a friendly subcommand is a convenience"},
              "cli_commands_without_friendly_path": cli_gaps, "in_mcp_md_table_not_registered": md_only, "registered_not_named_in_mcp_md": not_in_md,
              "tools_the_engine_check_cannot_see": sorted(n for n, t in src["tools"].items() if t.get("var") != "t"),
              "engine_mcp_coverage": engine}
    code = 1 if (stale or missing_ref or cli_missing) else 0
    if strict and (no_friendly or cli_gaps):
        code = 1
    return report, code


def default_root(arg=None):
    root = arg or os.environ.get("NUCLEON_ROOT")
    if not root:
        try:
            root = json.load(open(os.path.join(SKILL, "config.json"), encoding="utf-8")).get("paths", {}).get("nucleonSource", "")
        except (OSError, ValueError):
            root = ""
    return root or DEFAULT_ROOT


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", help="the Nucleon checkout (default NUCLEON_ROOT, config.json paths.nucleonSource, %s)" % DEFAULT_ROOT)
    p.add_argument("--out", default=OUT_MD, help="the generated markdown")
    p.add_argument("--json-out", default=OUT_JSON, help="the machine-readable companion ('' = none)")
    p.add_argument("--ncli", help="the ncli.py to scan for friendly paths (default the one next to this script)")
    p.add_argument("--check", action="store_true", help="coverage check instead of generating")
    p.add_argument("--strict", action="store_true", help="with --check: a tool or CLI command without a friendly ncli path also fails")
    p.add_argument("--text", action="store_true", help="--check: a readable summary instead of JSON")
    p.add_argument("--quiet", action="store_true", help="print nothing when generating, unless it fails (installer use)")
    a = p.parse_args(argv)
    root = default_root(a.root)
    if not os.path.isdir(os.path.join(root, "editor", "src")):
        msg = {"ok": False, "error": "no Nucleon checkout at %s (--root / NUCLEON_ROOT)" % root}
        print(json.dumps(msg))
        return 3
    if a.check:
        report, code = check(root, a.out, a.ncli, a.strict)
        if a.text:
            print("tools %d (registered %d, MCP.md rows %d); generated %s" % (report["tools"], report["registered"], report["mcp_md_table_rows"], report["generated"]))
            for s in report["stale"]:
                print("STALE:", s)
            for k in ("missing_reference_entry", "cli_commands_missing_reference", "in_mcp_md_table_not_registered", "registered_not_named_in_mcp_md", "cli_commands_without_friendly_path"):
                if report[k]:
                    print("%s (%d): %s" % (k, len(report[k]), ", ".join(report[k])))
            nf = report["no_friendly_ncli_path"]
            print("no friendly ncli path: %d tools (generic `ncli tool` works for all)" % nf["count"])
            eng = report["engine_mcp_coverage"]
            if eng and "tools" in eng:
                print("engine tools/verify/mcp_coverage.py: %s tools seen (this scan: %d), %d problems%s" % (
                    eng["tools"], report["registered"], len(eng.get("problems", [])),
                    "; its regex `t.name` does not see: " + ", ".join(report["tools_the_engine_check_cannot_see"]) if report["tools_the_engine_check_cannot_see"] else ""))
            elif eng:
                print("engine mcp_coverage.py: %s" % eng.get("error"))
            if eng and eng.get("problems"):
                for pr in eng["problems"]:
                    print("engine check %s: %s: %s" % (pr.get("check"), pr.get("tool") or pr.get("command"), pr.get("problem")))
            print("nc_sync --check:", "OK" if code == 0 else "FAILED")
        else:
            print(json.dumps({"ok": code == 0, **report}, separators=(",", ":"), ensure_ascii=False))
        return code
    res = generate(root, a.out, a.json_out or None, a.ncli)
    if not a.quiet:
        print(json.dumps({"ok": True, **res}, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
