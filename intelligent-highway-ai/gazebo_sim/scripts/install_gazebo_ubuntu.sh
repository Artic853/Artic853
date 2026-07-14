#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

if [[ "${EUID}" -eq 0 ]]; then
  SUDO=""
else
  SUDO="sudo"
fi

if [[ "$(. /etc/os-release && echo "${VERSION_CODENAME}")" != "noble" ]]; then
  echo "This installer targets Ubuntu 24.04 (noble)."
  exit 1
fi

${SUDO} apt-get update
${SUDO} apt-get install -y curl lsb-release gnupg

${SUDO} curl -fsSL https://packages.osrfoundation.org/gazebo.gpg \
  --output /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg

echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] https://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" \
  | ${SUDO} tee /etc/apt/sources.list.d/gazebo-stable.list >/dev/null

${SUDO} apt-get update
${SUDO} apt-get install -y \
  build-essential \
  pkg-config \
  gz-jetty \
  python3-gz-sim10 \
  python3-gz-transport15 \
  python3-gz-msgs12

echo
echo "Gazebo installation complete."
gz sim --versions || true
echo "Run the highway simulation with: ./scripts/run_gazebo.sh"
