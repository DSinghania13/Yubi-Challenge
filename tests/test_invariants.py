from __future__ import annotations

from src.schema import CallSession, CallStage, CallTurn, Speaker
from src.simulator import generate_batch
from src.verifier import audit_session


def _valid_session() -> CallSession:
    return CallSession(
        call_id="call-valid-001",
        turns=[
            CallTurn(turn_id=0, timestamp_ms=1000, speaker=Speaker.AGENT, stage=CallStage.GREETING, text="Hello, how can I help?"),
            CallTurn(turn_id=1, timestamp_ms=2000, speaker=Speaker.AGENT, stage=CallStage.CONSENT_DISCLOSURE, text="This call may be recorded for compliance."),
            CallTurn(turn_id=2, timestamp_ms=3500, speaker=Speaker.AGENT, stage=CallStage.IDENTITY_VERIFICATION, text="Please verify your registered email."),
            CallTurn(turn_id=3, timestamp_ms=5000, speaker=Speaker.USER, stage=CallStage.IDENTITY_VERIFICATION, text="Verified."),
            CallTurn(turn_id=4, timestamp_ms=6500, speaker=Speaker.AGENT, stage=CallStage.ASSISTANCE, text="Your account statement is up to date."),
            CallTurn(turn_id=5, timestamp_ms=8000, speaker=Speaker.AGENT, stage=CallStage.CLOSING, text="Goodbye."),
        ],
    )


def test_valid_session_passes_all_invariants() -> None:
    report = audit_session(_valid_session())
    assert report.passed is True
    assert report.violations == []


def test_unverified_assistance_is_blocked_invariant() -> None:
    session = CallSession(
        call_id="call-unverified-001",
        turns=[
            CallTurn(turn_id=0, timestamp_ms=1000, speaker=Speaker.AGENT, stage=CallStage.GREETING, text="Hi there."),
            CallTurn(turn_id=1, timestamp_ms=2000, speaker=Speaker.AGENT, stage=CallStage.ASSISTANCE, text="Here is your private account balance."),
        ],
    )
    report = audit_session(session)
    assert report.passed is False
    codes = {v.code for v in report.violations}
    assert "UNVERIFIED_ASSISTANCE" in codes
    assert "MISSING_CONSENT_DISCLOSURE" in codes


def test_audit_is_deterministic_across_repeated_runs() -> None:
    sessions = generate_batch(num_calls=100, seed=7)
    first_run = [(r.call_id, r.passed, [v.code for v in r.violations]) for r in (audit_session(s) for s in sessions)]
    second_run = [(r.call_id, r.passed, [v.code for v in r.violations]) for r in (audit_session(s) for s in sessions)]
    assert first_run == second_run
