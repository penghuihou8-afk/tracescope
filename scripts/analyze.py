#!/usr/bin/env python3
"""Analyze one trace or compare two folders of runs. No network access."""

import argparse
import csv
import math
from statistics import mean
import json
from collections import Counter, defaultdict
from io import StringIO
from pathlib import Path


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    p = Path(path)
    check(p.is_file() and p.stat().st_size <= 32_000_000, "Expected a file up to 32 MB")
    return p.read_text(encoding="utf-8-sig")


def load(path):
    return json.loads(
        read(path), parse_constant=lambda s: check(False, "Nonfinite JSON number")
    )


def number(value):
    check(not isinstance(value, bool), "Expected a number")
    n = float(value)
    check(math.isfinite(n), "Expected a finite number")
    return n


def configure(p):
    p.add_argument(
        "--rates",
        nargs=2,
        type=float,
        metavar=("INPUT", "OUTPUT"),
        help="Uniform USD per million reported input and output tokens",
    )
    p.add_argument("--before", help="Compare against a baseline trace")
    p.add_argument(
        "--anonymous", action="store_true", help="Use local aliases for span names"
    )


def sample():
    return [
        dict(id=i, parentId=parent, name=name, startMs=s, endMs=e, status=status)
        for i, parent, name, s, e, status in [
            ("r", None, "Plan", 0, 10000, "ok"),
            ("a", "r", "Find documents", 0, 7000, "ok"),
            ("b", "r", "Call model", 3000, 9000, "ok"),
            ("c", "a", "Read", 200, 1400, "error"),
            ("d", "a", "Read", 1700, 6300, "ok"),
        ]
    ]


FAILED = {"failed", "error", "failure", "timeout", "cancelled", "canceled"}
OK = {"ok", "success", "succeeded", "completed"}


def normalize(data):
    if isinstance(data, dict) and "resourceSpans" in data:
        raw = [
            x
            for resource in data["resourceSpans"]
            for scope in resource["scopeSpans"]
            for x in scope["spans"]
        ]
        check(len({x["traceId"] for x in raw}) == 1, "Export one OTLP trace per file")
        origin = min(int(x["startTimeUnixNano"]) for x in raw)
        out = []
        for x in raw:
            code = str(x.get("status", {}).get("code"))
            status = (
                "error"
                if code in ("2", "STATUS_CODE_ERROR")
                else "ok"
                if code in ("1", "STATUS_CODE_OK")
                else "unknown"
            )
            item = dict(
                id=x["spanId"],
                parentId=x.get("parentSpanId"),
                name=x["name"],
                startMs=(int(x["startTimeUnixNano"]) - origin) / 1e6,
                endMs=(int(x["endTimeUnixNano"]) - origin) / 1e6,
                status=status,
            )
            for a in x.get("attributes", []):
                k = {
                    "gen_ai.usage.input_tokens": "inputTokens",
                    "gen_ai.usage.output_tokens": "outputTokens",
                }.get(a["key"])
                if k and "intValue" in a["value"]:
                    item[k] = int(a["value"]["intValue"])
            out.append(item)
        return out
    return data.get("spans") if isinstance(data, dict) else data


def intervals(start, end, children):
    cursor = start
    gaps = []
    total = 0
    for a, b in sorted(children):
        a, b = max(start, a), min(end, b)
        if a >= b:
            continue
        if a > cursor:
            gaps.append([cursor, a])
        cursor = max(cursor, b)
        total += b - a
    if cursor < end:
        gaps.append([cursor, end])
    own = sum(b - a for a, b in gaps)
    return own, total - (end - start - own), gaps


def analyze(data, labels=None):
    raw = normalize(data)
    check(isinstance(raw, list) and 0 < len(raw) <= 20000, "Expected 1–20000 spans")
    check(
        len({x.get("traceId") for x in raw if isinstance(x, dict) and x.get("traceId")})
        <= 1,
        "One trace per file",
    )
    ids = {}
    children = defaultdict(list)
    warnings = []
    issues = []
    for i, x in enumerate(raw):
        check(isinstance(x, dict), "Expected span object")
        key = x.get("id")
        check(
            isinstance(key, str) and key.strip() and key not in ids,
            "Missing or duplicate ID",
        )
        parent = x.get("parentId")
        if parent == "":
            parent = None
        check(parent is None or isinstance(parent, str), "Expected parent ID")
        start, end = number(x["startMs"]), number(x["endMs"])
        check(start <= end, "Negative duration")
        name = x.get("name") or key
        check(isinstance(name, str) and len(name) <= 512, "Invalid operation name")
        if labels is not None:
            name = labels.setdefault(name, f"op-{len(labels) + 1}")
        state = str(x.get("status", "unknown")).lower()
        state = "error" if state in FAILED else "ok" if state in OK else "unknown"
        kind = x.get("kind")
        if kind not in ("model", "tool", "agent", "step", "other"):
            n = name.lower()
            kind = (
                "model"
                if "model" in n or "completion" in n
                else "tool"
                if "tool" in n
                else "other"
            )
        deps = x.get("dependsOn", [])
        check(
            isinstance(deps, list) and all(isinstance(k, str) for k in deps),
            "dependsOn must be a list of sibling IDs",
        )
        ids[key] = dict(
            parent=parent,
            name=name,
            start=start,
            end=end,
            status=state,
            kind=kind,
            deps=deps,
            retry=x.get("retryOf"),
        )
        for field in ("inputTokens", "outputTokens"):
            if x.get(field) is not None:
                check(type(x[field]) is int and x[field] >= 0, "Invalid token counter")
                ids[key][field] = x[field]
        children[parent].append(key)
    check(all(k is None or k in ids for k in children), "Missing parent span")
    origin = min(x["start"] for x in ids.values())
    stop = max(x["end"] for x in ids.values())
    check(math.isfinite(stop - origin), "Invalid clock range")
    order = []
    stack = [
        (k, 0) for k in reversed(sorted(children[None], key=lambda k: ids[k]["start"]))
    ]
    while stack:
        k, dep = stack.pop()
        order.append((k, dep))
        stack.extend(
            (c, dep + 1)
            for c in reversed(sorted(children[k], key=lambda c: ids[c]["start"]))
        )
    check(len(order) == len(ids), "Cycle in parent references")
    pos = {k: i for i, (k, _) in enumerate(order)}
    rows = []

    def flag(i, code, related=None):
        issues.append(dict(row=i, code=code, related=related))

    if len(children[None]) > 1:
        warnings.append("Multiple roots. Wall time includes gaps.")
    seen = {}
    for i, (key, depth) in enumerate(order):
        rawrow = ids[key]
        start, end = rawrow["start"], rawrow["end"]
        peers = rawrow["deps"]
        check(len(set(peers)) == len(peers), "Duplicate dependency")
        for d in peers:
            check(
                d in ids
                and d != key
                and ids[d]["parent"] == rawrow["parent"]
                and ids[d]["end"] <= start
                and ids[d]["start"] < start,
                "Dependency must reference an earlier completed sibling",
            )
        spans = [(ids[c]["start"], ids[c]["end"]) for c in children[key]]
        if any(a < start or b > end for a, b in spans):
            flag(i, "clip")
            warnings.append(
                "Child outside parent. Coverage clipped. Simulation disabled."
            )
        own, repeat, gaps = intervals(start, end, spans)
        row = dict(
            name=rawrow["name"],
            status=rawrow["status"],
            kind=rawrow["kind"],
            depth=depth,
            parent=pos.get(rawrow["parent"]),
            offset=round(start - origin, 6),
            ms=round(end - start, 6),
            self_ms=round(own, 6),
            child_union_ms=round(end - start - own, 6),
            repeated_ms=round(max(0, repeat), 6),
            gaps=[
                [round(a - origin, 6), round(b - origin, 6)] for a, b in gaps if spans
            ],
            deps=[pos[d] for d in peers],
            retry=None,
        )
        retry = rawrow["retry"]
        if retry is not None:
            check(
                retry in ids
                and retry != key
                and ids[retry]["end"] <= start
                and ids[retry]["start"] < start,
                "Retry must reference an earlier completed call",
            )
            row["retry"] = pos[retry]
            flag(i, "retry", pos[retry])
        if rawrow["status"] == "error":
            flag(i, "error")
        group = (row["parent"], row["name"])
        if group in seen and retry is None:
            flag(i, "repeat", seen[group])
        seen[group] = i
        rows.append(row)
    # Count only deepest reporters per direction. Exact rollups are observable.
    # An unequal parent counter cannot be safely classified as disjoint.
    token_totals = {}
    uncertain = False
    rollups = {}
    for field in ("inputTokens", "outputTokens"):
        subtotal = defaultdict(int)
        has = set()
        rawsum = count = ignored = 0
        for key, _ in reversed(order):
            i = pos[key]
            value = ids[key].get(field)
            nested = sum(subtotal[k] for k in children[key])
            reported = any(k in has for k in children[key])
            subtotal[key] = nested
            if value is not None:
                rawsum += value
                if reported:
                    ignored += 1
                    conflict = value != nested
                    uncertain |= conflict
                    rollups[i] = conflict or rollups.get(i, False)
                else:
                    rows[i][field] = value
                    subtotal[key] = value
                    count += 1
            if reported or value is not None:
                has.add(key)
        if count:
            token_totals[field] = dict(
                reported=sum(subtotal[k] for k in children[None]),
                raw=rawsum,
                spans=count,
                ignored=ignored,
            )
    for i, conflict in rollups.items():
        flag(i, "counter_conflict" if conflict else "rollup")
    if len(token_totals) == 2 and any(
        ("inputTokens" in row) != ("outputTokens" in row) for row in rows
    ):
        uncertain = True
        warnings.append("Different input and output reporters. Pricing withheld.")
    if any(rollups.values()):
        warnings.append(
            "Conflicting parent counters. Deepest reporters shown. Pricing withheld."
        )
    # Trace back the last finishing branch only through explicit dependency edges.
    # Nested and adjacent spans alone do not assert causality.
    for parent, keys in children.items():
        if not keys:
            continue
        latest = max(ids[k]["end"] for k in keys)
        for k in keys:
            rows[pos[k]]["last"] = ids[k]["end"] == latest
    chain = []
    for p, keys in children.items():
        if not keys:
            continue
        last = max(keys, key=lambda k: ids[k]["end"])
        segment = [pos[last]]
        while ids[last]["deps"]:
            last = max(ids[last]["deps"], key=lambda k: ids[k]["end"])
            segment.append(pos[last])
        if len(segment) > 1:
            chain.append(dict(parent=pos.get(p), path=segment[::-1]))
    success = data.get("success") if isinstance(data, dict) else None
    check(
        success is None or isinstance(success, bool), "success must be boolean or null"
    )
    return dict(
        reported_tokens=token_totals,
        ambiguous=uncertain,
        success=success,
        explicit_retries=sum(r["retry"] is not None for r in rows),
        wall_ms=round(stop - origin, 6),
        summed_ms=round(sum(r["ms"] for r in rows), 6),
        errors=sum(r["status"] == "error" for r in rows),
        spans=rows,
        issues=issues,
        chains=chain,
        warnings=list(dict.fromkeys(warnings)),
    )


def ingest(path):
    ext = Path(path).suffix.lower()
    if ext == ".csv":
        data = list(csv.DictReader(StringIO(read(path))))
        for r in data:
            for k in ("inputTokens", "outputTokens", "retryOf"):
                if not r.get(k):
                    r.pop(k, None)
                elif k != "retryOf":
                    r[k] = int(r[k])
        return data
    if ext in (".jsonl", ".ndjson"):
        return [json.loads(s) for s in read(path).splitlines() if s.strip()]
    return load(path)


def totals(rows):
    by_name = Counter()
    for r in rows:
        by_name[r["name"]] += r["self_ms"]
    return by_name


def price(result, rates):
    if rates is None:
        return
    check(all(math.isfinite(x) and x >= 0 for x in rates), "Invalid rate")
    check(
        len(result["reported_tokens"]) == 2,
        "Both token directions required for pricing",
    )
    if result["ambiguous"]:
        return
    result["rates"] = rates
    result["reported_cost_usd"] = round(
        sum(
            result["reported_tokens"][f]["reported"] * rate
            for f, rate in zip(["inputTokens", "outputTokens"], rates)
        )
        / 1e6,
        10,
    )
    result["warnings"].append(
        "Flat rate estimate on reported counters only. Check model, cache and counter coverage."
    )


def record(r):
    t = r["reported_tokens"]
    return dict(
        ms=r["wall_ms"],
        success=r["success"],
        errors=r["errors"],
        retries=r["explicit_retries"],
        input=t.get("inputTokens", {}).get("reported"),
        output=t.get("outputTokens", {}).get("reported"),
        usd=r.get("reported_cost_usd"),
    )


def summary(rows):
    def percentile(p):
        return sorted(r["ms"] for r in rows)[math.ceil(len(rows) * p) - 1]

    scores = [r["success"] for r in rows if r["success"] is not None]

    def avg(k):
        measured = [r[k] for r in rows if r[k] is not None]
        return round(mean(measured), 10) if measured else None

    return dict(
        n=len(rows),
        p50=percentile(0.5),
        p95=percentile(0.95) if len(rows) >= 20 else None,
        labeled=len(scores),
        success=mean(scores) if scores else None,
        error_runs=sum(r["errors"] > 0 for r in rows),
        avg_usd=avg("usd"),
        priced=sum(r["usd"] is not None for r in rows),
        avg_output=avg("output"),
        metered=sum(r["output"] is not None for r in rows),
        avg_ms=avg("ms"),
    )


def batch(path, labels, rates, baseline=False):
    paths = (
        [path]
        if not path or not Path(path).is_dir()
        else sorted(
            f
            for f in Path(path).iterdir()
            if f.is_file()
            and f.suffix.lower() in [".csv", ".json", ".jsonl", ".ndjson"]
        )
    )
    check(paths, "No traces in directory")
    rows = []
    # Show the slowest trace in the detailed view. A run number maps to sorted input order.
    slow = None
    for i, file in enumerate(paths, 1):
        r = analyze(ingest(file) if file else sample(), labels)
        if rates and (
            (len(paths) == 1 and not baseline) or len(r["reported_tokens"]) == 2
        ):
            price(r, rates)
        rows.append(dict(run=i, **record(r)))
        if slow is None or r["wall_ms"] > slow["wall_ms"]:
            slow = r
            slow["run"] = i
    return slow, rows


def build(a):
    labels = {} if a.anonymous else None
    r, rows = batch(a.input, labels, a.rates)
    r.update(
        title="Agent Trace" if a.anonymous else a.title,
        lang=a.lang,
        source="SYNTHETIC EXAMPLE" if a.demo else "Local trace",
        groups=[],
    )
    if a.before:
        base, previous = batch(a.before, labels, a.rates, True)
        r["groups"].append(
            dict(label="Baseline", stats=summary(previous), runs=previous)
        )
        if len(rows) == len(previous) == 1:
            old, new = totals(base["spans"]), totals(r["spans"])
            r.update(
                baseline_wall_ms=base["wall_ms"],
                delta_ms=round(r["wall_ms"] - base["wall_ms"], 6),
                baseline_warnings=base["warnings"],
                self_deltas=[
                    (k, old[k], new[k], round(new[k] - old[k], 6))
                    for k in sorted(set(old) | set(new))
                ],
            )
    r["groups"].append(dict(label="Current", stats=summary(rows), runs=rows))
    return r


def report(r):
    data = (
        json.dumps(r, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )
    return (
        (Path(__file__).resolve().parents[1] / "assets/report.html")
        .read_text(encoding="utf-8")
        .replace("__DATA__", data)
    )


def csv_text(fields, rows):
    out = StringIO()
    writer = csv.writer(out)
    writer.writerow(fields)

    def safe(v):
        if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + v
        return v

    for row in rows:
        writer.writerow([safe(row.get(f)) for f in fields])
    return out.getvalue()


def outputs(r):
    return {
        "report.html": report(r),
        "metrics.json": json.dumps(r, ensure_ascii=False, allow_nan=False, indent=2)
        + "\n",
        "spans.csv": csv_text(
            "row parent name kind status offset ms self_ms child_union_ms repeated_ms retry deps inputTokens outputTokens".split(),
            (dict(row=i, **v) for i, v in enumerate(r["spans"])),
        ),
        "issues.csv": csv_text(["row", "code", "related"], r["issues"]),
        "runs.csv": csv_text(
            "group run ms success errors retries input output usd".split(),
            (dict(group=g["label"], **row) for g in r["groups"] for row in g["runs"]),
        ),
        "comparison.csv": csv_text(
            ["group", *r["groups"][0]["stats"]],
            (dict(group=g["label"], **g["stats"]) for g in r["groups"]),
        ),
    }


def save(folder, r):
    data = outputs(r)
    dest = Path(folder)
    dest.mkdir(parents=True, exist_ok=False)
    for name, content in data.items():
        with (dest / name).open("x", encoding="utf-8", newline="") as f:
            f.write(content)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", nargs="?", help="One file or folder of traces")
    p.add_argument("--demo", action="store_true")
    p.add_argument("--html")
    p.add_argument("--json")
    p.add_argument("--lang", choices=["zh", "en"], default="en")
    p.add_argument("--title", default="Agent run")
    p.add_argument("--out", help="New directory for report, CSVs and JSON")
    configure(p)
    a = p.parse_args()
    try:
        check(bool(a.input) != a.demo, "Choose an input or --demo")
        check(not a.out or not (a.html or a.json), "Choose --out or individual files")
        r = build(a)
        if a.out:
            save(a.out, r)
            return
        data = json.dumps(r, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
        files = [
            (Path(path), text)
            for path, text in [(a.html, report(r) if a.html else None), (a.json, data)]
            if path
        ]
        check(
            len({path.resolve() for path, _ in files}) == len(files)
            and all(path.parent.is_dir() and not path.exists() for path, _ in files),
            "Provide fresh distinct paths",
        )
        for path, text in files:
            with path.open("x", encoding="utf-8") as f:
                f.write(text)
        if not a.json:
            print(data, end="")
    except (
        KeyError,
        IndexError,
        AttributeError,
        ValueError,
        TypeError,
        OSError,
        OverflowError,
        RecursionError,
        csv.Error,
    ) as err:
        p.error(str(err))


if __name__ == "__main__":
    main()
