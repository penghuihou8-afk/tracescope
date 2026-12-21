# Handling traces

Treat exports as untrusted. Remove credentials, prompts, tool payloads and personal details before giving a trace to a hosted agent. The bundled analyzer reads local files and the report uses embedded assets. A host agent may have separate network or logging policies.

Reports retain operation names, relative times, outcome labels and usage. Names fall back to IDs when omitted. Use `--anonymous` to substitute aliases and a neutral title. Timing patterns may still identify a workload. Review files before sharing. Keep private exports and generated reports outside version control.

Report sensitive defects through a private channel. Use only minimal synthetic data in public issues.
