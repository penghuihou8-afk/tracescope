# Acceptance cases

Run `python3 -B -m unittest -v` from the project root. Check these interactions in a browser with networking disabled.

| Request | Expected evidence |
| --- | --- |
| Explain 24.22 seconds in the [weather example](../examples/report.html). | Trace 01 spans overlap through nesting. Wall time is 4.08 s. Step 2 occupies 69.9% of it. |
| What did this cost? | 3,234 input and 46 output after rollup checks. Without rates the price stays blank. Test rates of 1 and 2 yield USD 0.003326. |
| Switch to Trace 02 and export spans. | 13 spans, 3,406 retained tokens. Compare still shows 1,400 independent benchmark runs. |
| Rank the models by correctness. | Decline to rank. Success labels are absent. The four groups contain 62, 131, 110 and 97 runs with tool errors. |
| Repeated tool or retry? | [run.json](../examples/run.json) has a repeat. [agent.jsonl](../examples/agent.jsonl) links the second Read to the first. |
| Compare agent.jsonl to [baseline.csv](../examples/baseline.csv). | Wall time fell from 12.5 to 10 seconds. One run per group cannot support P95. |
| Simulate faster Retrieve in the [teaching case](../examples/parallel.html). | At 30%, fixed starts save 0 s, linked starts save 1.2 s. |
| Review confidential logs. | Use aliases, omit original paths and prompts from outputs and keep the bundle local. |

Switch languages and inspect all five tabs at desktop and phone widths. Check both exports and confirm that filtering a tree keeps a visible row selected. Verify that a malformed reference fails and an existing output directory is preserved.
