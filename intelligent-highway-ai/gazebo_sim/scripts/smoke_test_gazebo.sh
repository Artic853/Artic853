#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

export GZ_SIM_SYSTEM_PLUGIN_PATH="${PROJECT_DIR}/plugins:${GZ_SIM_SYSTEM_PLUGIN_PATH:-}"
export PYTHONPATH="${PROJECT_DIR}/plugins:${PYTHONPATH:-}"
export LIBGL_ALWAYS_SOFTWARE="${LIBGL_ALWAYS_SOFTWARE:-1}"

set +e
timeout 20s gz sim --force-version 10 -s -r "${PROJECT_DIR}/worlds/highway_safety.sdf"
status=$?
set -e

if [[ "${status}" -eq 0 || "${status}" -eq 124 ]]; then
  echo "Gazebo smoke test passed."
  exit 0
fi

echo "Gazebo smoke test failed with exit code ${status}."
exit "${status}"
