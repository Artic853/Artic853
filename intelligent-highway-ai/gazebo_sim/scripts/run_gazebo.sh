#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

if ! command -v gz >/dev/null 2>&1; then
  echo "Gazebo is not installed. Run ./scripts/install_gazebo_ubuntu.sh first."
  exit 1
fi

if ! command -v g++ >/dev/null 2>&1; then
  echo "The C++ compiler is missing. Install it with: sudo apt-get install -y build-essential pkg-config"
  exit 1
fi

export GZ_SIM_SYSTEM_PLUGIN_PATH="${PROJECT_DIR}/plugins:${GZ_SIM_SYSTEM_PLUGIN_PATH:-}"
export PYTHONPATH="${PROJECT_DIR}/plugins:${PYTHONPATH:-}"
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"
export LIBGL_DRI3_DISABLE="${LIBGL_DRI3_DISABLE:-1}"

VIDEO_RUNTIME_DIR="${XDG_CACHE_HOME:-${HOME}/.cache}/intelligent-highway-ai-video"
export HIGHWAY_VIDEO_ANALYZER="${PROJECT_DIR}/scripts/video_ai_analyzer.py"
export HIGHWAY_VIDEO_MODEL="${VIDEO_RUNTIME_DIR}/yolo11n.onnx"
if [[ -x "${VIDEO_RUNTIME_DIR}/venv/bin/python3" ]]; then
  export HIGHWAY_VIDEO_PYTHON="${VIDEO_RUNTIME_DIR}/venv/bin/python3"
else
  export HIGHWAY_VIDEO_PYTHON="$(command -v python3)"
fi

PANEL_BUILD_DIR="${XDG_CACHE_HOME:-${HOME}/.cache}/intelligent-highway-ai-gazebo/gui"
PANEL_LIBRARY="${PANEL_BUILD_DIR}/libHighwayLayerPanel.so"
PANEL_NEEDS_BUILD=false

if [[ ! -f "${PANEL_LIBRARY}" ]]; then
  PANEL_NEEDS_BUILD=true
else
  for source_file in "${PROJECT_DIR}/gui/"*; do
    if [[ -f "${source_file}" && "${source_file}" -nt "${PANEL_LIBRARY}" ]]; then
      PANEL_NEEDS_BUILD=true
      break
    fi
  done
fi

if [[ "${PANEL_NEEDS_BUILD}" == "true" ]]; then
  echo "Building the live AI framework panel..."
  cmake -S "${PROJECT_DIR}/gui" -B "${PANEL_BUILD_DIR}" \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_CXX_COMPILER="$(command -v g++)"
  cmake --build "${PANEL_BUILD_DIR}" --parallel
else
  echo "Live AI framework panel is up to date."
fi
export GZ_GUI_PLUGIN_PATH="${PANEL_BUILD_DIR}:${GZ_GUI_PLUGIN_PATH:-}"

echo "Starting Agentic AI Highway Safety in Gazebo Jetty..."
echo "Agent output: gz topic --echo -t /highway/agent_alert"
echo "Passenger output: gz topic --echo -t /highway/passenger_display"
echo "Scenario: ./scripts/set_scenario.sh clear|fog|cutin|pedestrian|auto"
echo "Real video: use VIDEO FILE in the AI framework panel"

exec gz sim --force-version 10 -r "${PROJECT_DIR}/worlds/highway_safety.sdf"
