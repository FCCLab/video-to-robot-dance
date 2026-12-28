#!/bin/bash
# Everything the skill needs, inside this folder: a Python environment (.venv) and public projects (third_party/).
#
#   ./setup.sh             video -> motion -> test in simulation -> videos (CPU is enough)
#   ./setup.sh training    also the parts for training: Isaac Lab and the G1's robot file (needs an NVIDIA GPU)
#
# Safe to run again: what is there already is kept.
set -euo pipefail
cd "$(dirname "$0")"

get() { # name, repository, commit, [folders to take; default: all]
  local name=$1 url=$2 commit=$3
  shift 3
  [ "$(git -C "third_party/$name" rev-parse HEAD 2>/dev/null)" = "$commit" ] && [ -e "third_party/$name/.ready" ] && return
  echo "== $name"
  mkdir -p "third_party/$name"
  git -C "third_party/$name" init -q
  git -C "third_party/$name" remote get-url origin >/dev/null 2>&1 || git -C "third_party/$name" remote add origin "$url"
  [ $# -gt 0 ] && git -C "third_party/$name" sparse-checkout set --no-cone "$@"
  git -C "third_party/$name" fetch -q --depth 1 --filter=blob:none origin "$commit"
  git -C "third_party/$name" checkout -q FETCH_HEAD
  touch "third_party/$name/.ready"
}

for program in git ffmpeg python3; do
  command -v $program >/dev/null || { echo "Please install $program first"; exit 1; }
done
for part in zscale:filters libx265:encoders; do
  ffmpeg -hide_banner -"${part#*:}" 2>/dev/null | grep -q "${part%%:*}" || echo "Note: ffmpeg has no ${part%%:*}: HDR videos will not work"
done

get GMR https://github.com/YanjieZe/GMR.git 25f56db79ac411258b377b6d4ccba0c8ff3372ac '/*' '!/assets/*' '/assets/unitree_g1/'
get RoboJuDo https://github.com/humanoidintelligence/RoboJuDo.git b756c333748788a23ae5c14e5824f906e2bed6a1 /assets/robots/g1/ '/LICENSE*'
get unitree_rl_lab https://github.com/unitreerobotics/unitree_rl_lab.git 4960b84732b0c2ec593dccbfe963fda1bcd7b1e3

[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/python -c 'import torch' 2>/dev/null || .venv/bin/pip install -q torch --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install -q -r scripts/requirements.txt
.venv/bin/pip install -q -e third_party/GMR

# the example dance, ready to try
for dance in assets/dances/*/; do
  name=$(basename "$dance")
  [ -e "scripts/out/$name" ] || { mkdir -p scripts/out && cp -r "$dance" "scripts/out/$name"; }
done

if [ "${1:-}" = training ]; then
  get IsaacLab https://github.com/isaac-sim/IsaacLab.git "$(git ls-remote https://github.com/isaac-sim/IsaacLab.git 'refs/tags/v2.3.2^{}' refs/tags/v2.3.2 | tail -1 | cut -f1)"
  get unitree_ros https://github.com/unitreerobotics/unitree_ros.git be7cab11443e37044c0b548a1073b0012f411133 /robots/g1_description/
  .venv/bin/python scripts/train/use_urdf.py third_party/unitree_rl_lab third_party/unitree_ros
  echo "Isaac Sim itself: follow https://isaac-sim.github.io/IsaacLab for Isaac Lab 2.3.2 (its source is in third_party/IsaacLab),"
  echo "then: export LAB_PYTHON=/path/to/the/python/of/that/environment"
fi
echo "Ready. Try:  cd scripts && ../.venv/bin/python dance_sim.py hai_doa_hoa_mua_xuan --video"
