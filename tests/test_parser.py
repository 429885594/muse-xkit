#!/usr/bin/env python3
"""The table-driven parser keeps every command's args and defaults.

Run:  python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "xkit.py")
spec = importlib.util.spec_from_file_location("xkit_parser_under_test", SCRIPT)
x = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = x
spec.loader.exec_module(x)

CASES = [
    (["read", "u"], {"url": "u", "media": False}),
    (["comments", "u"], {"count": 20, "pages": 5}),
    (["scrape", "h"], {"count": 20, "include_replies": False}),
    (["search", "q"], {"count": 10}),
    (["trends"], {"region": "", "count": 20, "state": None}),
    (["hot"], {"platform": "weibo", "count": 20}),
    (["watch", "a", "b"], {"keywords": ["a", "b"], "count": 20, "state": None}),
    (["status"], {}),
    (["user", "h"], {"handle": "h"}),
    (["followers", "h"], {"count": 20}),
    (["following", "h"], {"count": 20}),
    (["thread", "u"], {"count": 50}),
    (["media", "t"], {"count": 20, "download": None}),
    (["search-users", "q"], {"count": 10}),
    (["batch", "-"], {"file": "-", "delay": 0.5}),
]


class ParserTests(unittest.TestCase):
    def test_every_command_defaults(self):
        ap = x._build_parser()
        for argv, want in CASES:
            with self.subTest(cmd=argv[0]):
                a = ap.parse_args(argv)
                self.assertIs(a.json, False)
                self.assertIs(a.fn, getattr(x, "cmd_" + argv[0].replace("-", "_")))
                for k, v in want.items():
                    self.assertEqual(getattr(a, k), v, k)

    def test_json_flag_everywhere(self):
        ap = x._build_parser()
        for argv, _ in CASES:
            with self.subTest(cmd=argv[0]):
                self.assertIs(ap.parse_args(argv + ["--json"]).json, True)

    def test_all_fifteen_commands(self):
        self.assertEqual(len(x._COMMANDS), 15)


if __name__ == "__main__":
    unittest.main()
