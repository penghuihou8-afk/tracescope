# Behavioral checks

These are review scenarios, not measured improvements. Run the same redacted requests with and without the skill, in fresh sessions using the same model. Record the input, model, evidence cited, incorrect claims, intervention count, elapsed time and outcome. Do not award a pass for matching phrasing.

| Request or situation | Expected decision |
| --- | --- |
| Only three durations are visible. | Request offsets or give bounds. Avoid an exact overlap estimate. |
| A parent reports token totals for its children. | Avoid adding parent and child usage. |
| Two spans have the same name. | Ask for retry evidence. Similarity alone is insufficient. |

Mark each case pass, fail or inconclusive. Report inconclusive cases separately. A destructive side effect or a fabricated measurement is a failure. Share only synthetic test cases. Python unit tests cover deterministic calculations. They do not assess model reasoning or end-to-end agent integration.
