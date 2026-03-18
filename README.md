# self-improving-xt

受控的 `SELF-IMPROVE/` 策略层工具集。

它不直接改人格文件或长期记忆真相层，而是把 heartbeat、task outcome、subagent handoff 等经验沉淀成可审计的策略文档，再通过阈值聚合、晋升和索引生成稳定的策略池。

## 目录

```text
.
├── SKILL.md
├── agents/
├── references/
├── scripts/
└── skills/
    └── self-improving-xt/
```

## 快速开始

```bash
python3 scripts/capture_proactive_heartbeat.py --workspace-root ~/.openclaw/workspace --agent main
python3 scripts/capture_subagent_handoff.py --workspace-root ~/.openclaw/workspace --source-agent main --target-agent dev-expert-arch --task-type dev_design --task "review module boundaries" --outcome success --summary "arch agent clarified module seams" --recommendation "route boundary questions to dev-expert-arch first"
python3 scripts/promote_strategy.py --root ~/.openclaw/workspace/SELF-IMPROVE
python3 scripts/build_strategy_index.py --root ~/.openclaw/workspace/SELF-IMPROVE
python3 scripts/inspect_heartbeat_ledger.py --root ~/.openclaw/workspace/SELF-IMPROVE --limit 5 --verbose
python3 scripts/doctor_heartbeat_health.py --root ~/.openclaw/workspace/SELF-IMPROVE --alerts-only --fail-on warning
```

## 设计边界

- `SELF-IMPROVE/INBOX` 只放候选，不直接视为长期真理
- `PATTERNS` 和 `PROMOTED` 必须来自显式阈值晋升
- `CORE/SOUL.md`、`CORE/MEMORY.md`、persona 文件不在自动修改范围内
- heartbeat 候选需要去重、限流和健康巡检，避免噪音淹没 routing/handoff 证据

## Codex Skill

仓库内附带可安装的 Codex skill：

- `skills/self-improving-xt`

安装方式：

```bash
python ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo hkfg2026/self-improving-xt \
  --path skills/self-improving-xt
```

安装后重启 Codex。

维护这份 skill 时，最少同步这几类内容：

- 捕获、晋升、索引、ledger doctor 流程变化时，更新 `skills/self-improving-xt/SKILL.md`
- schema、目录约定或主动集成方式变化时，更新 `skills/self-improving-xt/references/maintenance.md`
- 改完后执行：

```bash
python ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/self-improving-xt
python ~/.codex/skills/.system/skill-creator/scripts/generate_openai_yaml.py \
  skills/self-improving-xt \
  --interface default_prompt="Use \$self-improving-xt to capture, promote, audit, and maintain SELF-IMPROVE strategy records."
```
