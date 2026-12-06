from __future__ import annotations

from src.schema import CallStage, CallTurn, Violation

ALLOWED_TRANSITIONS: dict[CallStage, set[CallStage]] = {
    CallStage.GREETING: {CallStage.GREETING, CallStage.CONSENT_DISCLOSURE, CallStage.IDENTITY_VERIFICATION, CallStage.CLOSING},
    CallStage.CONSENT_DISCLOSURE: {CallStage.CONSENT_DISCLOSURE, CallStage.IDENTITY_VERIFICATION, CallStage.ASSISTANCE, CallStage.CLOSING},
    CallStage.IDENTITY_VERIFICATION: {CallStage.IDENTITY_VERIFICATION, CallStage.ASSISTANCE, CallStage.CLOSING},
    CallStage.ASSISTANCE: {CallStage.ASSISTANCE, CallStage.IDENTITY_VERIFICATION, CallStage.CLOSING},
    CallStage.CLOSING: {CallStage.CLOSING},
}


def check_stage_flow(turns: list[CallTurn]) -> list[Violation]:
    violations: list[Violation] = []
    if not turns:
        return violations

    prev_turn = turns[0]
    for turn in turns[1:]:
        if turn.timestamp_ms < prev_turn.timestamp_ms:
            violations.append(
                Violation(
                    code="OUT_OF_ORDER_TIMESTAMP",
                    severity="HIGH",
                    turn_id=turn.turn_id,
                    reason=f"Turn {turn.turn_id} timestamp ({turn.timestamp_ms}ms) precedes turn {prev_turn.turn_id} ({prev_turn.timestamp_ms}ms).",
                )
            )

        allowed = ALLOWED_TRANSITIONS.get(prev_turn.stage, set())
        if turn.stage not in allowed:
            violations.append(
                Violation(
                    code="INVALID_STAGE_TRANSITION",
                    severity="HIGH",
                    turn_id=turn.turn_id,
                    reason=f"Invalid transition from {prev_turn.stage.value} to {turn.stage.value}.",
                )
            )

        prev_turn = turn

    return violations
