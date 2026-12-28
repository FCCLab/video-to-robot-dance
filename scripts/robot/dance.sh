#!/bin/bash
# The trained dances on the G1. Run ON THE ROBOT. Dances are started and stopped on the console: tab Dance.
# A new dance: prepare_dance.py on the workstation, then ./dance.sh start here.
#
#   ./dance.sh build    compile (robot untouched, no network)
#   ./dance.sh start    load it beside Unitree's controller (standby: it moves nothing)
#   ./dance.sh give     Unitree takes the robot back
#   ./dance.sh stop     Unitree takes the robot back, then it ends
#   ./dance.sh status | logs
set -euo pipefail
cd "$(dirname "$0")"
NAME=g1-controller-dance
APP=${DANCE_APP:-$HOME/.g1-controller-dance}
case "${1:-}" in
  build)
    mkdir -p "$APP"
    docker run --rm --network none --cpus "${CPUS:-2}" --cpu-shares 256 --user "$(id -u):$(id -g)" \
      -v "${SONIC_APP:-$HOME/.g1-controller-sonic/app}:/sonic:ro" -v "$PWD:/src:ro" -v "$PWD:/switch:ro" \
      -v "$APP:/out" --entrypoint bash "${IMAGE:-g1-deploy-dev:latest}" /src/build.sh
    ;;
  start) mkdir -p "$HOME/.g1-controller-dance-runs"; docker compose --profile robot up -d --force-recreate ;;
  give) docker exec $NAME sh -c 'echo give > /tmp/switch' ;;
  stop) docker compose --profile robot stop ;;
  status) docker ps -a --filter "name=^$NAME$" --format '{{.Names}} {{.Status}}'; docker exec $NAME cat /tmp/sonic_state ;;
  logs) docker logs --tail "${2:-60}" $NAME ;;
  *) sed -n '2,10p' "$0" ;;
esac
