import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Replay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "feedback.json"

    def replay(self, pattern, start=0, *flags, invalid=False):
        events = self.root / "sample"
        with events.open("w") as out:
            for i, result in enumerate(pattern, start):
                print(json.dumps({
                    "workload": "flux-system/fantasy-hockey",
                    "at": f"2026-12-01T{i // 60:02}:{i % 60:02}:00Z",
                    "result": {"F": "ReconciliationFailed", "R": "Ready"}.get(result, "PRIVATE"),
                    "message": "PRIVATE",
                }), file=out)
        proc = subprocess.run([sys.executable, "-IB", Path(__file__).with_name("feedback.py"),
                               self.root, events, *flags], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2 if invalid else 0)
        data = self.path.read_text() if self.path.exists() else "{}"
        self.assertNotIn("PRIVATE", data + proc.stdout + proc.stderr)
        return json.loads(data)

    def test_transient(self):
        self.assertNotIn("report", self.replay("FFRFF"))

    def test_persistent_and_duplicate(self):
        first = self.replay("FF")
        self.assertEqual(first, self.replay("FF"))
        report = self.replay("F", 2)["report"]
        self.assertEqual(report["status"], "open")
        self.assertEqual(report, self.replay("FFFF")["report"])

    def test_recovery(self):
        report = self.replay("FFFRFR")["report"]
        self.assertEqual(report["status"], "open")
        recovered = self.replay("R", 6)["report"]
        self.assertEqual(recovered["opened"], report["opened"])
        self.assertEqual(recovered["status"], "recovered")
        self.assertTrue(recovered["recovered"].endswith("00:06:00Z"))

    def test_rate_limit(self):
        flags = ("--failures", "1", "--successes", "1", "--cooldown-minutes", "5")
        self.assertEqual(self.replay("FRFFF", 0, *flags)["report"]["status"], "recovered")
        self.assertEqual(self.replay("F", 5, *flags)["report"]["status"], "open")

    def test_redaction_and_atomic_rejection(self):
        state = self.replay("FFF")
        self.assertEqual(state, self.replay("RR?", 3, invalid=True))

    def test_pause(self):
        state = self.replay("FF")
        (self.root / "PAUSED").touch()
        self.assertEqual(state, self.replay("F", 2))


if __name__ == "__main__":
    unittest.main()
