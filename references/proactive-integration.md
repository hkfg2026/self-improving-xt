# Proactive Integration

Use this integration when a proactive workspace already has `heartbeat_runner.py`, `SESSION-STATE.md`, and `TASK-QUEUE.md`.

## Recommended Wiring

1. Keep all strategy logic in `self-improving-xt`.
2. Let the proactive workspace call `scripts/capture_proactive_heartbeat.py`.
3. Write candidates under `<workspace>/SELF-IMPROVE/INBOX/`.
4. Run `promote_strategy.py` and `build_strategy_index.py` separately on a schedule or during maintenance.

Heartbeat capture is change-sensitive by default:
- if `Current Focus / Next Step / Blocker / first TODO / project hint` did not change for the same agent, the script skips writing a duplicate planning candidate
- once those fields change again, a new candidate is emitted normally
- for `planning` candidates, the inbox keeps a single latest slot per agent/title/task_type/scope; when a newer equivalent planning candidate is written, the older inbox file is pruned
- `INDEX/heartbeat-ledger.json` records the latest emitted candidate metadata plus the latest skip metadata per agent, so heartbeat dedupe stays auditable
- the ledger also keeps `skip_streak` and `same_strategy_streak`, so a runtime heartbeat can surface repeated skip or strategy stagnation as an active alert
- inspection now evaluates each agent as `ok / warning / critical`, with strategy-specific thresholds and an explicit remediation hint
- `doctor_heartbeat_health.py` can turn that evaluation into a machine-friendly health gate with non-zero exit codes for warning or critical states
- if you need a quick audit view, run `python3 scripts/inspect_heartbeat_ledger.py --root /path/to/SELF-IMPROVE --verbose`

## Environment

- `SELF_IMPROVING_XT_HOME`: optional override that points to this repo.
- If not set, local development can auto-detect a sibling `self-improving-xt` directory.

## Why This Split

- `proactive-core-specialized` stays a thin runtime shell.
- schema, scoring, and strategy text stay in one place.
- future Qdrant or OpenClaw hooks can reuse the same capture script.
