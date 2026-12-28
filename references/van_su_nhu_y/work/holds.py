"""Speed of both wrists in the still moments, and size of the bounce per beat.  python holds.py name ..."""

from bodykeys import height
from score import A, B_, K, OUT, T, band, gaussian_filter1d, np, sys, walk

HOLDS = [
    ("2 tay trái chống hông", "left", 2.9, 4.2),
    ("4 chữ V", "both", 8.9, 9.13),
    ("4 chữ V lần hai", "both", 10.82, 11.05),
    ("6 cằm tựa tay", "both", 14.9, 15.12),
    ("7 với xa", "both", 18.45, 18.72),
    ("9 giữ", "both", 22.35, 22.7),
    ("10 với xa", "both", 26.12, 26.35),
    ("12 giữ", "both", 30.0, 30.35),
    ("13 tay trái ra", "both", 32.0, 32.35),
    ("13 thế kết", "both", 33.05, 33.28),
]


def speed(c, fps):
    return np.linalg.norm(np.gradient(gaussian_filter1d(c, 0.04 * fps, axis=0), 1 / fps, axis=0), axis=1)


rows = {"dancer": {s: (np.arange(len(T)) / 30, speed(A[f"{s}_wr"], 30)) for s in ("left", "right")}}
tall = {"dancer": (T, height)}
for name in sys.argv[1:]:
    q = np.load(OUT / f"{name}.npz")["qpos"]
    w = walk(q)
    get = lambda link: w["P"][:, w["B"][link]]  # noqa: E731
    middle = (get("left_shoulder_pitch_link") + get("right_shoulder_pitch_link")) / 2
    rows[name[-2:]] = {
        s: (np.arange(len(q)) / 60, speed((get(f"{s}_wrist_yaw_link") - middle)[:, 1:], 60)) for s in ("left", "right")
    }
    tall[name[-2:]] = (np.arange(len(q)) / 60, 100 * (0.7 * middle[:, 2] + 0.3 * get("pelvis")[:, 2]))
for text, side, a, b in HOLDS:
    out = []
    for name, r in rows.items():
        sides = ("left", "right") if side == "both" else (side,)
        out.append(f"{name} " + "/".join(f"{r[s][1][(r[s][0] >= a) & (r[s][0] <= b)].mean():.2f}" for s in sides))
    print(f"{text:24s} {a:5.2f}-{b:5.2f} m/s:", " | ".join(out))
for name, (t, h) in tall.items():
    size = [np.ptp(h[(t >= 0.09 + 0.48 * k) & (t < 0.57 + 0.48 * k)]) for k in range(1, 69)]
    print(
        name,
        "height change inside one beat, cm: median %.1f, 25%% %.1f, 75%% %.1f; whole range %.1f"
        % (np.median(size), *np.percentile(size, [25, 75]), np.ptp(h)),
    )
