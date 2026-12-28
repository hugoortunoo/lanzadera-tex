# -*- coding: utf-8 -*-
"""
watcher.py — Zero-dependency polling file watcher for live ``--watch`` rebuilds.
"""

from __future__ import annotations

import datetime
import sys
import time
from collections.abc import Callable
from pathlib import Path


def snapshot_mtimes(paths: list[Path]) -> dict[Path, int]:
    """Return a map of existing file paths to their ``st_mtime_ns`` timestamps."""
    snap: dict[Path, int] = {}
    for p in paths:
        try:
            snap[p] = p.stat().st_mtime_ns
        except OSError:
            snap[p] = -1
    return snap


def watch_and_run(
    paths: list[Path],
    build_fn: Callable[[], None],
    interval: float = 0.6,
    max_cycles: int | None = None,
) -> None:
    """Run ``build_fn`` immediately and again whenever any watched file changes."""
    watched = [p.resolve() for p in paths if p is not None]

    def _run_once() -> None:
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        try:
            build_fn()
        except Exception as exc:
            print(f"[{ts}] [FAIL] {exc}", file=sys.stderr)

    _run_once()
    last = snapshot_mtimes(watched)
    print(f"[watch] Watching {len(watched)} file(s) (Ctrl+C to stop)...")

    cycles = 0
    try:
        while max_cycles is None or cycles < max_cycles:
            time.sleep(interval)
            cycles += 1
            curr = snapshot_mtimes(watched)
            if curr != last:
                changed = [p.name for p in watched if curr.get(p) != last.get(p)]
                ts = datetime.datetime.now().strftime("%H:%M:%S")
                print(f"[{ts}] [watch] Change detected in {', '.join(changed)} -> rebuilding...")
                last = curr
                _run_once()
    except KeyboardInterrupt:
        print("\n[watch] Stopped.")
