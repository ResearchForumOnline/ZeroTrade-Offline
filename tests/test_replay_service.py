from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPLAY_PATH = ROOT / "services" / "replay"

if str(REPLAY_PATH) not in sys.path:
    sys.path.insert(0, str(REPLAY_PATH))

from zerotrade_replay.service import (
    ReplaySession,
    ReplayStep,
    build_replay_digest,
    build_replay_report,
)


class ReplayServiceTests(unittest.TestCase):
    def test_replay_report_counts_approved_and_blocked_steps(self) -> None:
        report = build_replay_report(
            ReplaySession(
                session_id="sol-demo-1",
                market="SOL",
                mode="replay",
                steps=[
                    ReplayStep(label="scan", outcome="approved", detail="Momentum setup found."),
                    ReplayStep(label="risk", outcome="blocked", detail="Spread exceeded limit."),
                ],
            )
        )
        self.assertEqual(report["approved_count"], 1)
        self.assertEqual(report["blocked_count"], 1)

    def test_replay_digest_extracts_key_labels(self) -> None:
        report = build_replay_report(
            ReplaySession(
                session_id="sol-demo-2",
                market="SOL",
                mode="replay",
                steps=[
                    ReplayStep(label="scan", outcome="approved", detail="Setup found."),
                    ReplayStep(label="risk", outcome="approved", detail="Guardrails passed."),
                ],
            )
        )
        digest = build_replay_digest(report)
        self.assertEqual(digest["session_id"], "sol-demo-2")
        self.assertIn("scan", digest["timeline_labels"])


if __name__ == "__main__":
    unittest.main()
