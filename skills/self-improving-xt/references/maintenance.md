# Maintenance

Use this reference when maintaining `self-improving-xt`.

## Key Paths

- `scripts/common.py`
  Shared timestamp, frontmatter, and root initialization helpers.
- `scripts/extract_candidate.py`
  JSON payload to candidate document conversion.
- `scripts/capture_proactive_heartbeat.py`
  Heartbeat candidate capture, dedupe, single-slot planning retention, and ledger updates.
- `scripts/capture_subagent_handoff.py`
  Routing and handoff candidate capture.
- `scripts/promote_strategy.py`
  Pattern aggregation and promotion thresholds.
- `scripts/build_strategy_index.py`
  Strategy catalog generation.
- `scripts/heartbeat_health.py`
  Shared health classification logic.
- `scripts/inspect_heartbeat_ledger.py`
  Human-facing ledger inspection.
- `scripts/doctor_heartbeat_health.py`
  Machine-facing health gate and exit codes.
- `references/schema.md`
  Candidate schema and generated markdown contract.
- `references/proactive-integration.md`
  Bridge expectations for proactive-core-specialized.

## Validation Sequence

1. `python3 -m py_compile scripts/*.py`
2. Capture a heartbeat candidate into a writable workspace
3. Re-run capture to confirm dedupe or single-slot behavior
4. Run `inspect_heartbeat_ledger.py`
5. Run `doctor_heartbeat_health.py --alerts-only --fail-on warning`
6. If promotion logic changed, also run `promote_strategy.py` and `build_strategy_index.py`
