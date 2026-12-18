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
