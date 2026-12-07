from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class ReplayStep:
    label: str
    outcome: str
    detail: str


@dataclass(slots=True)
class ReplaySession:
    session_id: str
    market: str
    mode: str
    steps: list[ReplayStep] = field(default_factory=list)


def build_replay_report(session: ReplaySession) -> dict[str, object]:
    approved = sum(1 for step in session.steps if step.outcome == "approved")
    blocked = sum(1 for step in session.steps if step.outcome == "blocked")
    return {
        "session_id": session.session_id,
        "market": session.market,
        "mode": session.mode,
        "step_count": len(session.steps),
        "approved_count": approved,
        "blocked_count": blocked,
        "timeline": [
            {
                "label": step.label,
                "outcome": step.outcome,
                "detail": step.detail,
            }
            for step in session.steps
        ],
        "summary": f"{session.market} replay completed with {approved} approvals and {blocked} blocks.",
    }


def build_replay_digest(report: dict[str, object]) -> dict[str, object]:
    timeline = report.get("timeline", [])
    labels = [
        str(step.get("label", "step"))
        for step in timeline[:5]
        if isinstance(step, dict)
    ]
    return {
        "session_id": str(report.get("session_id", "unknown")),
        "market": str(report.get("market", "unknown")),
        "mode": str(report.get("mode", "replay")),
        "approved_count": int(report.get("approved_count", 0)),
        "blocked_count": int(report.get("blocked_count", 0)),
        "timeline_labels": labels,
        "summary": str(report.get("summary", "Replay digest prepared.")),
    }
