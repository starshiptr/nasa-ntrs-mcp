# NASA NTRS MCP Server

An [MCP](https://modelcontextprotocol.io) server that lets an AI assistant (Claude Code, Claude Desktop, or any MCP client) search and read NASA Technical Reports Server ([NTRS](https://ntrs.nasa.gov)) documents in plain English.

Ask *"find NASA papers on turbopump cavitation and summarize the top one"* and the assistant searches NTRS, pulls the report's full text, and answers. No manual API calls, no downloads, no browsing.

Backed by the public NTRS API, with no account or API key required.

## Tools

| Tool | What it does |
|------|--------------|
| `search_ntrs(query, limit=10)` | Search NTRS by topic, keyword, author, or report number. Returns matches with `id`, title, authors, year, report numbers, and abstract. |
| `read_ntrs_doc(id, page=1)` | Fetch a document's full text by `id`, split into pages of about 8,000 characters. Prefers NASA's plain text version and falls back to extracting the PDF. |

The assistant chains them on its own: search, pick the best result, read, answer.

## Requirements

* Python 3.10 or newer
* An MCP client: [Claude Code](https://docs.claude.com/en/docs/claude-code) or [Claude Desktop](https://claude.ai/download)

## Install

```bash
git clone https://github.com/starshiptr/nasa-ntrs-mcp
cd nasa-ntrs-mcp

python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1

pip install -r requirements.txt

python server.py selftest        # live round trip check, prints "round-trip green"
```

## Connect it to Claude

Use the virtual environment's Python in the paths below so the dependencies resolve.

**Claude Code:**

```bash
claude mcp add ntrs -- /absolute/path/to/nasa-ntrs-mcp/.venv/bin/python /absolute/path/to/nasa-ntrs-mcp/server.py
# Windows:
# claude mcp add ntrs -- C:\path\to\nasa-ntrs-mcp\.venv\Scripts\python.exe C:\path\to\nasa-ntrs-mcp\server.py

claude mcp list
```

**Claude Desktop**, in *Settings, Developer, Edit Config*, add:

```json
{
  "mcpServers": {
    "ntrs": {
      "command": "/absolute/path/to/nasa-ntrs-mcp/.venv/bin/python",
      "args": ["/absolute/path/to/nasa-ntrs-mcp/server.py"]
    }
  }
}
```

Restart Claude. The `ntrs` tools appear automatically. Nothing to run or keep alive, since Claude launches the server on demand.

## Use it

Just ask, in plain English:

* *"Search NTRS for combustion instability and list the top 5 papers."*
* *"Read paper 19670030070 and summarize its findings."*
* *"Find NASA reports on hall effect thrusters from the 1990s and compare their conclusions."*
* *"What does NTRS report NASA-TM-X-52361 say about chamber shape?"*

## Setting it up for someone else

The server runs on the user's own machine. To set it up for a non technical colleague, do **Install** and **Connect** once on their PC, then hand them the example prompts above. They only ever talk to Claude, never a terminal.

To update later, run `git pull` in the repo folder and restart Claude. The registration stays the same.

## Develop and test

```bash
python server.py selftest        # live assertion check of both tools
mcp dev server.py                # opens the MCP Inspector to call the tools directly
```

## Scope

Serves NASA's public, unclassified STI collection only. Do not route ITAR or otherwise controlled documents through this server.

## License

MIT
