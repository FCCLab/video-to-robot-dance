"""How far a robot motion is from the dancer in every step.  python steps_table.py name ..."""

import yaml
from score import A, B_, D, K, MASK, N, O, OUT, Ro, T, band, chest_yaw, fingertip, gaussian_filter1d, np, sys, walk

NAMES = yaml.safe_load((D / "van_su_nhu_y_be_gai_ten_buoc.yaml").read_text())
STARTS = sorted(float(k) for k in NAMES)


def curves(name):
    q = np.load(OUT / f"{name}.npz")["qpos"]
    w = walk(q)
    P, M, B = w["P"], w["M"], w["B"]
    at = np.clip(np.round(T * 60).astype(int), 0, len(q) - 1)
    get = lambda link: P[at][:, B[link]]  # noqa: E731
    middle = (get("left_shoulder_pitch_link") + get("right_shoulder_pitch_link")) / 2
    pelvis = get("pelvis")
    out = {}
    wrist, elbow, finger = [], [], []
    for s, sg in (("left", 1), ("right", -1)):
        flip = [1, sg, 1]
        wrist.append(100 * np.linalg.norm(((get(f"{s}_wrist_yaw_link") - middle) * flip)[:, 1:] - A[f"{s}_wr"], axis=1))
        elbow.append(100 * np.linalg.norm(((get(f"{s}_elbow_link") - middle) * flip)[:, 1:] - A[f"{s}_el"], axis=1))
        f = (fingertip(M[at][:, B[f"{s}_wrist_yaw_link"]], sg) * flip)[:, 1:]
        size = np.maximum(np.linalg.norm(f, axis=1), 1e-3)
        angle = np.degrees(np.arccos(np.clip((f * A[f"{s}_fing"]).sum(1) / size, -1, 1)))
        finger.append(np.where(A[f"{s}_hand"] > 0.55, angle, np.nan))
    out["wrist cm"], out["elbow cm"], out["fingers deg"] = np.mean(wrist, 0), np.mean(elbow, 0), np.nanmean(finger, 0)
    hip = 100 * gaussian_filter1d(0.5 * (B_["hip"][:, 0] + B_["sil"]), 1.5) / K
    out["hips side cm"] = np.abs(100 * pelvis[:, 1] - hip)
    chest = Ro.from_matrix(M[at][:, B["torso_link"]]).as_euler("ZYX", degrees=True)[:, 0]
    out["chest turn deg"] = np.abs(chest - chest_yaw(T))
    lean = np.degrees(np.arctan2(middle[:, 1] - pelvis[:, 1], middle[:, 2] - pelvis[:, 2]))
    out["lean deg"] = np.abs(lean - O["lean"])
    line = Ro.from_matrix(M[at][:, B["pelvis"]]).as_euler("ZYX", degrees=True)[:, 2]
    out["hip line deg"] = np.abs(line - O["hip_line"])
    out["_height"] = band(middle[:, 2])
    return out


dancer = band(gaussian_filter1d(B_["sh"][:, 1], 1) / K)
data = {name: curves(name) for name in sys.argv[1:]}
print("mean difference to the dancer, " + " | ".join(n.split("_g1_")[-1] for n in data))
for a, b in zip(STARTS, STARTS[1:] + [33.3]):
    part = (T >= a) & (T < b) & MASK
    cells = []
    for key in ("wrist cm", "elbow cm", "fingers deg", "hips side cm", "chest turn deg", "lean deg", "hip line deg"):
        cells.append(f"{key} " + " | ".join(f"{np.nanmean(x[key][part]):.1f}" for x in data.values()))
    wave = " | ".join(
        f"{np.corrcoef(dancer[part], x['_height'][part])[0, 1]:.2f} x{x['_height'][part].std() / dancer[part].std():.2f}"
        for x in data.values()
    )
    print(f"{a:5.2f} {str(NAMES[a if a in NAMES else int(a)])[:30]:30s}", "; ".join(cells) + "; bounce " + wave)
