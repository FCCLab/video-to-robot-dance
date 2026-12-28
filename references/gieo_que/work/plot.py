"""Small line charts with OpenCV (no matplotlib in this venv)."""
import numpy as np, cv2


def chart(panels, t0, t1, beats=None, width=2600, height=190, out="plot.jpg", title=""):
    """panels: [(name, (lo, hi), [(t, values, colour bgr, thickness), ...]), ...]"""
    left, top = 120, 34
    im = np.full((top + len(panels) * height + 30, width, 3), 255, np.uint8)
    X = lambda t: left + (np.asarray(t, float) - t0) / (t1 - t0) * (width - left - 10)
    cv2.putText(im, title, (left, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1, cv2.LINE_AA)
    for k, (name, (lo, hi), lines) in enumerate(panels):
        y0 = top + k * height
        Y = lambda v: y0 + 6 + (hi - np.clip(np.asarray(v, float), lo, hi)) / (hi - lo) * (height - 12)
        if beats is not None:
            for j, b in enumerate(beats):
                if t0 <= b <= t1:
                    x = int(X(b)); cv2.line(im, (x, y0), (x, y0 + height), (150, 150, 150) if j % 4 == 0 else (225, 225, 225), 1)
        step = [s for s in (1, 2, 5, 10, 20, 50, 100) if (hi - lo) / s <= 6.5][0]
        for v in np.arange(np.ceil(lo / step) * step, hi + 1e-6, step):
            y = int(Y(v)); cv2.line(im, (left, y), (width - 10, y), (0, 0, 0) if abs(v) < 1e-6 else (215, 215, 215), 1)
            cv2.putText(im, f"{v:g}", (left - 42, y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
        for t, v, col, lw in lines:
            s = (np.asarray(t) >= t0) & (np.asarray(t) <= t1)
            p = np.stack([X(np.asarray(t)[s]), Y(np.asarray(v)[s])], 1)
            cv2.polylines(im, [np.round(p * 8).astype(np.int32)], False, col, lw, cv2.LINE_AA, 3)
        cv2.rectangle(im, (left, y0), (width - 10, y0 + height), (120, 120, 120), 1)
        for j, part in enumerate(name.split("|")):
            cv2.putText(im, part, (4, y0 + 20 + 17 * j), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 160), 1, cv2.LINE_AA)
    for t in np.arange(np.ceil(t0 * 2) / 2, t1 + 1e-6, 0.5):
        cv2.putText(im, f"{t:g}", (int(X(t)) - 12, im.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(str(out), im, [cv2.IMWRITE_JPEG_QUALITY, 90])
