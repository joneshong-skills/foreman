---
name: foreman
description: >-
  This skill should be used when the user asks to "dispatch to agents",
  "assign work to agents", "which agent should handle this",
  "list my agents", "agent capabilities", "派任務給 agent",
  "哪個 agent 適合", "agent 清單", "工頭模式",
  mentions sub-agent dispatch, agent workforce management,
  task-to-agent matching, or agent orchestration within Claude Code.
version: 0.1.1
tools: Read, Glob, Grep, Bash
argument-hint: "<task description> or list/capabilities"
---

# Foreman — Sub-Agent Workforce Manager

The foreman knows your agent workforce. It scans available sub-agents, matches tasks
to the right agent, and orchestrates dispatch within Claude Code.

**Foreman ≠ Maestro**: Maestro dispatches across CLIs (claude/codex/gemini).
Foreman dispatches within Claude Code to sub-agents. They're complementary layers.

```
maestro (cross-CLI, heavy) ←→ foreman (within-session, light)
```

## Core Principle: Task Decomposition is an Art

> 拆解是門藝術 — 不是越細越好，也不是越粗越好。
> 大膽假設，小心求證。

- Tasks can be split into many small steps for incremental verification
- But splitting too much wastes effort and loses coherence
- Tasks too large lead to getting lost
- Find the sweet spot: each task should be independently completable and verifiable

## Quick Start

```bash
FOREMAN="python3 ~/.claude/skills/foreman/scripts/foreman.py"

# List available agents
$FOREMAN list

# Find best agent for a task
$FOREMAN match "review this code for security issues"

# Show agent details
$FOREMAN inspect code-reviewer

# Show capability matrix
$FOREMAN capabilities
```

## Workflow

### Step 1: Discover Available Agents

```bash
$FOREMAN list
```

Shows all agents from `~/.claude/agents/` (user) and `.claude/agents/` (project).

### Step 2: Match Task to Agent

```bash
$FOREMAN match "description of the task" --json
```

Returns ranked matches with scores. The matching considers keyword overlap between
the task description and each agent's description field.

> Note: The matcher does not filter stopwords (e.g., "for", "and", "the"). When scores
> are close or the workforce has 5+ agents, inspect the top candidates manually.

### Step 3: Dispatch

After finding the best agent, dispatch using Claude Code's native Task tool:

```
"use the {agent-name} agent to {task description}"
```

Claude Code will:
1. Load the agent's Markdown file
2. Apply model, tool, and permission constraints
3. Run the agent in an isolated context window
4. Return results to the main conversation

### Step 4: Review Results

The agent's output appears in the conversation. Verify:
- Output quality meets expectations
- Agent stayed within its constraints (read-only, tool access)
- Results are actionable

## Multi-Agent Dispatch

For tasks needing multiple agents, dispatch sequentially or describe the workflow:

```
Sequential: "First use code-reviewer to review, then use security-scanner to audit"
Parallel: Launch multiple Task tool calls simultaneously
Pipeline: Chain results — agent A's output becomes agent B's input
```

## Decision: Agent vs CLI

When to use foreman (sub-agent) vs maestro (CLI):

| Signal | Use Foreman (Agent) | Use Maestro (CLI) |
|--------|--------------------|--------------------|
| Read-only analysis | Yes (fast, cheap) | Overkill |
| Needs Codex sandbox | No | Yes |
| Needs Gemini 1M context | No | Yes |
| Quick specialist task | Yes | Overkill |
| Multi-phase with different CLIs | No | Yes |
| Budget-sensitive, agent exists | Yes (no CLI startup cost) | No |

**Rule of thumb**: If a matching agent exists and the task doesn't need cross-CLI
capabilities, use the agent. It's faster and cheaper.

## Creating New Agents

When no existing agent matches a task, create one:

```
/create-sub-agent <name>
```

Or suggest to the user that a new specialized agent would help for recurring tasks.

## Integration with Maestro

Maestro can delegate to foreman for lightweight steps in a pipeline:

```
Pipeline: Build feature
  Phase 1: Claude -p (plan)          → cli_dispatch (needs full reasoning)
  Phase 2: Codex -p (implement)      → cli_dispatch (needs sandbox)
  Phase 3: code-reviewer agent       → agent_dispatch via foreman (read-only, fast)
```

This hybrid approach uses heavy CLI dispatch for heavy work and lightweight
agent dispatch for specialist tasks.

## Important Notes

- Foreman ONLY manages agents within Claude Code. It cannot dispatch to Codex or Gemini.
- Agent matching is heuristic-based (keyword overlap). For ambiguous matches, inspect
  the top candidates and choose manually.
- Sub-agents run in isolated context windows — they cannot see the main conversation.
  Pass all needed context in the task description.
- Sub-agents cannot nest (no agent calling another agent). If you need multi-layer
  orchestration, use maestro + foreman together.

## Continuous Improvement

After every invocation:
1. **Reflect** — Did the right agent get matched? Was the dispatch effective?
2. **Record** — Append lessons to `lessons.md`
3. **Refine** — Update SKILL.md when patterns recur (2+ times)
