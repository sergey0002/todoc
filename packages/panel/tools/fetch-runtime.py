#!/usr/bin/env python3
"""Опциональный скачачик portable PHP (T9 шаг 1b, W10): кладёт бинарник в
packages/panel/runtime/<os>-<arch>/php[.exe] для самодостаточного режима
без установленного PHP. В git не хранится (.gitignore: runtime/).

Источники (по порядку попыток):
1. static-php-cli prebuilt: https://dl.static-php.dev/static-php-cli/common/
   (CLI-билд ~3–9 МБ, статический; лицензия PHP License, см. README);
2. pmmp/PHP-Binaries (GitHub Releases, статические Linux/Windows сборки).

Офлайн-путь: скачайте архив вручную и распакуйте бинарник php в
packages/panel/runtime/<os>-<arch>/php (путь печатает --print-path).

Запуск: python3 packages/panel/tools/fetch-runtime.py [--php-version 8.3]
"""

from __future__ import annotations

import argparse
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

PANEL = Path(__file__).resolve().parents[1]
RUNTIME = PANEL / "runtime"
SUPPORTED_PHP = ("8.3", "8.4", "8.5")


def target_dir() -> Path:
    system = platform.system().lower()  # linux | darwin | windows
    machine = platform.machine().lower()
    arch = {"x86_64": "x86_64", "amd64": "x86_64", "aarch64": "aarch64", "arm64": "aarch64"}.get(machine, machine)
    suffix = ".exe" if system == "windows" else ""
    return RUNTIME / f"{system}-{arch}" / f"php{suffix}"


def candidate_urls(php_version: str) -> list[str]:
    system = platform.system().lower()
    machine = platform.machine().lower()
    arch = "aarch64" if machine in ("aarch64", "arm64") else "x86_64"
    urls: list[str] = []
    if system in ("linux", "darwin", "windows"):
        plat = {"linux": "linux", "darwin": "macos", "windows": "windows"}[system]
        urls.append(
            "https://dl.static-php.dev/static-php-cli/common/"
            f"php-{php_version}-cli-{plat}-{arch}.tar.gz"
        )
    if system in ("linux", "windows"):
        tag = f"pm5-latest-PHP-{php_version.split('.')[0]}.{php_version.split('.')[1]}"
        asset = ("PHP-Windows-x64-PM5.zip" if system == "windows"
                 else f"PHP-{php_version}-Linux-x86_64-PM5.tar.gz")
        urls.append(f"https://github.com/pmmp/PHP-Binaries/releases/download/{tag}/{asset}")
    return urls


def download(url: str, dest: Path) -> None:
    print(f"загрузка: {url}")
    with urllib.request.urlopen(url, timeout=180) as response:  # noqa: S310 - фиксированные URL
        dest.write_bytes(response.read())


def extract_binary(archive: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    name = dest.name
    if archive.name.endswith((".tar.gz", ".tgz")):
        with tarfile.open(archive, "r:gz") as tar:
            for member in tar.getmembers():
                if member.isfile() and Path(member.name).name in ("php", "php8", name):
                    member_path = tar.extractfile(member)
                    if member_path is not None:
                        dest.write_bytes(member_path.read())
                        break
            else:
                raise RuntimeError("в архиве нет бинарника php")
    elif archive.name.endswith(".zip"):
        with zipfile.ZipFile(archive) as bundle:
            for member in bundle.namelist():
                if Path(member).name in ("php.exe", name):
                    dest.write_bytes(bundle.read(member))
                    break
            else:
                raise RuntimeError("в zip нет php.exe")
    else:
        # Уже бинарник
        shutil.copyfile(archive, dest)
    if dest.parent != dest and dest.suffix != ".exe":
        dest.chmod(0o755)


def verify(dest: Path) -> bool:
    try:
        result = subprocess.run(
            [str(dest), "-v"], capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=30, check=False,
        )
        return result.returncode == 0 and "PHP" in (result.stdout or "")
    except (OSError, subprocess.SubprocessError):
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--php-version", default="8.3", choices=SUPPORTED_PHP)
    parser.add_argument("--print-path", action="store_true", help="печать целевого пути без загрузки")
    args = parser.parse_args()

    dest = target_dir()
    if args.print_path:
        print(dest)
        return 0
    if dest.is_file() and verify(dest):
        print(f"уже установлен: {dest}")
        return 0

    with tempfile.TemporaryDirectory(prefix="panel-fetch-") as tmp:
        archive = Path(tmp) / "php-download"
        for url in candidate_urls(args.php_version):
            try:
                download(url, archive)
                extract_binary(archive, dest)
                break
            except (urllib.error.URLError, OSError, RuntimeError, tarfile.TarError, zipfile.BadZipFile) as exc:
                print(f"источник не сработал ({exc.__class__.__name__}: {exc})", file=sys.stderr)
                archive.unlink(missing_ok=True)
        else:
            print("загрузка не удалась.", file=sys.stderr)
            print("Офлайн-путь: скачайте prebuilt PHP вручную и положите бинарник в", file=sys.stderr)
            print(f"  {dest}")
            print("Лицензии: PHP License (см. README, раздел «Портативный PHP»).", file=sys.stderr)
            return 1
    if not verify(dest):
        print(f"бинарник {dest} не прошёл проверку `php -v`", file=sys.stderr)
        return 1
    print(f"готово: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
