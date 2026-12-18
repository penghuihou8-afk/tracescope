# TraceScope

[简体中文](README.zh-CN.md) · [Skill](SKILL.md) · [Examples](examples/)

TraceScope puts model calls, tool calls and retries on one timeline so you can see how long an agent run took from start to finish.

The five spans in [run.json](examples/run.json) add up to **28.8 seconds**. The user waited **10 seconds**.

![Document search runs from 0 to 7 seconds and the model runs from 3 to 9. Both reads happen inside the search.](docs/preview.svg)

Search took 7 seconds and the model took 6. They ran together for 4 seconds, so the two branches covered **9 seconds**. Search already includes the failed read and its retry.

No child span covers the last second. The trace alone can't tell us whether the agent was waiting or doing work we didn't instrument.

## Explore the trace

[Download the project](https://github.com/penghuihou8-afk/tracescope/archive/refs/heads/main.zip), unzip it and open `lab.html`. Set **Depth** to **Roots + one level** to see the two branches. Switch back to **All levels** to inspect the retry.

## Install the skill

```sh
npx skills add penghuihou8-afk/tracescope
```

Attach a redacted trace to a Codex session and try this prompt.

> $tracescope Which two operations took the longest? How much did they overlap? Did the failed read recover?

## Compare runs

Run this from the repository root with Python 3.9+, then open `comparison.html`.

```sh
python3 scripts/analyze.py examples/run.json --before examples/baseline.csv --html comparison.html
```

The [baseline](examples/baseline.csv) took 12.5 seconds, so the new run finished 2.5 seconds sooner. The baseline lacks separate read spans. That change in instrumentation alone can make search appear to spend less time on its own work.

The script reads JSON, [JSONL](examples/agent.jsonl), CSV and a single trace in OTLP JSON. The first three use millisecond timestamps and the fields in [run.json](examples/run.json). The browser takes a JSON array in that format.

[Manual install](docs/install.md) · [Method](references/playbook.md) · [Evaluation](docs/evaluation.md) · [Contributing](CONTRIBUTING.md)
