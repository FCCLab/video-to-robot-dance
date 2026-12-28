import cv2, numpy as np


class Panel:
    def __init__(s, w, h, xlim, ylim, title="", beats=(), strong=(), xt=0.5, yt=None, left=60, bottom=22, top=22):
        s.w, s.h, s.x0, s.x1, s.y0, s.y1 = w, h, *xlim, *ylim
        s.l, s.b, s.t = left, bottom, top
        s.im = np.full((h, w, 3), 255, np.uint8)
        for b in beats:
            if xlim[0] <= b <= xlim[1]:
                cv2.line(s.im, s.p(b, s.y0), s.p(b, s.y1), (215, 215, 215), 1)
        for b in strong:
            if xlim[0] <= b <= xlim[1]:
                cv2.line(s.im, s.p(b, s.y0), s.p(b, s.y1), (120, 190, 255), 1)
        yt = yt or (s.y1 - s.y0) / 4
        v = np.ceil(s.y0 / yt) * yt
        while v <= s.y1 + 1e-9:
            cv2.line(s.im, s.p(s.x0, v), s.p(s.x1, v), (235, 235, 235) if abs(v) > 1e-9 else (150, 150, 150), 1)
            cv2.putText(s.im, f"{v:g}", (4, s.p(0, v)[1] + 4), 0, 0.42, (90, 90, 90), 1, cv2.LINE_AA)
            v += yt
        v = np.ceil(s.x0 / xt) * xt
        while v <= s.x1 + 1e-9:
            x = s.p(v, s.y0)[0]
            cv2.line(s.im, (x, h - bottom), (x, h - bottom + 4), (90, 90, 90), 1)
            cv2.putText(s.im, f"{v:g}", (x - 10, h - 6), 0, 0.42, (90, 90, 90), 1, cv2.LINE_AA)
            v += xt
        cv2.putText(s.im, title, (left + 4, 15), 0, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
        s.k = left + 12 + 9 * len(title)

    def p(s, x, y):
        return (
            int(s.l + (x - s.x0) / (s.x1 - s.x0) * (s.w - s.l - 8)),
            int(s.h - s.b - (y - s.y0) / (s.y1 - s.y0) * (s.h - s.b - s.t)),
        )

    def line(s, x, y, col, lw=2, name=None):
        x = np.asarray(x, float)
        y = np.asarray(y, float)
        m = (x >= s.x0) & (x <= s.x1)
        pts = np.array([s.p(a, np.clip(b, s.y0, s.y1)) for a, b in zip(x[m], y[m])], np.int32)
        if len(pts) > 1:
            cv2.polylines(s.im, [pts], False, col, lw, cv2.LINE_AA)
        if name:
            cv2.putText(s.im, name, (s.k, 15), 0, 0.5, col, 1, cv2.LINE_AA)
            s.k += 12 + 9 * len(name)
        return s

    def dots(s, x, y, col, r=3):
        for a, b in zip(x, y):
            if s.x0 <= a <= s.x1:
                cv2.circle(s.im, s.p(a, np.clip(b, s.y0, s.y1)), r, col, -1, cv2.LINE_AA)
        return s

    def text(s, x, y, t, col=(0, 0, 0), k=0.45):
        cv2.putText(s.im, t, s.p(x, y), 0, k, col, 1, cv2.LINE_AA)
        return s


BLACK = (0, 0, 0)
BLUE = (200, 110, 20)
RED = (40, 40, 220)
GREEN = (60, 150, 40)
PURPLE = (170, 40, 140)
ORANGE = (0, 140, 255)
BEAT0, PER = 0.09, 0.48
beats = BEAT0 + PER * np.arange(0, 70)
strong = 1.05 + 4 * PER * np.arange(0, 18)
