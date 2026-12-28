"""Puts a finished motion into the project: NAME.npz (qpos, fps, source_time) and NAME_60hz.csv (quaternion x y z w).
python export.py out/v10_final.npz gieo_que_ao_den_g1_v10_ket"""
import sys

import numpy as np

from lib import OUT

motion, name = sys.argv[1], sys.argv[2]
assert name.startswith("gieo_que_ao_den_g1_v10"), "only files of version 10 are written into the project"
data = np.load(motion)
q = data["qpos"]
assert np.isfinite(q).all() and abs(np.linalg.norm(q[:, 3:7], axis=1) - 1).max() < 1e-6
np.savez(OUT / f"{name}.npz", qpos=q, fps=data["fps"], source_time=data["source_time"])
np.savetxt(OUT / f"{name}_60hz.csv", np.hstack([q[:, :3], q[:, [4, 5, 6, 3]], q[:, 7:]]), delimiter=",", fmt="%.6f")
print(OUT / f"{name}.npz", q.shape, f"{len(q) / float(data['fps']):.1f} s")
print(OUT / f"{name}_60hz.csv")
