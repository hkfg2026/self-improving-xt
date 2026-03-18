# Schema

## Directory Layout

```text
SELF-IMPROVE/
  RULES.md
  INBOX/
  PATTERNS/
    routing/
    retrieval/
    compaction/
    planning/
    anti-patterns/
    handoff/
    other/
  PROMOTED/
    routing/
    retrieval/
    compaction/
    planning/
    anti-patterns/
    handoff/
    other/
  INDEX/
    strategy-catalog.json
    promotion-ledger.json
```

## JSON Input For `extract_candidate.py`

```json
{
  "title": "Project-first retrieval for architecture design",
  "producer_agent": "dev-expert-arch",
  "task_type": "dev_design",
  "strategy_kind": "retrieval",
  "scope": {
    "level": "project",
    "value": "openclaw-system"
  },
  "consumers": ["main", "tag:dev"],
  "score": 0.84,
  "summary": "Query project facts first, then session state, and only then global memory.",
  "why_it_worked": [
    "It reduced global-memory noise.",
    "It kept the design answer aligned with current project constraints."
  ],
  "anti_case": [
    "Do not skip core memory when the task is about global principles."
  ],
  "evidence": [
    "Turn finished with a focused architecture proposal."
  ]
}
```

## Proactive Heartbeat Input For `capture_proactive_heartbeat.py`

The heartbeat capture script reads these files directly:
- `AGENTS/<agent>/SESSION-STATE.md`
- `AGENTS/<agent>/TASK-QUEUE.md`
- one project fact file inferred from the agent domain

It then generates a candidate with:
- `strategy_kind`: one of `planning`, `retrieval`, `compaction`, `anti-patterns`
- `task_type`: derived from the agent role
- `scope.level/value`: derived from the mapped project or workspace fallback
- `consumers`: agent and domain tags such as `main`, `tag:dev`

## Subagent Handoff Input For `capture_subagent_handoff.py`

The handoff capture script accepts explicit CLI fields:
- `source-agent`
- `target-agent`
- `task-type`
- `task`
- `outcome`
- `summary`
- `recommendation`
- optional `project`, `score`, `root`

It then generates a candidate with:
- `strategy_kind`: `routing`, `handoff`, or `anti-patterns`
- `producer_agent`: `source-agent`
- `consumers`: `source-agent`, `target-agent`, and derived domain tags
- `scope.level/value`: project when `--project` is provided, otherwise workspace

## Required Fields

- `producer_agent`
- `task_type`
- `strategy_kind`
- `summary`

`strategy_kind` should usually be one of:
- `routing`
- `retrieval`
- `compaction`
- `planning`
- `anti-patterns`
- `handoff`
- `other`

## Generated Candidate Frontmatter

```yaml
---
candidate_id: "si_20260318_001"
created_at: "2026-03-18T10:20:11Z"
producer_agent: "dev-expert-arch"
task_type: "dev_design"
strategy_kind: "retrieval"
scope:
  level: "project"
  value: "openclaw-system"
consumers:
  - "main"
  - "dev"
score: 0.84
status: "candidate"
evidence_count: 1
---
```

## Generated Pattern Frontmatter

```yaml
---
pattern_id: "pattern_retrieval_dev_design_project_project-first-retrieval"
strategy_kind: "retrieval"
task_type: "dev_design"
producer_agent: "system"
scope:
  level: "project"
  value: "openclaw-system"
consumers:
  - "dev"
  - "main"
average_score: 0.88
score: 0.88
status: "pattern"
evidence_count: 3
source_candidates:
  - "si_20260318_001"
  - "si_20260319_004"
---
```

## Generated Catalog Entry

```json
{
  "id": "pattern_retrieval_dev_design_project_project-first-retrieval",
  "status": "pattern",
  "path": "PATTERNS/retrieval/dev_design--project--project-first-retrieval-for-architecture-design.md",
  "strategy_kind": "retrieval",
  "task_type": "dev_design",
  "scope_level": "project",
  "scope_value": "openclaw-system",
  "consumers": ["dev", "main"],
  "score": 0.88,
  "evidence_count": 3
}
```
