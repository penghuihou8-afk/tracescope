# Install

Install directly from GitHub with the skills CLI.

```sh
npx skills add penghuihou8-afk/agent-trace
```

## Local install

Unpack the project so that `agent-trace/SKILL.md` is directly inside the folder. Keep `scripts/`, `assets/`, `examples/` and `references/` beside it. Use Python 3.9 or newer for the analyzer.

From the parent directory, a client with the skills CLI can discover and install the local project.

```sh
npx skills add ./agent-trace --list
npx skills add ./agent-trace
```

Alternatively, copy the complete folder to your project's `.agents/skills/agent-trace/` for Codex or `.claude/skills/agent-trace/` for Claude Code. Keep an existing installation intact until you have reviewed it. Start a new session and invoke `$agent-trace` in Codex or `/agent-trace` in Claude Code.

> Compare ./after with ./before. Which change deserves a replay? Include the offline report.

To check the analyzer directly, run these commands from the project folder.

```sh
python3 -B -m unittest -v
python3 -B scripts/analyze.py examples/join.json --out local/first-run
```

Open `local/first-run/report.html` locally. Use a fresh destination on subsequent runs. The optional [public dataset rebuild](../examples/public/README.md) has a separate dependency.
