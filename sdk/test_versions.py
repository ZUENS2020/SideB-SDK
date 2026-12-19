"""Exercise the same public manifest contract as the registry."""
import json
from pathlib import Path
import unittest

from protocol_v2 import validate


class Versions(unittest.TestCase):
    def setUp(self):
        self.m = json.loads((Path(__file__).parent / "artist/plugin.json").read_bytes())

    def check(self):
        validate(self.m, packed=False)

    def test_music_provider(self):
        self.m = dict(api=2, kind="provider", name="Music", id="music", version="1.0.0",
                      description="Test", requires=["javascript"], domains=["example.org"],
                      provider=dict(protocol=1, auth="qr", actions=["favorite"]))
        self.check()
        for field, bad in [("auth", "webview"), ("actions", ["favorite", "favorite"]),
                           ("protocol", 2), ("protocol", True)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate({**self.m, "provider": {**self.m["provider"], field: bad}}, packed=False)

    def test_network_groups(self):
        self.m = dict(api=2, kind="provider", name="Music", id="music", version="1.0.0",
                      description="Test", requires=["javascript"], domains=["example.org"],
                      provider=dict(protocol=1, auth="none", actions=[]))
        roles = dict(auth=["example.org"], catalog=["example.org"], write=[], media=[])
        self.m["provider"]["network"] = roles
        self.check()
        for bad in [dict(roles, auth=[]), dict(roles, media=["outside.org"]),
                    dict(roles, extra=[]), dict(roles, catalog=["example.org"]*2)]:
            with self.subTest(network=bad), self.assertRaises(ValueError):
                self.m["provider"]["network"] = bad
                self.check()

    def test_ranges(self):
        self.check()
        self.m["compatibility"] = {"host": ">=2.0.8"}
        self.m["requires"] = [{"capability": "javascript", "version": ">=2.0.0, <3.0.0"}]
        self.check()
        self.m["requires"].append("javascript")
        with self.assertRaises(ValueError):
            self.check()

    def test_invalid_ranges(self):
        for value in (None, "", "*", ">=01.0.0", ">=1.0", "1.2.3 || 2.0.0",
                      ">=18446744073709551616.0.0", "1.0.0-beta", "1.0.0+local"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.m["compatibility"] = {"host": value}
                self.check()


if __name__ == "__main__":
    unittest.main()
