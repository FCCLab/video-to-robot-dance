#!/usr/bin/env bash
# Builds van_su_nhu_y_be_gai_g1_v9 again from the plans and checks it (about 5 minutes).
#   bash dung_lai.sh           writes than.yaml and tay.yaml again, then the motion
#   bash dung_lai.sh --keep    uses than.yaml and tay.yaml as they are (after changing them by hand)
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
export MUJOCO_GL=egl OMP_NUM_THREADS=2
BASE=van_su_nhu_y_be_gai_g1_v8
NAME=van_su_nhu_y_be_gai_g1_v9
run() { nice -n 10 "python" "$@" 2>&1 | grep -v -i "xrobot\|^fine\|Exception ignored\|Traceback\|mujoco/egl\|eglGetCurrentContext\|self.free()\|EGL.eglGetCurrentContext" || true; }

[ "${1:-}" = "--keep" ] || run plan_body.py
run whole_body_steps.py $BASE --body than.yaml --name $NAME --only body
[ "${1:-}" = "--keep" ] || run plan_arms.py
run whole_body_steps.py $BASE --body than.yaml --arms tay.yaml --name $NAME --no-video
run score.py $BASE $NAME
run hand_gap.py $NAME
