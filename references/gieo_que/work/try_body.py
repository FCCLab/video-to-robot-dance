"""Only hips, chest and legs again, with the arms of an earlier result (seconds instead of minutes, to try a change).
python try_body.py out/v10m.npz than.yaml out/test.npz"""
import sys

import balance
import body_stage
import choreograph as ch
import numpy as np
import polish as po
import yaml

if __name__ == "__main__":
    old, plan, out = np.load(sys.argv[1]), yaml.safe_load(open(sys.argv[2])), sys.argv[3]
    model = ch.robot_model()
    q, info = body_stage.move_body(model, plan, old["qpos"][:, po.ARM :].copy(), rounds=6)
    np.savez(out, qpos=q, fps=ch.FPS, source_time=old["source_time"])
    tracks = {f"{s}_{k}": v for s, x in info["tracks"].items() for k, v in x.items()}
    np.savez(out.replace(".npz", "_info.npz"), zmp=info["zmp"], up=info["up"], torque=info["torque"], **tracks)
    balance.close_pool()
