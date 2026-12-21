# Reproducing the [public report](../report.html)

The report combines two independent datasets in separate views. These are recorded benchmark executions. The two weather lookups do not contribute to the model comparison.

## Waterfall, usage, diagnostics and simulation

[Kshitij Thakkar · SMOLTRACE](https://huggingface.co/datasets/kshitijthakkar/smoltrace-traces-20260424_105907/tree/13f91e20f73405773f09ecc044e83f7220997964) provides two weather-agent runs. The dataset card lists [AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.html). The report retains operation names, relative intervals, hierarchy, status and usage statistics. It discards raw IDs and request and response content.

Both runs are included, longest first. Timestamps use the first span as the origin. The adapter reads `llm.token_count.prompt` and `llm.token_count.completion`. On Trace 01, the two completion records report 1,581 + 19 and 1,653 + 27 tokens. Both the model wrapper and the agent include these counts. Retaining one layer gives 3,280 tokens. No price is assumed. No dependency edges are inferred.

## Compare

[AgentTrace · Oleksii Paharskyi and Heorhii Haina](https://huggingface.co/datasets/pagarsky/agent-trace/tree/4b05b2f00eea267a5bb4d841c228059d1bf9ac0c/datasets) supplies four raw JSONL files. See the [collection code](https://github.com/pagarsky/agent-trace), [citation](AgentTrace-CITATION.cff) and [Apache-2.0 terms](AgentTrace-LICENSE.txt). The authors flag additional upstream terms for MBPP and NL2Bash/InterCode.

| Task | Model | N | P50 (s) | P95 (s) | Runs with tool errors | Output counts available |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| MBPP | Qwen3-0.6B | 500 | 30.79 | 162.57 | 62 | 500 |
| MBPP | Qwen3-1.7B | 500 | 102.44 | 1,418.51 | 131 | 498 |
| NL2Bash | Qwen3-0.6B | 200 | 15.97 | 49.11 | 110 | 199 |
| NL2Bash | Qwen3-1.7B | 200 | 78.70 | 439.58 | 97 | 199 |

The [adapter](../../scripts/public_case.py) checks unique task IDs and matches prompt hashes within each task family across models. It retains all 700 pairs. Wall time comes from `total_duration_ms`. A run enters the tool-error column once if any tool has a nonzero exit code. Token sums use available LLM steps. Four runs without steps have missing usage. No per-step duration, task success, retry count or monetary cost is inferred. Hardware, dates and generation settings can differ. These observations cannot isolate a model effect.

## Build locally

1. Download `data/train-00000-of-00001.parquet` from the pinned SMOLTRACE revision above and save it as `smol.parquet`.
2. Download all four `mbpp_*.jsonl` and `nl2bash_*.jsonl` files from the pinned AgentTrace directory into the same flat folder. Keep their filenames. The script verifies all five SHA-256 hashes before reading records.
3. In an environment with DuckDB for Python (tested with 2.0.1), run from the project root. Only the Parquet adapter uses DuckDB.

```sh
python3 scripts/public_case.py /path/to/raw --out local/public
```

Open `local/public/report.html`. The span and issue CSVs cover Trace 01. To export Trace 02, select it in the report and export spans. The JSON includes both weather traces. The runs and comparison CSVs contain the four AgentTrace groups. The HTML is self-contained and opens in Chinese with an English switch.

Only derived telemetry appears in the example. Source terms above refer to their respective data. Original prompts, reasoning text, tool payloads and raw dataset files are excluded. The other fixtures under `examples/` are synthetic and independent of this report.
