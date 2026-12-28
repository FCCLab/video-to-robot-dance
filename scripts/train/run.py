"""Run a script of unitree_rl_lab with our dance task added.

  run.py npz   -f dance_60hz.csv --output_name dance.npz --headless     motion for Isaac Lab
  run.py train --headless --num_envs 4096 --max_iterations 10000        learn (DANCE_MOTION=dance.npz)
  run.py play  --headless ...                                           watch / export the policy

Use train.sh, which sets the paths.
"""

import os
import runpy
import sys
from pathlib import Path

LAB = Path(os.environ["UNITREE_RL_LAB"])
SCRIPTS = {"npz": "mimic/csv_to_npz.py", "train": "rsl_rl/train.py", "play": "rsl_rl/play.py"}


def main():
    script = LAB / "scripts" / SCRIPTS[sys.argv.pop(1)]
    if "rsl_rl" in str(script):
        import gymnasium

        gymnasium.register(
            id="Unitree-G1-29dof-Mimic-Hai-Doa-Hoa-Mua-Xuan",
            entry_point="isaaclab.envs:ManagerBasedRLEnv",
            disable_env_checker=True,
            kwargs={
                "env_cfg_entry_point": "dance_task:DanceEnvCfg",
                "play_env_cfg_entry_point": "dance_task:DancePlayEnvCfg",
                "rsl_rl_cfg_entry_point": "dance_task:DanceRunnerCfg",
            },
        )
        sys.argv += ["--task", "Unitree-G1-29dof-Mimic-Hai-Doa-Hoa-Mua-Xuan"]
    sys.argv[0] = str(script)
    sys.path.insert(0, str(script.parent))
    runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()
