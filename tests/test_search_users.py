"""search-users must honour its wall-clock budget and grace window.

Offline: every leg is replaced by a stub, so no network is touched.
Budgets are shrunk so the suite stays fast.
"""
import contextlib
import io
import os
import sys
import threading
import time
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import xkit  # noqa: E402

_HANG = threading.Event()  # never set during a test; released in tearDown


def _hang(*_a, **_k):
    _HANG.wait(30)
    return []


def _user(handle, score=10, **extra):
    return dict({"screen_name": handle, "_score": score}, **extra)


class SearchUsersBudget(unittest.TestCase):
    def setUp(self):
        _HANG.clear()
        self.patches = [
            mock.patch.object(xkit, "_SEARCH_USERS_BUDGET", 1.5),
            mock.patch.object(xkit, "_SEARCH_USERS_GRACE", 0.5),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        _HANG.set()  # let abandoned daemon legs finish
        for p in self.patches:
            p.stop()

    def run_cmd(self, nitter=_hang, ddg=_hang, searxng=_hang, fx=_hang):
        out = io.StringIO()
        with mock.patch.object(xkit, "_search_users_nitter", lambda q, t: nitter()), \
             mock.patch.object(xkit, "_search_users_ddg", lambda q, *a: ddg()), \
             mock.patch.object(xkit, "_search_users_searxng", lambda q: searxng()), \
             mock.patch.object(xkit, "_search_users_fxembed", lambda q: fx()), \
             contextlib.redirect_stdout(out), \
             contextlib.redirect_stderr(io.StringIO()):
            t = time.monotonic()
            code = 0
            try:
                xkit.cmd_search_users(types.SimpleNamespace(query="jack", count=5))
            except SystemExit as e:
                code = e.code
            return code, time.monotonic() - t, out.getvalue()

    def test_all_legs_hang_stops_at_budget(self):
        code, dt, out = self.run_cmd()
        self.assertEqual(code, 3)
        self.assertLess(dt, 2.5)
        self.assertIn("channel=none", out)

    def test_one_fast_leg_returns_at_grace_not_budget(self):
        code, dt, out = self.run_cmd(fx=lambda: [_user("jack", 100)])
        self.assertEqual(code, 0)
        self.assertGreaterEqual(dt, 0.4)
        self.assertLess(dt, 1.2)
        self.assertIn("@jack", out)
        self.assertIn("channel=fxembed-profile", out)

    def test_nitter_hit_returns_immediately(self):
        code, dt, out = self.run_cmd(nitter=lambda: [_user("jack")])
        self.assertEqual(code, 0)
        self.assertLess(dt, 0.4)
        self.assertIn("channel=nitter-users", out)

    def test_leg_exception_is_ignored(self):
        def boom():
            raise RuntimeError("leg down")
        code, _, out = self.run_cmd(ddg=boom, fx=lambda: [_user("jack")])
        self.assertEqual(code, 0)
        self.assertIn("@jack", out)

    def test_merge_sums_scores_and_fills_fields(self):
        code, _, out = self.run_cmd(
            ddg=lambda: [_user("a", 5), _user("Jack", 4)],
            searxng=lambda: [_user("jack", 4, name="Jack D", verified=True)],
            fx=lambda: [], nitter=lambda: [])
        self.assertEqual(code, 0)
        lines = [l for l in out.splitlines() if l.strip().startswith("@")]
        self.assertTrue(lines[0].strip().startswith("@Jack [verified]"))
        self.assertIn("Jack D", lines[0])


class NitterUsersLeg(unittest.TestCase):
    def tearDown(self):
        _HANG.set()

    def test_first_healthy_host_wins_without_waiting_for_dead_ones(self):
        _HANG.clear()
        hosts = ["dead1.example", "live.example", "dead2.example"]

        def fake_curl(url, timeout=0, tor_timeout=None):
            if "live.example" in url:
                return 200, "<html>users</html>"
            _HANG.wait(30)
            return 0, ""

        with mock.patch.object(xkit, "_nitter_pool_ordered", lambda: hosts), \
             mock.patch.object(xkit, "_valid_nitter_host", lambda h: True), \
             mock.patch.object(xkit, "_curl_get", fake_curl), \
             mock.patch.object(xkit, "_parse_nitter_users",
                               lambda text: [_user("jack")]):
            tried = []
            t = time.monotonic()
            users = xkit._search_users_nitter("jack", tried)
            dt = time.monotonic() - t
        self.assertEqual([u["screen_name"] for u in users], ["jack"])
        self.assertLess(dt, 1.0)
        self.assertEqual(tried, ["live.example:200"])


class DdgUsersDeadline(unittest.TestCase):

    def test_no_attempt_with_under_one_second_left(self):
        calls = []
        with mock.patch.object(xkit, "_ddg_fetch",
                               lambda *a, **k: calls.append(k) or (202, "")):
            self.assertEqual(
                xkit._search_users_ddg("jack", deadline=time.time() + 0.5), [])
        self.assertEqual(calls, [])

    def test_attempt_timeout_capped_by_time_left(self):
        calls = []

        def fake(url, cred=None, timeout=20):
            calls.append(timeout)
            return 202, ""  # bot challenge -> retry
        with mock.patch.object(xkit, "_ddg_fetch", fake):
            xkit._search_users_ddg("jack", deadline=time.time() + 4)
        self.assertTrue(calls)
        self.assertTrue(all(t <= 4 for t in calls), calls)

    def test_without_deadline_keeps_10s_attempts(self):
        calls = []

        def fake(url, cred=None, timeout=20):
            calls.append(timeout)
            return 202, ""
        with mock.patch.object(xkit, "_ddg_fetch", fake):
            xkit._search_users_ddg("jack")
        self.assertEqual(calls, [10, 10, 10])


if __name__ == "__main__":
    unittest.main()
