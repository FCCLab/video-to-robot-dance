"""Picture effects for camera_moves.py --effects, from the plan of the dance: petals, glints, soft flashes, warm glow.

Petals live in the picture of the robot, so they grow and move with the camera like real ones in the room.
"""

import cv2
import numpy as np

PINK = [(203, 178, 255), (188, 150, 250), (222, 205, 255), (170, 120, 240)]  # bgr


def petal(size, colour, blur):
    """One petal seen from the front, bgr and cover 0..1."""
    big = np.zeros((128, 128), np.uint8)
    a = np.linspace(0, 2 * np.pi, 80)
    round_ = 1 - 0.16 * np.exp(-(((a - np.pi / 2 + np.pi) % (2 * np.pi) - np.pi) / 0.22) ** 2)  # notch at the top
    x = 64 + 34 * np.sin(a - np.pi) * round_ * (0.8 + 0.2 * np.cos(a))
    y = 64 - 46 * np.cos(a - np.pi) * round_
    cv2.fillPoly(big, [np.int32(np.stack([x, y], 1))], 255, cv2.LINE_AA)
    cover = cv2.GaussianBlur(big, (0, 0), 1.2 + blur * 7).astype(np.float32) / 255
    shade = np.linspace(1.03, 0.8, 128)[:, None] - 0.04 * np.exp(-(((np.arange(128) - 64) / 5.0) ** 2))[None]
    image = np.clip(np.array(colour, np.float32) * shade[..., None], 0, 255)
    return cv2.resize(image, (size, size), interpolation=cv2.INTER_AREA), cv2.resize(cover, (size, size), interpolation=cv2.INTER_AREA)


class Effects:
    def __init__(self, plan, drop, period):
        rng = np.random.default_rng(3)
        self.plan, self.white = plan, 255  # white: value of paper white in the picture (camera_moves.py --hdr)
        self.when = lambda beat: drop + beat * period
        self.shapes = [(petal(96, c, b), b) for c in PINK for b in (0.0, 0.0, 0.5)]
        self.petals = []
        for beat, (points, number, speed) in plan.get("petals", {}).items():
            for k in range(number):
                x, y = points[k % len(points)]
                angle = rng.uniform(0, 2 * np.pi)
                v = speed * rng.uniform(0.25, 1) * np.array([np.cos(angle), 0.75 * np.sin(angle) - 0.3])
                self.petals.append({"t": self.when(beat) + rng.uniform(-0.03, 0.22), "p": np.array([x, y]) + rng.normal(0, 25, 2), "v": v,
                                    "size": rng.uniform(26, 58), "shape": rng.integers(len(self.shapes)), "spin": rng.uniform(-3, 3), "roll": rng.uniform(2, 5),
                                    "phase": rng.uniform(0, 6.3), "fall": rng.uniform(90, 200), "life": rng.uniform(1.6, 3.0)})

    def draw(self, image, t, scale, left, top):
        height, width = image.shape[:2]
        for p in self.petals:
            age = t - p["t"]
            if not 0 < age < p["life"]:
                continue
            place = p["p"] + p["v"] * (1 - np.exp(-2.6 * age)) / 2.6 + [28 * np.sin(2.2 * age + p["phase"]), p["fall"] * age * min(1, age)]
            centre = (place - [left, top]) * scale
            (colour, cover), blur = self.shapes[p["shape"]]
            size = p["size"] * scale * (1.7 if blur else 1) * min(1, age / 0.12)
            box = int(size) + 2
            x0, y0 = int(centre[0]) - box, int(centre[1]) - box
            if x0 >= width or y0 >= height or x0 + 2 * box <= 0 or y0 + 2 * box <= 0:
                continue
            turn, thin = p["spin"] * age + p["phase"], 0.3 + 0.7 * abs(np.cos(p["roll"] * age + p["phase"]))
            c, s = np.cos(turn) * size / 96, np.sin(turn) * size / 96
            m = np.float32([[c * thin, -s, 0], [s * thin, c, 0]])
            m[:, 2] = [centre[0] - x0, centre[1] - y0] - m[:, :2] @ [48, 48]
            a = cv2.warpAffine(cover, m, (2 * box, 2 * box))
            b = cv2.warpAffine(colour, m, (2 * box, 2 * box), borderMode=cv2.BORDER_REPLICATE)
            u0, v0, u1, v1 = max(0, -x0), max(0, -y0), min(2 * box, width - x0), min(2 * box, height - y0)
            a = a[v0:v1, u0:u1, None] * min(1, (p["life"] - age) / 0.5) * (0.8 if blur else 0.95)
            part = image[y0 + v0 : y0 + v1, x0 + u0 : x0 + u1]
            part[:] = (part * (1 - a) + b[v0:v1, u0:u1] * a).astype(np.uint8)
        light = np.zeros((height // 4, width // 4, 3), np.float32)
        for beat, points in self.plan.get("glints", {}).items():
            for k, (x, y) in enumerate(points):
                age = t - self.when(beat) - 0.09 * k
                if 0 < age < 0.45:
                    power = np.sin(np.pi * age / 0.45) ** 1.5
                    cx, cy = (x - left) * scale / 4, (y - top) * scale / 4
                    yy, xx = np.mgrid[0 : height // 4, 0 : width // 4].astype(np.float32)
                    dx, dy = np.abs(xx - cx), np.abs(yy - cy)
                    long = 15 * scale * power + 1
                    star = np.exp(-dx / long - dy / 1.3) + np.exp(-dy / long - dx / 1.3) + 0.8 * np.exp(-(dx**2 + dy**2) / (2 * (4 * scale) ** 2))
                    light += (star * power * 255)[..., None] * np.float32([1.0, 0.97, 0.92])
        for beat, power in self.plan.get("glow", {}).items():
            age = t - self.when(beat)
            if age > 0:
                small = cv2.resize(image, (width // 4, height // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
                bright = cv2.GaussianBlur(np.maximum(small - 120, 0), (0, 0), 14)
                light += bright * power * min(1, age / 0.5) * np.float32([0.75, 0.85, 1.05])
        if light.any():
            image = np.clip(image + cv2.resize(light, (width, height), interpolation=cv2.INTER_LINEAR), 0, 255).astype(np.uint8)
        for beat, power in self.plan.get("flash", {}).items():
            age = t - self.when(beat)
            if -0.005 < age < 0.35:
                a = power * np.exp(-age / 0.08)
                image = cv2.addWeighted(image, 1 - a, np.full_like(image, np.array((235, 242, 255)) / 255 * self.white), a, 0)
        return image
