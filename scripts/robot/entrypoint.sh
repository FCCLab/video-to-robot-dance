#!/bin/bash
# The dances in standby + the switch program (shared with SONIC). Unitree keeps balancing the robot until "take".
# docker stop: first the robot goes back to Unitree, then the dance program ends.
set -u
rm -f /tmp/keys /tmp/switch /tmp/sonic_ready
mkfifo -m 600 /tmp/keys /tmp/switch
exec 3<>/tmp/keys 4<>/tmp/switch
export SWITCH_NAME=dance SWITCH_LABEL="Dance"

/app/bin/dance "$DANCE_INTERFACE" /dances "$@" <&3 &
dancer=$!
/app/bin/sonic_switch "$DANCE_INTERFACE" <&4 &
switch=$!

finish() {
  echo "stop asked: back to Unitree, then end"
  kill -TERM "$switch" 2>/dev/null
  while kill -0 "$switch" 2>/dev/null; do sleep 0.05; done
  printf O >&3
}
trap finish TERM INT
while kill -0 "$dancer" 2>/dev/null; do
  wait -n "$dancer" "$switch"
  # without the switch program it must not go on
  kill -0 "$switch" 2>/dev/null || printf O >&3
  sleep 0.2
done
kill -TERM "$switch" 2>/dev/null
wait
