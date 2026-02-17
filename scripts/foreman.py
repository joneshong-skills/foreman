#!/usr/bin/env python3
"""foreman — Sub-agent workforce manager.

Scans available Claude Code sub-agents, matches tasks to agents
by description similarity, and recommends the best agent for a task.

Usage:
    python3 foreman.py list                          # List all agents
    python3 foreman.py match "review this code"      # Find best agent
    python3 foreman.py inspect code-reviewer          # Show agent details
    python3 foreman.py capabilities                   # Show agent capability matrix

Data sources:
    - ~/.claude/agents/          (user-level agents)
    - .claude/agents/            (project-level agents)

No external dependencies — Python 3.10+ stdlib only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

# ── Agent Discovery ───────────────────────────────────────────────

AGENT_DIRS = [
    Path.home() / ".claude" / "agents",          # user-level
    Path(".claude") / "agents",                   # project-level (cwd)
]

VALID_MODELS = {"haiku", "sonnet", "opus", "inherit"}  # used by validate below

def _validate_model(model: str) -> str:
    """Return validated model or 'inherit' as fallback."""
    return model if model in VALID_MODELS else "inherit"


@dataclass
class AgentInfo:
    name: str
    path: str
    description: str
    model: str = "inherit"
    tools: list[str] = field(default_factory=list)
    permission_mode: str = "default"
    max_turns: int = 0
    skills: list[str] = field(default_factory=list)
    scope: str = "user"        # user | project
    has_write: bool = False
    has_web: bool = False


def parse_frontmatter(content: str) -> dict[str, str]:
    """Extract YAML-like frontmatter from markdown."""
    if not content.startswith("---"):
        return {}
    end = content.find("---", 3)
    if end == -1:
        return {}

    fm_text = content[3:end].strip()
    fields: dict[str, str] = {}
    current_key: str | None = None
    current_mode: str = ""  # "array", "folded", or ""
    collected: list[str] = []

    def _flush():
        nonlocal current_key, current_mode, collected
        if current_key and collected:
            if current_mode == "array":
                fields[current_key] = ",".join(collected)
            else:
                fields[current_key] = " ".join(collected)
        current_key = None
        current_mode = ""
        collected = []

    for line in fm_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        is_indented = line.startswith(" ") or line.startswith("\t")

        # Folded/literal block continuation takes priority over array detection
        # Fix: "- " lines inside folded blocks stay as folded content
        if is_indented and current_key and current_mode == "folded":
            collected.append(stripped)
            continue

        # Array item (starts with "- " and we have an active key in array mode)
        if stripped.startswith("- ") and current_key and current_mode == "array":
            collected.append(stripped[2:].strip())
            continue

        # Key-value pair
        if ":" in stripped:
            _flush()

            key, _, value = stripped.partition(":")
            key = key.strip()
            value = value.strip()

            # Handle multi-line YAML (>- or > or | or |-)
            if value in (">-", ">", "|", "|-"):
                current_key = key
                current_mode = "folded"
                collected = []
                continue

            if value:
                fields[key] = value
            else:
                current_key = key
                current_mode = "array"
                collected = []

        # Indented continuation for empty-value keys (plain scalar, not array)
        # Fix: don't assume empty-value key is always array — allow plain text
        elif is_indented and current_key:
            if current_mode == "array" and not collected:
                current_mode = "folded"  # no "- " items yet → plain text
            collected.append(stripped)

    _flush()
    return fields


def discover_agents(extra_dirs: list[Path] | None = None) -> list[AgentInfo]:
    """Scan all agent directories and parse agent files."""
    agents: list[AgentInfo] = []
    dirs = list(AGENT_DIRS)
    if extra_dirs:
        dirs.extend(extra_dirs)

    for agent_dir in dirs:
        if not agent_dir.exists():
            continue
        scope = "project" if ".claude/agents" in str(agent_dir) and not str(agent_dir).startswith(str(Path.home())) else "user"

        for md_file in sorted(agent_dir.glob("*.md")):
            try:
                content = md_file.read_text(encoding="utf-8")
                fm = parse_frontmatter(content)
                if not fm:
                    continue

                name = fm.get("name", md_file.stem)
                tools_str = fm.get("tools", "")
                tools = [t.strip() for t in tools_str.split(",") if t.strip()] if tools_str else []
                skills_str = fm.get("skills", "")
                skills = [s.strip() for s in skills_str.split(",") if s.strip()] if skills_str else []

                max_turns = 0
                if fm.get("maxTurns"):
                    try:
                        max_turns = int(fm["maxTurns"])
                    except ValueError:
                        pass

                agent = AgentInfo(
                    name=name,
                    path=str(md_file),
                    description=fm.get("description", ""),
                    model=_validate_model(fm.get("model", "inherit")),
                    tools=tools,
                    permission_mode=fm.get("permissionMode", "default"),
                    max_turns=max_turns,
                    skills=skills,
                    scope=scope,
                    has_write="Edit" in tools or "Write" in tools,
                    has_web="WebSearch" in tools or "WebFetch" in tools,
                )
                agents.append(agent)
            except Exception as exc:
                print(f"warning: skipped {md_file.name}: {exc}", file=sys.stderr)
                continue

    return agents


# ── Task-Agent Matching ───────────────────────────────────────────

def _tokenize(text: str) -> set[str]:
    """Split text into lowercase tokens, handling CJK."""
    # Latin words
    words = set(re.findall(r'[a-z]+', text.lower()))
    # CJK characters as individual tokens
    cjk = set(re.findall(r'[\u4e00-\u9fff]', text))
    return words | cjk


def match_score(task: str, agent: AgentInfo) -> float:
    """Score how well a task matches an agent's description.

    Returns 0.0-1.0 similarity score based on token overlap.
    """
    task_tokens = _tokenize(task)
    desc_tokens = _tokenize(agent.description)

    if not task_tokens or not desc_tokens:
        return 0.0

    # Jaccard-like overlap, weighted toward task coverage
    overlap = task_tokens & desc_tokens
    if not overlap:
        return 0.0

    # How much of the task is covered by the agent description
    task_coverage = len(overlap) / len(task_tokens)
    # How relevant the agent is (bidirectional)
    desc_relevance = len(overlap) / len(desc_tokens)

    # Weighted: task coverage matters more
    return 0.7 * task_coverage + 0.3 * desc_relevance


@dataclass
class MatchResult:
    agent: AgentInfo
    score: float
    reason: str


def find_matches(task: str, agents: list[AgentInfo],
                 top_n: int = 3, threshold: float = 0.05) -> list[MatchResult]:
    """Find the best-matching agents for a task description."""
    results: list[MatchResult] = []

    for agent in agents:
        score = match_score(task, agent)
        if score >= threshold:
            # Generate reason
            task_tokens = _tokenize(task)
            desc_tokens = _tokenize(agent.description)
            overlap = task_tokens & desc_tokens
            overlap_words = sorted(overlap)[:5]
            reason = f"matched: {', '.join(overlap_words)}" if overlap_words else "general match"
            results.append(MatchResult(agent=agent, score=score, reason=reason))

    results.sort(key=lambda r: r.score, reverse=True)
    return results[:top_n]


# ── CLI Commands ──────────────────────────────────────────────────

def cmd_list(args):
    """List all discovered agents."""
    agents = discover_agents()

    if not agents:
        print("No agents found.")
        print(f"  Searched: {', '.join(str(d) for d in AGENT_DIRS)}")
        return

    if args.json:
        print(json.dumps([asdict(a) for a in agents], indent=2, ensure_ascii=False))
        return

    # Table format
    print(f"{'Name':<20} {'Model':<8} {'Scope':<8} {'Tools':<30} {'Description'}")
    print("-" * 100)
    for a in agents:
        tools_str = ", ".join(a.tools[:4])
        if len(a.tools) > 4:
            tools_str += f" +{len(a.tools)-4}"
        desc = a.description[:40].replace("\n", " ")
        print(f"{a.name:<20} {a.model:<8} {a.scope:<8} {tools_str:<30} {desc}")

    print(f"\nTotal: {len(agents)} agent(s)")


def cmd_match(args):
    """Find the best agent for a task."""
    task = " ".join(args.task)
    if not task:
        print("Error: task description required", file=sys.stderr)
        sys.exit(1)

    agents = discover_agents()
    if not agents:
        print("No agents available. Create one with /create-sub-agent")
        sys.exit(1)

    matches = find_matches(task, agents, top_n=args.top)

    if args.json:
        output = [{
            "name": m.agent.name,
            "score": round(m.score, 3),
            "model": m.agent.model,
            "reason": m.reason,
            "path": m.agent.path,
        } for m in matches]
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return

    if not matches:
        print(f"No matching agent found for: {task}")
        print("Consider creating a specialized agent with /create-sub-agent")
        return

    print(f"Task: {task}")
    print(f"{'Rank':<6} {'Agent':<20} {'Score':<8} {'Model':<8} {'Reason'}")
    print("-" * 70)
    for i, m in enumerate(matches, 1):
        marker = " <-- best" if i == 1 else ""
        print(f"  {i:<4} {m.agent.name:<20} {m.score:<8.3f} {m.agent.model:<8} {m.reason}{marker}")

    best = matches[0]
    print(f"\nRecommendation: use the {best.agent.name} agent")
    print(f"  Model: {best.agent.model} | Tools: {', '.join(best.agent.tools)}")
    if best.agent.skills:
        print(f"  Skills: {', '.join(best.agent.skills)}")


def cmd_inspect(args):
    """Show detailed info about a specific agent."""
    agents = discover_agents()
    agent = next((a for a in agents if a.name == args.name), None)

    if not agent:
        print(f"Agent '{args.name}' not found.", file=sys.stderr)
        available = [a.name for a in agents]
        if available:
            print(f"Available: {', '.join(available)}", file=sys.stderr)
        sys.exit(1)

    if args.json:
        print(json.dumps(asdict(agent), indent=2, ensure_ascii=False))
        return

    print(f"=== Agent: {agent.name} ===")
    print(f"Path: {agent.path}")
    print(f"Scope: {agent.scope}")
    print(f"Model: {agent.model}")
    print(f"Tools: {', '.join(agent.tools) or '(inherit all)'}")
    print(f"Permission: {agent.permission_mode}")
    print(f"Max turns: {agent.max_turns or '(default)'}")
    print(f"Skills: {', '.join(agent.skills) or '(none)'}")
    print(f"Can write: {'Yes' if agent.has_write else 'No'}")
    print(f"Web access: {'Yes' if agent.has_web else 'No'}")
    print(f"Description: {agent.description}")


def cmd_capabilities(args):
    """Show capability matrix of all agents."""
    agents = discover_agents()
    if not agents:
        print("No agents found.")
        return

    if args.json:
        caps = [{
            "name": a.name,
            "model": a.model,
            "read": bool({"Read", "Glob", "Grep"} & set(a.tools)),
            "write": a.has_write,
            "bash": "Bash" in a.tools,
            "web": a.has_web,
            "skills": a.skills,
        } for a in agents]
        print(json.dumps(caps, indent=2, ensure_ascii=False))
        return

    print(f"{'Agent':<20} {'Model':<8} {'Read':<6} {'Write':<6} {'Bash':<6} {'Web':<6} {'Skills'}")
    print("-" * 80)
    for a in agents:
        has_read = "Y" if {"Read", "Glob", "Grep"} & set(a.tools) else "-"
        has_write = "Y" if a.has_write else "-"
        has_bash = "Y" if "Bash" in a.tools else "-"
        has_web = "Y" if a.has_web else "-"
        skills = ", ".join(a.skills[:3]) or "-"
        print(f"{a.name:<20} {a.model:<8} {has_read:<6} {has_write:<6} {has_bash:<6} {has_web:<6} {skills}")


def main():
    parser = argparse.ArgumentParser(
        prog="foreman",
        description="Sub-agent workforce manager — discover, match, and recommend agents",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # list
    p_list = sub.add_parser("list", help="List all available agents")
    p_list.add_argument("--json", action="store_true")

    # match
    p_match = sub.add_parser("match", help="Find best agent for a task")
    p_match.add_argument("task", nargs="+", help="Task description")
    p_match.add_argument("--top", type=int, default=3, help="Number of results")
    p_match.add_argument("--json", action="store_true")

    # inspect
    p_inspect = sub.add_parser("inspect", help="Show agent details")
    p_inspect.add_argument("name", help="Agent name")
    p_inspect.add_argument("--json", action="store_true")

    # capabilities
    p_caps = sub.add_parser("capabilities", help="Show agent capability matrix")
    p_caps.add_argument("--json", action="store_true")

    args = parser.parse_args()
    cmds = {
        "list": cmd_list,
        "match": cmd_match,
        "inspect": cmd_inspect,
        "capabilities": cmd_capabilities,
    }
    cmds[args.command](args)


if __name__ == "__main__":
    main()
