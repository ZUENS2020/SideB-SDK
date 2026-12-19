"""Offline validation shared by the SDK and registry. No third-party imports."""
import re

ID = re.compile(r"(?!(?:con|prn|aux|nul|com[0-9]|lpt[0-9])$)[a-z][a-z0-9-]{0,63}")
HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")


def require(test, field):
    if not test:
        raise ValueError("Invalid API 2 " + field)


def distinct(items, limit):
    require(isinstance(items, list) and 0 < len(items) <= limit
            and all(isinstance(x, str) for x in items) and len(set(items)) == len(items), "list")
    return set(items)


def label(text, size):
    require(isinstance(text, str) and 0 < len(text) <= size and text.strip()
            and all(ord(c) >= 32 and ord(c) != 127 for c in text), "text")


KINDS = {
    "decoder": {"extensions", "fallback", "probe_batch", "skip_with_marker"},
    "lyrics": {"suffixes"},
    "translation": {"suffixes"},
    "effects": set(),
    "javascript": {"session_protocol"},
    "sidecar": {"suffixes"},
    "js-command": {"domains"},
    "js-lyrics": {"suffixes"},
    "js-ui": {"placements", "hooks", "appearance", "commands", "columns", "declarative"},
    "provider": {"domains", "provider", "placements", "declarative"},
    "js-provider": {"domains", "sources"},
}
PAGES = set("page-home page-library page-songs page-recent page-albums page-artists page-album page-source".split())
TARGETS = set("home sidebar track player settings selection album playlist cache".split())
EVENTS = set("app.ready library.changed track.changed playback.play playback.pause playback.seek queue.changed lyrics.loaded page.changed".split())


RELEASE = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")


def release(text):
    return (isinstance(text, str) and len(text) <= 62 and RELEASE.fullmatch(text)
            and all(int(x) < 2**64 for x in text.split(".")))


def constraint(text):
    require(isinstance(text, str) and 1 <= len(text.split(",")) <= 8, "version range")
    for part in text.split(","):
        match = re.fullmatch(r"(?:>=|<=|[<>=~^])? *([0-9.]+)", part.strip(" "))
        require(match and release(match[1]), "version range")


def package_edges(m):
    for field in ("depends", "conflicts"):
        links = m.get(field, {})
        require(isinstance(links, dict) and len(links) <= 16, field)
        for key, version in links.items():
            require(isinstance(key, str) and ID.fullmatch(key) and key != m["id"], field)
            constraint(version)
    require(not m.get("depends", {}).keys() & m.get("conflicts", {}).keys(), "contradictory edges")


def requirements(m):
    package_edges(m)
    if "compatibility" in m:
        c = m["compatibility"]
        require(isinstance(c, dict) and set(c) == {"host"}, "compatibility")
        constraint(c["host"])
    if "requires" not in m:
        return set()
    items = m["requires"]
    require(isinstance(items, list) and 0 < len(items) <= len(KINDS), "dependencies")
    names = set()
    for item in items:
        if isinstance(item, dict):
            require(set(item) == {"capability", "version"}, "dependency fields")
            constraint(item["version"])
            item = item["capability"]
        require(isinstance(item, str) and item in KINDS and item not in names, "dependency")
        names.add(item)
    return names


def page_layout(target, layout):
    require(isinstance(layout, dict) and "order" in layout and
            layout.keys() <= {"order","blocks","heading","append","before","after"}, "inline layout")
    home = target == "page-home"
    order = distinct(layout["order"], 3)
    require(order <= ({"featured","recent","custom"} if home else {"content","custom"}), "order")
    require(type(layout.get("append", False)) is bool, "append")
    if layout.get("append"):
        require(order == {"custom"} and "heading" not in layout, "append-only layout")
    anchors = layout.keys() & {"before", "after"}
    if anchors:
        require(len(anchors) == 1 and layout.get("append") and all(isinstance(layout[k], str)
                and ID.fullmatch(layout[k]) for k in anchors), "placement anchor")
    if "heading" in layout:
        label(layout["heading"],48)
    cells = layout.get("blocks", [])
    require(isinstance(cells,list) and len(cells)<=48 and bool(cells)==("custom" in order), "custom region")
    validate_cells(cells, 20 if home else 2)


def validate_cells(cells, rows, static=False):
    occupied=set()
    for b in cells:
        require(isinstance(b, dict) and {"col","row","span","kind"} <= b.keys()
                <= {"col","row","span","kind","label","value","bind","action","options"}, "block")
        x,y,w=b["col"],b["row"],b["span"]
        require(all(type(n) is int for n in (x,y,w)) and 0<=x<x+w<=12 and 0<=y<rows, "grid")
        used={(i,y) for i in range(x,x+w)}
        require(occupied.isdisjoint(used),"overlap")
        occupied.update(used)
        action=b.get("action","")
        require(isinstance(action,str),"action")
        callback = not static and action.startswith("event:") and ID.fullmatch(action[6:])
        if b["kind"]=="button":
            command = action.startswith("command:") and ID.fullmatch(action[8:])
            require(callback or command or action in (
                "toggle", "next", "previous", "like-now", "queue", "listen", "mute", "mode"
            ), "button")
        elif b["kind"] in ("menu","input","slider","switch"):
            require(callback,"event")
        else:
            require(not action and b["kind"] in ("text","metric","volume","progress","art"),"kind")
        if b["kind"]=="menu":
            options=b.get("options")
            require(isinstance(options,list) and 1<=len(options)<=12,"menu")
            for item in options:
                label(item,32)
        else:
            require(b.get("options",[])==[],"options")
        if b["kind"]=="slider":
            require(isinstance(b.get("value"),str) and re.fullmatch("[0-9]{1,3}",b["value"])
                    and int(b["value"])<=100,"slider")
        require(b.get("bind","") in ("","title","artist","album","elapsed","remaining","lyric","translation","playing","volume"),"binding")
        for field,length in (("label",48),("value",144)):
            if b.get(field,"")!="":
                label(b[field],length)


SECTIONS = {"online", "library", "folders", "lists", "extensions"}
ICONS = {"grid", "folder", "music", "album", "artist", "list", "heart", "star", "time", "lyrics", "plugin"}
ROUTES = {"home", "recent", "artists", "albums", "songs", "favorites", "history", "frequent", "cache"}


def links(items, maximum):
    require(isinstance(items, list) and len(items) <= maximum, "links")
    seen = set()
    for item in items:
        require(isinstance(item, dict) and item.keys() <= {"key", "title", "icon"}, "link")
        key = item.get("key")
        require(isinstance(key, str) and key not in seen, "link key")
        if key != "group":
            seen.add(key)
        if "title" in item:
            label(item["title"], 32)
        require(item.get("icon", "") in ICONS | {""}, "icon")
        yield key, item


def navigation(nav, placements):
    require(isinstance(nav, dict) and set(nav) == {"order", "items"}, "navigation")
    require(distinct(nav["order"], 5) <= SECTIONS, "section")
    widgets = {"widget:" + p["id"] for p in placements if p["target"] == "sidebar"}
    for key, item in links(nav["items"], 32):
        require(key in ROUTES | widgets or key == "group" and "title" in item, "route")


def validate_vfs(spec, m):
    vfs = spec.get("vfs")
    if "vfs" in spec:
        require(isinstance(vfs, dict) and set(vfs) == {"backend", "roots"}
                and vfs["backend"] in ("directory", "remote") and vfs["roots"], "vfs")
        for key, item in links(vfs["roots"], 16):
            require(re.fullmatch("[A-Za-z0-9_.-]{1,128}", key) and "title" in item, "mount")
        require(len({r["key"] for r in vfs["roots"]}) == len(vfs["roots"]), "root keys")
        if vfs["backend"] == "directory":
            require(len(vfs["roots"]) == 1 and key == "root" and spec["auth"] == "none"
                    and "domains" not in m and "network" not in spec and spec["actions"] == [], "local scope")
            return
    require("domains" in m, "remote domains")


def ui_style(appearance):
    require(isinstance(appearance, dict) and appearance.keys() <= {
        "accent", "sidebar", "canvas", "sidebar_width", "tile_width", "radius", "heading", "style", "navigation"
    }, "appearance")
    style = appearance.get("style", {})
    require(isinstance(style, dict) and style.keys() <= {
        "font", "gap", "shadow", "duration", "motion", "material", "slots"
    }, "style")
    if "font" in style:
        label(style["font"], 64)
    if "heading" in appearance:
        label(appearance["heading"], 24)
    for obj, limits in [(style, {"gap": (0, 24), "shadow": (0, 40), "duration": (0, 600)}),
                        (appearance, {"sidebar_width": (197, 260), "tile_width": (165, 285),
                                      "radius": (0, 36), "accent": (0, 0xffffff),
                                      "canvas": (0, 0xffffff), "sidebar": (0, 0xffffff)})]:
        for key, (lo, hi) in limits.items():
            if key in obj:
                require(type(obj[key]) is int and lo <= obj[key] <= hi, key)
    require(style.get("motion", "slide") in ("spring", "slide", "fade", "none"), "motion")
    require(style.get("material", "glass") in ("glass", "solid", "tint"), "material")
    slots = style.get("slots", {})
    require(isinstance(slots, dict) and slots.keys() <= {"dock", "lyrics", "cover"}, "slots")
    for name, blocks in slots.items():
        require(isinstance(blocks, list) and 1 <= len(blocks) <= 48, "slot blocks")
        validate_cells(blocks, 1 if name == "dock" else 6, static=True)
        if name == "dock":
            require(any(b.get("action") == "toggle" for b in blocks), "missing play control")


NATIVE = set(("toggle previous next volume-up volume-down mute mini like-now lyrics translation "
              "queue listen mode full stop home songs albums artists recent favorites settings plugins").split())
SURFACES = {"track", "library", "mini", "player", "sidebar", "queue", "lyrics", "double-click"}
COLUMN_FIELDS = {"format", "plays", "number", "lyrics", "favorite"}
HOTKEY = re.compile(r"(?:Ctrl\+(?:Alt\+)?|Alt\+)(?:Shift\+)?[A-Z0-9]")


def validate_commands(m):
    columns = m.get("columns", [])
    require(isinstance(columns, list) and len(columns) <= len(COLUMN_FIELDS), "columns")
    fields = set()
    for c in columns:
        require(isinstance(c, dict) and {"field", "title"} <= c.keys()
                <= {"field", "title", "before", "after", "badge"}, "column")
        key = c["field"]
        require(isinstance(key, str) and key in COLUMN_FIELDS and key not in fields, "column field")
        fields.add(key)
        label(c["title"], 10)
        require(type(c.get("badge", False)) is bool, "column badge")
        require(not ("before" in c and "after" in c), "column order")
        for name in ("before", "after"):
            if name in c:
                require(isinstance(c[name], str) and c[name] in COLUMN_FIELDS and c[name] != key, "column anchor")
    placements = m.get("placements", [])
    widgets = {"widget:" + p["id"] for p in placements if "layout" not in p}
    commands = m.get("commands", [])
    require(isinstance(commands, list) and len(commands) <= 16, "commands")
    ids = set()
    for c in commands:
        require(isinstance(c, dict) and {"id", "title", "action"} <= c.keys()
                <= {"id", "title", "action", "surfaces", "when", "shortcut"}, "command fields")
        require(isinstance(c["id"], str) and ID.fullmatch(c["id"]) and c["id"] not in ids, "command id")
        ids.add(c["id"])
        label(c["title"], 32)
        require(isinstance(c["action"], str) and c["action"] in NATIVE | widgets, "command action")
        if c.get("surfaces", []) != []:
            require(distinct(c["surfaces"], len(SURFACES)) <= SURFACES, "command surfaces")
        require(c.get("when", "") in ("", "track", "playing", "paused", "selection"), "command condition")
        key = c.get("shortcut", "")
        require(isinstance(key, str) and (not key or HOTKEY.fullmatch(key)), "command shortcut")
    blocks = [p.get("layout", {}).get("blocks", []) for p in placements]
    blocks.extend(m.get("appearance", {}).get("style", {}).get("slots", {}).values())
    for cells in blocks:
        for b in cells:
            action = b.get("action", "")
            if action.startswith("command:"):
                require(action[8:] in ids, "unknown command")
            if m.get("declarative"):
                require(not action.startswith("event:"), "script callback")


def validate(m, packed=True):
    kind = m["kind"]
    require(m["api"] == 2 and kind in KINDS, "runtime")
    require(ID.fullmatch(m["id"]) and release(m["version"]) and len(m["version"]) <= 32, "id/version")
    label(m["name"], 128)
    label(m["description"], 768)
    dependencies = requirements(m)
    allowed = set("api id name kind version description requires compatibility depends conflicts".split()) | KINDS[kind]
    if packed:
        allowed.add("files")
    require(type(m.get("declarative", False)) is bool, "declarative")
    if "session_protocol" in m:
        require(type(m["session_protocol"]) is int and m["session_protocol"] == 1, "session protocol")
    if m.get("declarative"):
        require(kind in ("js-ui", "provider") and "javascript" not in dependencies and not m.get("hooks")
                and not m.get("domains") and (not packed or m.get("files") == {}), "declarative package")
    elif kind.startswith("js-") or kind == "provider":
        require("javascript" in dependencies, "JavaScript engine")
        if packed:
            require(set(m["files"]) == {"main.js"} and re.fullmatch("[a-f0-9]{64}", m["files"]["main.js"]), "files")
    elif kind == "sidecar":
        require(not m.get("files"), "data-only association")
    else:
        allowed.update(("priority", "platforms", "source_commit", "signature"))
    require(m.keys() <= allowed, "fields for " + kind)
    if "domains" in m:
        hosts = distinct(m["domains"], 8)
        require(all(len(d) <= 253 and HOST.fullmatch(d) for d in hosts), "domain")
    if kind == "decoder" or "extensions" in m:
        distinct(m["extensions"], 96)
    if "suffixes" in m or kind in ("js-lyrics", "sidecar"):
        distinct(m["suffixes"], 32)
    for part in m.get("extensions", []) + m.get("suffixes", []):
        require(re.fullmatch(r"[a-zA-Z0-9_+-][a-zA-Z0-9._+-]{0,39}", part) and ".." not in part and not part.endswith("."), "file type")
        if kind == "js-lyrics":
            require(part.endswith((".lyrics.json", ".lyrics.txt")), "script suffix")
        if kind == "sidecar":
            require(part.rsplit(".", 1)[-1] in {"lrc", "ttml", "txt", "yrc"}, "text suffix")
    if "appearance" in m:
        ui_style(m["appearance"])
    if kind == "js-ui" or kind == "provider" and "placements" in m:
        entries = m.get("placements", [])
        if "navigation" in m.get("appearance", {}):
            navigation(m["appearance"]["navigation"], entries)
        else:
            require(entries or "appearance" in m or m.get("commands") or m.get("columns"), "placements")
        require(isinstance(entries, list) and len(entries) <= 8, "placements")
        if entries:
            distinct([p["id"] for p in entries], 8)
        pages = set()
        for p in entries:
            target = p.get("target")
            if target in PAGES:
                require(set(p)=={"target","id","title","layout"} and target not in pages,"page")
                pages.add(target)
                page_layout(target,p["layout"])
                require(all(p["layout"].get(k) != m["id"] for k in ("before", "after")), "self anchor")
            else:
                require(not m.get("declarative") and set(p)=={"target","id","title"} and target in TARGETS,"placement")
            require(ID.fullmatch(p["id"]),"placement id")
            label(p["title"], 32)
            if kind == "provider":
                require(p["target"] in ("home", "sidebar", "page-source"), "provider placement")
        if m.get("hooks"):
            require(distinct(m["hooks"], len(EVENTS)) <= EVENTS, "events")
    validate_commands(m)
    if kind == "provider":
        spec = m.get("provider")
        require(isinstance(spec, dict)
                and set(spec) - {"network", "vfs"} == {"protocol", "auth", "actions"}
                and type(spec["protocol"]) is int and spec["protocol"] == 1
                and spec["auth"] in ("qr", "none"), "music provider")
        validate_vfs(spec, m)
        if m.get("declarative"):
            require(spec.get("vfs", {}).get("backend") == "directory", "declarative mount")
        if "network" in spec:
            roles = spec["network"]
            require(isinstance(roles, dict) and set(roles) == {"auth", "catalog", "write", "media"}
                    and roles["auth"], "provider network groups")
            used = set()
            for group in roles.values():
                if group != []:
                    used.update(distinct(group, 8))
            require(used == set(m["domains"]), "provider network domains")
        actions = spec["actions"]
        require(actions == [] or all(ID.fullmatch(a) for a in distinct(actions, 16)), "music actions")
    if kind != "js-provider":
        return
    require("domains" in m, "provider domains")
    ids, used = set(), set()
    require(isinstance(m["sources"], list) and 1 <= len(m["sources"]) <= 8, "sources")
    for s in m["sources"]:
        require(set(s) == {"id","name","domains","capabilities","outputs"}
                and ID.fullmatch(s["id"]) and s["id"] not in ids, "source")
        ids.add(s["id"])
        label(s["name"], 64)
        used.update(distinct(s["domains"], 8))
        caps = distinct(s["capabilities"], 2)
        outputs = distinct(s["outputs"], 3)
        require({"lyrics.fetch"} <= caps <= {"lyrics.fetch","lyrics.refresh"}, "capability")
        require(outputs <= {"word","line","translation"} and outputs & {"word","line"}, "outputs")
    require(used == hosts, "domain scope")
