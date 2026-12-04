"""Playwright Chromium detection and AppData install (never beside EXE).

Packaged EXE must NEVER run ``sys.executable -m playwright`` — that relaunches
Karrierekrake.exe. Use the Playwright driver binary. Browsers live under
``%LOCALAPPDATA%\\Karrierekrake\\browsers`` (not next to the EXE, not bundled).
Browser-Adapter, Qt-frei; ``desktop.services.browser_install`` ist derselbe Modul-Alias.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path

from core.cv_llm_runtime import is_frozen
from core.platform_paths import user_data_dir

logger = logging.getLogger("karrierekrake")

BROWSERS_DIRNAME = "browsers"
LEGACY_MS_PLAYWRIGHT = "ms-playwright"


def project_or_bundle_root() -> Path:
    """Directory containing the EXE (frozen) or the repo root (dev)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def meipass_dir() -> Path | None:
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS"))
    return None


def appdata_browsers_dir() -> Path:
    """Canonical install location: %LOCALAPPDATA%\\Karrierekrake\\browsers."""
    return user_data_dir() / BROWSERS_DIRNAME


def candidate_browsers_dirs() -> list[Path]:
    """Ordered list of places where Chromium may live."""
    roots: list[Path] = []
    env = (os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or "").strip()
    if env:
        roots.append(Path(env))
    roots.append(appdata_browsers_dir())
    # Legacy locations (read-only fallback during migration)
    if sys.platform == "win32" or os.environ.get("LOCALAPPDATA"):
        local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        roots.append(Path(local) / LEGACY_MS_PLAYWRIGHT)
    root = project_or_bundle_root()
    roots.append(root / LEGACY_MS_PLAYWRIGHT)
    roots.append(root / BROWSERS_DIRNAME)
    mi = meipass_dir()
    if mi:
        roots.append(mi / LEGACY_MS_PLAYWRIGHT)
        roots.append(mi / BROWSERS_DIRNAME)
    # Deduplicate while preserving order
    seen: set[str] = set()
    out: list[Path] = []
    for p in roots:
        key = str(p.resolve()) if p.exists() else str(p)
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    return out


def find_system_browser() -> Path | None:
    """Find an installed Chromium-compatible browser without starting a driver.

    Stock Firefox cannot speak Playwright's patched Firefox protocol. OAuth
    continues to use the OS default browser, including Firefox.
    """
    import shutil

    candidates: list[Path] = []
    if sys.platform == "win32":
        for base in (os.environ.get("PROGRAMFILES", r"C:\Program Files"),
                     os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
                     os.environ.get("LOCALAPPDATA", "")):
            if base:
                for relative in ("Microsoft/Edge/Application/msedge.exe",
                                 "Google/Chrome/Application/chrome.exe",
                                 "BraveSoftware/Brave-Browser/Application/brave.exe",
                                 "Vivaldi/Application/vivaldi.exe"):
                    candidates.append(Path(base) / relative)
    elif sys.platform == "darwin":
        for root in (Path("/Applications"), Path.home() / "Applications"):
            for app, binary in (("Microsoft Edge", "Microsoft Edge"),
                                ("Google Chrome", "Google Chrome"),
                                ("Brave Browser", "Brave Browser"),
                                ("Chromium", "Chromium")):
                candidates.append(root / f"{app}.app/Contents/MacOS/{binary}")
    else:
        for binary in ("microsoft-edge", "microsoft-edge-stable", "google-chrome",
                       "google-chrome-stable", "chromium", "chromium-browser",
                       "brave-browser", "vivaldi"):
            executable = shutil.which(binary)
            if executable:
                candidates.append(Path(executable))
    return next((path for path in candidates if path.is_file()), None)


def find_chromium_executable(browsers_dir: Path | None = None) -> Path | None:
    dirs = [browsers_dir] if browsers_dir else candidate_browsers_dirs()
    for base in dirs:
        if not base or not base.exists():
            continue
        for pattern in (
            "chromium-*/chrome-win*/chrome.exe",
            "chromium-*/chrome-linux*/chrome",
            "chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium",
            "chromium-*/chrome-mac*/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing",
            "chromium_headless_shell-*/chrome-win*/headless_shell.exe",
            "chromium_headless_shell-*/chrome-linux*/headless_shell",
            "chromium_headless_shell-*/chrome-mac*/headless_shell",
        ):
            matches = sorted(p for p in base.glob(pattern) if p.is_file())
            if matches:
                return matches[-1]
    return None


def preferred_browsers_dir() -> Path:
    """Directory we set as PLAYWRIGHT_BROWSERS_PATH for installs/repairs."""
    env = (os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or "").strip()
    if env:
        return Path(env)
    # Always AppData for both frozen and dev — never beside the EXE.
    return appdata_browsers_dir()


def configure_playwright_browsers_path() -> Path:
    """Set PLAYWRIGHT_BROWSERS_PATH for packaged/dev use. Call at app startup."""
    existing = (os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or "").strip()
    if existing and find_chromium_executable(Path(existing)):
        return Path(existing)

    for candidate in candidate_browsers_dirs():
        if find_chromium_executable(candidate):
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(candidate)
            return candidate

    target = preferred_browsers_dir()
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(target)
    return target


_AVAILABLE_CACHE: tuple[float, bool] | None = None


def playwright_available_cached(ttl_s: float = 60.0) -> bool:
    """Für Statusanzeigen auf dem GUI-Thread: Ergebnis bis zu ttl_s Sekunden merken.

    Ohne Browser startet playwright_available() den Playwright-Treiber (Sekunden).
    """
    import time

    global _AVAILABLE_CACHE
    now = time.monotonic()
    if _AVAILABLE_CACHE is not None and (_AVAILABLE_CACHE[1] or now - _AVAILABLE_CACHE[0] < ttl_s):
        return _AVAILABLE_CACHE[1]
    ok = playwright_available()
    _AVAILABLE_CACHE = (now, ok)
    return ok


def playwright_available() -> bool:
    if find_system_browser():
        return True
    configure_playwright_browsers_path()
    if find_chromium_executable():
        return True
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            path = Path(getattr(p.chromium, "executable_path", "") or "")
            return bool(path) and path.exists()
    except Exception:
        return False


def browser_status_detail() -> str:
    configure_playwright_browsers_path()
    exe = find_system_browser() or find_chromium_executable()
    if exe:
        return f"OK: {exe}"
    return f"missing (expected under {preferred_browsers_dir()})"


def _playwright_driver_command() -> list[str]:
    """Return argv to run Playwright CLI via its driver — never sys.executable when frozen."""
    from playwright._impl._driver import compute_driver_executable

    driver_executable, driver_cli = compute_driver_executable()
    return [str(driver_executable), str(driver_cli)]


def _run_playwright_install(browsers_path: Path) -> tuple[bool, str]:
    browsers_path.mkdir(parents=True, exist_ok=True)
    try:
        from playwright._impl._driver import get_driver_env
    except Exception as exc:  # noqa: BLE001
        return False, f"Playwright-Treiber fehlt: {exc}"

    try:
        cmd = _playwright_driver_command() + ["install", "chromium"]
    except Exception as exc:  # noqa: BLE001
        return False, f"Playwright-Treiber nicht gefunden: {exc}"

    # Safety: never pass Karrierekrake.exe as interpreter
    if is_frozen() and Path(cmd[0]).resolve() == Path(sys.executable).resolve():
        return False, "Interner Fehler: Playwright-Treiber zeigt auf Karrierekrake.exe."

    env = os.environ.copy()
    env.update(get_driver_env())
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(browsers_path)

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=env,
            timeout=600,
        )
    except subprocess.TimeoutExpired:
        return False, "Zeitüberschreitung bei der Browser-Reparatur."
    except OSError as exc:
        return False, str(exc)

    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        return False, detail or "Browser-Reparatur fehlgeschlagen."

    configure_playwright_browsers_path()
    if not find_chromium_executable(browsers_path) and not find_chromium_executable():
        return False, (
            "Download meldete Erfolg, aber Chromium wurde nicht gefunden. "
            f"Bitte Ordner prüfen: {browsers_path}"
        )
    return True, f"Browser-Komponente bereit ({browsers_path})"


def check_browser() -> tuple[bool, str]:
    """Verify optional Chromium install is present (no download)."""
    configure_playwright_browsers_path()
    exe = find_system_browser() or find_chromium_executable()
    if exe:
        return True, f"Browser-Komponente gefunden:\n{exe}"
    return False, (
        "Browser-Automatisierung ist noch nicht installiert.\n\n"
        f"Zielordner:\n{preferred_browsers_dir()}\n\n"
        "Nutze „Browser-Automatisierung installieren“ "
        "(einmaliger Download; danach offline nutzbar)."
    )


def repair_browser() -> tuple[bool, str]:
    """Install/repair Chromium into %LOCALAPPDATA%\\Karrierekrake\\browsers.

    Uses the Playwright driver binary — never relaunches the frozen EXE.
    Always attempts a driver-based install/repair (even if a previous binary
    path looks present) so "Reparieren" actually re-downloads a broken install.
    """
    configure_playwright_browsers_path()
    target = preferred_browsers_dir()
    # Hard safety: never invoke sys.executable -m playwright when frozen.
    if is_frozen():
        try:
            cmd = _playwright_driver_command()
        except Exception as exc:  # noqa: BLE001
            return False, f"Playwright-Treiber nicht verfügbar: {exc}"
        if Path(cmd[0]).resolve() == Path(sys.executable).resolve():
            return False, "Interner Fehler: Playwright-Treiber zeigt auf Karrierekrake.exe."

    ok, msg = _run_playwright_install(target)
    if ok:
        return True, msg

    # If install failed but a usable Chromium still exists, report degraded success.
    existing = find_chromium_executable()
    if existing:
        return True, (
            f"Neue Installation fehlgeschlagen ({msg}), "
            f"vorhandene Komponente bleibt nutzbar:\n{existing}"
        )

    if is_frozen():
        return False, (
            f"{msg}\n\n"
            "Chromium konnte nicht installiert werden.\n"
            f"Zielordner: {target}\n"
            "Bitte Internetverbindung prüfen. Die App bleibt geöffnet."
        )
    return False, msg


def install_chromium() -> tuple[bool, str]:
    """Legacy entry: check first; repair only if missing."""
    ok, msg = check_browser()
    if ok:
        return True, msg
    return repair_browser()
