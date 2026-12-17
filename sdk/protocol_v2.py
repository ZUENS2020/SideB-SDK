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


def validate(m, packed=True):
    require(m["api"] == 2 and m["kind"] in {"sidecar","js-command","js-lyrics","js-ui","js-provider","decoder","effects","lyrics","translation","javascript"}, "runtime")
    require(ID.fullmatch(m["id"]) and re.fullmatch(r"(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}", m["version"]), "id/version")
    label(m["name"], 128)
    label(m["description"], 768)
    if m["kind"] != "js-provider":
        require("sources" not in m, "sources")
        return
    fields = set("api id name version description kind requires domains sources".split())
    if packed:
        fields.add("files")
        require(set(m["files"]) == {"main.js"} and re.fullmatch("[a-f0-9]{64}", m["files"]["main.js"]), "files")
    require(set(m) == fields and m["requires"] == ["javascript"], "manifest")
    domains = m["domains"]
    hosts = distinct(domains, 8)
    require(all(len(d) <= 253 and HOST.fullmatch(d) for d in hosts), "domain")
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
