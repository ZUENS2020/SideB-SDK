"""Exercise the same manifests against SDK and optionally the registry."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from pack import package
from test_ui import validators

HERE = Path(__file__).resolve().parent


class Composition(unittest.TestCase):
    def setUp(self):
        self.m = json.loads((HERE / "quick-controls/plugin.json").read_bytes())

    def check(self, meta):
        for validate in validators:
            validate(meta, packed=False)

    def reject(self, meta):
        for validate in validators:
            with self.subTest(validator=validate.__module__), self.assertRaises(ValueError):
                validate(meta, packed=False)

    def test_ids_match_windows_host_and_named_dependencies(self):
        long_id = "x" * 64
        self.check(dict(self.m, id=long_id))
        self.check(dict(self.m, depends={long_id: "^1.0.0"}))
        for key in ["nul", "prn", "aux", "con", "com0", "lpt9", "a" * 65, "a_b"]:
            self.reject(dict(self.m, id=key))
            self.reject(dict(self.m, depends={key: "^1.0.0"}))
        self.check(dict(self.m, id="auxiliary"))

    def test_commands_and_placements(self):
        self.check(self.m)
        for field, value in [
            ("action", "widget:no-such-widget"), ("action", "shell"), ("when", "always"),
            ("surfaces", ["player", "player"]), ("surfaces", ["other"]), ("id", "queue"),
            ("shortcut", "A"), ("shortcut", "Ctrl+Shift+*"), ("shortcut", "Alt+F4"),
        ]:
            m = copy.deepcopy(self.m)
            m["commands"][1][field] = value
            self.reject(m)
        for action in ["event:not-a-script", "command:other", "command:a.like", "cmd:a.test"]:
            m = copy.deepcopy(self.m)
            m["placements"][0]["layout"]["blocks"][0]["action"] = action
            self.reject(m)

    def test_columns_and_opt_in_gestures(self):
        m = self.m
        del m["commands"], m["placements"]
        col = dict(field="plays", title="播放次数", badge=True, after="format")
        self.check(dict(m, columns=[col]))
        self.reject(dict(m, columns=[col, col]))
        for patch in [dict(field="path"), dict(title=" "), dict(badge=1), dict(after="plays"),
                      dict(before="number"), dict(after="unknown"), dict(action="script")]:
            self.reject(dict(m, columns=[dict(col, **patch)]))
        self.check(dict(m, commands=[dict(id="show", title="队列", action="queue",
                                          surfaces=["queue", "lyrics", "double-click"])]))

    def test_no_layout_takeover_from_append(self):
        for patch in [dict(order=["custom", "recent"]), dict(heading="Mine"), dict(append=1)]:
            m = copy.deepcopy(self.m)
            m["placements"][0]["layout"].update(patch)
            self.reject(m)

    def test_ordering_hints_stay_local_to_appended_content(self):
        for key in ("before", "after"):
            m = copy.deepcopy(self.m)
            layout = m["placements"][0]["layout"]
            layout[key] = "optional-peer"
            self.check(m)
            layout[key] = m["id"]
            self.reject(m)
            layout.update(before="one", after="two")
            self.reject(m)
            del layout["before"], layout["append"]
            self.reject(m)

    def test_script_free_theme_and_edges(self):
        m = self.m
        del m["commands"], m["placements"]
        m["appearance"] = dict(canvas=0x16161a)
        self.check(m)
        self.check(dict(m, depends={"other": "^1.0.0"}, conflicts={"theme": "<2.0.0"}))
        for patch in (dict(requires=["javascript"]), dict(hooks=["app.ready"]),
                      dict(placements=[dict(target="track", id="x", title="X")]),
                      dict(depends={m["id"]: "=1.0.0"}), dict(depends={"X": "1.0.0"}),
                      dict(depends={"x": ">=0.1.0"}, conflicts={"x": "<0.2.0"}),
                      dict(conflicts={"x": "*"}), dict(session_protocol=1)):
            self.reject(dict(m, **patch))

    def test_declared_script_free_never_includes_code(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "plugin.json").write_text(json.dumps(self.m), encoding="utf8")
            with ZipFile(package(d, d / "test.sbp")) as package_file:
                self.assertEqual(["plugin.json"], package_file.namelist())
                packed = json.loads(package_file.read("plugin.json"))
                for validate in validators:
                    validate(packed)
                    with self.assertRaises(ValueError):
                        validate(dict(packed, files={"main.js": "a"*64}))
            (d / "main.js").write_text("return {}", encoding="utf8")
            with self.assertRaises(ValueError):
                package(d, d / "other.sbp")

    def test_versioned_runtime_and_composable_requirements(self):
        m = json.loads((HERE / "native-panel/plugin.json").read_bytes())
        m["commands"] = [dict(id="test", action="home", title="Home")]
        m["requires"] = [dict(capability="javascript", version=">=2.0.0"), "lyrics"]
        self.check(m)
        self.reject(dict(m, requires=["lyrics"]))


if __name__ == "__main__":
    unittest.main()
