"""Leistungs-Messlauf der echten App: ``Karrierekrake.exe --perf-probe <datei.json>``.

Baut das Hauptfenster wie beim normalen Start, klickt sich intern durch alle Seiten,
öffnet und schließt die Hilfe, wechselt danach in die Einstellungen und misst jeweils,
wie lange die Oberfläche blockiert war. Ein Wächter-Thread merkt sich bei jeder
Blockade über 120 ms, an welcher Code-Stelle der GUI-Thread steckt.

Keine Eingaben am Bildschirm, keine Netzwerkaktionen außer denen, die die App beim
Öffnen einer Seite ohnehin startet. Daten: wie beim normalen Start (oder
KARRIEREKRAKE_DATA_DIR).
"""
from __future__ import annotations

import collections
import json
import os
import sys
import threading
import time
import traceback
from pathlib import Path

STALL_MS = 120


class _StallWatch:
    def __init__(self) -> None:
        self.main_id = threading.get_ident()
        self.beat = time.perf_counter()
        self.samples: collections.Counter[str] = collections.Counter()
        self.max_gap = 0.0
        self._stop = False

    def tick(self) -> None:
        now = time.perf_counter()
        self.max_gap = max(self.max_gap, now - self.beat)
        self.beat = now

    def reset(self) -> None:
        self.beat = time.perf_counter()
        self.max_gap = 0.0

    def run(self) -> None:
        while not self._stop:
            time.sleep(0.02)
            if (time.perf_counter() - self.beat) * 1000 < STALL_MS:
                continue
            frame = sys._current_frames().get(self.main_id)
            if frame is None:
                continue
            stack = traceback.extract_stack(frame)[-8:]
            key = " < ".join(
                f"{Path(f.filename).name}:{f.lineno}:{f.name}" for f in reversed(stack)
            )
            self.samples[key] += 1


def run_probe(out_path: str) -> int:
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QAccessible
    from PySide6.QtWidgets import QApplication

    from desktop.app import apply_appearance
    from desktop.main_window import MainWindow
    from desktop.services import ConfigService

    app = QApplication.instance() or QApplication(sys.argv)
    result: dict = {"frozen": bool(getattr(sys, "frozen", False)), "steps": []}
    t0 = time.perf_counter()
    cs = ConfigService()
    apply_appearance(app, cs)
    window = MainWindow(cs)
    window.showMaximized()
    app.processEvents()
    result["start_ms"] = round((time.perf_counter() - t0) * 1000)

    watch = _StallWatch()
    hb = QTimer()
    hb.timeout.connect(watch.tick)
    hb.start(10)
    threading.Thread(target=watch.run, daemon=True).start()

    def settle(seconds: float) -> None:
        end = time.perf_counter() + seconds
        while time.perf_counter() < end:
            app.processEvents()
            time.sleep(0.005)

    def step(label: str, fn, settle_s: float = 1.5) -> None:
        settle(0.3)
        watch.reset()
        t = time.perf_counter()
        fn()
        window.repaint()
        app.processEvents()
        direct = (time.perf_counter() - t) * 1000
        settle(settle_s)
        result["steps"].append({
            "step": label,
            "direct_ms": round(direct),
            "max_block_ms": round(max(watch.max_gap * 1000, direct)),
        })

    settle(5.0)  # Hintergrundarbeit nach dem Start
    from desktop.widgets.help_dialog import HelpDialog

    # Ablauf wie gemeldet: direkt nach dem Start Hilfe auf/zu, dann Einstellungen.
    for i in range(2):
        holder: dict = {}

        def open_help() -> None:
            holder["d"] = HelpDialog(window, data_dir=cs.dirs["root"])
            holder["d"].show()

        step(f"hilfe auf #{i}", open_help, 0.8)
        step(f"hilfe zu #{i}", lambda: holder["d"].close(), 0.3)
        step(f"einstellungen #{i}", lambda: window.navigate_to("nav.settings"))
        step(f"uebersicht #{i}", lambda: window.navigate_to("nav.overview"))

    for key in list(window._page_index):
        step("seite " + key, lambda k=key: window.navigate_to(k))

    watch._stop = True
    result["accessibility_active"] = bool(QAccessible.isActive())
    result["stalls"] = [
        {"samples_20ms": n, "where": k} for k, n in watch.samples.most_common(25)
    ]
    Path(out_path).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    hb.stop()
    window.hide()
    app.processEvents()
    os._exit(0)


def main(argv: list[str]) -> int:
    idx = argv.index("--perf-probe")
    out = argv[idx + 1] if idx + 1 < len(argv) else os.path.join(os.getcwd(), "perf_probe.json")
    return run_probe(out)
