#!/usr/bin/env python3
"""Лаунчер веб-панели todoc: проверяет окружение и поднимает PHP-сервер.

Приоритет конфигурации: CLI-флаг > env PANEL_* > config.json > дефолт (§4.2 плана).
План: demo/projects/todoc/plan/web-panel-php-js-over-cli.md (задача 1, §11/W1).

Запуск:
    python3 packages/panel/run.py --root <DATASET> [--port P] [--auto-port]
                                    [--no-browser] [--readonly] [--selfcheck]

 stdout: PANEL_URL=http://host:port (после готовности сервера), PANEL_PID=<pid>.
 Выходные коды: 0 — успех/чистая остановка; 1 — окружение/сервер; 2 — конфиг/вызов.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

PANEL_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = PANEL_DIR / "config.json"
SERVER_DIR = PANEL_DIR / "server"
SESSION_FILE = PANEL_DIR / ".panel-session.json"
RUNTIME_DIR = PANEL_DIR / "runtime"
REPO_DIR = PANEL_DIR.parent.parent

DEFAULTS: dict = {
    "todoc_cli": "../../tools/todoc",
    "root": None,
    "project": None,
    "host": "127.0.0.1",
    "port": 8765,
    "port_mode": "fixed",
    "readonly": False,
    "cli_timeout_s": 60,
    "workers": 4,
    "open_browser": True,
    "locale": "ru",
}

MIN_PHP = (8, 5)


class LauncherError(Exception):
    """Честная ошибка лаунчера: код, сообщение, подсказка."""

    def __init__(self, code: str, message: str, hint: str = "") -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint or "см. packages/panel/README.md"

    def render(self) -> str:
        return f"ОШИБКА [{self.code}]: {self.message}\nПодсказка: {self.hint}"


def utf8_stdio() -> None:
    """Явный UTF-8 для stdout/stderr (класс bug-unicode-encode-error-windows-stdout, bug-cli-returns-windows-paths-with-backslash; §4.2)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def encoding_ok(enc: str | None) -> bool:
    """True, если кодировка потока — UTF-8 в любой записи имени."""
    return bool(enc) and enc.lower().replace("-", "") == "utf8"


def load_config(path: Path) -> dict:
    """Читает config.json; отсутствие — пустой dict (работают дефолты)."""
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LauncherError(
            "config.invalid",
            f"Конфиг {path} не читается: {exc}",
            "Исправьте JSON или удалите файл, чтобы использовать значения по умолчанию",
        )
    if not isinstance(data, dict):
        raise LauncherError(
            "config.invalid",
            f"Конфиг {path} должен быть JSON-объектом",
            "Формат — см. packages/panel/config.json",
        )
    return data


def _env_overrides(env: dict) -> dict:
    """PANEL_* env поверх конфига (§4.2: env сильнее config.json)."""
    out: dict = {}
    for var, key in (("PANEL_HOST", "host"), ("PANEL_ROOT", "root"),
                     ("PANEL_PROJECT", "project"), ("PANEL_PHP", "php")):
        raw = env.get(var)
        if raw:
            out[key] = raw
    raw_port = env.get("PANEL_PORT")
    if raw_port:
        try:
            out["port"] = int(raw_port)
        except ValueError:
            raise LauncherError(
                "config.invalid",
                f"PANEL_PORT={raw_port!r} — не целое число",
                "Задайте числовой порт, например PANEL_PORT=8765",
            )
    raw_ro = env.get("PANEL_READONLY")
    if raw_ro:
        out["readonly"] = raw_ro.strip().lower() in ("1", "true", "yes", "on")
    return out


def resolve_config(args: argparse.Namespace, env: dict,
                   config_path: Path | None = None) -> dict:
    """Слияние: дефолты < config.json < PANEL_* env < CLI-флаги."""
    merged = dict(DEFAULTS)
    merged.update(load_config(config_path or DEFAULT_CONFIG_PATH))
    merged.update(_env_overrides(env))
    for key in ("root", "project", "host", "port", "port_mode", "readonly"):
        val = getattr(args, key, None)
        if val is not None:
            merged[key] = val
    if getattr(args, "auto_port", False):
        merged["port_mode"] = "auto"
    if getattr(args, "no_browser", False):
        merged["open_browser"] = False
    if merged.get("root"):
        # Корень передаётся PHP-серверу через env, а php -S стартует в
        # packages/panel/server: относительный путь там указывал бы в пустоту
        # (config.missing_dataset у всех вызовов). Фиксируем абсолютный путь.
        merged["root"] = str(Path(str(merged["root"])).expanduser().resolve())
    try:
        merged["port"] = int(merged["port"])
    except (TypeError, ValueError):
        raise LauncherError(
            "config.invalid",
            f"port={merged['port']!r} — не целое число",
            "Задайте числовой порт в config.json или --port N",
        )
    return merged


def _php_version_ok(php: str) -> bool:
    """PHP ≥ 8.5 CLI? Версия спрашивается у самого бинарника."""
    try:
        proc = subprocess.run(
            [php, "-r", "echo PHP_VERSION;"],
            capture_output=True, text=True, timeout=15,
            encoding="utf-8", errors="replace",
        )
    except (OSError, subprocess.SubprocessError):
        return False
    match = re.match(r"(\d+)\.(\d+)", (proc.stdout or "").strip())
    if not match:
        return False
    return (int(match.group(1)), int(match.group(2))) >= MIN_PHP


def _bundled_php() -> str | None:
    """Bundled StaticPHP: runtime/<os>-<arch>/php[.exe] (в git не хранится)."""
    directory = RUNTIME_DIR / f"{platform.system().lower()}-{platform.machine().lower()}"
    for name in ("php", "php.exe"):
        candidate = directory / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def find_php(cfg: dict) -> tuple[str, str] | None:
    """Цепочка PANEL_PHP → системный php ≥ 8.5 → bundled StaticPHP.

    Возвращает (путь, источник) или None (с инструкцией в selfcheck/main).
    Явно заданный PANEL_PHP с проблемой — честная ошибка, а не тихий fallback.
    """
    explicit = cfg.get("php")
    if explicit:
        if Path(explicit).is_file() and os.access(explicit, os.X_OK):
            if _php_version_ok(explicit):
                return explicit, "PANEL_PHP"
            raise LauncherError(
                "php.version",
                f"PANEL_PHP указывает на PHP с неподдерживаемой версией: {explicit}",
                f"Нужен PHP CLI ≥ {MIN_PHP[0]}.{MIN_PHP[1]}",
            )
        raise LauncherError(
            "php.not_found",
            f"PANEL_PHP указан, но файл не найден или не исполняем: {explicit}",
            "Проверьте путь к бинарнику php",
        )
    which = shutil.which("php")
    if which and _php_version_ok(which):
        return which, "system"
    bundled = _bundled_php()
    if bundled:
        return bundled, "bundled"
    return None


def find_cli(cfg: dict) -> list[str] | None:
    """CLI todoc: путь из конфига либо fallback `python3 -m todoc`."""
    raw = cfg.get("todoc_cli")
    if raw:
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = (PANEL_DIR / candidate).resolve()
        if candidate.is_file():
            return [str(candidate)]
    python = shutil.which("python3") or shutil.which("python")
    if python:
        return [python, "-m", "todoc"]
    return None


def _cli_env(cli_cmd: list[str] | None, repo_dir: Path) -> dict:
    """Env для вызова CLI: PYTHONPATH для `python -m todoc` без установки."""
    env = dict(os.environ)
    if cli_cmd and len(cli_cmd) > 1 and cli_cmd[1] == "-m" and (repo_dir / "src").is_dir():
        env["PYTHONPATH"] = os.pathsep.join(
            ["src", "packages/skill-manager/src", "packages/session-mining/src"])
    return env


def check_root(cli_cmd: list[str] | None, root, timeout_s: int) -> tuple[bool, str]:
    """Валидность корня датасета через `todoc status --root R` (§5/Т1 шаг 1)."""
    if cli_cmd is None:
        return False, "CLI todoc не найден — см. packages/panel/README.md"
    env = _cli_env(cli_cmd, REPO_DIR)
    try:
        proc = subprocess.run(
            [*cli_cmd, "status", "--root", str(root), "--output", "json"],
            capture_output=True, text=True, timeout=timeout_s,
            encoding="utf-8", errors="replace", cwd=str(REPO_DIR), env=env,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"CLI не запустился: {exc}"
    try:
        data = json.loads(proc.stdout or "")
    except ValueError:
        return False, f"CLI вернул не JSON (exit {proc.returncode})"
    if data.get("ok"):
        return True, ""
    diagnostics = data.get("diagnostics") or []
    code = diagnostics[0].get("code") if diagnostics else "unknown"
    return False, f"CLI ответил ok=false (exit {proc.returncode}, {code})"


def probe_port(host: str, port: int) -> bool:
    """Свободен ли TCP-порт (pre-flight probe до spawn; §4.2)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        # TIME_WAIT от прошлого запуска панели не должен выглядеть «занято»:
        # перезапуск на том же порту сразу после остановки — штатный сценарий.
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
        except OSError:
            return False
        return True


def pick_port(cfg: dict) -> int:
    """fixed — strictPort (занят → честная ошибка); auto — идти вверх до свободного."""
    host, port, mode = cfg["host"], cfg["port"], cfg["port_mode"]
    if mode == "fixed":
        if probe_port(host, port):
            return port
        raise LauncherError(
            "port.busy",
            f"Порт {port} на {host} занят",
            "Освободите порт или запустите с --auto-port (port_mode=auto)",
        )
    if mode != "auto":
        raise LauncherError(
            "config.invalid",
            f"port_mode={mode!r} — допустимы fixed|auto",
            "Поправьте config.json или используйте --port-mode",
        )
    for candidate in range(port, port + 51):
        if probe_port(host, candidate):
            return candidate
    raise LauncherError(
        "port.busy",
        f"Нет свободного порта в диапазоне {port}..{port + 50}",
        "Освободите порты или задайте другой стартовый --port",
    )


def _server_env(cfg: dict, cli_cmd: list[str] | None) -> dict:
    """Env потомка: воркеры php -S, UTF-8, параметры панели для router.php."""
    env = dict(os.environ)
    env["PHP_CLI_SERVER_WORKERS"] = str(cfg.get("workers", 4))
    env["PYTHONIOENCODING"] = "utf-8"
    env["PANEL_ROOT"] = str(cfg.get("root") or "")
    env["PANEL_PROJECT"] = str(cfg.get("project") or "")
    env["PANEL_READONLY"] = "1" if cfg.get("readonly") else "0"
    env["PANEL_CLI_JSON"] = json.dumps(cli_cmd or [], ensure_ascii=False)
    env.update(_cli_env(cli_cmd, REPO_DIR))
    return env


def spawn_server(php: str, cfg: dict, port: int, cli_cmd: list[str] | None):
    """spawn `php -S host:port router.php` argv-массивом, без shell."""
    argv = [php, "-S", f"{cfg['host']}:{port}", "router.php"]
    return subprocess.Popen(
        argv, cwd=str(SERVER_DIR), env=_server_env(cfg, cli_cmd),
    )


def wait_ready(host: str, port: int, proc, timeout_s: float = 15.0) -> None:
    """Ждёт, пока сервер откроет порт; ранний выход/таймаут — честные ошибки."""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise LauncherError(
                "server.died",
                f"Сервер завершился до готовности (exit {proc.returncode})",
                "Смотрите вывод php -S в консоли",
            )
        try:
            with socket.create_connection((host, port), timeout=0.25):
                return
        except OSError:
            time.sleep(0.05)
    raise LauncherError(
        "server.timeout",
        f"Сервер не открыл порт {port} за {timeout_s} с",
        "Проверьте, что php -S стартует вручную: cd packages/panel/server && php -S 127.0.0.1:8765 router.php",
    )


def write_session(cfg: dict, port: int, pid: int) -> None:
    """Пишет .panel-session.json {pid, port, url, root, ...} (§4.2)."""
    SESSION_FILE.write_text(
        json.dumps({
            "pid": pid,
            "port": port,
            "url": f"http://{cfg['host']}:{port}",
            "root": str(cfg.get("root") or ""),
            "project": cfg.get("project"),
            "readonly": bool(cfg.get("readonly")),
            "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def cleanup_session() -> None:
    try:
        SESSION_FILE.unlink()
    except FileNotFoundError:
        pass


def _make_forward(proc, state: dict):
    """Фабрика обработчика сигналов: гасит потомка, помечает сигнал."""

    def _forward(_signum, _frame) -> None:
        state["received"] = True
        if proc.poll() is None:
            proc.terminate()

    return _forward


def run_panel(cfg: dict, php: str, cli_cmd: list[str] | None) -> int:
    """Поднимает сервер, ждёт готовности, печатает URL, гасит по Ctrl+C/SIGTERM."""
    port = pick_port(cfg)
    proc = spawn_server(php, cfg, port, cli_cmd)
    write_session(cfg, port, proc.pid)
    print(f"PANEL_PID={proc.pid}", flush=True)
    state = {"received": False}
    forward = _make_forward(proc, state)
    prev_int = signal.signal(signal.SIGINT, forward)
    prev_term = signal.signal(signal.SIGTERM, forward)
    try:
        try:
            wait_ready(cfg["host"], port, proc)
            url = f"http://{cfg['host']}:{port}"
            if cfg.get("open_browser"):
                webbrowser.open(url)
            print(f"PANEL_URL={url}", flush=True)
            code = proc.wait()
        except LauncherError:
            if state["received"]:
                return 0  # сигнал пришёл во время старта — это чистая остановка
            raise
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:  # pragma: no cover - упрямый потомок
                proc.kill()
        cleanup_session()
        signal.signal(signal.SIGINT, prev_int)
        signal.signal(signal.SIGTERM, prev_term)
    return 0 if code <= 0 else 1


def selfcheck(cfg: dict) -> int:
    """Отчёт окружения (§5/Т1 шаг 1): php/кли/root/порт/кодировка; exit 0/1."""
    lines = ["PANEL_SELFCHECK v1"]
    lines.append(f"python: {sys.version.split()[0]}")
    ok = True
    try:
        found = find_php(cfg)
    except LauncherError as exc:
        lines.append(f"php: FAIL — {exc.message} | {exc.hint}")
        found = None
        ok = False
    if found:
        lines.append(f"php: OK — {found[0]} (источник: {found[1]})")
    else:
        lines.append(
            "php: НЕ НАЙДЕН — установите PHP "
            f"{MIN_PHP[0]}.{MIN_PHP[1]} CLI (например, `apt install php-cli` в WSL) "
            "или положите bundled StaticPHP в packages/panel/runtime/<os>-<arch>/php"
        )
        ok = False
    cli_cmd = find_cli(cfg)
    if cli_cmd:
        lines.append(f"cli: OK — {' '.join(cli_cmd)}")
    else:
        lines.append("cli: НЕ НАЙДЕН (ожидались tools/todoc в репо или python3 -m todoc)")
        ok = False
    if cfg.get("root") and cli_cmd:
        good, msg = check_root(cli_cmd, cfg["root"], cfg.get("cli_timeout_s", 60))
        suffix = f" ({msg})" if msg else ""
        lines.append(f"root: {'OK' if good else 'FAIL'} — {cfg['root']}{suffix}")
        ok = ok and good
    elif cfg.get("root"):
        lines.append("root: пропущен — CLI не найден")
    else:
        lines.append("root: не задан (запускайте с --root <DATASET>)")
    if probe_port(cfg["host"], cfg["port"]):
        lines.append(f"port {cfg['port']}: свободен")
    else:
        lines.append(f"port {cfg['port']}: занят (запуск с --auto-port или port_mode=auto)")
    enc = getattr(sys.stdout, "encoding", None)
    if encoding_ok(enc):
        lines.append(f"stdout encoding: {enc}")
    else:
        lines.append(f"stdout encoding: {enc} — предупреждение: не UTF-8 (класс bug-unicode-encode-error-windows-stdout)")
    print("\n".join(lines), flush=True)
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="packages/panel/run.py",
        description="Лаунчер веб-панели todoc (план web-panel-php-js-over-cli, W1)",
    )
    parser.add_argument("--root", default=None, help="корень датасета DATA_ROOT")
    parser.add_argument("--project", default=None, help="фокус-проект окна (D13)")
    parser.add_argument("--host", default=None, help="хост привязки (по умолчанию 127.0.0.1)")
    parser.add_argument("--port", type=int, default=None, help="порт (по умолчанию 8765)")
    parser.add_argument("--auto-port", action="store_true",
                        help="идти вверх до свободного порта")
    parser.add_argument("--port-mode", choices=["fixed", "auto"], default=None)
    parser.add_argument("--readonly", action="store_true",
                        help="панель только для чтения (мост блокирует мутации)")
    parser.add_argument("--no-browser", action="store_true",
                        help="не открывать браузер автоматически")
    parser.add_argument("--config", default=None,
                        help="путь к config.json (по умолчанию packages/panel/config.json)")
    parser.add_argument("--selfcheck", action="store_true",
                        help="отчёт окружения без запуска сервера (exit 0/1)")
    return parser


def main(argv: list[str] | None = None) -> int:
    utf8_stdio()
    args = build_parser().parse_args(argv)
    config_path = Path(args.config).expanduser() if args.config else DEFAULT_CONFIG_PATH
    try:
        cfg = resolve_config(args, os.environ, config_path)
    except LauncherError as exc:
        print(exc.render(), file=sys.stderr)
        return 2
    if args.selfcheck:
        return selfcheck(cfg)
    if not cfg.get("root"):
        print(LauncherError(
            "root.missing",
            "не задан корень датасета",
            "python3 packages/panel/run.py --root <DATASET>",
        ).render(), file=sys.stderr)
        return 2
    try:
        php = find_php(cfg)
    except LauncherError as exc:
        print(exc.render(), file=sys.stderr)
        return 1
    if php is None:
        print(LauncherError(
            "php.not_found",
            "PHP не найден: PANEL_PHP → системный php ≥ 8.5 → "
            "packages/panel/runtime/<os>-<arch>/php — всё отсутствует",
            "Установите php-cli (например, `apt install php-cli` в WSL) или положите "
            "bundled StaticPHP в packages/panel/runtime/<os>-<arch>/php",
        ).render(), file=sys.stderr)
        return 1
    cli_cmd = find_cli(cfg)
    good, msg = check_root(cli_cmd, cfg["root"], cfg.get("cli_timeout_s", 60))
    if not good:
        print(LauncherError(
            "root.invalid",
            f"корень датасета не проходит проверку: {msg}",
            "Проверьте --root: `tools/todoc status --root <DATASET>`",
        ).render(), file=sys.stderr)
        return 2
    try:
        return run_panel(cfg, php[0], cli_cmd)
    except LauncherError as exc:
        print(exc.render(), file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
