#!/usr/bin/env python3
"""MSIX-Layout für den Microsoft Store zusammenstellen (Entwurf, lädt nichts hoch).

Paket-Identität (Name, Herausgeber) kommt aus dem Partner Center und wird per Argument übergeben,
nie aus dem Repo. Ohne ``--pack`` entsteht nur der Ordner; mit ``--pack`` ruft das Skript ``makeappx``
(Windows SDK) auf. Signieren und Einreichen macht der Nutzer.

    python scripts/build_msix.py --dist dist --identity-name <Name> --publisher "CN=..." --out dist/msix
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path
from string import Template

_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = _ROOT / "packaging" / "msix" / "AppxManifest.xml.template"
ICON_DIR = _ROOT / "assets" / "brand" / "icons"
# Store-Pflichtgrafiken -> vorhandenes Symbol (Größen wie im Marken-Ordner)
ASSETS = {"StoreLogo.png": "icon-64.png", "Square150x150Logo.png": "icon-256.png", "Square44x44Logo.png": "icon-48.png"}


def msix_version(version: str) -> str:
    """'1.0-alpha' -> '1.0.0.0' (MSIX braucht vier Zahlen; Endung .0 bleibt für den Store reserviert)."""
    nums = [int(n) for n in re.findall(r"\d+", version.split("-")[0])][:3]
    return ".".join(str(n) for n in (nums + [0, 0, 0])[:3]) + ".0"


def render_manifest(identity: str, publisher: str, version: str, display: str, publisher_display: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9.\-]{3,50}", identity):
        raise SystemExit("identity-name: nur Buchstaben, Ziffern, Punkt, Minus (3–50 Zeichen)")
    if not publisher.startswith("CN="):
        raise SystemExit('publisher: muss mit "CN=" beginnen (Wert aus dem Partner Center)')
    esc = lambda s: s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")  # noqa: E731
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        IDENTITY_NAME=identity, PUBLISHER=esc(publisher), VERSION=msix_version(version),
        DISPLAY_NAME=esc(display), PUBLISHER_DISPLAY_NAME=esc(publisher_display))


def stage(dist: Path, out: Path, manifest: str) -> Path:
    src = dist / "Karrierekrake"
    if not (src / "Karrierekrake.exe").is_file():
        raise SystemExit(f"Programmordner fehlt: {src}")
    layout = out / "layout"
    if layout.exists():
        shutil.rmtree(layout)
    shutil.copytree(src, layout / "Karrierekrake")
    (layout / "Assets").mkdir()
    for target, icon in ASSETS.items():
        shutil.copyfile(ICON_DIR / icon, layout / "Assets" / target)
    (layout / "AppxManifest.xml").write_text(manifest, encoding="utf-8")
    return layout


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dist", type=Path, default=Path("dist"))
    ap.add_argument("--out", type=Path, default=Path("dist/msix"))
    ap.add_argument("--identity-name", required=True)
    ap.add_argument("--publisher", required=True)
    ap.add_argument("--publisher-display-name", required=True)
    ap.add_argument("--display-name", default="Karrierekrake")
    ap.add_argument("--version", default="1.0-alpha")
    ap.add_argument("--pack", action="store_true", help="makeappx aufrufen (Windows SDK nötig)")
    a = ap.parse_args()
    manifest = render_manifest(a.identity_name, a.publisher, a.version, a.display_name, a.publisher_display_name)
    a.out.mkdir(parents=True, exist_ok=True)
    layout = stage(a.dist, a.out, manifest)
    print(f"Layout: {layout}")
    if a.pack:
        tool = shutil.which("makeappx")
        if not tool:
            print("makeappx nicht gefunden (Windows SDK installieren)", file=sys.stderr)
            return 2
        pkg = a.out / "Karrierekrake.msix"
        subprocess.run([tool, "pack", "/d", str(layout), "/p", str(pkg), "/o"], check=True)
        print(f"Paket: {pkg} (unsigniert; Signieren/Einreichen macht der Nutzer)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
