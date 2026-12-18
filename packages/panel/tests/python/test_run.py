"""Тесты лаунчера packages/panel/run.py (W1, D11: 100% строк и веток)."""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

PANEL_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PANEL_DIR))

import run  # noqa: E402  (packages/panel/run.py)

from helpers import make_cli_stub, make_php_stub, stub_env  # noqa: E402

REPO_ROOT = PANEL_DIR.parents[1]
DEMO_ROOT = REPO_ROOT / "demo"


def args(**kwargs) -> argparse.Namespace:
    base = dict(root=None, project=None, host=None, port=None, auto_port=False,
                port_mode=None, readonly=False, no_browser=False, config=None,
                selfcheck=False)
    base.update(kwargs)
    return argparse.Namespace(**base)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="panel-w1-"))
        self.addCleanup(lambda: subprocess.run(
            ["rm", "-rf", str(self.tmp)], check=False))
        self.php = make_php_stub(self.tmp)
        self.cli = make_cli_stub(self.tmp)
        self.no_external = stub_env(self.tmp)

    def config_file(self, body: dict) -> Path:
        path = self.tmp / "config.json"
        path.write_text(json.dumps(body), encoding="utf-8")
        return path

    def config_bad(self, raw: str) -> Path:
        path = self.tmp / "config.json"
        path.write_text(raw, encoding="utf-8")
        return path

    def patched_module(self, **overrides):
        """run.py с подмененными путями песочницы (SESSION/RUNTIME/REPO/CONFIG)."""
        patches = {
            "SESSION_FILE": self.tmp / "session.json",
            "RUNTIME_DIR": self.tmp / "runtime",
            "REPO_DIR": self.tmp,
            "DEFAULT_CONFIG_PATH": self.tmp / "config.json",
        }
        patches.update(overrides)
        return mock.patch.multiple(run, **patches)


class TestStdio(Base):
    def test_reconfigure_ok_and_failure_branch(self) -> None:
        run.utf8_stdio()  # реальные потоки — ветка успеха
        class Weird:
            encoding = "cp1252"
        with mock.patch.object(sys, "stdout", Weird()), \
             mock.patch.object(sys, "stderr", Weird()):
            run.utf8_stdio()  # AttributeError → ветка except
        self.assertTrue(run.encoding_ok("utf-8"))
        self.assertTrue(run.encoding_ok("UTF8"))
        self.assertFalse(run.encoding_ok("cp1252"))
        self.assertFalse(run.encoding_ok(None))


class TestLoadConfig(Base):
    def test_missing_returns_empty(self) -> None:
        self.assertEqual(run.load_config(self.tmp / "nope.json"), {})

    def test_valid(self) -> None:
        self.assertEqual(run.load_config(self.config_file({"port": 9999})),
                         {"port": 9999})

    def test_broken_json(self) -> None:
        with self.assertRaises(run.LauncherError) as ctx:
            run.load_config(self.config_bad("{oops"))
        self.assertEqual(ctx.exception.code, "config.invalid")

    def test_not_a_dict(self) -> None:
        with self.assertRaises(run.LauncherError):
            run.load_config(self.config_bad("[1, 2]"))


class TestEnvOverrides(Base):
    def test_string_vars(self) -> None:
        out = run._env_overrides({"PANEL_HOST": "0.0.0.0", "PANEL_ROOT": "/r",
                                  "PANEL_PROJECT": "todoc", "PANEL_PHP": "/php"})
        self.assertEqual(out, {"host": "0.0.0.0", "root": "/r",
                               "project": "todoc", "php": "/php"})

    def test_empty_vars_ignored(self) -> None:
        self.assertEqual(run._env_overrides({"PANEL_HOST": "", "PANEL_PORT": ""}), {})

    def test_port_ok(self) -> None:
        self.assertEqual(run._env_overrides({"PANEL_PORT": "9000"})["port"], 9000)

    def test_port_bad(self) -> None:
        with self.assertRaises(run.LauncherError):
            run._env_overrides({"PANEL_PORT": "8o65"})

    def test_readonly_truthy_and_falsy(self) -> None:
        self.assertTrue(run._env_overrides({"PANEL_READONLY": "YES"})["readonly"])
        self.assertFalse(run._env_overrides({"PANEL_READONLY": "off"})["readonly"])


class TestResolveConfig(Base):
    def test_defaults_only(self) -> None:
        cfg = run.resolve_config(args(), self.no_external)
        self.assertEqual(cfg["port"], 8765)
        self.assertEqual(cfg["port_mode"], "fixed")
        self.assertTrue(cfg["open_browser"])

    def test_config_layer(self) -> None:
        cfg = run.resolve_config(args(), self.no_external,
                                 self.config_file({"port": 9001, "project": "demo"}))
        self.assertEqual(cfg["port"], 9001)
        self.assertEqual(cfg["project"], "demo")

    def test_env_beats_config(self) -> None:
        env = dict(self.no_external, PANEL_PORT="9002")
        cfg = run.resolve_config(args(), env, self.config_file({"port": 9001}))
        self.assertEqual(cfg["port"], 9002)

    def test_cli_beats_env_and_config(self) -> None:
        env = dict(self.no_external, PANEL_PORT="9002")
        cfg = run.resolve_config(args(port=9003, root="/x"), env,
                                 self.config_file({"port": 9001}))
        self.assertEqual(cfg["port"], 9003)
        self.assertEqual(cfg["root"], "/x")

    def test_auto_port_flag(self) -> None:
        cfg = run.resolve_config(args(auto_port=True), self.no_external)
        self.assertEqual(cfg["port_mode"], "auto")

    def test_port_mode_flag(self) -> None:
        cfg = run.resolve_config(args(port_mode="auto"), self.no_external)
        self.assertEqual(cfg["port_mode"], "auto")

    def test_no_browser_flag(self) -> None:
        self.assertFalse(
            run.resolve_config(args(no_browser=True), self.no_external)["open_browser"])

    def test_readonly_flag(self) -> None:
        self.assertTrue(
            run.resolve_config(args(readonly=True), self.no_external)["readonly"])

    def test_bad_port_in_file(self) -> None:
        with self.assertRaises(run.LauncherError):
            run.resolve_config(args(), self.no_external,
                               self.config_file({"port": "many"}))


class TestPhpVersion(Base):
    def test_ok(self) -> None:
        self.assertTrue(run._php_version_ok(str(self.php)))

    def test_old_version(self) -> None:
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_VERSION="7.4.3")):
            self.assertFalse(run._php_version_ok(str(self.php)))

    def test_garbage_version(self) -> None:
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_VERSION="abc")):
            self.assertFalse(run._php_version_ok(str(self.php)))

    def test_binary_missing(self) -> None:
        self.assertFalse(run._php_version_ok(str(self.tmp / "ghost")))


class TestFindPhp(Base):
    def test_explicit(self) -> None:
        self.assertEqual(run.find_php({"php": str(self.php)}),
                         (str(self.php), "PANEL_PHP"))

    def test_explicit_missing(self) -> None:
        with self.assertRaises(run.LauncherError) as ctx:
            run.find_php({"php": str(self.tmp / "ghost")})
        self.assertEqual(ctx.exception.code, "php.not_found")

    def test_explicit_bad_version(self) -> None:
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_VERSION="8.4.0")), \
             mock.patch.object(run, "RUNTIME_DIR", self.tmp / "runtime"):
            with self.assertRaises(run.LauncherError) as ctx:
                run.find_php({"php": str(self.php)})
        self.assertEqual(ctx.exception.code, "php.version")

    def test_system(self) -> None:
        with mock.patch("shutil.which", return_value=str(self.php)), \
             mock.patch.object(run, "RUNTIME_DIR", self.tmp / "runtime"):
            self.assertEqual(run.find_php({}), (str(self.php), "system"))

    def test_system_bad_falls_to_bundled(self) -> None:
        bundled_dir = self.tmp / "runtime" / "linux-x86_64"
        bundled_dir.mkdir(parents=True)
        make_php_stub(bundled_dir).rename(bundled_dir / "php")
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_VERSION="7.4.3")), \
             mock.patch("shutil.which", return_value=str(self.php)), \
             mock.patch("platform.system", return_value="Linux"), \
             mock.patch("platform.machine", return_value="x86_64"), \
             mock.patch.object(run, "RUNTIME_DIR", self.tmp / "runtime"):
            self.assertEqual(run.find_php({}), (str(bundled_dir / "php"), "bundled"))

    def test_none(self) -> None:
        with mock.patch("shutil.which", return_value=None), \
             mock.patch.object(run, "RUNTIME_DIR", self.tmp / "runtime"):
            self.assertIsNone(run.find_php({}))

    def test_bundled_not_executable(self) -> None:
        bundled_dir = self.tmp / "runtime" / "linux-x86_64"
        bundled_dir.mkdir(parents=True)
        php = make_php_stub(bundled_dir).rename(bundled_dir / "php")
        php.chmod(0o644)
        with mock.patch("shutil.which", return_value=None), \
             mock.patch("platform.system", return_value="Linux"), \
             mock.patch("platform.machine", return_value="x86_64"), \
             mock.patch.object(run, "RUNTIME_DIR", self.tmp / "runtime"):
            self.assertIsNone(run.find_php({}))


class TestFindCli(Base):
    def test_relative_resolves_against_panel_dir(self) -> None:
        with mock.patch.object(run, "PANEL_DIR", self.tmp):
            self.assertEqual(run.find_cli({"todoc_cli": self.cli.name}),
                             [str(self.cli)])

    def test_absolute_path(self) -> None:
        self.assertEqual(run.find_cli({"todoc_cli": str(self.cli)}), [str(self.cli)])

    def test_missing_falls_back_to_python(self) -> None:
        cmd = run.find_cli({"todoc_cli": str(self.tmp / "ghost")})
        self.assertEqual(cmd[1:], ["-m", "todoc"])

    def test_no_python_at_all(self) -> None:
        with mock.patch("shutil.which", return_value=None):
            self.assertIsNone(run.find_cli({}))

    def test_no_config_path(self) -> None:
        self.assertIsNotNone(run.find_cli({}))  # fallback до живого python3


class TestCliEnv(Base):
    def test_python_m_with_src(self) -> None:
        (self.tmp / "src").mkdir()
        env = run._cli_env([sys.executable, "-m", "todoc"], self.tmp)
        self.assertIn("PYTHONPATH", env)
        self.assertIn("src", env["PYTHONPATH"])

    def test_python_m_without_src(self) -> None:
        self.assertNotIn("PYTHONPATH",
                         run._cli_env([sys.executable, "-m", "todoc"], self.tmp))

    def test_direct_binary_and_none(self) -> None:
        self.assertNotIn("PYTHONPATH", run._cli_env([str(self.cli)], self.tmp))
        self.assertNotIn("PYTHONPATH", run._cli_env(None, self.tmp))


class TestCheckRoot(Base):
    def test_no_cli(self) -> None:
        good, msg = run.check_root(None, "demo", 10)
        self.assertFalse(good)
        self.assertIn("CLI todoc не найден", msg)

    def test_ok(self) -> None:
        with mock.patch.dict(os.environ, self.no_external):
            good, msg = run.check_root([str(self.cli)], self.tmp, 10)
        self.assertTrue(good)
        self.assertEqual(msg, "")

    def test_cli_fail(self) -> None:
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_CLI_MODE="fail")):
            good, msg = run.check_root([str(self.cli)], self.tmp, 10)
        self.assertFalse(good)
        self.assertIn("ok=false", msg)

    def test_okfalse_without_diagnostics(self) -> None:
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_CLI_MODE="okfalse")):
            good, msg = run.check_root([str(self.cli)], self.tmp, 10)
        self.assertFalse(good)
        self.assertIn("unknown", msg)

    def test_non_json(self) -> None:
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_CLI_MODE="nonjson")):
            good, msg = run.check_root([str(self.cli)], self.tmp, 10)
        self.assertFalse(good)
        self.assertIn("не JSON", msg)

    def test_nonzero_without_json(self) -> None:
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_CLI_MODE="crash")):
            good, msg = run.check_root([str(self.cli)], self.tmp, 10)
        self.assertFalse(good)
        self.assertIn("не JSON", msg)

    def test_binary_is_directory(self) -> None:
        good, msg = run.check_root([str(self.tmp)], self.tmp, 10)
        self.assertFalse(good)
        self.assertIn("не запустился", msg)

    def test_real_cli_python_m(self) -> None:
        """Интеграция: настоящий `python -m todoc status --root demo`."""
        good, msg = run.check_root(
            [sys.executable, "-m", "todoc"], DEMO_ROOT, 60)
        self.assertTrue(good, msg)


class TestProbePort(Base):
    def test_free_and_busy(self) -> None:
        port = free_port()
        self.assertTrue(run.probe_port("127.0.0.1", port))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))
            sock.listen(1)
            self.assertFalse(run.probe_port("127.0.0.1", port))


class TestPickPort(Base):
    def test_fixed_free(self) -> None:
        port = free_port()
        self.assertEqual(
            run.pick_port({"host": "127.0.0.1", "port": port,
                           "port_mode": "fixed"}), port)

    def test_fixed_busy(self) -> None:
        port = free_port()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))
            sock.listen(1)
            with self.assertRaises(run.LauncherError) as ctx:
                run.pick_port({"host": "127.0.0.1", "port": port,
                               "port_mode": "fixed"})
        self.assertEqual(ctx.exception.code, "port.busy")
        self.assertIn("--auto-port", ctx.exception.hint)

    def test_bad_mode(self) -> None:
        with self.assertRaises(run.LauncherError):
            run.pick_port({"host": "127.0.0.1", "port": 1, "port_mode": "yolo"})

    def test_auto_skips_busy(self) -> None:
        busy = free_port()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", busy))
            sock.listen(1)
            picked = run.pick_port({"host": "127.0.0.1", "port": busy,
                                    "port_mode": "auto"})
        self.assertEqual(picked, busy + 1)

    def test_auto_first_free(self) -> None:
        port = free_port()
        self.assertEqual(
            run.pick_port({"host": "127.0.0.1", "port": port,
                           "port_mode": "auto"}), port)

    def test_auto_exhausted(self) -> None:
        port = free_port()
        socks = []
        for offset in range(51):
            sock = socket.socket()
            sock.bind(("127.0.0.1", port + offset))
            socks.append(sock)
        try:
            with self.assertRaises(run.LauncherError):
                run.pick_port({"host": "127.0.0.1", "port": port,
                               "port_mode": "auto"})
        finally:
            for sock in socks:
                sock.close()


class TestServerEnv(Base):
    def test_values(self) -> None:
        cfg = {"root": "/r", "project": "p", "readonly": True, "workers": 6}
        env = run._server_env(cfg, [str(self.cli)])
        self.assertEqual(env["PHP_CLI_SERVER_WORKERS"], "6")
        self.assertEqual(env["PANEL_ROOT"], "/r")
        self.assertEqual(env["PANEL_PROJECT"], "p")
        self.assertEqual(env["PANEL_READONLY"], "1")
        self.assertEqual(json.loads(env["PANEL_CLI_JSON"]), [str(self.cli)])

    def test_defaults_and_none_cli(self) -> None:
        env = run._server_env({"root": None, "readonly": False}, None)
        self.assertEqual(env["PANEL_ROOT"], "")
        self.assertEqual(env["PANEL_PROJECT"], "")
        self.assertEqual(env["PANEL_READONLY"], "0")
        self.assertEqual(json.loads(env["PANEL_CLI_JSON"]), [])

    def test_python_m_env_merge(self) -> None:
        (self.tmp / "src").mkdir()
        env = run._server_env({"root": None}, [sys.executable, "-m", "todoc"])
        # _cli_env вклеен в env потомка (при наличии src в REPO_DIR)
        self.assertIn("PYTHONIOENCODING", env)


class TestSpawnAndWait(Base):
    def _cfg(self, port: int, **over) -> dict:
        cfg = {"host": "127.0.0.1", "port": port, "root": str(self.tmp),
               "project": None, "readonly": False, "workers": 4}
        cfg.update(over)
        return cfg

    def test_spawn_and_ready(self) -> None:
        port = free_port()
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_MODE="serve-once")):
            proc = run.spawn_server(str(self.php), self._cfg(port), port, None)
            run.wait_ready("127.0.0.1", port, proc, timeout_s=5)
            code = proc.wait(timeout=10)
        self.assertEqual(code, 0)

    def test_died(self) -> None:
        port = free_port()
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_MODE="dies")):
            proc = run.spawn_server(str(self.php), self._cfg(port), port, None)
            with self.assertRaises(run.LauncherError) as ctx:
                run.wait_ready("127.0.0.1", port, proc, timeout_s=5)
        self.assertEqual(ctx.exception.code, "server.died")

    def test_timeout(self) -> None:
        port = free_port()
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_MODE="silent")):
            proc = run.spawn_server(str(self.php), self._cfg(port), port, None)
            try:
                with self.assertRaises(run.LauncherError) as ctx:
                    run.wait_ready("127.0.0.1", port, proc, timeout_s=0.4)
            finally:
                proc.kill()
                proc.wait(timeout=5)
        self.assertEqual(ctx.exception.code, "server.timeout")


class TestForward(Base):
    def test_alive_and_dead_branches(self) -> None:
        port = free_port()
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_MODE="serve")), \
             self.patched_module():
            proc = run.spawn_server(str(self.php),
                                    {"host": "127.0.0.1", "port": port,
                                     "root": str(self.tmp), "readonly": False,
                                     "workers": 4}, port, None)
            state = {"received": False}
            forward = run._make_forward(proc, state)
            forward(signal.SIGTERM, None)          # жив → terminate
            self.assertTrue(state["received"])
            self.assertEqual(proc.wait(timeout=10), -signal.SIGTERM)
            forward(signal.SIGTERM, None)          # мёртв → ветка False
            state["received"] = False
            forward(signal.SIGTERM, None)
            self.assertTrue(state["received"])     # флаг ставится всегда


class TestSession(Base):
    def test_write_and_cleanup(self) -> None:
        cfg = {"host": "127.0.0.1", "port": 1234, "root": "/r", "project": "p",
               "readonly": True}
        with self.patched_module():
            run.write_session(cfg, 1234, 42)
            data = json.loads(run.SESSION_FILE.read_text(encoding="utf-8"))
            self.assertEqual(data["pid"], 42)
            self.assertEqual(data["url"], "http://127.0.0.1:1234")
            run.cleanup_session()
            self.assertFalse(run.SESSION_FILE.exists())
            run.cleanup_session()  # второй раз — тихо


class TestRunPanel(Base):
    def _cfg(self, port: int, **over) -> dict:
        cfg = {"host": "127.0.0.1", "port": port, "root": str(self.tmp),
               "project": None, "readonly": False, "workers": 4,
               "open_browser": True, "port_mode": "fixed"}
        cfg.update(over)
        return cfg

    def test_happy_path_browser_and_clean_exit(self) -> None:
        port = free_port()
        opened = []
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_MODE="serve-once")), \
             self.patched_module(), \
             mock.patch.object(run.webbrowser, "open", side_effect=opened.append):
            code = run.run_panel(self._cfg(port), str(self.php), None)
        self.assertEqual(code, 0)
        self.assertEqual(opened, [f"http://127.0.0.1:{port}"])
        self.assertFalse(run.SESSION_FILE.exists())

    def test_no_browser(self) -> None:
        port = free_port()
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_MODE="serve-once")), \
             self.patched_module(), \
             mock.patch.object(run.webbrowser, "open") as browser:
            code = run.run_panel(self._cfg(port, open_browser=False),
                                 str(self.php), None)
        self.assertEqual(code, 0)
        browser.assert_not_called()

    def test_busy_port_propagates_and_cleans(self) -> None:
        port = free_port()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))
            sock.listen(1)
            with self.patched_module():
                with self.assertRaises(run.LauncherError):
                    run.run_panel(self._cfg(port), str(self.php), None)
        self.assertFalse(run.SESSION_FILE.exists())

    def test_cleanup_terminates_living_child(self) -> None:
        port = free_port()
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_MODE="serve")), \
             self.patched_module(), \
             mock.patch.object(run, "wait_ready",
                               side_effect=run.LauncherError("test", "fail")):
            with self.assertRaises(run.LauncherError):
                run.run_panel(self._cfg(port, open_browser=False),
                              str(self.php), None)
        self.assertFalse(run.SESSION_FILE.exists())

    def test_sigterm_during_start_is_clean_zero(self) -> None:
        """SIGTERM до готовности сервера (silent-стаб): чистый код 0."""
        port = free_port()
        cfg = self._cfg(port, open_browser=False)

        def killer() -> None:
            time.sleep(0.4)
            os.kill(os.getpid(), signal.SIGTERM)

        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_MODE="silent")), \
             self.patched_module():
            threading.Thread(target=killer, daemon=True).start()
            code = run.run_panel(cfg, str(self.php), None)
        self.assertEqual(code, 0)

    def test_sigterm_during_wait_is_clean_zero(self) -> None:
        """SIGTERM после готовности: код 0, потомок погашен."""
        port = free_port()
        cfg = self._cfg(port, open_browser=False)

        def killer() -> None:
            time.sleep(1.2)
            os.kill(os.getpid(), signal.SIGTERM)

        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_MODE="serve")), \
             self.patched_module():
            threading.Thread(target=killer, daemon=True).start()
            code = run.run_panel(cfg, str(self.php), None)
        self.assertEqual(code, 0)

    def test_server_dies_before_ready(self) -> None:
        port = free_port()
        with mock.patch.dict(os.environ,
                             dict(self.no_external, STUB_PHP_MODE="dies")), \
             self.patched_module():
            with self.assertRaises(run.LauncherError):
                run.run_panel(self._cfg(port), str(self.php), None)
        self.assertFalse(run.SESSION_FILE.exists())


class TestSelfcheck(Base):
    def _cfg(self, cli_path: str, root: str | None = None,
             env_overrides: dict | None = None) -> dict:
        path = self.config_file({"todoc_cli": cli_path})
        env = dict(self.no_external, **(env_overrides or {}))
        return run.resolve_config(args(root=root), env, path)

    def _report(self, cfg, env) -> tuple[int, str]:
        buffer = io.StringIO()
        with mock.patch.dict(os.environ, env), \
             self.patched_module(), \
             mock.patch.object(sys, "stdout", buffer):
            code = run.selfcheck(cfg)
        return code, buffer.getvalue()

    def test_happy(self) -> None:
        # Свободный порт, а не дефолт 8765: selfcheck не должен зависеть от того,
        # занят ли дефолтный порт на машине (панель уже запущена, другой сервис).
        cfg = self._cfg(str(self.cli), root=str(self.tmp),
                        env_overrides={"PANEL_PHP": str(self.php),
                                       "PANEL_PORT": str(free_port())})
        code, out = self._report(cfg, self.no_external)
        self.assertEqual(code, 0, out)
        self.assertIn("php: OK", out)
        self.assertIn("cli: OK", out)
        self.assertIn("root: OK", out)
        self.assertIn("свободен", out)

    def test_php_missing(self) -> None:
        cfg = self._cfg(str(self.cli))
        with mock.patch("shutil.which", return_value=None):
            code, out = self._report(cfg, self.no_external)
        self.assertEqual(code, 1)
        self.assertIn("php: НЕ НАЙДЕН", out)
        self.assertIn("apt install php-cli", out)

    def test_php_explicit_broken(self) -> None:
        cfg = self._cfg(str(self.cli),
                        env_overrides={"PANEL_PHP": str(self.tmp / "ghost")})
        code, out = self._report(cfg, self.no_external)
        self.assertEqual(code, 1)
        self.assertIn("php: FAIL", out)

    def test_cli_missing_with_root(self) -> None:
        cfg = self._cfg(str(self.tmp / "ghost"), root=str(self.tmp))
        env = dict(self.no_external, PANEL_PHP=str(self.php))
        with mock.patch("shutil.which", return_value=None):
            code, out = self._report(cfg, env)
        self.assertEqual(code, 1)
        self.assertIn("cli: НЕ НАЙДЕН", out)
        self.assertIn("root: пропущен", out)

    def test_root_fail(self) -> None:
        cfg = self._cfg(str(self.cli), root=str(self.tmp),
                        env_overrides={"PANEL_PHP": str(self.php)})
        env = dict(self.no_external, STUB_CLI_MODE="fail")
        code, out = self._report(cfg, env)
        self.assertEqual(code, 1)
        self.assertIn("root: FAIL", out)

    def test_warnings_only_exit_zero(self) -> None:
        port = free_port()
        cfg = self._cfg(str(self.cli),
                        env_overrides={"PANEL_PORT": str(port),
                                       "PANEL_PHP": str(self.php)})
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))
            sock.listen(1)
            env = dict(self.no_external, PANEL_PHP=str(self.php))
            code, out = self._report(cfg, env)
        self.assertEqual(code, 0)
        self.assertIn("root: не задан", out)
        self.assertIn("занят", out)
        # stdout теста — StringIO без encoding → предупреждение bug-unicode-encode-error-windows-stdout
        self.assertIn("не UTF-8", out)


class TestMain(Base):
    def run_main(self, argv, env_overrides=None, patch_module=True) -> int:
        env = dict(self.no_external, **(env_overrides or {}))
        module_ctx = self.patched_module() if patch_module else contextlib.nullcontext()
        with mock.patch.dict(os.environ, env), module_ctx, \
             mock.patch.object(sys, "stderr", io.StringIO()) as err:
            code = run.main(argv)
        self.err = err
        return code

    def test_selfcheck_ok(self) -> None:
        with mock.patch("shutil.which", return_value=str(self.cli)):
            code = self.run_main(["--selfcheck"], {"PANEL_PHP": str(self.php)})
        self.assertEqual(code, 0)

    def test_root_missing(self) -> None:
        code = self.run_main([], {"PANEL_PHP": str(self.php)})
        self.assertEqual(code, 2)
        self.assertIn("root.missing", self.err.getvalue())

    def test_config_invalid(self) -> None:
        bad = self.config_bad("{oops")
        code = self.run_main(["--config", str(bad)])
        self.assertEqual(code, 2)
        self.assertIn("config.invalid", self.err.getvalue())

    def test_php_missing(self) -> None:
        with mock.patch("shutil.which", return_value=None):
            code = self.run_main(["--root", str(DEMO_ROOT)])
        self.assertEqual(code, 1)
        self.assertIn("php.not_found", self.err.getvalue())

    def test_php_explicit_broken(self) -> None:
        code = self.run_main(["--root", str(DEMO_ROOT)],
                             {"PANEL_PHP": str(self.tmp / "ghost")})
        self.assertEqual(code, 1)
        self.assertIn("php.not_found", self.err.getvalue())

    def test_root_invalid(self) -> None:
        code = self.run_main(["--root", str(self.tmp / "no-such-root")],
                             {"PANEL_PHP": str(self.php)})
        self.assertEqual(code, 2)
        self.assertIn("root.invalid", self.err.getvalue())

    def test_happy_run_with_real_cli(self) -> None:
        env = {"PANEL_PHP": str(self.php), "STUB_PHP_MODE": "serve-once"}
        port = free_port()
        code = self.run_main(
            ["--root", str(DEMO_ROOT), "--no-browser",
             "--port", str(port), "--config", str(self.tmp / "absent.json")], env)
        self.assertEqual(code, 0)

    def test_server_dies_returns_one(self) -> None:
        port = free_port()
        env = {"PANEL_PHP": str(self.php), "STUB_PHP_MODE": "dies"}
        code = self.run_main(
            ["--root", str(DEMO_ROOT), "--no-browser", "--port", str(port)], env)
        self.assertEqual(code, 1)
        self.assertIn("server.died", self.err.getvalue())


class TestIntegration(Base):
    """Через subprocess: реальный SIGTERM гасит и лаунчер, и сервер."""

    def test_sigterm_stops_everything(self) -> None:
        port = free_port()
        session = PANEL_DIR / ".panel-session.json"
        self.addCleanup(lambda: session.unlink(missing_ok=True))
        env = dict(self.no_external,
                   PANEL_PHP=str(self.php),
                   PANEL_PORT=str(port),
                   STUB_PHP_MODE="serve")
        proc = subprocess.Popen(
            [sys.executable, str(PANEL_DIR / "run.py"),
             "--root", str(DEMO_ROOT), "--no-browser", "--port", str(port)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace", env=env)
        deadline = time.monotonic() + 40
        url_seen = False
        while time.monotonic() < deadline:
            line = proc.stdout.readline()
            if line.startswith("PANEL_URL="):
                url_seen = True
                break
        self.assertTrue(url_seen, "PANEL_URL не появился в stdout")
        self.assertTrue(session.exists(), ".panel-session.json не записан")
        proc.send_signal(signal.SIGTERM)
        code = proc.wait(timeout=30)
        self.assertEqual(code, 0)
        self.assertFalse(session.exists(), "session-файл не убран после остановки")


class TestParser(Base):
    def test_defaults(self) -> None:
        ns = run.build_parser().parse_args([])
        self.assertIsNone(ns.root)
        self.assertFalse(ns.selfcheck)

    def test_invalid_port_mode_exits(self) -> None:
        with self.assertRaises(SystemExit):
            run.build_parser().parse_args(["--port-mode", "yolo"])


if __name__ == "__main__":
    unittest.main()
