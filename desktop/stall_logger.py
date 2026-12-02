"""Hänger-Wächter: meldet im Protokoll, wenn die Oberfläche länger als 0,4 s stockt.

Ein Herzschlag-Timer läuft auf dem GUI-Thread, ein Wächter-Thread prüft ihn. Stockt
der GUI-Thread, merkt sich der Wächter die Code-Stelle (nur Dateiname, Zeile,
Funktion – keine Daten) und schreibt nach dem Hänger eine Zeile ``ui_stall``.
So lässt sich echtes Ruckeln beim Nutzer genau zuordnen. Abschalten:
KARRIEREKRAKE_STALL_LOG=0.
"""
from __future__ import annotations

import collections
import logging
import os
import sys
import threading
import time
import traceback
from pathlib import Path

THRESHOLD_S = 0.4
_log = logging.getLogger("karrierekrake")
_keep: list[object] = []


def _where(frame) -> str:
    stack = traceback.extract_stack(frame)[-6:]
    return " < ".join(f"{Path(f.filename).name}:{f.lineno}:{f.name}" for f in reversed(stack))


def install(app) -> None:
    if os.environ.get("KARRIEREKRAKE_STALL_LOG", "1").strip() == "0":
        return
    from PySide6.QtCore import QTimer

    main_id = threading.get_ident()
    state = {"beat": time.monotonic()}
    samples: collections.Counter[str] = collections.Counter()

    def tick() -> None:
        now = time.monotonic()
        gap = now - state["beat"]
        state["beat"] = now
        if gap >= THRESHOLD_S and samples:
            where, _ = samples.most_common(1)[0]
            _log.warning("ui_stall ms=%d where=%s", int(gap * 1000), where)
        samples.clear()

    def watch() -> None:
        while True:
            time.sleep(0.05)
            if time.monotonic() - state["beat"] < THRESHOLD_S:
                continue
            frame = sys._current_frames().get(main_id)
            if frame is not None:
                samples[_where(frame)] += 1

    timer = QTimer(app)
    timer.timeout.connect(tick)
    timer.start(50)
    threading.Thread(target=watch, name="kk-stall-watch", daemon=True).start()
    _keep.append(timer)
