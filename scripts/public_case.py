"""Produce the public report from pinned local data. Only the Parquet adapter needs DuckDB."""

import argparse
import hashlib
import json
from pathlib import Path
from analyze import analyze, check, save, summary

FILES = {
    "mbpp_0_6B_20260328T133144Z.jsonl": "eec90a6ceae030b4119d760bcf28a59058b25b1b9e54a2adb841fe8afdedda19",
    "mbpp_1_7B_20260403T211347Z.jsonl": "43f3b82675c0d680cc4d2d1e9689da421a70597eb45ade928eb0f77c800652fc",
    "nl2bash_0_6B_20260328T133144Z.jsonl": "15ce46f5ad2a26de02f86c030bb1c9e174f65cdfedcb1490e642ac5c6ba519e6",
    "nl2bash_1_7B_20260403T211347Z.jsonl": "250313ae096b0bb8c1986b6f571b68f4ff7617a12026db20214ad84188d12ae5",
    "smol.parquet": "8a9786e6759d6e11f2c8686ed8558e7d59a1379483f2d0eb041c86128e142151",
}


def groups(path):
    cohorts = []
    pairs = {}
    for file in list(FILES)[:-1]:
        task = "MBPP" if file.startswith("mbpp") else "NL2Bash"
        size = "0.6B" if "0_6B" in file else "1.7B"
        tasks = {}
        with (path / file).open(encoding="utf-8") as f:
            for raw in f:
                x = json.loads(raw)
                key = x["metadata"]["task_id"]
                check(key not in tasks, "Duplicate task")
                tasks[key] = dict(
                    run=key,
                    ms=x["total_duration_ms"],
                    success=None,
                    errors=sum(s["exit_code"] != 0 for s in x["spans"]),
                    retries=None,
                    input=sum(s["input_tokens"] for s in x["llm_steps"])
                    if x["llm_steps"]
                    else None,
                    output=sum(s["output_tokens"] for s in x["llm_steps"])
                    if x["llm_steps"]
                    else None,
                    usd=None,
                )
                digest = hashlib.sha256(x["prompt"].encode()).digest()
                check(
                    pairs.setdefault((task, key), digest) == digest,
                    "Task changed across models",
                )
        rows = [tasks[k] for k in sorted(tasks)]
        cohorts.append(
            dict(label=f"{task} · Qwen3-{size}", stats=summary(rows), runs=rows)
        )
    check(
        len(pairs) == 700 and sum(c["stats"]["n"] for c in cohorts) == 1400,
        "Unpaired tasks",
    )
    return cohorts


def weather(path):
    import duckdb

    results = []
    for (src,) in duckdb.sql(
        "SELECT spans FROM read_parquet(?)", params=[str(path / "smol.parquet")]
    ).fetchall():
        base = min(x["start_time"] for x in src)
        spans = []
        for x in sorted(src, key=lambda s: s["start_time"]):
            kind = {
                "test_evaluation": "agent",
                "ToolCallingAgent.run": "agent",
                "Step 1": "step",
                "Step 2": "step",
                "WeatherTool": "tool",
                "FinalAnswerTool": "tool",
                "LiteLLMModel.generate": "model",
                "completion": "model",
                "openai.chat.completion": "model",
            }[x["name"]]
            item = dict(
                id=x["span_id"],
                parentId=x["parent_span_id"],
                name=x["name"],
                kind=kind,
                status=x["status"]["code"],
                startMs=(x["start_time"] - base) / 1e6,
                endMs=(x["end_time"] - base) / 1e6,
            )
            for attr, key in [
                ("prompt", "inputTokens"),
                ("completion", "outputTokens"),
            ]:
                count = x["attributes"].get("llm.token_count." + attr)
                if count is not None:
                    item[key] = int(count)
            spans.append(item)
        results.append(analyze(spans))
    check(len(results) == 2, "Expected two traces")
    return sorted(results, key=lambda r: -r["wall_ms"])


def build(path):
    for name, sha in FILES.items():
        check(
            hashlib.sha256((path / name).read_bytes()).hexdigest() == sha,
            "Unexpected revision: " + name,
        )
    runs = weather(path)
    return dict(
        runs[0],
        groups=groups(path),
        public=True,
        source="SMOLTRACE",
        title="Weather agent",
        lang="zh",
        alternate=runs[1],
        run=1,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    save(args.out, build(args.raw))
