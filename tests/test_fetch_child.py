#!/usr/bin/env python3
"""The fetch child must run from _FETCH_CORE alone (no re-import of the
whole xkit module) and still map errors to the parent's exceptions.

Run:  python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "xkit.py")


def load_xkit():
    spec = importlib.util.spec_from_file_location("xkit_fetch_child_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


x = load_xkit()


class FetchCoreTests(unittest.TestCase):
    def test_core_names_are_module_attributes(self):
        for name in ("_SafeRedirectHandler", "_OPENER", "_TruncatedBody", "_fetch_capped"):
            self.assertTrue(hasattr(x, name), name)
        self.assertTrue(issubclass(x._TruncatedBody, OSError))

    def test_child_does_not_reimport_module(self):
        self.assertNotIn("spec_from_file_location", x._FETCH_CHILD)
        self.assertNotIn("__file__", x._FETCH_CHILD)

    def test_child_connection_error_maps_to_oserror(self):
        # Port 1 on loopback refuses at once: exercises the child's
        # exec(_FETCH_CORE) path and the parent's error mapping with no
        # real network.
        with self.assertRaises(OSError):
            x._fetch_via_child("https://127.0.0.1:1/", 5)


if __name__ == "__main__":
    unittest.main()
