"""Offline validation shared by the SDK and registry. No third-party imports."""
import re

ID = re.compile(r"[a-z][a-z0-9-]{0,47}")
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
    "javascript": set(),
    "sidecar": {"suffixes"},
    "js-command": {"domains"},
    "js-lyrics": {"suffixes"},
    "js-ui": {"placements", "hooks", "appearance"},
    "js-provider": {"domains", "sources"},
}
TARGETS = set("home sidebar track player settings selection album playlist cache".split())
EVENTS = set("app.ready library.changed track.changed playback.play playback.pause playback.seek queue.changed lyrics.loaded page.changed".split())


def validate(m, packed=True):
    kind = m["kind"]
    require(m["api"] == 2 and kind in KINDS, "runtime")
    require(ID.fullmatch(m["id"]) and re.fullmatch(r"(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}", m["version"]), "id/version")
    label(m["name"], 128)
    label(m["description"], 768)
    allowed = set("api id name kind version description requires".split()) | KINDS[kind]
    if packed:
        allowed.add("files")
    if kind.startswith("js-"):
        require(m.get("requires") == ["javascript"], "JavaScript engine")
        if packed:
            require(set(m["files"]) == {"main.js"} and re.fullmatch("[a-f0-9]{64}", m["files"]["main.js"]), "files")
    elif kind == "sidecar":
        require(not m.get("files"), "data-only association")
    else:
        allowed.update(("priority", "platforms", "source_commit", "signature"))
    require(m.keys() <= allowed, "fields for " + kind)
    if "requires" in m:
        require(distinct(m["requires"], len(KINDS)) <= KINDS.keys(), "dependencies")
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
    if kind == "js-ui":
        entries = m["placements"]
        require(isinstance(entries, list) and 1 <= len(entries) <= 8, "placements")
        distinct([p["id"] for p in entries], 8)
        for p in entries:
            require(set(p) == {"target", "id", "title"} and p["target"] in TARGETS and ID.fullmatch(p["id"]), "placement")
            label(p["title"], 32)
        if m.get("hooks"):
            require(distinct(m["hooks"], len(EVENTS)) <= EVENTS, "events")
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
