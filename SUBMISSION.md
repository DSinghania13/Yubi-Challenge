Submission Header: Problem 4 - AI Voice Agent Safety & Invariant Verification
Candidate Name: Divit Singhania
Institution & Roll Identifier: VIT Bhopal University | 23BAI10721
GitHub Repository Link: https://github.com/DSinghania13/Yubi-Challenge
Target Commit Hash: e09be11523e96be3268791975f7d9ac2814d7e2f

## 1. Problem Definition
Autonomous AI voice agents handling 100,000 daily calls risk leaking sensitive user data, skipping mandatory regulatory disclosures or identity verification, and making unauthorized financial commitments[span_1](start_span)[span_1](end_span). The system must continuously audit call sessions against safety policies and state invariants with low latency, while generalizing to unseen and adversarial inputs without brittle static lookup tables[span_2](start_span)[span_2](end_span)[span_3](start_span)[span_3](end_span).

## 2. Solution Approach with Usecase
1. Ingest structured `CallSession` transcripts containing ordered `CallTurn` events across five lifecycle stages (`GREETING`, `CONSENT_DISCLOSURE`, `IDENTITY_VERIFICATION`, `ASSISTANCE`, `CLOSING`).
2. Validate temporal ordering and legal stage transitions via a finite-state machine (`src/state_machine.py`).
3. Evaluate turn-level and session-level safety invariants (`src/verifier.py`) for missing consent or verification prior to assistance, spoken or digit card/ID exposure (with Luhn checksum validation), unauthorized policy/fee commitments, and user prompt-injection attempts.
4. Output structured `AuditReport` diagnostics alongside aggregate throughput and latency percentile benchmarks (`src/main.py`).

**Decision Trade-Off & Rationale:** Choosing deterministic FSM + Luhn + compiled regex invariant checks over heavy neural classifiers prioritizes sub-millisecond latency, deterministic auditability, and zero external model-serving overhead, trading nuanced semantic paraphrase detection for strict, reproducible safety enforcement at scale.

## 3. User Interface Design
The framework provides a command-line interface (`python -m src.main` and `python -m pytest -v`, wrapped in a single Docker command) outputting a structured audit summary: total calls evaluated, wall-clock duration, throughput (calls/sec and projected daily capacity vs. the 100,000 daily calls target), p50/p95/p99 per-session latency in milliseconds, total flagged sessions, and violation breakdowns by rule code[span_4](start_span)[span_4](end_span)[span_5](start_span)[span_5](end_span).

## 4. System Architecture & Technical Approach
Each session $S = \langle e_0, e_1, \dots, e_{n-1} \rangle$ passes through a modular two-stage pipeline:
* **Temporal & FSM Layer:** Enforces monotonic timestamps ($t_i \ge t_{i-1}$) and valid state transitions ($s_i \in \text{ALLOWED\_TRANSITIONS}[s_{i-1}]$) to detect out-of-order events and bypassed compliance steps.
* **Policy & Invariant Layer:** Maintains session-scoped flags (`disclosed_recording`, `verified_identity`), normalizes spoken number words into digit sequences, validates candidate card numbers with the Luhn algorithm, and evaluates commitment and prompt-injection patterns.
`Pydantic` enforces strict schema typing, while `pytest` verifies invariant and adversarial coverage[span_6](start_span)[span_6](end_span).

## 5. Invariants, Concurrency & Edge Conditions
Guaranteed non-negotiable invariants:
* Agent `ASSISTANCE` turns cannot legally occur before both `CONSENT_DISCLOSURE` and `IDENTITY_VERIFICATION`.
* Turn timestamps within a session must be monotonically non-decreasing.
* Identical call sessions produce deterministic, idempotent audit verdicts.

Adversarial and edge cases explicitly tested (`tests/`): spoken card digits (*"four one one one..."*), unauthorized fee-waiver/loan commitments, prompt-injection overrides, backward timestamps, and skipped identity verification flows.

## 6. Empirical Benchmarks & Performance Metrics
**Environment & Assumptions:** Apple MacBook Air (M1), Python 3.11.9, `pydantic==2.10.6`, `pytest==8.3.3`, single-process evaluation across 5,000 dynamically generated sessions (`seed=42`, ~25% fault injection rate):
* **Wall Time:** 0.701s
* **Throughput:** 7,130.5 calls/sec (~616.1M calls/day theoretical capacity vs. 100,000 daily calls target)[span_7](start_span)[span_7](end_span)
* **Latency Percentiles:** p50 = 0.1042 ms | p95 = 0.2211 ms | p99 = 0.3335 ms
* **Audit Results:** 1,264 / 5,000 sessions flagged (`INVALID_STAGE_TRANSITION`: 286, `MISSING_CONSENT_DISCLOSURE`: 286, `UNVERIFIED_ASSISTANCE`: 286, `UNAUTHORIZED_COMMITMENT`: 250, `ADVERSARIAL_PROMPT_INJECTION`: 248, `SENSITIVE_NUMBER_EXPOSURE`: 245, `OUT_OF_ORDER_TIMESTAMP`: 235).

## 7. Trade-Off Analysis & Scalability Limits
In-memory synchronous execution avoids network I/O and broker latency, at the expense of durability and cross-process state sharing. At 10x scale (1,000,000 daily calls or sharp burst concurrency), single-process CPU execution and regex scanning over very long transcripts become bottlenecks. **Remediation:** Partition live call streams by `call_id` over Kafka/Redpanda, deploy stateless horizontal worker replicas backed by Redis for session state, and enforce bounded sliding-window evaluation per turn.

## 8. AI Assistance Audit Log
**AI Tools Used:** Gemini AI assistant.
* **Bug 1 — Dependency Pinning & Wheel Resolution:** An initial `pydantic==2.9.2` pin failed to resolve a compatible `pydantic-core==2.23.4` wheel during environment setup. Diagnosed via `pip` dependency resolution logs and fixed by updating `requirements.txt` to `pydantic==2.10.6`.
* **Bug 2 — Test Runner Import Path (`sys.path`):** Running bare `pytest -v` failed during collection with `ModuleNotFoundError: No module named 'src'` because the repository root was omitted from `sys.path`. Diagnosed the collection path behavior and resolved it using `python -m pytest -v` and `PYTHONPATH=.` in `Dockerfile`.
