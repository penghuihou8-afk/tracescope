# Trace contract and analysis guide

## Minimum example

```json
{
  "success": true,
  "spans": [
    {"id":"r","name":"Agent","kind":"agent","startMs":0,"endMs":920},
    {"id":"a","parentId":"r","name":"Search","kind":"tool","startMs":20,"endMs":220,"status":"ok"},
    {"id":"b","parentId":"r","name":"Answer","kind":"model","startMs":250,"endMs":900,"dependsOn":["a"],"inputTokens":120,"outputTokens":18}
  ]
}
```

Use UTF-8. Each input file holds one run, up to 32,000,000 bytes. Keep the same clock across all spans. Avoid rounding before normalization.

| Field | Meaning |
| --- | --- |
| `id` | Unique nonempty string within the file |
| `startMs`, `endMs` | Finite absolute or relative milliseconds with end ≥ start |
| `parentId` | Omit or use null for a root. Parent links form a forest. |
| `name`, `kind` | Name defaults to ID. Kinds are agent, step, model, tool or other. Some names imply a display color when kind is absent. |
| `status` | ok, success, succeeded or completed indicate a completed span. failed, error, failure, timeout, canceled or cancelled indicate a failed span. Everything else is unknown. |
| `retryOf` | Earlier completed span ID. An explicit retry link does not imply a scheduling dependency. |
| `dependsOn` | Array of distinct completed sibling IDs. Each must start earlier and end by this span's start. Use JSON or JSONL. |
| `inputTokens`, `outputTokens` | Optional nonnegative integers. Omit missing directions. Zero means measured zero. |
| `success` | Boolean or null on the outer JSON object, supplied by an independent task evaluator. |

JSON accepts a bare array or the wrapper above. JSONL and NDJSON use one span per line. CSV uses the same column names without arrays, with empty optional cells. For OTLP JSON the path is `resourceSpans[].scopeSpans[].spans[]`. The adapter maps one trace ID, span and parent IDs, name, Unix nanosecond bounds, status code and integer `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens` attributes. Other events, links and provider-specific fields are ignored. Raw vendor conversation logs, binary OTLP and screenshots require preprocessing.

## Time, coverage and gaps

Wall time runs from the earliest start to the latest finish, including gaps between roots. Summed time counts every span. For direct children, intersect each interval with its parent and merge overlapping intervals. Coverage is the union length. Self time is parent duration minus coverage. Repeated time is the sum of clipped child durations minus coverage. It can exceed the duration of the parent. A gap may be queueing, missing instrumentation or local work. It does not measure CPU.

For each sibling group, follow the latest finisher back through the latest completed declared predecessor. Ties select one path. This gives one local chain under the stated dependencies. Shared parents and sequential timestamps alone cannot identify a global critical path. Clipped timestamps disable simulation.

## What changes if a span shrinks?

1. Contract the selected span as a unit by 0–90% of its duration. Keep its start fixed.
2. In fixed mode, keep all other starts. In linked mode, visit siblings by start time. Move each linked start earlier by the change in the latest finish among its declared predecessors. Preserve the measured gap after that finish.
3. At each join, subtract the new latest finish from the old latest finish. Apply this saving to the parent duration, preserving its original tail. Continue to the root group.
4. Hold resource contention, retries, output length and all other work constant. A parent that returns early, cancels work or streams partial results violates the join assumption.

In [join.json](../examples/join.json), Retrieve finishes at 4 s and Generate finishes at 9 s. The side branch ends at 6 s. A 30% shorter Retrieve moves Generate's finish to 7.8 s only in linked mode. The parent keeps a 1 s tail and finishes at 8.8 s.

## Counters and rates

For each direction, keep the deepest reporting spans on each branch. Ignore any ancestor counter with a reporting descendant. Equal subtotals are consistent with a rollup. Unequal values may reflect partial coverage or a different measuring scope. Inspect those rows before using the retained amount. Pricing is withheld for conflicting totals or different sets of input and output reporters. Missing counters on unmetered branches remain unknown.

For a uniform price, multiply each reported direction by its USD price per million, add and divide by one million. A single current file requires both directions when rates are requested. For a batch, unpriced runs stay in latency statistics. Browser rate changes affect the open view only. Regenerate with `--rates` for estimates in exported batch files.

## Reading tables

Folders use immediate files with supported extensions sorted by filename, starting at run 1. A tied maximum selects the first run. Span references in JSON and CSV are zero-based. The visual row #01 corresponds to row 0. One-file comparisons group self time by exact operation name. Concurrent deltas can overlap.

P50 and P95 use sorted observation number `ceil(p × n)`. P95 is hidden below 20 runs. Latency includes failures and unlabeled runs. Success uses only explicit labels. Each average uses observations available for that metric. Report the labeled, metered or priced count alongside it. Compare like-for-like tasks and check whether long timeouts or missing traces bias the result. The general folder analyzer does not match task IDs across folders.
