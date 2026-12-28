from lib import *

B_ = np.load(E / "dancer_body.npz")
K = 1.155
T = np.arange(N) / 30
d = (B_["head"] - B_["sh"]) / K
print(
    "face centre above the middle of the shoulders, robot m: median %.3f  10%% %.3f 90%% %.3f; sideways median %.3f 10%% %.3f 90%% %.3f"
    % (np.median(d[:, 1]), *np.percentile(d[:, 1], [10, 90]), np.median(d[:, 0]), *np.percentile(d[:, 0], [10, 90]))
)
S_ = np.load(OUT / "van_su_nhu_y_be_gai.npz")["raw"]
# chin and eyebrows from the 68 face points (23..90): 23..39 jaw, chin = 23+8
W = np.load(E / "world0.npz")["W"]
print(W.shape)
if W.shape[1] >= 91:
    sh = W[:, [5, 6]].mean(1)[:, :2]
    jaw = (W[:, 23 + 8, :2] - sh) / K
    brow = (W[:, 23 + 17 : 23 + 27, :2].mean(1) - sh) / K
    eyes = (W[:, [1, 2], :2].mean(1) - sh) / K
    print(
        "chin up %.3f, eyes up %.3f, brows up %.3f, face half width %.3f"
        % (
            np.median(jaw[:, 1]),
            np.median(eyes[:, 1]),
            np.median(brow[:, 1]),
            np.median(np.abs(W[:, 23, 0] - W[:, 23 + 16, 0])) / 2 / K,
        )
    )
A = np.load(E / "arms.npz")
for s in ("right", "left"):
    w = A[s + "_wr"]
    f = w + 0.10 * A[s + "_fing"] * np.clip(A[s + "_hand"], 0, 1)[:, None]  # middle of the hand
    face = (np.abs(f[:, 0]) < 0.11) & (f[:, 1] > 0.02) & (f[:, 1] < 0.33)
    k = np.flatnonzero(face)
    g = np.split(k, np.flatnonzero(np.diff(k) > 2) + 1)
    print(s, "hand before the face at", [(round(x[0] / 30, 2), round(x[-1] / 30, 2)) for x in g if len(x)])
