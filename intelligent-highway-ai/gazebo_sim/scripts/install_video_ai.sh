#!/usr/bin/env bash
set -euo pipefail

RUNTIME_DIR="${XDG_CACHE_HOME:-${HOME}/.cache}/intelligent-highway-ai-video"
VENV_DIR="${RUNTIME_DIR}/venv"
MODEL_PATH="${RUNTIME_DIR}/yolo11n.onnx"
MODEL_URL="https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.onnx"

mkdir -p "${RUNTIME_DIR}"

if ! dpkg -s python3-venv >/dev/null 2>&1; then
  SUDO=""
  if [[ "${EUID}" -ne 0 ]]; then
    SUDO="sudo"
  fi
  ${SUDO} apt-get update
  ${SUDO} apt-get install -y python3-venv
fi

if [[ ! -x "${VENV_DIR}/bin/pip" ]]; then
  python3 -m venv --clear "${VENV_DIR}"
fi

"${VENV_DIR}/bin/python3" -m pip install --upgrade pip
"${VENV_DIR}/bin/python3" -m pip install \
  "opencv-python-headless>=4.10,<5" \
  "numpy>=1.26,<3" \
  "onnxruntime>=1.20,<2"

if [[ ! -s "${MODEL_PATH}" ]]; then
  curl -fL --retry 3 --progress-bar "${MODEL_URL}" -o "${MODEL_PATH}"
fi

echo "Video AI runtime ready."
echo "Python: ${VENV_DIR}/bin/python3"
echo "Model:  ${MODEL_PATH}"
