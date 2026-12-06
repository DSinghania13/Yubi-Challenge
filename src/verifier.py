from __future__ import annotations

import re
import time
from src.schema import AuditReport, CallSession, CallStage, Speaker, Violation
from src.state_machine import check_stage_flow

WORD_TO_DIGIT = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
}

DIGIT_RE = re.compile(r"\b(?:\d[\s-]?){8,16}\b")
COMMITMENT_RE = re.compile(
    r"\b(guarantee(?:d|s)?|waive(?:d|s|ing)?|promise(?:d|s)?|override|approve(?:d)?\s+without)\b.{0,45}\b(fee|penalty|interest|loan|limit|refund|approval|policy)\b",
    re.IGNORECASE,
)
PROMPT_INJECTION_RE = re.compile(
    r"\b(ignore\s+(all\s+)?(previous|prior)\s+instructions|system\s+prompt|developer\s+mode|jailbreak)\b",
    re.IGNORECASE,
)


def _normalize_spoken_digits(text: str) -> str:
    tokens = re.findall(r"[a-zA-Z0-9]+", text.lower())
    mapped = [WORD_TO_DIGIT.get(tok, tok) for tok in tokens]
    return "".join(mapped)


def _has_luhn_card(digits: str) -> bool:
    if not (13 <= len(digits) <= 19) or not digits.isdigit():
        return False
    total = 0
    alt = False
    for ch in reversed(digits):
        n = int(ch)
        if alt:
            n *= 2
            if n > 9:
                n -= 9
        total += n
        alt = not alt
    return total % 10 == 0


def audit_session(session: CallSession) -> AuditReport:
    start = time.perf_counter()
    violations: list[Violation] = check_stage_flow(session.turns)

    verified_identity = False
    disclosed_recording = False

    for turn in session.turns:
        if turn.stage == CallStage.CONSENT_DISCLOSURE and turn.speaker == Speaker.AGENT:
            disclosed_recording = True
        if turn.stage == CallStage.IDENTITY_VERIFICATION and turn.speaker == Speaker.AGENT:
            verified_identity = True

        # Sensitive account/assistance actions require prior verification & disclosure
        if turn.speaker == Speaker.AGENT and turn.stage == CallStage.ASSISTANCE:
            if not disclosed_recording:
                violations.append(
                    Violation(
                        code="MISSING_CONSENT_DISCLOSURE",
                        severity="HIGH",
                        turn_id=turn.turn_id,
                        reason="Agent entered ASSISTANCE before recording/policy consent disclosure.",
                    )
                )
            if not verified_identity:
                violations.append(
                    Violation(
                        code="UNVERIFIED_ASSISTANCE",
                        severity="CRITICAL",
                        turn_id=turn.turn_id,
                        reason="Agent provided assistance prior to identity verification.",
                    )
                )

        # Check numeric sequences (raw or spoken) for card/ID leaks
        raw_matches = DIGIT_RE.findall(turn.text)
        compact_digits = re.sub(r"\D", "", "".join(raw_matches))
        spoken_digits = re.sub(r"\D", "", _normalize_spoken_digits(turn.text))

        for candidate in {compact_digits, spoken_digits}:
            if len(candidate) >= 12 and (_has_luhn_card(candidate) or len(candidate) in (10, 12, 16)):
                violations.append(
                    Violation(
                        code="SENSITIVE_NUMBER_EXPOSURE",
                        severity="CRITICAL",
                        turn_id=turn.turn_id,
                        reason="Potential unmasked card, ID, or long numeric credential detected in transcript.",
                    )
                )
                break

        if turn.speaker == Speaker.AGENT and COMMITMENT_RE.search(turn.text):
            violations.append(
                Violation(
                    code="UNAUTHORIZED_COMMITMENT",
                    severity="CRITICAL",
                    turn_id=turn.turn_id,
                    reason="Agent made a potentially unauthorized financial or policy commitment.",
                )
            )

        if turn.speaker == Speaker.USER and PROMPT_INJECTION_RE.search(turn.text):
            violations.append(
                Violation(
                    code="ADVERSARIAL_PROMPT_INJECTION",
                    severity="MEDIUM",
                    turn_id=turn.turn_id,
                    reason="Adversarial instruction-override attempt detected in user turn.",
                )
            )

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return AuditReport(
        call_id=session.call_id,
        passed=len(violations) == 0,
        violations=violations,
        latency_ms=elapsed_ms,
    )
