import pathlib
import tempfile
import unittest

from lanzadera_tex.watcher import snapshot_mtimes, watch_and_run


class TestWatcher(unittest.TestCase):
    def test_snapshot_and_watch_runs_build_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "doc.md"
            target.write_text("# v1\n", encoding="utf-8")
            snap = snapshot_mtimes([target])
            self.assertGreater(snap[target], 0)

            calls = 0

            def _counting_build():
                nonlocal calls
                calls += 1

            watch_and_run([target], _counting_build, interval=0.01, max_cycles=1)
            self.assertEqual(calls, 1)


if __name__ == "__main__":
    unittest.main()
