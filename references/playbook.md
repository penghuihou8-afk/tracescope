# Trace reasoning

## Map exports conservatively

| Source | Mapping | Caution |
| --- | --- | --- |
| Canonical JSON / CSV / JSONL | id, parentId, name, startMs, endMs, optional status | All offsets must share an origin. Blank parent indicates a root. |
| OTLP JSON | resourceSpans → scopeSpans → spans | One trace only. Converts Unix nanoseconds to ms. Status code 2 marks error. Token attributes need a separate mapping. |
| Observation exports | Map observation ID and parent observation ID, convert ISO timestamps with timezone to ms | Product and export versions vary. Inspect real columns and show a mapping table before transforming. |
| Run exports | Use the run ID and parent run ID, select the same root run, map start and end timestamps | Linked calls may be causal without being nested. Explain any links lost. |
| Screenshot | Transcribe visible times and labels only | Approximate missing times as ranges or request a timeline. |

Nested OTLP wrappers and timestamps containing nanoseconds may lose sub-millisecond precision. Do not derive billing from API durations. Never count summary usage together with its child model calls. Report whether cached reads, writes and reasoning tokens are included.

## Walk through an overlap

The root is [0,10]. A runs [0,7] and B [3,9]. Their union covers nine seconds. The four seconds shared by A and B count twice in a naive sum. Root self time equals 10 − 9 = 1 second. A nested call inside A contributes to A's own breakdown and must not be subtracted again from the root.

If both children launch independently and the parent waits for both, finishing A two seconds earlier may change nothing. Finishing B two seconds earlier moves the join point from 9 to 7. These are conditional predictions. A span tree lacks dependency edges, so never assert a precise critical path from nesting alone.

## Failure triage

1. Find the earliest failing interval, then look for a parent that recovers. A successful parent can hide a degraded result.
2. Compare intended operation, request identity and retryOf. Similar names alone can indicate independent shards.
3. Separate repeated latency, queueing and extra tokens. Use disjoint intervals when describing additional wall time.
4. Compare like outcomes under the same task. Pair stable operation names. A split or rename can appear as unrelated additions and removals.
5. For a single observation avoid claims about P95. For a cohort report sample size, selection rule and the same percentile definition on each side.

## Answer format

One sentence describing outcome, a table of operation, start, total, own time, overlap and evidence, then one falsifiable optimization. Mark missing context and list any assumptions behind a cost estimate.

## Input contract and calculation notes



Supply one trace per file. Use an array or a spans wrapper. Each entry has a unique string id, optional parentId, name, startMs and endMs. All times share the same clock. Optional status values include error, failure and failed. Optional retryOf references a span ID. inputTokens and outputTokens are nonnegative integers on individual calls. The OTLP JSON adapter accepts resourceSpans / scopeSpans / spans with nanosecond timestamps and status codes. It handles timings and errors only. Convert other formats in a separate temporary file, documenting units. Never invent missing spans.
