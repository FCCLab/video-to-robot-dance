#!/bin/bash
# The trained dances on the G1. Copy this folder to the robot and run it THERE. Needs only Docker.
# A new dance: prepare_dance.py on the workstation, copy dances/<dance>, then ./dance.sh start again.
#
#   ./dance.sh build         make the programs (needs internet, robot untouched)
#   ./dance.sh start         load the dances beside Unitree's controller (standby: moves nothing)
#   ./dance.sh list          the dances that are there
#   ./dance.sh dance NAME    THE ROBOT MOVES: it dances once, with its song, then Unitree takes it back.
#                            First stand it up in Unitree's walk (FSM 500 or 501), safety line on, space around it.
#   ./dance.sh give          stop the dance: Unitree takes the robot back. L2 + B on the remote = damping
#   ./dance.sh stop          the same, then the dance programs end
#   ./dance.sh status | logs
#
# G1_DDS_INTERFACE = network card to the robot's motors (see: ip addr, the one with 192.168.123.x), default eth0
# SONG_LATE_S      = seconds from sending the song to hearing it, default 0.30; larger = the song starts earlier
set -euo pipefail
cd "$(dirname "$0")"
NAME=robot-dance
inside() { docker exec $NAME "$@"; }
case "${1:-}" in
  build) docker compose build ;;
  start)
    others=$(docker ps --format '{{.Names}}' | grep -E 'g1-controller-(dance|sonic|walk506)' || true)
    [ -z "$others" ] || { echo "Another program that can move the robot is running, stop it first:" $others; exit 1; }
    mkdir -p dances runs
    docker compose up -d --force-recreate
    ;;
  list) ls dances ;;
  dance) docker exec -e SONG_LATE_S="${SONG_LATE_S:-}" $NAME sh -c 'exec /app/bin/dance_start "$DANCE_INTERFACE" "$1"' sh "${2:?which dance? see ./dance.sh list}" ;;
  give) inside sh -c 'echo give > /tmp/switch' ;;
  stop) docker compose stop ;;
  status) docker ps -a --filter "name=^$NAME$" --format '{{.Names}} {{.Status}}'; echo "in charge: $(inside cat /tmp/sonic_state)" ;;
  logs) docker logs --tail "${2:-60}" $NAME ;;
  *) sed -n '2,18p' "$0" ;;
esac
