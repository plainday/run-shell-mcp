#!/bin/bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="${ROOT_DIR}/run-shell-mcp.pid"

find_running_pids() {
  ps -ef | awk '
    (/[p]ython/ && /run_shell_mcp/) || /(^|[[:space:]]|\/)run-shell-mcp([[:space:]]|$)/ {print $2}
  '
}

if [ -f "${PID_FILE}" ]; then
  PID="$(cat "${PID_FILE}")"
  if kill -0 "${PID}" 2>/dev/null && ps -ef | awk -v pid="${PID}" '
    (((/[p]ython/ && /run_shell_mcp/) || /(^|[[:space:]]|\/)run-shell-mcp([[:space:]]|$)/) && $2 == pid) {found=1}
    END {exit found ? 0 : 1}
  '; then
    kill "${PID}"
    echo "Stopped run-shell-mcp (PID ${PID})"
    rm -f "${PID_FILE}"
    exit 0
  fi
fi

RUNNING_PIDS="$(find_running_pids)"
if [ -n "${RUNNING_PIDS}" ]; then
  printf '%s\n' "${RUNNING_PIDS}" | while IFS= read -r PID; do
    [ -n "${PID}" ] || continue
    kill "${PID}"
    echo "Stopped run-shell-mcp (PID ${PID})"
  done
  rm -f "${PID_FILE}"
  exit 0
fi

echo "run-shell-mcp is not running"
rm -f "${PID_FILE}"
