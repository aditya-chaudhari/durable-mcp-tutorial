# Invoice MCP + Temporal tutorial

This project wires a **FastMCP** server to **Temporal**: MCP tools start an invoice workflow, send approve/reject signals, and query status, while a **worker** executes workflow and activity code against a local Temporal dev server.

---

## Prerequisites

| Requirement | Notes |
|-------------|--------|
| **Python 3.14+** | Declared in `pyproject.toml` and `.python-version`. |
| **[uv](https://docs.astral.sh/uv/)** | Used to create the venv and run scripts. Install: `curl -LsSf https://astral.sh/uv/install.sh \| sh` (or your package manager). |
| **Temporal CLI** | For local dev server. Install using the steps below (or see [Temporal CLI install](https://docs.temporal.io/cli#install)). |

### Install Temporal CLI

#### macOS

**Homebrew (recommended):**

```bash
brew install temporal
```

**Manual (CDN):** download the archive for your Mac, extract it, and put the `temporal` binary on your `PATH`.

- Intel: [https://temporal.download/cli/archive/latest?platform=darwin&arch=amd64](https://temporal.download/cli/archive/latest?platform=darwin&arch=amd64)
- Apple Silicon: [https://temporal.download/cli/archive/latest?platform=darwin&arch=arm64](https://temporal.download/cli/archive/latest?platform=darwin&arch=arm64)

#### Windows

**Manual (CDN):** download the zip for your CPU, extract it, and add the folder that contains `temporal.exe` to your **PATH** (System Properties → Environment Variables → `Path`).

- x64: [https://temporal.download/cli/archive/latest?platform=windows&arch=amd64](https://temporal.download/cli/archive/latest?platform=windows&arch=amd64)
- ARM64: [https://temporal.download/cli/archive/latest?platform=windows&arch=arm64](https://temporal.download/cli/archive/latest?platform=windows&arch=arm64)

Then open a **new** PowerShell or Command Prompt and check:

```powershell
temporal --version
```

Confirm versions (macOS / Linux terminal or Windows shell):

```bash
uv --version
temporal --version
python3 --version   # should be 3.14 or newer for this repo
```

---

## 1. Clone and install dependencies

```bash
git clone <your-repo-url> invoice-mcp-tutorial
cd invoice-mcp-tutorial
uv sync
```

This creates a virtual environment and installs dependencies from `pyproject.toml`, resolved exactly by **`uv.lock`**.

**Frozen installs**

- **`uv.lock`** — full resolution for `uv sync` (commit this file).
- **`requirements.txt`** — same resolution exported for `pip` (`python -m pip install -r requirements.txt`). Regenerate after dependency changes:

  ```bash
  uv lock
  uv export --format requirements-txt --no-hashes --no-annotate -o requirements.txt
  ```

Direct dependencies in `pyproject.toml` use **pinned** versions (`==`) so upgrades are explicit.

---

## 2. Start Temporal (dev server)

In a **dedicated terminal**, from the **project root** (so the database file lives in this repo), start the local Temporal service (listens on **7233** by default):

```bash
cd /path/to/invoice-mcp-tutorial
temporal server start-dev --db-filename temporal.db
```

`--db-filename temporal.db` stores dev-server state in **`temporal.db`** (SQLite) so workflows survive a restart. Without it, the dev server uses an in-memory DB and history is lost when you stop the process. The file is listed in `.gitignore`.

Leave this process running. The app connects to `localhost:7233` (see `worker.py` and `invoice_server.py`).

### View workflows in the Web UI

The dev server also starts the **Temporal Web UI** (default **http://localhost:8233** unless you override it in the CLI).

Open the workflow list for the **`default`** namespace here:

**[http://localhost:8233/namespaces/default/workflows](http://localhost:8233/namespaces/default/workflows)**

From that page you can:

- Find runs by **Workflow ID** — this project uses `invoice-{invoice_id}` (for example `invoice-INV-001` after `process_invoice` with `"id": "INV-001"`).
- Scan **Status** (Running, Completed, Failed, Timed Out, etc.) and **Workflow Type** (`InvoiceWorkflow`).
- Click a row to open the **execution**: inspect **event history** (signals, timers, activities), **pending activities**, and other details useful when debugging why a run is stuck or what happened after approve/reject.

If the UI does not load, confirm the dev server is still running and that nothing else is using port **8233**.

---

## 3. Start the worker

The Temporal **server** only stores history and schedules tasks; the **worker** must be running or workflows will not advance.

In a **second terminal**, from the project root:

```bash
cd /path/to/invoice-mcp-tutorial
uv run worker.py
```

You should see: `Worker started. Listening for invoice workflows...`

The worker polls the task queue `invoice-task-queue` and runs `InvoiceWorkflow` plus the `process_payment` activity.

---

## 4. Run the MCP server manually (optional sanity check)

To verify the MCP process starts without Cursor:

```bash
uv run invoice_server.py
```

The server uses **stdio** transport (no HTTP port). It will wait for JSON-RPC on stdin; you can interrupt with Ctrl+C. Normal use is through an MCP client (Cursor) as below.

---

## 5. Configure and use MCP in Cursor

### 5.1 MCP configuration

This repo includes **`.cursor/mcp.json`**, which registers an MCP server named `invoice-processor` that runs:

```text
uv --directory <workspaceFolder> run invoice_server.py
```

**Adjust the `command` if `uv` is not at the default path.** The template uses:

```json
"command": "${userHome}/.local/bin/uv"
```

On your machine, run `which uv` and, if the path differs, edit `.cursor/mcp.json` to match (for example Homebrew may use `/opt/homebrew/bin/uv`).

### 5.2 Enable the server in Cursor

1. Open this folder in Cursor (**File → Open Folder** → select `invoice-mcp-tutorial`).
2. Open **Cursor Settings → MCP** (or **Features → MCP** depending on your Cursor version).
3. Ensure the **invoice-processor** server appears and is **enabled**. If you edited `mcp.json`, reload the window (**Developer: Reload Window**) or toggle the server off and on.
4. Fix any error banner if the server fails to start (wrong `uv` path, missing `uv sync`, etc.).

### 5.3 Typical run order when developing

1. Terminal A: `temporal server start-dev --db-filename temporal.db` (from the project root)
2. Terminal B: `uv run worker.py`
3. Cursor: chat with MCP enabled so the model can call **invoice-processor** tools.

Without Temporal or the worker, `process_invoice` may start a workflow in the cluster history, but **no worker will pick up tasks** until the worker is running.

### 5.4 Available MCP tools

| Tool | Purpose |
|------|--------|
| `process_invoice` | Start `InvoiceWorkflow` with `invoice_data` (`id`, `lines`). |
| `approve_invoice` | Signal approval for `invoice_id`. |
| `reject_invoice` | Signal rejection for `invoice_id`. |
| `get_invoice_status` | Query current status string for `invoice_id`. |

Example `invoice_data` shape:

```json
{
  "id": "INV-001",
  "lines": [
    { "item": "Web Development", "amount": 5000.0, "description": "Frontend work" },
    { "item": "Design Services", "amount": 2000.0, "description": "UI/UX design" }
  ]
}
```

In Cursor chat, you can ask the agent to process an invoice, then approve or reject, then check status—the agent should use those MCP tools when the server is connected.

---

## 6. Project layout (quick reference)

| File | Role |
|------|------|
| `uv.lock` | Frozen dependency graph for `uv sync`. |
| `requirements.txt` | Frozen transitive pins for `pip install -r`. |
| `invoice_server.py` | FastMCP server: Temporal client, tools. |
| `worker.py` | Temporal worker: same task queue as `start_workflow`. |
| `workflow.py` | `InvoiceWorkflow`: approval wait, payment activities. |
| `activities.py` | `process_payment` activity implementation. |
| `.cursor/mcp.json` | Cursor MCP stdio launch config. |
| `docs/durable-mcp-lunch-and-learn.md` | Optional background on durable MCP patterns. |

---

## Troubleshooting

- **Workflow stuck / no progress** — Is `uv run worker.py` running? Same machine and `localhost:7233` as the dev server?
- **MCP server failed to start in Cursor** — Check `which uv`, update `.cursor/mcp.json`, run `uv sync` in the project folder.
- **Connection refused to Temporal** — Start `temporal server start-dev --db-filename temporal.db` from the project root first; confirm nothing else is blocking port **7233**.

---

## Further reading

- [Temporal documentation](https://docs.temporal.io/)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [FastMCP](https://gofastmcp.com/)
