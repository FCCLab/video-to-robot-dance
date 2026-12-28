#!/bin/bash
# The robot's own programs against a simulated G1, on a PC, in a container WITHOUT network.
#   ./test_in_sim.sh [--dance NAME --seconds 36] [--freeze]        needs: ../../../setup.sh, prepare_dance.py NAME
set -euo pipefail
cd "$(dirname "$0")"
SKILL=$(cd ../../.. && pwd)
docker build -q --target test -t robot-dance:test .. >/dev/null
mkdir -p "$SKILL/scripts/out/robot_test"
docker run --rm --network none --ipc host --cap-add NET_ADMIN --cap-add SYS_NICE --ulimit rtprio=60 -e DANCE_INTERFACE=lo \
  -v "$SKILL:/skill:ro" -v "$SKILL/scripts/robot/dances:/dances:ro" -v "$SKILL/scripts/out/robot_test:/runs" \
  -e MUJOCO_GL=off --entrypoint bash robot-dance:test -c '
    ip link set lo multicast on; ip route add 224.0.0.0/4 dev lo
    /entrypoint.sh --no-crc > /runs/programs.log 2>&1 & service=$!
    until grep -q "waiting for robot" /runs/programs.log; do kill -0 $service || { cat /runs/programs.log; exit 1; }; sleep 0.5; done
    python3 /skill/scripts/robot/test/robot_dds_sim.py /runs/test.npz "$@"; result=$?
    pkill -CONT -f "/app/bin/dance lo"; kill -TERM $service; wait $service
    grep "switch\]\|dance\]" /runs/programs.log; exit $result' sh "$@"
