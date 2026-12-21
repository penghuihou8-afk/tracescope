# Agent Trace

Turn an agent trace into an offline report. Find slow calls, check for duplicate token counts, and compare latency across releases.

[简体中文](README.zh-CN.md) · [Sample report](https://github.com/penghuihou8-afk/agent-trace/raw/refs/heads/main/examples/report.html) · [Install](docs/install.md) · [Data sources](examples/public/README.md)

A weather lookup took **4.08 seconds**. Add up the 12 spans and you get **24.22 seconds**. Each parent already includes the time its children took. Select `Step 2` in the waterfall and you’ll see that a model call accounts for almost all of its 2.85 seconds. The weather tool itself took 0.078 milliseconds.

[![Weather trace with Step 2 selected. It accounts for 69.9% of elapsed time.](docs/report.jpg)](https://github.com/penghuihou8-afk/agent-trace/raw/refs/heads/main/examples/report.html)

Save [report.html](https://github.com/penghuihou8-afk/agent-trace/raw/refs/heads/main/examples/report.html) locally, open it in a browser and select **EN**. Switch between the two weather runs. Under **Usage & cost**, the agent, model wrapper and completion each recorded the same usage. Adding every counter gives 9,840 tokens. Keeping the deepest counters gives **3,280**.

## When to use it

| Question | Where to look |
| --- | --- |
| Should I speed up retrieval or generation first? | Select a span and simulate a 30% reduction. A parallel branch can absorb the entire gain. |
| Why did usage triple after an SDK change? | Check parent counters against their descendants. Enter unit prices to estimate cost on consistent counters. |
| Did the agent retry the same tool five times? | Inspect failures, linked retries and repeated calls separately. Jump to the matching span. |
| The mean went down. Why are users still waiting? | Compare median and P95 latency, inspect slow runs and check coverage for outcomes and usage. |

<details>
<summary>Compare 1,400 public runs</summary>

[![Latency distributions, runs with errors and output tokens by model for MBPP and NL2Bash.](docs/compare.jpg)](https://github.com/penghuihou8-afk/agent-trace/raw/refs/heads/main/examples/report.html)

The Compare tab uses a separate public dataset. Two Qwen3 models each ran the same 700 tasks. Answer scores are unavailable, so success stays blank. An agent can recover from a tool error. Execution environments can differ, which limits comparisons between models.

</details>

## Inputs

Supply one file or a folder with one run per file. Optionally supply a baseline. Supported formats are JSON, JSONL, NDJSON, CSV and single-trace OTLP JSON.

Each span needs a unique string `id` and two timestamps in milliseconds, `startMs` and `endMs`. Include `name` and `parentId` to reconstruct the call tree. Optional fields capture status, token usage, explicit dependencies (`dependsOn`), retries (`retryOf`) and a run-level success label. See the [input contract and calculations](references/playbook.md).

## Run a review

```sh
npx skills add penghuihou8-afk/agent-trace
```

[Install the skill](docs/install.md) and give your agent the trace paths and a question.

> Use $agent-trace to compare traces/v2 against traces/v1. Did P95 change? Show me the slowest run in v2 and the first call worth investigating. Include the report and CSVs.

Or run the analyzer directly from the project root with Python 3.9+. Choose a fresh output directory.

```sh
python3 scripts/analyze.py examples/agent.jsonl --before examples/baseline.csv --out local/review
```

Try the [parallel retrieval example](https://github.com/penghuihou8-afk/agent-trace/raw/refs/heads/main/examples/parallel.html) with [synthetic spans](examples/join.json). In **Simulator**, choose `Retrieve` and reduce its duration by 30%. You save zero time with fixed starts, or 1.2 seconds if generation can start as soon as retrieval finishes.

## Outputs

| File | Contents |
| --- | --- |
| `report.html` | Interactive English and Chinese report with CSV export and what-if controls |
| `metrics.json` | Span tree, counters, dependency chains, warnings and cohort statistics |
| `spans.csv` | One row per span with offset, duration, child coverage, overlap and tokens |
| `issues.csv` | Row references for failures, retries, repeated calls, counter checks and timing issues |
| `runs.csv` | Wall time, outcome, errors, usage and estimated cost per run |
| `comparison.csv` | Sample size, P50, P95, success, means and coverage by cohort |

For folders, the waterfall and span-level files cover the slowest current run. Group statistics include all runs. P95 requires 20 runs per group. Missing outcomes and costs stay blank.

Analysis runs locally. Check names, titles and timing before sharing. `--anonymous` replaces span names and the report title. [Privacy](SECURITY.md) · [Reproduce the public example](examples/public/README.md) · [Test cases](docs/evaluation.md)
