---
name: self-improving-xt
description: Capture, audit, and maintain SELF-IMPROVE strategy records for proactive OpenClaw workspaces. Use when turning heartbeat or handoff outcomes into strategy candidates, promoting patterns, rebuilding the strategy index, or checking heartbeat-ledger health in this repo.
---

# Self Improving XT

Operate `SELF-IMPROVE/` as a controlled strategy pool, not as unconstrained self-modification. Capture evidence first, then consolidate, promote, and audit it.

## Workflow

1. Ground the repo
- Work from the `self-improving-xt` repository root.
- Read `README.md` and `references/maintenance.md` before changing capture, promotion, or ledger logic.
- Inspect `git status` before edits.

2. Capture and promotion logic
- Keep the fixed layout: `INBOX/`, `PATTERNS/`, `PROMOTED/`, `INDEX/`.
- Preserve the rule that heartbeat and handoff evidence land as candidates before any promotion.
- Keep `planning` noisier paths gated more conservatively than routing and handoff evidence.

3. Validate
- Run `python3 -m py_compile scripts/*.py`.
- Run the relevant command against a writable `SELF-IMPROVE` root or proactive workspace.
- If ledger logic changed, verify both inspection and doctor entry points.

4. Safety boundaries
- Do not auto-edit persona files or long-term truth files.
- Do not let one transcript directly become a promoted strategy without thresholds.
- Do not remove audit metadata like score, evidence count, or producer/consumer tags without updating docs.

## Commands

- Capture a heartbeat candidate:
  `python3 scripts/capture_proactive_heartbeat.py --workspace-root ~/.openclaw/workspace --agent main`
- Capture a handoff candidate:
  `python3 scripts/capture_subagent_handoff.py --workspace-root ~/.openclaw/workspace --source-agent main --target-agent dev-expert-arch --task-type dev_design --task "review module boundaries" --outcome success --summary "arch agent clarified module seams" --recommendation "route boundary questions to dev-expert-arch first"`
- Promote and aggregate:
  `python3 scripts/promote_strategy.py --root ~/.openclaw/workspace/SELF-IMPROVE`
- Rebuild the catalog:
  `python3 scripts/build_strategy_index.py --root ~/.openclaw/workspace/SELF-IMPROVE`
- Inspect ledger:
  `python3 scripts/inspect_heartbeat_ledger.py --root ~/.openclaw/workspace/SELF-IMPROVE --limit 5 --verbose`
- Run doctor:
  `python3 scripts/doctor_heartbeat_health.py --root ~/.openclaw/workspace/SELF-IMPROVE --alerts-only --fail-on warning`

## References

- Use `references/maintenance.md` for the file map and validation sequence.
