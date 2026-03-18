# Workflow

Use this skill to maintain a controlled strategy pool under `SELF-IMPROVE/`.

## Sequence

1. Capture a task outcome as JSON.
2. Write one candidate markdown file into `INBOX/`.
3. Consolidate compatible candidates into `PATTERNS/`.
4. Promote only high-confidence patterns into `PROMOTED/`.
5. Rebuild `INDEX/strategy-catalog.json`.

## Capture Guidelines

- Capture reusable process knowledge, not raw transcripts.
- Keep summaries short and imperative.
- Record boundaries in `anti_case` so the strategy stays scoped.
- Use `consumers` for dynamic consumers such as `main`, `tag:dev`, or `global`.
- Use `scope.level` and `scope.value` to define where the strategy applies.

## Default Promotion Policy

- `score < 0.60`: keep as low-confidence candidate only.
- `0.60 <= score < 0.90`: aggregate into a pattern when compatible.
- `score >= 0.90` and `evidence_count >= 3`: allow promotion into `PROMOTED/`.

## Kind-Specific Guardrails

- `planning` can use stricter thresholds than routing or handoff when the runtime wants to suppress heartbeat noise.
- In the current proactive-core integration, maintenance raises `planning` to roughly `pattern>=0.75`, `promote>=0.96`, `evidence>=4`.
- `routing` and `handoff` keep the default thresholds unless a workspace adds stronger overrides.

The scripts keep the inbox files as audit artifacts. Promotion does not delete historical evidence.

## Recommended Hook Points

- `afterTurn`: capture reusable retrieval, planning, or anti-pattern candidates.
- `onSubagentEnded`: capture routing, handoff, and specialist-selection candidates.
- heartbeat review: capture compaction, prioritization, and next-step strategies.

For proactive heartbeat integration, use `scripts/capture_proactive_heartbeat.py` instead of hand-building payload JSON. The script reads the workspace state directly and emits one audited candidate into `SELF-IMPROVE/INBOX/`.

For specialist collaboration, use `scripts/capture_subagent_handoff.py` at the moment a subagent returns a result. This keeps routing and handoff evidence separate from generic heartbeat planning evidence.

## Safety Rules

- Never modify persona or long-term truth files as part of this skill.
- Never infer promotion from a single successful turn when the task is high-risk.
- Rebuild the catalog after any manual edits inside `PATTERNS/` or `PROMOTED/`.
