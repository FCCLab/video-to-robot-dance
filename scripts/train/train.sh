#!/bin/bash
# Usage: train.sh npz|train|play [options of the unitree_rl_lab script]. Runs at low priority, output in ../out/train.
# DANCE_NAME names the log folder, DANCE_MOTION is the motion .npz. Start two trainings at least 10 s apart.
# First: ../../setup.sh training. LAB_PYTHON is the python of the Isaac Lab environment, LAB_DIR another place for the checkouts.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
GIT=${LAB_DIR:-$(cd "$HERE/../../third_party" && pwd)}
export UNITREE_RL_LAB=${UNITREE_RL_LAB:-$GIT/unitree_rl_lab}
SRC=$GIT/IsaacLab/source
export PYTHONPATH=$HERE:$UNITREE_RL_LAB/source/unitree_rl_lab:$SRC/isaaclab:$SRC/isaaclab_assets:$SRC/isaaclab_tasks:$SRC/isaaclab_rl:$SRC/isaaclab_mimic
export DANCE_MOTION=${DANCE_MOTION:-$HERE/../out/train/${DANCE_NAME:-dance}.npz}
export OMNI_KIT_ACCEPT_EULA=YES PYTHONUNBUFFERED=1 OMP_NUM_THREADS=4
unset DISPLAY
mkdir -p "$HERE/../out/train"
cd "$HERE/../out/train"
exec nice -n 15 "${LAB_PYTHON:?set LAB_PYTHON to the python of the Isaac Lab environment}" "$HERE/run.py" "$@"
