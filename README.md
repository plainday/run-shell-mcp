# run-shell-mcp

FastMCP server that exposes shell scripts stored in `run-scripts/` as MCP tools.

Korean: [README.ko.md](README.ko.md)

## Layout

- `run-scripts/*.sh`: executable shell scripts prepared in advance.
- `run-descriptions/*.txt`: tool descriptions matching script file names.
- `run-logs/*.log`: execution logs.
- `run-logs/*.state.yml`: cooldown state files for each script.
- `logs/*.log`: MCP server process logs.

## Description format

`run-descriptions/hello.txt`

```text
Print host, current time, and up to nine parsed arguments.
Args: raw arguments
```

`Args:` is optional. When present, the MCP tool accepts one raw string and tokenizes it with shell-style parsing via `shlex.split()`.

## Local development

Use Python 3.12 inside WSL or Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .
./start-mcp.sh
```

## Run Log State Files

`run-logs/` stores both execution logs and per-script state files used for cooldown handling.

Example state file:

`run-logs/hello.state.yml`

```yaml
last_run_at: 2026-03-10T07:54:11.123456+00:00
cooldown_seconds: 30
last_log_path: /opt/run-shell-mcp/run-logs/hello_20260310_075411.log
last_exit_code: 0
```

Field meanings:

- `last_run_at`: timestamp of the most recent completed run
- `cooldown_seconds`: cooldown window for reusing the previous result
- `last_log_path`: path to the most recent execution log file
- `last_exit_code`: exit code from the most recent script run

Safe manual edits:

- `cooldown_seconds`: can be changed if you want to shorten or extend cooldown for that script
- `last_run_at`: can be cleared or changed to force the next call to bypass cooldown

Usually avoid editing:

- `last_log_path`: should point to a real log file created by the server
- `last_exit_code`: informational only; normally no need to change it

To disable cooldown for one script immediately, you can either delete its `.state.yml` file or set `last_run_at` to an older time.

## Copying To An Offline Linux Server

When you copy this project to an internet-isolated Linux server, you usually do not need local caches, Git metadata, test files, or runtime logs.

Use `deploy-exclude.rsync.txt` with `rsync`:

```bash
rsync -av --exclude-from=deploy-exclude.rsync.txt ./ user@server:/opt/run-shell-mcp/
```

If `rsync` is unavailable, use the `tar`-specific exclude file. `tar` does not reliably match directory entries when patterns end with `/`.

```bash
tar -czf run-shell-mcp.tar.gz -X deploy-exclude.tar.txt .
```

Copy `run-shell-mcp.tar.gz` to the offline server, then extract it there:

```bash
mkdir -p /opt/run-shell-mcp
tar -xzf run-shell-mcp.tar.gz -C /opt/run-shell-mcp
```

If you want to normalize file permissions after copying on the Linux server:

```bash
find . -type d -exec chmod 775 {} \;
find . -type f ! -name '*.sh' -exec chmod 664 {} \;
find . -type f -name '*.sh' -exec chmod 754 {} \;
```

Main exclusions:

- `.git/`: local Git metadata
- `.venv/`, `venv/`, `env/`, `ENV/`: local virtual environments
- `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`: Python and tool caches
- `logs/*.log`, `run-logs/*.log`, `run-logs/*.state.yml`: generated runtime files
- `tests/`: optional for production copy if the server only runs the MCP service

Keep these in the copy:

- `src/`
- `run-scripts/`
- `run-descriptions/`
- `start-mcp.sh`
- `stop-mcp.sh`
- `pyproject.toml`

Runtime defaults for internal-network access:

- Transport: `streamable-http`
- Listen address: `0.0.0.0`
- Listen port: `39000`
- MCP endpoint path: `/mcp`
- Allowed Host headers: `*` (normalized to `*:*`)
- Allowed origins: `*` (normalized to `http://*:*` and `https://*:*`)
- DNS rebinding protection: disabled by default for internal-network use

Example:

```bash
PYTHON_BIN_DIR=/opt/python/bin PYTHON_CMD=python3 ./start-mcp.sh
```

If you want to restrict Host headers instead of allowing all, set `MCP_ALLOWED_HOSTS` as a comma-separated list such as `localhost,127.0.0.1,192.168.0.10`.
Origins can also be restricted with `MCP_ALLOWED_ORIGINS`.
DNS rebinding protection can be re-enabled with `MCP_DISABLE_DNS_REBINDING_PROTECTION=false`.

Important:

- `0.0.0.0` is a bind address, not a client-facing host name
- For internal-network clients, prefer setting `MCP_LISTEN_ADDRESS` to the server's real IP if host-header validation blocks access
- If you keep `MCP_LISTEN_ADDRESS=0.0.0.0`, set `MCP_PUBLIC_HOST` to the actual server IP for the printed endpoint

Recommended internal-network example:

```bash
PYTHON_BIN_DIR=/opt/python/bin \
PYTHON_CMD=python3 \
MCP_LISTEN_ADDRESS=192.168.0.10 \
MCP_PUBLIC_HOST=192.168.0.10 \
MCP_ALLOWED_HOSTS='*' \
MCP_ALLOWED_ORIGINS='*' \
MCP_DISABLE_DNS_REBINDING_PROTECTION=true \
./start-mcp.sh
```
