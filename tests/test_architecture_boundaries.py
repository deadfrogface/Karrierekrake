"""Systemgrenzen aus ARCHITECTURE.md als Test: eine Änderung an einem System soll kein anderes brechen.

Liest nur den Quelltext (``ast``), lädt kein Qt und kein Modell. Erfasst auch Importe innerhalb von Funktionen,
denn die späten Importe sind hier üblich und zählen genauso als Abhängigkeit.

Regeln:
1. Qt (PySide6) nur in der Oberfläche (``desktop``, ``app``).
2. Kern und Adapter (``core``, ``search``, ``apply``, ``browser``, ``integrations``, ``guenther``) importieren nie
   die Oberfläche.
3. ``core`` erreicht Adapter nur über die bekannten Stellen unten (Altlasten, die Liste darf nur schrumpfen).
4. Adapter importieren einander nur an den bekannten Stellen.
5. Der Lebenslauf-Parser bleibt lokal und deterministisch: kein Netz, keine Cloud-KI, kein Sprachmodell.
6. Plattform-Zugänge bleiben in ihrem Adapter: Store-Kauf (``winrt``) nur in ``core/commercial/store_license.py``,
   Cloud-SDKs nur in ``core/cloud_ai.py``.
"""

from __future__ import annotations

import ast
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GUI = ("desktop", "app")
ADAPTERS = ("search", "apply", "browser", "integrations", "guenther")
BELOW_GUI = ("core", *ADAPTERS)
PACKAGES = (*BELOW_GUI, *GUI)
QT = {"PySide6", "shiboken6", "PyQt5", "PyQt6"}

# Regel 3: bekannte Wege von core in Adapter (Datei, Zielpaket). Neue Wege gehören hinter eine Schnittstelle.
CORE_TO_ADAPTER = {
    ("core/app_updates.py", "guenther"),
    ("core/case_pipeline.py", "guenther"),
    ("core/case_pipeline.py", "integrations"),
    ("core/cloud_ai.py", "integrations"),
    ("core/config.py", "guenther"),
    ("core/config.py", "integrations"),
    ("core/contacts/extract.py", "search"),
    ("core/cover_quality.py", "guenther"),
    ("core/cv_docpick_models.py", "guenther"),
    ("core/cv_intelligence.py", "guenther"),
    ("core/cv_llm_runtime.py", "guenther"),
    ("core/database.py", "integrations"),
    ("core/job_repair.py", "search"),
    ("core/local_model_lock.py", "guenther"),
    ("core/model_probe.py", "guenther"),
    ("core/native_model_download.py", "guenther"),
    ("core/privacy/lifecycle.py", "integrations"),
    ("core/security/search_runtime.py", "search"),
    ("core/shared_contracts.py", "guenther"),
    ("core/shared_contracts.py", "integrations"),
}

# Regel 4: bekannte Wege zwischen Adaptern.
ADAPTER_TO_ADAPTER = {
    ("apply/manager.py", "browser"),
    ("guenther/runtime/heuristic_provider.py", "integrations"),
    ("guenther/service.py", "integrations"),
}

CV_PARSER_GLOBS = ("core/cv_parser*.py", "core/cv_sections.py")
CV_PARSER_FORBIDDEN = {"guenther", "requests", "httpx", "urllib3", "aiohttp", "socket", "llama_cpp",
                       "anthropic", "openai", "urllib.request", "core.cloud_ai", "core.cv_llm_runtime"}


@lru_cache(maxsize=None)
def _imports_of(rel: str) -> tuple[str, ...]:
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"), filename=rel)
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.append(node.module)
            found.extend(f"{node.module}.{alias.name}" for alias in node.names)
    return tuple(found)


def _files(package: str) -> list[str]:
    return sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / package).rglob("*.py"))


def _edges(packages, targets) -> set[tuple[str, str]]:
    edges: set[tuple[str, str]] = set()
    for package in packages:
        for rel in _files(package):
            for module in _imports_of(rel):
                top = module.split(".")[0]
                if top in targets and top != package:
                    edges.add((rel, top))
    return edges


def test_every_system_package_is_scanned():
    for package in PACKAGES:
        assert _files(package), package


def test_qt_only_in_the_gui():
    offenders = sorted(e for e in _edges(BELOW_GUI, QT))
    assert not offenders, f"Qt außerhalb der Oberfläche: {offenders}"


def test_core_and_adapters_never_import_the_gui():
    offenders = sorted(_edges(BELOW_GUI, set(GUI)))
    assert not offenders, f"Kern/Adapter greifen in die Oberfläche: {offenders}"


def test_core_reaches_adapters_only_through_known_doors():
    edges = _edges(("core",), set(ADAPTERS))
    new = sorted(edges - CORE_TO_ADAPTER)
    assert not new, f"Neuer Weg von core in einen Adapter (Schnittstelle nutzen): {new}"
    gone = sorted(CORE_TO_ADAPTER - edges)
    assert not gone, f"Altlast entfernt – bitte aus CORE_TO_ADAPTER streichen: {gone}"


def test_adapters_stay_apart():
    edges = _edges(ADAPTERS, set(ADAPTERS))
    new = sorted(edges - ADAPTER_TO_ADAPTER)
    assert not new, f"Adapter greift in anderen Adapter: {new}"
    gone = sorted(ADAPTER_TO_ADAPTER - edges)
    assert not gone, f"Weg entfernt – bitte aus ADAPTER_TO_ADAPTER streichen: {gone}"


def test_cv_parser_stays_local_and_deterministic():
    files = sorted({p.relative_to(ROOT).as_posix() for g in CV_PARSER_GLOBS for p in ROOT.glob(g)})
    assert "core/cv_parser.py" in files
    offenders = []
    for rel in files:
        for module in _imports_of(rel):
            if module in CV_PARSER_FORBIDDEN or module.split(".")[0] in CV_PARSER_FORBIDDEN:
                offenders.append((rel, module))
    assert not offenders, offenders


def test_platform_access_stays_in_its_adapter():
    allowed = {"winrt": {"core/commercial/store_license.py"}, "anthropic": {"core/cloud_ai.py"},
               "openai": {"core/cloud_ai.py"}}
    for package in PACKAGES:
        for rel in _files(package):
            for module in _imports_of(rel):
                top = module.split(".")[0]
                if top in allowed:
                    assert rel in allowed[top], (rel, module)


def test_gui_shims_are_the_core_modules():
    """Frühere desktop-Pfade bleiben gültig und zeigen auf dasselbe Modul (ein Zustand, ein Monkeypatch-Ziel)."""
    import importlib

    pairs = {
        "desktop.paths": "core.app_paths",
        "desktop.legacy_migration": "core.legacy_migration",
        "desktop.services.shutdown": "core.shutdown",
        "desktop.services.browser_install": "browser.install",
        "desktop.i18n": "core.i18n",
    }
    for old, new in pairs.items():
        assert importlib.import_module(old) is importlib.import_module(new), old


def test_data_folder_name_matches_the_brand():
    from core.app_paths import APP_NAME
    from desktop.branding import DATA_DIR_NAME

    assert APP_NAME == DATA_DIR_NAME
