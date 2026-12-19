"""Run against the SDK, or point SIDEB_REGISTRY at a local market checkout."""
import copy
import json
import os
from pathlib import Path
import sys
import unittest

import protocol_v2

validators = [protocol_v2.validate]
if "SIDEB_REGISTRY" in os.environ:
    sys.path.insert(0, os.environ["SIDEB_REGISTRY"])
    from catalog import validate
    validators.append(validate)


class NativeUI(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).parent / "native-panel/plugin.json"
        self.m = json.loads(path.read_bytes())

    def test_layout(self):
        for validate in validators:
            validate(self.m, packed=False)
            for bad in [dict(duration=601), dict(motion="random"), dict(font=""),
                        dict(slots={"unknown":[]}), dict(slots={"dock":[]})]:
                m = copy.deepcopy(self.m)
                m["appearance"]["style"].update(bad)
                with self.subTest(case=bad), self.assertRaises(ValueError):
                    validate(m, packed=False)
            for bad in [dict(action="shell"),dict(col=1),dict(span=13),dict(row=1),
                        dict(action="event:run"),dict(bind="path")]:
                m = copy.deepcopy(self.m)
                m["appearance"]["style"]["slots"]["dock"][0].update(bad)
                with self.subTest(case=bad), self.assertRaises(ValueError):
                    validate(m, packed=False)

    def test_page(self):
        for validate in validators:
            for order in [["featured","featured"],["content"],["recent"],[]]:
                m=copy.deepcopy(self.m)
                m["placements"][0]["layout"]["order"]=order
                with self.assertRaises(ValueError):
                    validate(m,packed=False)

    def test_inline_boundaries(self):
        for validate in validators:
            m = copy.deepcopy(self.m)
            page = m["placements"][1]
            page["layout"]["order"] = ["custom"]
            for target in ("page-library", "page-recent", "page-artists",
                           "page-albums", "page-album", "page-songs"):
                with self.subTest(target=target):
                    page["target"] = target
                    validate(m, packed=False)
            page["layout"]["blocks"][0]["row"] = 2
            with self.assertRaises(ValueError):
                validate(m, packed=False)
            page["layout"]["blocks"][0]["row"] = 0
            duplicate = copy.deepcopy(page)
            duplicate["id"] = "duplicate"
            m["placements"].append(duplicate)
            with self.assertRaises(ValueError):
                validate(m, packed=False)

    def test_navigation(self):
        for validate in validators:
            m = copy.deepcopy(self.m)
            del m["placements"]
            validate(m, packed=False)
            nav = m["appearance"]["navigation"]
            for key in ("songs", "widget:missing", "settings"):
                nav["items"].append({"key": key})
                with self.assertRaises(ValueError):
                    validate(m, packed=False)
                nav["items"].pop()
            nav["order"].append("library")
            with self.assertRaises(ValueError):
                validate(m, packed=False)

    def test_vfs(self):
        p = Path(__file__).parent / "directory/plugin.json"
        for validate in validators:
            m = json.loads(p.read_bytes())
            validate(m, packed=False)
            m["domains"] = ["example.org"]
            with self.assertRaises(ValueError):
                validate(m, packed=False)
            vfs = m["provider"]["vfs"]
            vfs["backend"] = "remote"
            validate(m, packed=False)
            vfs["roots"].append(dict(vfs["roots"][0]))
            with self.assertRaises(ValueError):
                validate(m, packed=False)
            vfs["roots"][1]["key"] = "../exit"
            with self.assertRaises(ValueError):
                validate(m, packed=False)

    def test_provider(self):
        self.m.pop("appearance")
        self.m["placements"] = [self.m["placements"][-1]]
        self.m.update(kind="provider",domains=["example.org"],
                      provider={"protocol":1,"auth":"none","actions":[]})
        for validate in validators:
            validate(self.m, packed=False)
            bad = copy.deepcopy(self.m)
            bad["placements"][0]["target"] = "settings"
            with self.assertRaises(ValueError):
                validate(bad, packed=False)


if __name__ == "__main__":
    unittest.main()
