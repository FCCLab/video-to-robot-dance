"""Flicks of the hands (fast turn of the fingers in the picture) and the bounce, against the beat.  python flicks.py [robot ...]"""

from bodykeys import height
from score import A, N, OUT, T, fingertip, gaussian_filter1d, np, sys, walk
from scipy.signal import find_peaks

SIDES = (("right", -1), ("left", 1))


def phase(t):
    """s after the nearest beat (- = before)"""
    x = ((t - 0.09) / 0.48) % 1
    return 0.48 * (x if x < 0.6 else x - 1)


def rate(direction):
    """rad/s of the finger direction in the picture"""
    return np.linalg.norm(np.gradient(gaussian_filter1d(direction, 0.7, axis=0), axis=0), axis=1) * 30


dancer = {s: rate(A[f"{s}_fing"] * np.clip(A[f"{s}_hand"], 0, 1)[:, None]) for s, _ in SIDES}
flicks = {s: find_peaks(v, height=7.5, distance=3)[0] for s, v in dancer.items()}
if len(sys.argv) == 1:
    for s, _ in SIDES:
        print(
            s, "time: s after the beat (rad/s)", " ".join(f"{T[i]:.2f}:{phase(T[i]):+.2f}({dancer[s][i]:.0f})" for i in flicks[s])
        )
    low, high = find_peaks(-height, prominence=1.2)[0], find_peaks(height, prominence=1.2)[0]
    print(
        "low points after the beat: median %.2f s; high points: %.2f s"
        % tuple(np.median([((T[i] - 0.09) % 0.48) for i in k]) for k in (low, high))
    )
for name in sys.argv[1:]:
    q = np.load(OUT / f"{name}.npz")["qpos"]
    w = walk(q)
    at = np.clip(np.round(T * 60).astype(int), 0, len(q) - 1)
    total, found, late, size, lost, off = 0, 0, [], [], [], []
    for s, sg in SIDES:
        mine = rate((fingertip(w["M"][at][:, w["B"][f"{s}_wrist_yaw_link"]], sg) * [1, sg, 1])[:, 1:])
        for i in flicks[s]:
            total += 1
            near = np.arange(max(i - 3, 0), min(i + 4, N))
            k = near[mine[near].argmax()]
            if mine[k] > 0.6 * dancer[s][i]:
                found += 1
                # finer: shift of the robot's rate curve that fits the dancer's best
                wide = np.arange(max(i - 4, 0), min(i + 5, N))
                shifts = np.arange(-4, 4.01, 0.25)
                fit = [
                    np.interp(wide + x, np.arange(N), mine)
                    @ dancer[s][wide]
                    / np.linalg.norm(np.interp(wide + x, np.arange(N), mine))
                    for x in shifts
                ]
                late.append(shifts[int(np.argmax(fit))] / 30)
                off.append(f"{T[i]:.2f}{s[0]}:{1000 * late[-1]:+.0f}")
                size.append(mine[k] / dancer[s][i])
            else:
                lost.append(f"{T[i]:.2f}{s[0]}")
    print(
        f"{name}: {found} of {total} flicks of the dancer, {1000 * np.mean(late):+.0f} ms late, {np.mean(size):.2f} x as fast; missing: {' '.join(lost)}"
    )
    print("  ms late:", " ".join(x for x in off if abs(float(x.split(":")[1])) > 32))
