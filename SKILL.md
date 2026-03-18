---
name: self-improving-xt
description: Controlled strategy-improvement skill for proactive-agent and OpenClaw style workspaces. Use when Codex needs to capture reusable strategy candidates from task outcomes, organize them into a SELF-IMPROVE pool, promote stable patterns with explicit score/evidence thresholds, or maintain auditable retrieval/routing/compaction/anti-pattern strategy docs without directly editing core memory or persona files.
---

# Self Improving Xt

Operate self-improving as an audited strategy layer, not as an unconstrained self-modifying agent. Write reusable strategy artifacts into `SELF-IMPROVE/` and keep long-term memory, persona, and core safety files unchanged unless a separate promotion process explicitly asks for them.

## Workflow

1. Ground the workspace
- Locate the target `SELF-IMPROVE` root or create it on demand.
- Keep the pool layout fixed: `INBOX/`, `PATTERNS/`, `PROMOTED/`, `INDEX/`.
- Treat `producer_agent` as metadata only. Organize storage by strategy kind and applicability, not by fixed agent folders.

2. Capture a candidate
- Normalize a task outcome, heartbeat review, or subagent result into the JSON shape documented in `references/schema.md`.
- Run `scripts/extract_candidate.py --root <SELF-IMPROVE> --input <payload.json>`.
- For proactive workspaces, prefer `scripts/capture_proactive_heartbeat.py --workspace-root <workspace> --agent <agent>` so the candidate is derived from `SESSION-STATE`, `TASK-QUEUE`, and project facts with the same schema.
- For subagent collaboration, prefer `scripts/capture_subagent_handoff.py` so routing and handoff patterns are recorded with explicit source, target, task type, outcome, and recommendation fields.
- Prefer concise strategy statements that describe what to do, why it worked, and when not to use it.

3. Consolidate patterns
- Run `scripts/promote_strategy.py --root <SELF-IMPROVE>` after new candidates land.
- Let the script aggregate compatible candidates into `PATTERNS/<strategy_kind>/`.
- Keep the default thresholds unless the user gives a stronger rule:
  `pattern_threshold=0.60`, `promote_threshold=0.90`, `min_evidence=3`.

4. Rebuild the catalog
- Run `scripts/build_strategy_index.py --root <SELF-IMPROVE>` after promotion or manual edits.
- Use `INDEX/strategy-catalog.json` as the structured lookup surface for later hooks or Qdrant ingestion.

5. Respect safety boundaries
- Do not auto-edit `CORE/SOUL.md`, `CORE/MEMORY.md`, or permanent persona files.
- Do not treat a single episodic transcript as a reusable strategy until it has been summarized and scored.
- Do not auto-generate new permanent skills from candidate strategies.

## Commands

- Create a candidate from a JSON payload:
  `python3 scripts/extract_candidate.py --root /path/to/SELF-IMPROVE --input /tmp/candidate.json`
- Capture one proactive heartbeat candidate:
  `python3 scripts/capture_proactive_heartbeat.py --workspace-root ~/.openclaw/workspace --agent main`
- Capture one subagent handoff candidate:
  `python3 scripts/capture_subagent_handoff.py --workspace-root ~/.openclaw/workspace --source-agent main --target-agent dev-expert-arch --task-type dev_design --task "review module boundaries" --outcome success --summary "arch agent clarified module seams" --recommendation "route boundary questions to dev-expert-arch first"`
- Consolidate inbox candidates and promote strong patterns:
  `python3 scripts/promote_strategy.py --root /path/to/SELF-IMPROVE`
- Rebuild the JSON catalog:
  `python3 scripts/build_strategy_index.py --root /path/to/SELF-IMPROVE`
- Inspect the heartbeat dedupe ledger:
  `python3 scripts/inspect_heartbeat_ledger.py --root /path/to/SELF-IMPROVE --limit 5 --verbose`
- Run a health check over the heartbeat ledger:
  `python3 scripts/doctor_heartbeat_health.py --root /path/to/SELF-IMPROVE --alerts-only --fail-on warning`

## References

- Use `references/workflow.md` for the operational sequence and promotion policy.
- Use `references/schema.md` for the directory layout, JSON input schema, and generated markdown format.
- Use `references/proactive-integration.md` when wiring the skill into `heartbeat_runner.py` or other proactive hooks.
