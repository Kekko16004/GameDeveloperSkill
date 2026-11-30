#!/usr/bin/env python3
"""nc_tools: live discovery of the Nucleon editor's MCP tools for ncli (standard library only, no side effects on import).

Why: ncli had a friendly subcommand for about 30 of the 170 tools and a verified snapshot (data/nucleon-mcp-tools.json) that
went stale with every engine build. The editor is the source of truth: `tools/list` gives every tool with its description and
its JSON Schema, so ncli reads it, caches it and validates arguments against it. A tool that lands today is usable today:

    ncli tools --grep profile          # names, one-line purpose, required arguments
    ncli tools perf_sample             # the whole tool: description, schema, an example call
    ncli tool perf_sample --args '{"seconds": 10}'

Cache: ~/.game-developer/nucleon-tools/ (NCLI_CACHE overrides). tools-<fingerprint>.json holds one listing; the fingerprint is the
hash of every tool name + schema, so a new editor build (a different listing) is a different file and old ones are kept for
`--offline` use; current.json says which one the last live editor gave and when. A listing is reused for NCLI_TOOLS_TTL seconds
(default 600). It is read again at once when a tool is unknown or the arguments fail the cached schema (the build may have changed
in the meantime), and always with `--refresh`.
"""
import hashlib
import json
import os
import re
import time

TTL = 600.0


class ToolError(Exception):
    pass


# ------------------------------------------------------------------------------------------------------------------- cache
def cache_dir():
    return os.environ.get("NCLI_CACHE") or os.path.join(os.path.expanduser("~"), ".game-developer", "nucleon-tools")


def fingerprint(tools):
    """Hash of every tool name and input schema, in name order: the same editor build always gives the same value."""
    h = hashlib.sha256()
    for t in sorted(tools, key=lambda t: t.get("name", "")):
        h.update(json.dumps([t.get("name"), t.get("inputSchema")], sort_keys=True, separators=(",", ":")).encode())
    return h.hexdigest()[:16]


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(tmp, path)   # atomic: another ncli reading at the same moment never sees half a file


def save_catalog(tools, server_info=None, endpoint=None, now=None):
    now = now or time.time()
    fp = fingerprint(tools)
    cat = {"version": 1, "fingerprint": fp, "fetchedAt": now, "serverInfo": server_info, "endpoint": endpoint,
           "tools": {t["name"]: t for t in tools}}
    base = cache_dir()
    _write_json(os.path.join(base, "tools-%s.json" % fp), cat)
    _write_json(os.path.join(base, "current.json"), {"fingerprint": fp, "fetchedAt": now, "endpoint": endpoint,
                                                      "count": len(tools), "serverInfo": server_info})
    return cat


def load_cached(fingerprint_=None):
    """The cached listing: that fingerprint, else the one the last live editor gave. None when there is none."""
    base = cache_dir()
    cur = _read_json(os.path.join(base, "current.json")) or {}
    fp = fingerprint_ or cur.get("fingerprint")
    if not fp:
        return None
    cat = _read_json(os.path.join(base, "tools-%s.json" % fp))
    if cat and isinstance(cat.get("tools"), dict):
        cat["fetchedAt"] = cat.get("fetchedAt") or cur.get("fetchedAt") or 0
        return cat
    return None


def is_fresh(cat, endpoint=None, ttl=None, now=None):
    if not cat:
        return False
    ttl = float(os.environ.get("NCLI_TOOLS_TTL", TTL)) if ttl is None else ttl
    if endpoint and cat.get("endpoint") and cat["endpoint"] != endpoint:
        return False   # another editor (port) than the one this listing came from
    return (now or time.time()) - cat.get("fetchedAt", 0) < ttl


# ----------------------------------------------------------------------------------------------------------------- fetching
def fetch_tools(rpc):
    """tools/list through `rpc(method, params) -> result`, following nextCursor (NC_MCP_TOOLS_PAGE pages the list).
    Returns (tools, server_info). `initialize` is asked once for serverInfo; an editor that refuses it still lists tools."""
    server_info = None
    try:
        init = rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "ncli", "version": "1"}})
        server_info = (init or {}).get("serverInfo")
    except Exception:   # noqa: BLE001  (a client that is not asked to initialize still works: ncli did this for months)
        pass
    tools, cursor, pages = [], None, 0
    while True:
        res = rpc("tools/list", {"cursor": cursor} if cursor else {})
        tools.extend(res.get("tools", []))
        cursor = res.get("nextCursor")
        pages += 1
        if not cursor or pages > 50:
            break
    return tools, server_info


def get_catalog(rpc, endpoint=None, refresh=False, offline=False, ttl=None):
    """(catalog, source): source is 'live', 'cache' or 'stale-cache' (the editor did not answer, the last known listing is used).
    offline=True never touches the editor. Raises ToolError when there is neither."""
    cached = load_cached()
    if offline:
        if not cached:
            raise ToolError("no cached tool listing yet: run `ncli tools --refresh` with the editor open")
        return cached, "cache"
    if not refresh and is_fresh(cached, endpoint, ttl):
        return cached, "cache"
    try:
        tools, info = fetch_tools(rpc)
    except Exception as e:   # noqa: BLE001  (McpError of ncli; kept generic so this module does not import ncli)
        if cached:
            return cached, "stale-cache"
        raise ToolError("the editor did not answer tools/list and there is no cached listing (%s)" % e)
    return save_catalog(tools, info, endpoint), "live"


def find_tool(cat, name):
    return (cat or {}).get("tools", {}).get(name)


def suggest(cat, name, limit=5):
    import difflib
    names = sorted((cat or {}).get("tools", {}))
    close = difflib.get_close_matches(name, names, n=limit, cutoff=0.5)
    return close or [n for n in names if name in n][:limit]


# ----------------------------------------------------------------------------------------------------------------- listing
def first_sentence(text, limit=140):
    text = re.sub(r"\s+", " ", (text or "").strip())
    m = re.match(r"(.+?[.;:])(\s|$)", text)
    s = m.group(1) if m and len(m.group(1)) >= 20 else text
    return s if len(s) <= limit else s[:limit - 1].rstrip() + "…"


def tool_row(t, full=False):
    schema = t.get("inputSchema") or {}
    meta = t.get("_meta") or {}
    row = {"name": t["name"], "category": meta.get("nucleon/category"), "required": schema.get("required", []),
           "summary": t.get("description", "") if full else first_sentence(t.get("description", ""))}
    if full:
        row["fields"] = sorted((schema.get("properties") or {}))
    return row


def grep_tools(cat, pattern, full=False):
    """Tools whose name, description, property names or property descriptions match the regular expression (case insensitive)."""
    try:
        rx = re.compile(pattern, re.I)
    except re.error:
        rx = re.compile(re.escape(pattern), re.I)
    out = []
    for name in sorted(cat["tools"]):
        t = cat["tools"][name]
        props = (t.get("inputSchema") or {}).get("properties", {})
        hay = [name, t.get("title", ""), t.get("description", "")] + list(props) + [p.get("description", "") for p in props.values() if isinstance(p, dict)]
        if any(rx.search(h or "") for h in hay):
            out.append(tool_row(t, full))
    return out


# ---------------------------------------------------------------------------------------------------------------- examples
def example_value(schema, name=""):
    """A plausible value for one property: its default, the first enum value, 0 / "" / false, a vec3 of zeros."""
    if not isinstance(schema, dict):
        return None
    if "default" in schema:
        return schema["default"]
    if "const" in schema:
        return schema["const"]
    if schema.get("enum"):
        return schema["enum"][0]
    for key in ("oneOf", "anyOf"):
        if schema.get(key):
            return example_value(schema[key][0], name)
    t = schema.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), t[0] if t else None)
    if t == "string":
        return "<%s>" % (name or "text")
    if t == "integer":
        return schema.get("minimum", 0)
    if t == "number":
        return schema.get("minimum", 0)
    if t == "boolean":
        return False
    if t == "array":
        n = schema.get("minItems", 0)
        item = schema.get("items") or {}
        return [example_value(item, name) if item.get("type") != "number" else 0 for _ in range(n)]
    if t == "object":
        return example_args(schema)
    return None


def example_args(schema):
    """A minimal valid call: the required properties, plus `action` when the tool is a verb switch."""
    schema = schema or {}
    props = schema.get("properties") or {}
    want = list(schema.get("required") or [])
    if "action" in props and "action" not in want:
        want.insert(0, "action")
    out = {k: example_value(props.get(k, {}), k) for k in want if k in props or k in (schema.get("required") or [])}
    enum = (props.get("action") or {}).get("enum") if isinstance(props.get("action"), dict) else None
    if enum and "action" in out:   # an example should read, not change: prefer a read-only verb when the tool has one
        out["action"] = next((v for v in ("list", "get", "status", "state", "info", "summary", "presets", "rules", "run") if v in enum), enum[0])
    return out


def coordinate_note(tool):
    """Z up or Y up: what the tool's fields speak (docs/engine/COORDINATES.md)."""
    name = tool.get("name", "")
    text = (tool.get("description", "") or "") + json.dumps(tool.get("inputSchema") or {})
    if name == "run_lua":
        return "engine space, Y up (the legacy Lua API); every other tool is Z up"
    props = (tool.get("inputSchema") or {}).get("properties") or {}
    spatial = {"position", "rotation", "scale", "extents", "bounds", "origin", "from", "to", "target", "direction", "point",
               "capture_offset", "center", "forward"}
    has_vec3 = any(isinstance(p, dict) and p.get("type") == "array" and p.get("minItems") == 3 for p in props.values())
    if has_vec3 or spatial & set(props) or re.search(r"\bZ up\b|display space", tool.get("description", "") or ""):
        return "Z up, meters, rotation [pitch, roll, yaw] degrees (Y up when the Up axis preference is Y)"
    return ""


# ---------------------------------------------------------------------------------------------------------------- validation
def _type_ok(t, v):
    if t == "string":
        return isinstance(v, str) or (isinstance(v, (int, float)) and not isinstance(v, bool))   # the editor accepts a number for a string
    if t == "integer":
        return (isinstance(v, int) and not isinstance(v, bool)) or (isinstance(v, float) and v == int(v))
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == "boolean":
        return isinstance(v, bool)
    if t == "array":
        return isinstance(v, list)
    if t == "object":
        return isinstance(v, dict)
    if t == "null":
        return v is None
    return True


def validate(schema, value, path="args"):
    """The problems of `value` against a JSON Schema, as strings (empty = valid). Covers what the editor's schemas use: type (also a
    list of types), enum, const, required, properties, items, minItems / maxItems, minimum / maximum, minLength, oneOf / anyOf /
    allOf, additionalProperties false. Arguments the schema does not name are NOT errors (the editor ignores them and reports a
    warning): see unknown_args."""
    problems = []
    if not isinstance(schema, dict) or not schema:
        return problems
    if "const" in schema and value != schema["const"]:
        problems.append("%s must be %r" % (path, schema["const"]))
    t = schema.get("type")
    if t is not None:
        types = t if isinstance(t, list) else [t]
        if not any(_type_ok(x, value) for x in types):
            return ["%s must be %s, got %s" % (path, "/".join(types), type(value).__name__ if value is not None else "null")]
    if "enum" in schema and value not in schema["enum"]:
        shown = ", ".join(str(x) for x in schema["enum"][:30])
        problems.append("%s must be one of: %s%s" % (path, shown, " ..." if len(schema["enum"]) > 30 else ""))
    for key in ("oneOf", "anyOf"):
        if schema.get(key) and not any(not validate(s, value, path) for s in schema[key]):
            problems.append("%s matches none of the %d allowed forms" % (path, len(schema[key])))
    for sub in schema.get("allOf") or []:
        problems.extend(validate(sub, value, path))
    if isinstance(value, bool):
        return problems
    if isinstance(value, (int, float)):
        if "minimum" in schema and value < schema["minimum"]:
            problems.append("%s must be >= %s" % (path, schema["minimum"]))
        if "maximum" in schema and value > schema["maximum"]:
            problems.append("%s must be <= %s" % (path, schema["maximum"]))
    if isinstance(value, str) and "minLength" in schema and len(value) < schema["minLength"]:
        problems.append("%s is too short" % path)
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            problems.append("%s needs at least %d items" % (path, schema["minItems"]))
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            problems.append("%s takes at most %d items" % (path, schema["maxItems"]))
        if isinstance(schema.get("items"), dict):
            for i, item in enumerate(value[:200]):
                problems.extend(validate(schema["items"], item, "%s[%d]" % (path, i)))
    if isinstance(value, dict):
        props = schema.get("properties") or {}
        for r in schema.get("required") or []:
            if r not in value:
                problems.append("%s is required%s" % (r if path == "args" else "%s.%s" % (path, r),
                                                      " (%s)" % props[r]["description"] if isinstance(props.get(r), dict) and props[r].get("description") else ""))
        for k, v in value.items():
            if k in props:
                problems.extend(validate(props[k], v, k if path == "args" else "%s.%s" % (path, k)))
            elif schema.get("additionalProperties") is False:
                problems.append("%s.%s is not an argument of this tool" % (path, k))
    return problems


def unknown_args(schema, args):
    """Top level arguments the schema does not name (the editor ignores them and answers a warning: usually a typo)."""
    props = (schema or {}).get("properties")
    if not props or not isinstance(args, dict):
        return []
    return sorted(k for k in args if k not in props and not k.startswith("_"))


def check_call(cat, tool, args):
    """(problems, warnings, tool_dict) for a call. problems are refusals, warnings are what the editor would only report."""
    t = find_tool(cat, tool)
    if not t:
        return ["unknown tool %r" % tool], [], None
    schema = t.get("inputSchema") or {}
    problems = validate(schema, args if args is not None else {})
    warnings = ["%r is not an argument of %s (the editor ignores it): %s" % (k, tool, ", ".join(sorted(schema.get("properties", {}))[:25]))
                for k in unknown_args(schema, args)]
    return problems, warnings, t
