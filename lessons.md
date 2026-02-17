# Foreman — Lessons Learned

### 2026-02-18 — Live test: foreman match → code-reviewer agent → bug fixes
- **Friction**: `parse_frontmatter()` had two real bugs discovered by the code-reviewer agent:
  1. Folded block (`>-`) content was hijacked when a line started with `"- "` — the array check ran before the folded continuation check, corrupting multi-line descriptions containing bullet points.
  2. Empty-value keys (e.g., `description:` with no inline value) always assumed array mode, silently dropping plain-text continuations that didn't start with `"- "`.
- **Fix**:
  1. Reordered checks: folded continuation now takes priority over array item detection.
  2. Added `elif` fallback: indented lines under an empty-value key auto-switch from array to folded mode when no `"- "` items have been collected.
  3. Also fixed: silent `except Exception: continue` → now prints warning to stderr; wired up `VALID_MODELS` via `_validate_model()`.
- **Rule**: In a hand-rolled YAML parser, folded/literal block continuation must ALWAYS be checked before array item detection. Order of checks matters — the more specific/restricted mode (folded) should take priority over the greedy pattern (`"- "` prefix).

### 2026-02-18 — Agent dispatch latency and token cost
- **Observation**: code-reviewer agent consumed 42,948 tokens across 8 tool calls for a single 410-line Python file. Review quality was high (found genuine bugs, not just style nits).
- **Rule**: sonnet model is the sweet spot for code review — thorough enough to find real logic bugs, fast enough for interactive use. Reserve opus for security audits or architecture reviews where missing a subtle issue is costly.

### 2026-02-18 — Match score calibration
- **Observation**: "review foreman.py for bugs and security issues" scored 0.396 (matched: review, security, for, and). The stopwords "for" and "and" inflated the match. A pure content query like "review this code" scored 0.735 (matched: code, review, this — "this" is also a stopword).
- **Rule**: Current keyword-overlap scoring works but is noisy. A minimal stopword list would improve precision. Not urgent with only 1 agent, but will matter when the workforce grows to 5+ agents with overlapping descriptions.
