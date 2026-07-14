#!/usr/bin/env bash
set -euo pipefail

SCENARIO="${1:-auto}"

case "${SCENARIO}" in
  auto|clear|fog|cutin|pedestrian) ;;
  *)
    echo "Usage: $0 auto|clear|fog|cutin|pedestrian"
    exit 1
    ;;
esac

gz topic \
  -t /highway/scenario \
  -m gz.msgs.StringMsg \
  -d 0.2 \
  -p "data: '${SCENARIO}'"

echo "Scenario command sent: ${SCENARIO}"
