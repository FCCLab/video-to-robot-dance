import time, sys, numpy as np, yaml
from body_stage import *
from balance import *
import balance
model = ch.robot_model()
plan = yaml.safe_load(open("than.yaml"))
n = int(sys.argv[1])
old = np.load(ch.OUT / "gieo_que_ao_den_g1_v9_ket.npz")["qpos"]
arms = old[np.minimum(np.arange(n), len(old) - 1), 22:]
times = np.arange(n) / 60
a = time.time()
tracks = foot_tracks(plan["feet"], times); body = body_curves(plan, times); middle = support_middle(tracks)
hips = np.c_[middle[:, 0] - 0.02, body[:, 0], ch.STAND - body[:, 1]]
print("tracks", time.time() - a, flush=True); a = time.time()
need = sink_where_short(model, body, hips, tracks, arms); print("sink", time.time() - a, need.max(), (need > 0.002).mean(), flush=True); a = time.time()
hips[:, 2] -= need
q, mis = stand(model, body, hips, tracks, arms); print("stand", time.time() - a, mis[:, :, 0].max(), mis[:, :, 1].max(), flush=True); a = time.time()
np.savez("prof.npz", q=q)
w = weight_and_hips(model, q); print("com", time.time() - a, flush=True); a = time.time()
p, z, s = plan_weight(np.c_[middle[:, 0], w[:, 1]], w[:, 2], tracks, np.zeros((n, 2))); print("qp", time.time() - a, s.max(), flush=True)
