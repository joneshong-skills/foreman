<h1 align="center">Foreman</h1>

<p align="center">
  <a href="README.md"><kbd><strong>English</strong></kbd></a>
  <a href="README.zh.md"><kbd>繁體中文</kbd></a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/joneshong-skills/foreman/main/logo.png" alt="Foreman Logo" width="200"/>
</p>

<p align="center">
  <a href="https://github.com/joneshong-skills/foreman">
    <img alt="GitHub" src="https://img.shields.io/github/stars/joneshong-skills/foreman?style=social">
  </a>
  <a href="https://deepwiki.com/joneshong-skills/foreman">
    <img alt="DeepWiki" src="https://img.shields.io/badge/DeepWiki-docs-blue">
  </a>
  <a href="https://github.com/joneshong-skills/foreman/blob/main/LICENSE">
    <img alt="License" src="https://img.shields.io/badge/license-MIT-green.svg">
  </a>
</p>

<p align="center">
  <strong>Sub-agent workforce manager for Claude Code</strong>
</p>

<p align="center">
  Scans available sub-agents, matches tasks to the right agent, and orchestrates dispatch
  within Claude Code. The lightweight counterpart to Maestro's cross-CLI orchestration.
</p>

## Features

- **Agent Discovery** -- Scans `~/.claude/agents/` and `.claude/agents/` to inventory your workforce
- **Smart Matching** -- Ranks agents against task descriptions using keyword-overlap scoring
- **Capability Matrix** -- View all agents and their tool/model/permission configurations at a glance
- **Maestro Integration** -- Acts as the lightweight dispatch layer inside Maestro pipelines for read-only tasks
- **Task Decomposition Guidance** -- Helps find the sweet spot between too-fine and too-coarse task splitting
- **Agent vs CLI Decision Support** -- Clear decision table for when to use an agent vs spinning up a full CLI

## Usage

Trigger phrases: "dispatch to agents", "assign work to agents", "which agent should handle this", "list my agents", "agent capabilities"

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

1. **Discover** -- Run `$FOREMAN list` to see all available sub-agents
2. **Match** -- Run `$FOREMAN match "task description" --json` to get ranked agent matches
3. **Dispatch** -- Tell Claude Code: "use the {agent-name} agent to {task description}"
4. **Review** -- Verify the agent's output quality and constraint adherence

## Integration

| Skill | Relationship |
|-------|-------------|
| **maestro** | Maestro delegates lightweight steps to foreman; foreman handles within-session dispatch |
| **create-sub-agent** | When no agent matches a task, use create-sub-agent to build one |
| **team-tasks** | Foreman can dispatch agents as part of team-tasks coordination |

## Installation

Clone this repository into your Claude skills directory:

```bash
git clone https://github.com/joneshong-skills/foreman.git ~/.claude/skills/foreman
```

Prerequisites:
- Python 3.10+
- At least one sub-agent configured in `~/.claude/agents/` or `.claude/agents/`

## License

MIT
