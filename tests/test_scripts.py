#!/usr/bin/env python3
"""Behaviour tests for the vendored skill scripts this repository patches.

    python3 -I tests/test_scripts.py        (also run by tests/run.sh)

Standard library only (pytest is not installed in agentbox). Covers the local
changes recorded in THIRD_PARTY.md for webapp-testing's `with_server.py`,
systematic-debugging's `find-polluter.sh`, and supply-chain-risk-auditor's
`render.py`. Every script runs in a fresh temporary directory, servers bind
127.0.0.1 on a free port, and `npm` is a stub on PATH: nothing here touches the
network or the repository tree. Exits 0 only if every case passes.

Needs `python3` (>= 3.11) and `bash`. See docs/decisions.md, "Tests run the
patched skill scripts".
"""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WITH_SERVER = REPO / "skills/webapp-testing/scripts/with_server.py"
FIND_POLLUTER = REPO / "skills/systematic-debugging/find-polluter.sh"
AUDITOR_SCRIPTS = REPO / "skills/supply-chain-risk-auditor/scripts"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def wait_until(cond, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if cond():
            return True
        time.sleep(0.1)
    return cond()


def http_server(port: int) -> str:
    # A compound command, so the shell stays as the parent of the real server.
    return f"cd . && {sys.executable} -m http.server {port} --bind 127.0.0.1"


class WithServer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = {**os.environ, "TMPDIR": self.tmp.name, "PYTHONUNBUFFERED": "1"}

    def run_ws(self, *args: str, timeout: float = 30) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", str(WITH_SERVER), *args], cwd=self.tmp.name,
                              env=self.env, capture_output=True, text=True, timeout=timeout)

    def test_compound_server_is_stopped_after_the_command(self):
        port = free_port()
        r = self.run_ws("--server", http_server(port), "--port", str(port), "--timeout", "10",
                        "--", sys.executable, "-c", "pass")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(wait_until(lambda: port_open(port), 0.5) and port_open(port),
                         "the server outlived with_server.py")

    def test_killed_with_server_still_stops_its_servers(self):
        for sig in (signal.SIGTERM, signal.SIGHUP):
            with self.subTest(signal=sig.name):
                port = free_port()
                p = subprocess.Popen([sys.executable, "-B", str(WITH_SERVER), "--server", http_server(port),
                                      "--port", str(port), "--timeout", "10", "--", "sleep", "30"],
                                     cwd=self.tmp.name, env=self.env, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True)
                try:
                    for line in p.stdout:
                        if "server(s) ready" in line:
                            break
                    self.assertTrue(port_open(port))
                    p.send_signal(sig)
                    p.wait(timeout=15)
                    self.assertNotEqual(p.returncode, 0)
                    self.assertTrue(wait_until(lambda: not port_open(port), 2),
                                    f"server still listening after {sig.name} to with_server.py")
                finally:
                    if p.poll() is None:
                        p.kill()
                    p.stdout.close()

    def test_busy_port_is_refused(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            s.listen()
            port = s.getsockname()[1]
            r = self.run_ws("--server", "sleep 30", "--port", str(port), "--", "true")
        self.assertEqual(r.returncode, 1)
        self.assertIn(f"port {port} is already in use", r.stdout)

    def test_server_that_exits_fails_at_once_with_its_status(self):
        port = free_port()
        start = time.monotonic()
        r = self.run_ws("--server", "echo boom; exit 3", "--port", str(port), "--timeout", "20", "--", "true")
        self.assertNotEqual(r.returncode, 0)
        self.assertLess(time.monotonic() - start, 10)
        self.assertIn("exited with status 3", r.stderr)
        self.assertIn("boom", r.stderr)

    def test_server_that_exits_zero_is_told_to_stay_in_the_foreground(self):
        port = free_port()
        r = self.run_ws("--server", "true", "--port", str(port), "--timeout", "10", "--", "true")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("exited with status 0", r.stderr)
        self.assertIn("foreground", r.stderr)

    def test_chatty_server_does_not_block(self):
        port = free_port()
        chatty = f"head -c 200000 /dev/zero | tr '\\0' x; echo; {http_server(port)}"
        r = self.run_ws("--server", chatty, "--port", str(port), "--timeout", "15", "--", "true")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_help_states_the_contract(self):
        r = self.run_ws("--help")
        text = " ".join(r.stdout.split())
        for phrase in ("already in use", "process group", "log", "foreground"):
            self.assertIn(phrase, text)


NPM_STUB = """#!/bin/sh
# Stub npm: `npm test <file>` runs <file> with sh.
[ "$1" = test ] || exit 99
sh "$2"
"""


class FindPolluter(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.project = root / "project"
        (self.project / "src").mkdir(parents=True)
        bin_dir = root / "bin"
        bin_dir.mkdir()
        (bin_dir / "npm").write_text(NPM_STUB)
        (bin_dir / "npm").chmod(0o755)
        self.env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "TMPDIR": self.tmp.name}

    def write_test(self, name: str, body: str) -> None:
        (self.project / "src" / name).write_text(body)

    def run_fp(self, target: str, pattern: str = "src/*.test.sh") -> subprocess.CompletedProcess:
        return subprocess.run(["bash", str(FIND_POLLUTER), target, pattern], cwd=self.project,
                              env=self.env, capture_output=True, text=True, timeout=30)

    def test_finds_the_polluter(self):
        self.write_test("a.test.sh", "true\n")
        self.write_test("b.test.sh", "mkdir -p junk\n")
        r = self.run_fp("junk")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("Test: ./src/b.test.sh", r.stdout)

    def test_clean_run(self):
        self.write_test("a.test.sh", "true\n")
        r = self.run_fp("junk")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("all tests clean", r.stdout)

    def test_no_matching_test_file(self):
        r = self.run_fp("junk", "src/*.nothing")
        self.assertEqual(r.returncode, 2, r.stdout)

    def test_no_test_run_succeeded(self):
        self.write_test("a.test.sh", "exit 1\n")
        r = self.run_fp("junk")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("No test run succeeded", r.stdout)

    def test_some_failures_make_a_weak_result(self):
        self.write_test("a.test.sh", "true\n")
        self.write_test("b.test.sh", "exit 1\n")
        r = self.run_fp("junk")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("weak", r.stdout)

    def test_existing_target_is_refused_without_telling_the_agent_to_delete_it(self):
        # The upstream example target is '.git', which at a repository root is the repository itself.
        self.write_test("a.test.sh", "true\n")
        (self.project / ".git").mkdir()
        r = self.run_fp(".git")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("already exists", r.stdout)
        self.assertNotIn("remove it", r.stdout)
        self.assertTrue((self.project / ".git").is_dir())
        usage = subprocess.run(["bash", str(FIND_POLLUTER)], capture_output=True, text=True).stdout
        self.assertNotIn("'.git'", usage)


class RenderSafeText(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(AUDITOR_SCRIPTS))
        sys.dont_write_bytecode = True
        try:
            from render import _safe_text
        finally:
            sys.path.remove(str(AUDITOR_SCRIPTS))
        cls.safe = staticmethod(_safe_text)

    def test_value_backtick_cannot_pair_with_the_defusing_code_span(self):
        self.assertEqual(self.safe("x` https://evil.example/p"), "x\\` `https://evil.example/p`")

    def test_value_backslash_cannot_escape_the_defusing_code_span(self):
        self.assertEqual(self.safe("x\\https://evil.example/p"), "x\\\\`https://evil.example/p`")

    def test_value_backslash_cannot_unescape_a_bracket(self):
        self.assertEqual(self.safe("\\[text](https://e.example)"), "\\\\\\[text](`https://e.example`)")

    def test_email_with_underscore_in_the_domain_is_defused(self):
        self.assertEqual(self.safe("mail bob@evil_corp.example now"), "mail `bob@evil_corp.example` now")

    def test_existing_defusing_is_unchanged(self):
        self.assertEqual(self.safe("see <https://a.example/x>, www.b.example. & c@d.example!"),
                         "see &lt;`https://a.example/x`&gt;, `www.b.example`. &amp; `c@d.example`!")

    def test_long_runs_take_linear_time(self):
        for value in ("a" * 50_000, "a1" * 25_000, "a@" + "b" * 50_000, "a." * 25_000, "-" * 50_000):
            with self.subTest(value=value[:6]):
                start = time.monotonic()
                self.safe(value)
                self.assertLess(time.monotonic() - start, 1.0)


if __name__ == "__main__":
    unittest.main()
