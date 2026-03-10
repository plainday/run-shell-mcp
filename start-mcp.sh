#!/bin/bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="${ROOT_DIR}/run-shell-mcp.pid"
PYTHON_BIN_DIR="${PYTHON_BIN_DIR:-/usr/bin}"
PYTHON_CMD="${PYTHON_CMD:-python3}"
BOOT_LOG_FILE="${ROOT_DIR}/logs/start-mcp.log"
BOOT_LOG_ARCHIVE_PREFIX="${ROOT_DIR}/logs/start-mcp"

find_running_pids() {
  ps -ef | awk '
    (/[p]ython/ && /run_shell_mcp/) || /(^|[[:space:]]|\/)run-shell-mcp([[:space:]]|$)/ {print $2}
  '
}

rotate_boot_log() {
  if [ -f "${BOOT_LOG_FILE}" ] && [ -s "${BOOT_LOG_FILE}" ]; then
    rotated_log="${BOOT_LOG_ARCHIVE_PREFIX}-$(date '+%Y%m%d-%H%M%S').log"
    mv "${BOOT_LOG_FILE}" "${rotated_log}"
  fi

  find "${ROOT_DIR}/logs" -maxdepth 1 -type f -name 'start-mcp-*.log' -mtime +10 -delete
}

export MCP_LISTEN_PORT="${MCP_LISTEN_PORT:-39000}"
export MCP_LISTEN_ADDRESS="${MCP_LISTEN_ADDRESS:-0.0.0.0}"
export MCP_PUBLIC_HOST="${MCP_PUBLIC_HOST:-${MCP_LISTEN_ADDRESS}}"
export RUN_SCRIPTS_DIR="${RUN_SCRIPTS_DIR:-${ROOT_DIR}/run-scripts}"
export RUN_LOGS_DIR="${RUN_LOGS_DIR:-${ROOT_DIR}/run-logs}"
export RUN_DESCRIPTIONS_DIR="${RUN_DESCRIPTIONS_DIR:-${ROOT_DIR}/run-descriptions}"
export SERVER_LOGS_DIR="${SERVER_LOGS_DIR:-${ROOT_DIR}/logs}"
export MCP_STREAMABLE_HTTP_PATH="${MCP_STREAMABLE_HTTP_PATH:-/mcp}"
export MCP_MOUNT_PATH="${MCP_MOUNT_PATH:-/}"
export MCP_STATELESS_HTTP="${MCP_STATELESS_HTTP:-true}"
export MCP_JSON_RESPONSE="${MCP_JSON_RESPONSE:-true}"
export MCP_ALLOWED_HOSTS="${MCP_ALLOWED_HOSTS:-*}"
export MCP_ALLOWED_ORIGINS="${MCP_ALLOWED_ORIGINS:-*}"
export MCP_DISABLE_DNS_REBINDING_PROTECTION="${MCP_DISABLE_DNS_REBINDING_PROTECTION:-true}"
export LOG_LEVEL="${LOG_LEVEL:-${LOG_LEVLE:-INFO}}"
export PATH="${PYTHON_BIN_DIR}:${PATH}"
export PYTHONPATH="${ROOT_DIR}/src${PYTHONPATH:+:${PYTHONPATH}}"

mkdir -p "${RUN_SCRIPTS_DIR}" "${RUN_LOGS_DIR}" "${RUN_DESCRIPTIONS_DIR}" "${SERVER_LOGS_DIR}"
rotate_boot_log

if ! command -v "${PYTHON_CMD}" >/dev/null 2>&1; then
  echo "Python command not found: ${PYTHON_CMD}" | tee -a "${BOOT_LOG_FILE}"
  echo "PATH=${PATH}" >> "${BOOT_LOG_FILE}"
  exit 1
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] starting with ${PYTHON_CMD} at $(command -v "${PYTHON_CMD}")" >> "${BOOT_LOG_FILE}"

if [ -f "${PID_FILE}" ]; then
  PID_FROM_FILE="$(cat "${PID_FILE}")"
  if kill -0 "${PID_FROM_FILE}" 2>/dev/null; then
    if ps -ef | awk -v pid="${PID_FROM_FILE}" '
      (((/[p]ython/ && /run_shell_mcp/) || /(^|[[:space:]]|\/)run-shell-mcp([[:space:]]|$)/) && $2 == pid) {found=1}
      END {exit found ? 0 : 1}
    '; then
      echo "run-shell-mcp is already running with PID ${PID_FROM_FILE}"
      exit 0
    fi

    rm -f "${PID_FILE}"
  else
    rm -f "${PID_FILE}"
  fi
fi

RUNNING_PIDS="$(find_running_pids)"
if [ -n "${RUNNING_PIDS}" ]; then
  ACTUAL_PID="$(printf '%s\n' "${RUNNING_PIDS}" | head -n 1)"
  echo "${ACTUAL_PID}" > "${PID_FILE}"
  echo "run-shell-mcp is already running with PID ${ACTUAL_PID}"
  exit 0
fi

if [ -f "${ROOT_DIR}/.venv/bin/activate" ]; then
  source "${ROOT_DIR}/.venv/bin/activate"
fi

nohup "${PYTHON_CMD}" -m run_shell_mcp >> "${BOOT_LOG_FILE}" 2>&1 &
echo $! > "${PID_FILE}"

sleep 1
if ! kill -0 "$(cat "${PID_FILE}")" 2>/dev/null; then
  echo "run-shell-mcp failed to start"
  echo "bootstrap_log: ${BOOT_LOG_FILE}"
  tail -n 20 "${BOOT_LOG_FILE}" 2>/dev/null || true
  rm -f "${PID_FILE}"
  exit 1
fi

echo "run-shell-mcp started"
echo "pid: $(cat "${PID_FILE}")"
echo "listen: ${MCP_LISTEN_ADDRESS}:${MCP_LISTEN_PORT}"
echo "endpoint: http://${MCP_PUBLIC_HOST}:${MCP_LISTEN_PORT}${MCP_STREAMABLE_HTTP_PATH}"
echo "allowed_hosts: ${MCP_ALLOWED_HOSTS}"
echo "allowed_origins: ${MCP_ALLOWED_ORIGINS}"
echo "bootstrap_log: ${BOOT_LOG_FILE}"
