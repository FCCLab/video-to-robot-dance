"""Turn a trained dance (scripts/out/<dance>) into dances/<dance>/ for the robot. Run on the workstation.
A file song.* in scripts/out/<dance> (sound or video) becomes the song the robot plays.

python prepare_dance.py hai_doa_hoa_mua_xuan
"""

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
TRAINED = HERE.parent / "out"
FPS = 60


def main(name):
    source, target = TRAINED / name, HERE / "dances" / name
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy(source / "policy/exported/policy.onnx", target / "policy.onnx")
    cfg = yaml.safe_load((source / "policy/params/deploy.yaml").read_text())
    assert cfg["step_dt"] == 0.02
    action = cfg["actions"]["JointPositionAction"]
    motion = np.loadtxt(source / f"{name}_60hz.csv", delimiter=",")  # root xyz, quaternion xyzw, 29 joints
    lists = [cfg["joint_ids_map"], cfg["stiffness"], cfg["damping"], cfg["default_joint_pos"]]
    lists += [action["scale"], action["offset"]]
    frames = np.hstack([motion[:, [6, 3, 4, 5]], motion[:, 7:]])  # quaternion wxyz, 29 joints
    with open(target / "motion.txt", "w") as f:
        f.write(f"{FPS} {len(frames)}\n")
        for values in lists:
            assert len(values) == 29
            f.write(" ".join(map(str, values)) + "\n")
        np.savetxt(f, frames, fmt="%.6f")
    for song in sorted(source.glob("song.*"))[:1]:  # second 0 of the song = first moment of the dance
        probe = ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=duration", "-of", "csv=p=0", song]
        seconds = float(subprocess.run(probe, capture_output=True, text=True, check=True).stdout)
        sound = f"loudnorm=I=-14:TP=-1.5,afade=t=out:st={seconds - 1:.2f}:d=1"  # once, its own end faded
        command = ["ffmpeg", "-y", "-v", "error", "-i", song, "-vn", "-af", sound, "-ac", "1", "-ar", "16000", target / "song.wav"]
        subprocess.run(command, check=True)
    print(target, f"{(len(frames) - 1) / FPS:.1f} s")


if __name__ == "__main__":
    for dance in sys.argv[1:]:
        main(dance)
