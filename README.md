# Open Deep Research

An open-source research agent built on LangChain's [`deepagents`](https://pypi.org/project/deepagents/) SDK and powered by [Anthropic Claude](https://www.anthropic.com/) and [Tavily](https://tavily.com/).

Give it a topic and it will:

1. Plan and run multiple targeted web searches.
2. Cross-reference sources and synthesize the findings.
3. Save a polished, fully-cited Markdown report to `reports/`.

The agent uses a **research supervisor** that delegates web exploration to a dedicated `web-search-agent` subagent, then writes the final report itself.

## Features

- **Multi-step research** — Supervisor agent decomposes the topic, delegates exploration, and synthesizes results into a structured report.
- **Dedicated search subagent** — Isolated `web-search-agent` runs 3–6 cross-referenced Tavily searches per topic.
- **Markdown reports** — Each run produces a fully-cited `.md` file under `reports/` with title, executive summary, body, and sources.
- **Reusable skill** — The `research-process` skill encodes the supervisor's workflow and report format, so the behavior is editable without touching code.
- **Live streaming** — Token-level streaming with `[main]` / `[subagent]` prefixes so you can watch the agent think and see which subagent is active.
- **Optional tracing** — Set `LANGSMITH_API_KEY` and traces are automatically sent to LangSmith.
- **Zero infrastructure** — Just a Python venv and a `.env` file. No databases, no containers, no cloud setup.

## Requirements

- Python 3.10 or newer
- An [Anthropic API key](https://console.anthropic.com/)
- A [Tavily API key](https://tavily.com/) (free tier is plenty for getting started)

## Installation

```bash
git clone <your-fork-url> open-deep-research
cd open-deep-research

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

## Configuration

Copy the example environment file and fill in your keys:

```bash
cp .env.example .env
```

```dotenv
# Required
ANTHROPIC_API_KEY=sk-ant-...
TAVILY_API_KEY=tvly-...

# Optional — enables LangSmith tracing when set
LANGSMITH_API_KEY=
```

Variables already present in your shell environment take precedence over `.env`.

## Usage

### Run from the command line

```bash
python main.py
```

This runs the agent on the default prompt in `main.py`, streams its progress to stdout, and writes the final report to `reports/<topic-slug>.md`.

To research a different topic, edit the `prompt` string in `main.py`.

### Use it as a library

```python
from src.agent import deep_research

deep_research("What are the latest breakthroughs in fusion energy?")
```

`deep_research` streams the agent's output to stdout, writes the Markdown report to `reports/`, and returns the supervisor's final completion message as a string.

## How it works

```
┌────────────────────────────────────────────────────┐
│              research-supervisor (main)            │
│                                                    │
│   - Plans the research                             │
│   - Delegates exploration via task()               │
│   - Synthesizes the final report                   │
│   - Writes /reports/<topic-slug>.md                │
└─────────────────────────┬──────────────────────────┘
                          │ task()
                          ▼
┌────────────────────────────────────────────────────┐
│                  web-search-agent                  │
│                                                    │
│   - Runs 3–6 targeted Tavily searches              │
│   - Cross-references sources                       │
│   - Returns a markdown synthesis with links        │
└────────────────────────────────────────────────────┘
```

The supervisor's behavior — workflow, report structure, file-naming convention — is defined in `skills/research-process/SKILL.md`. Edit that file to change how the agent works without touching Python code.

## Project structure

```
main.py                       # Entry point — runs the agent on a sample prompt
src/agent.py                  # Supervisor agent + web-search subagent + tools
skills/research-process/      # Skill describing the supervisor's workflow
reports/                      # Generated Markdown reports
requirements.txt              # Python dependencies
.env.example                  # Template for environment variables
```

## Contributing

Issues and pull requests are welcome. Some ideas for contributions:

- Additional subagents (academic search, GitHub search, internal-document search, etc.)
- Alternative report templates or output formats (HTML, PDF)
- Async / parallel subagent execution for faster research
- A lightweight web UI that renders the streamed output
- Sandboxed code-execution backend for analytical reports

Before submitting a PR, please make sure `python main.py` runs end-to-end against a fresh `.env`.

## License

MIT — see `LICENSE` for details.
