# NotebookLM MCP

**English** | [🇩🇪 Deutsch](README.de.md)

An [MCP](https://modelcontextprotocol.io) server that gives agentic tools (Claude Code, Claude Desktop, etc.) programmatic access to **Google NotebookLM** — create notebooks, add sources, run web research, chat with your sources, and generate podcasts (Audio Overviews), reports (incl. Blog Post), videos, quizzes and more.

It is a thin, security-hardened wrapper around the [`notebooklm-py`](https://github.com/teng-lin/notebooklm-py) CLI. Verified against **notebooklm-py CLI v0.6.0**.

> ⚠️ NotebookLM has no official consumer API. `notebooklm-py` uses a reverse-engineered, undocumented interface. It can break when Google changes things, and automating an account may conflict with Google's Terms of Service. Use at your own risk, ideally with a dedicated account.

---

## Features

**21 MCP tools**, grouped:

| Area | Tools |
|------|-------|
| Auth & Notebooks | `auth_check`, `list_notebooks`, `create_notebook`, `delete_notebook` |
| Sources | `add_source`, `list_sources`, `source_fulltext`, `source_wait`, `delete_source` |
| Chat | `ask` (answer incl. citations, ready to copy) |
| Research | `research` (start), `research_status`, `research_wait` (incl. auto-import of found sources) |
| Generation | `generate_audio` (podcast), `generate_video`, `generate_report`, `generate_quiz`, `generate_generic` (mind-map / data-table / slide-deck / flashcards / infographic) |
| Artifacts & Download | `artifact_status`, `artifact_wait`, `download` |

Audio & reports support **format**, **length**, **output language** (e.g. German) and **custom prompts** — e.g. a *Brief* podcast in German, or a *Blog Post* report.

---

## Requirements

- **Python ≥ 3.10**
- **Google Chrome** (used for the one-time login)
- A Google account with NotebookLM access
- An MCP client (e.g. Claude Code)

---

## Installation

Use an **isolated virtual environment** so the dependencies never collide with other Python tools on your machine.

```bash
# 1) Create an isolated venv (anywhere, e.g. next to the repo)
python -m venv notebooklm-mcp-venv

# 2) Install the server dependencies into that venv
#    Windows:
notebooklm-mcp-venv\Scripts\python -m pip install -r mcp-server/requirements.txt
#    macOS/Linux:
notebooklm-mcp-venv/bin/python -m pip install -r mcp-server/requirements.txt

# 3) Install Playwright (needed for the browser login)
notebooklm-mcp-venv\Scripts\python -m pip install playwright
```

> The server invokes the CLI via `sys.executable -m notebooklm` — i.e. exactly the Python that runs the server. **No PATH setup needed**, but you must run the server with the venv's Python.

---

## Authentication (one-time)

This opens your installed Chrome; log in with your NotebookLM Google account. The session is saved automatically (to `~/.notebooklm/profiles/<profile>/storage_state.json`).

```bash
# Windows
notebooklm-mcp-venv\Scripts\python -m notebooklm login --browser chrome

# Verify
notebooklm-mcp-venv\Scripts\python -m notebooklm auth check --test
```

> The login session expires after a few weeks (Google rotates cookies). Re-run `login` when `auth_check` starts failing.

---

## Connect to Claude Code

Create a `.mcp.json` in your project root (adjust the paths):

```json
{
  "mcpServers": {
    "notebooklm": {
      "command": "C:\\path\\to\\notebooklm-mcp-venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\NotebookLM-Skill-MCP\\mcp-server\\server.py"],
      "env": {
        "NOTEBOOKLM_DOWNLOAD_DIR": "C:\\path\\to\\downloads"
      }
    }
  }
}
```

Restart Claude Code and approve the `notebooklm` server when prompted. Then the 21 tools are available. (The same `command`/`args`/`env` block works for any MCP client, e.g. Claude Desktop's config.)

---

## Example: research → podcast → blog post

1. `create_notebook` → note the returned `notebook_id`
2. `add_source` (URLs / files / YouTube), then `source_wait` until indexed
3. `ask` to check for gaps; `research` + `research_wait(import_all=true)` to fill them
4. `generate_audio` `format=brief`, `language=de` → returns a `task_id`
5. `artifact_wait(task_id)` → then `download` (`artifact_type=audio`, `filename=podcast.mp3`)
6. `generate_report` `format=blog-post`, `language=de` → `artifact_wait` → `download` (`report.md`)

Generation runs asynchronously (each `generate_*` returns immediately). Always gate downloads behind `*_wait`.

---

## Security

- **Run via stdio (local)** — the default and recommended mode.
- **HTTP transport has NO authentication wired in.** Only use `--transport http` inside a trusted network. The server prints a warning.
- Inputs are validated (Pydantic + enums); downloads are confined to `NOTEBOOKLM_DOWNLOAD_DIR` (path-traversal protected); error messages are sanitized of tokens/paths.
- The server acts on behalf of your logged-in Google account. Prefer a dedicated account and avoid uploading sensitive content.

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `notebooklm-py is not installed` | Install it into the **same venv** the server runs with. |
| `auth check` fails / "Unauthorized" | Re-run `notebooklm login --browser chrome` (session expired). |
| Login fails (no browser) | Ensure `playwright` is installed in the venv; Chrome must be present (`--browser chrome`). |
| Antivirus blocks commands | Heuristics (e.g. Bitdefender `CMD:Heur...`) can false-positive on PowerShell launchers. Run the commands in a plain `cmd.exe`/terminal, or add a scoped exclusion. |
| Two Python versions on the machine | Always reference the venv's `python.exe` explicitly in `.mcp.json`. |
| Generation seems stuck | It takes minutes; poll with `artifact_status` or block with `artifact_wait`. |

---

## Compatibility

Verified against `notebooklm-py` **0.6.0**. Pinned to `>=0.6,<0.7` because 0.7.0 introduced breaking changes. If you bump the version, re-check the CLI surface (`python -m notebooklm <cmd> --help`).

## License

MIT — see [LICENSE](LICENSE).
