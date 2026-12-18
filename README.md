# TraceScope

[简体中文](README.zh-CN.md) · [Agent instructions](SKILL.md) · [Field guide](references/playbook.md) · [Examples](examples/)

## Where did the ten seconds go?

When several operations overlap, adding span durations exaggerates latency. Read one run on a shared clock, compare it with another, and find a testable bottleneck.

![The direct children run for 7 s and 6 s, overlapping by 4 s. Two reads are nested inside the first child. Together the direct children cover 9 s. The uncovered second might be waiting or uninstrumented work.](docs/preview.svg)

The direct children run for 7 s and 6 s, overlapping by 4 s. Two reads are nested inside the first child. Together the direct children cover 9 s. The uncovered second might be waiting or uninstrumented work.

## Try it without Python

**In your browser** · [Download ZIP](https://github.com/penghuihou8-afk/tracescope/archive/refs/heads/main.zip) and open `lab.html`. Load a normalized span array. Filter by depth or errors. The full parent timing stays fixed while you filter. All examples are synthetic. Use Print report to save a PDF.

**With an agent** · Install the skill with the optional [Skills CLI](https://github.com/vercel-labs/skills) or use the manual path below.

```sh
npx skills add penghuihou8-afk/tracescope
```

Try this prompt in Codex. In Claude Code, use `/tracescope` with the same request.

> $tracescope Explain this trace in plain English. Show the overlap, error recovery and one latency experiment that preserves output quality.

<details><summary>Manual installation, updates and removal</summary>

Copy the extracted folder containing SKILL.md to one of these project paths. Rename the folder exactly as shown. Keep scripts and references together.

| Client | Project folder |
| --- | --- |
| Codex | `.agents/skills/tracescope/` |
| Claude Code | `.claude/skills/tracescope/` |

Start a fresh session. Check the skill appears and try the sample question. For updates compare your edits before replacing this one folder. To uninstall move that folder out of the discovery path. Other clients may require different paths.

</details>

## Choose a workflow

| Task | What you get |
| --- | --- |
| One slow run | Read wall time, active branches, repeated coverage and self time. |
| Two versions | Compare wall time and aggregate self time by operation name. |
| Usage review | Follow explicit retries and sum reported token counters. Flat pricing is optional. |

## Reproduce the analysis

For exact calculations use Python 3.9+ from the project root. Choose fresh output paths.

```sh
python3 scripts/analyze.py --demo --html report.html --json report.json
python3 scripts/analyze.py examples/run.json --before examples/baseline.csv --html comparison.html
python3 scripts/analyze.py examples/agent.jsonl --anonymous --rates 1 2 --json usage.json
python3 -B -m unittest -v
```

The browser and the script work locally. The agent can explain a small case directly in chat. The local CLI accepts files up to 32 MB each. The browser accepts text up to 2 MB and includes a resettable sample.

## Limitations and privacy

Canonical CSV, JSONL and JSON use millisecond timestamps. One OTLP JSON trace is supported for timings and errors. The sample rates above are fictional USD per million tokens. Check for parent counters before pricing. Nesting alone cannot prove a critical path.

Use redacted inputs. Your agent may transmit context under its own data policy. Review local outputs before sharing. Client installation paths are documented for manual verification.

[Evaluation cases](docs/evaluation.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changes](CHANGELOG.md)
