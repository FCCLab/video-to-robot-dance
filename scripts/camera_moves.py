"""One continuous take of the robot, filmed by a lively camera: zoom in, zoom out, left, right, with its moves.

  python camera_moves.py robot.mp4 song.wav out.mp4 --drop 1.919 --tempo 145.1 [--power 1] [--four four.mp4]

With --four: the pictures of tiktok_cut.py (cuts on the beat, now and then the block dancer / skeleton / simulation,
which stays still while the camera moves in the large picture below it).
With --plan: the camera follows a plan made by hand from the meaning of the steps, see hai_doa_hoa_mua_xuan_camera.yaml.

Nothing is done to the picture itself (no flash, no colours, no stutter, normal speed). tiktok_moves.py finds when
an arm stops in its pose, which way it came and where it is; the camera arrives there at the same moment:
strong pose = zoom in on it, the next = back out, the others = a pan the way the arm went.
"""

import argparse
import subprocess

import cv2
import numpy as np
import yaml

from tiktok_cut import FPS, H, W, frames
from picture_effects import Effects
from tiktok_moves import moves

SMALL = 460  # rows of the small pictures in four.mp4 (real_demo.py, Four)
CUTS = {0: (1.06, 0.5, 0.5), 8: (1.1, 0.5, 0.45), 16: (1.3, 0.5, 0.36), 20: (1.06, 0.5, 0.5), 24: (1.1, 0.5, 0.45), 28: (1.12, 0.5, 0.45)}
EARLY = 0.14  # s: the camera starts before the pose
KIND, PEAK, WHITE = np.uint8, 255, 255  # --hdr: 16 bit; WHITE = paper white (75 % of the HLG signal), the rest is for lamps


def brighter(gain):
    """Table for a 16 bit HLG picture: this many times more light in the dark and middle parts, the lamps stay below their end."""
    a, b, c = 0.17883277, 0.28466892, 0.55991073
    y = np.arange(65536) / 65535
    light = np.where(y <= 0.5, y * y / 3, (np.exp((y - c) / a) + b) / 12)
    light = light * gain / (1 + light * (gain - 1))
    y = np.where(light <= 1 / 12, np.sqrt(3 * light), a * np.log(np.maximum(12 * light - b, 1e-6)) + c)
    return (y.clip(0, 1) * 65535 + 0.5).astype(np.uint16)


def frames_hdr(path, start, normal, gain=1.0):
    """Pictures of a file from a second on as HLG, 16 bit bgr; normal = the file has normal colours, they become HLG."""
    table = brighter(gain)
    probe = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_tags=rotate", "-of", "csv=p=0", path]
    size = [int(v) for v in subprocess.run(probe, capture_output=True, text=True, check=True).stdout.replace("\n", ",").split(",") if v]
    width, height = size[1::-1] if len(size) > 2 and abs(size[2]) in (90, 270) else size[:2]
    chain = f"fps={FPS},"
    if normal:
        chain += "zscale=tin=bt709:pin=bt709:min=bt709:rin=tv:t=linear:npl=203,format=gbrpf32le,zscale=p=bt2020:t=arib-std-b67:m=gbr:r=pc:npl=203,format=gbrp16le,format=bgr48le"
    else:
        chain += "scale=in_color_matrix=bt2020:in_range=tv:out_range=pc:flags=lanczos+accurate_rnd+full_chroma_int,format=bgr48le"
    command = ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", path, "-vf", chain, "-pix_fmt", "bgr48le", "-f", "rawvideo", "-"]
    pipe = subprocess.Popen(command, stdout=subprocess.PIPE)
    frame = None
    try:
        while True:
            raw = pipe.stdout.read(width * height * 6)
            if len(raw) == width * height * 6:
                frame = table[np.frombuffer(raw, np.uint16)].reshape(height, width, 3)
            yield frame
    finally:
        pipe.kill()


def swing(t):
    """0 -> 1 like a camera moved by hand: fast, a little too far, back."""
    t = np.maximum(t, 0)
    fast, soft = 23.0, 0.62
    turn = fast * np.sqrt(1 - soft**2)
    return 1 - np.exp(-soft * fast * t) * (np.cos(turn * t) + soft * fast / turn * np.sin(turn * t))


def sigmoid(t, length):
    """0 -> 1 on an S curve of this length, fastest at t = 0, no overshoot."""
    u = np.clip(t / length + 0.5, 0, 1)
    return u**3 * (10 - 15 * u + 6 * u * u)


def card_masks(width=340, height=432, corner=30, soft=26):
    """Rounded card: its cover and its soft shadow (with a margin of 2 * soft)."""
    def rounded(w, h, r):
        mask = np.zeros((h * 4, w * 4), np.uint8)
        cv2.rectangle(mask, (r * 4, 0), ((w - r) * 4, h * 4), 255, -1)
        cv2.rectangle(mask, (0, r * 4), (w * 4, (h - r) * 4), 255, -1)
        for cx in (r, w - r):
            for cy in (r, h - r):
                cv2.circle(mask, (cx * 4, cy * 4), r * 4, 255, -1)
        return cv2.resize(mask, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

    cover = rounded(width, height, corner)
    edge = cover - np.pad(rounded(width - 6, height - 6, corner - 3), 3)
    shadow = cv2.GaussianBlur(np.pad(cover, 2 * soft), (0, 0), soft / 1.6)
    return cover[..., None], np.clip(edge, 0, 1)[..., None], shadow[..., None]


def steady(t, seconds, soft=0.25):
    """0 -> 1 at an even speed with soft ends (this share each), there at t = 0."""
    u = np.clip(t / seconds + 1, 0, 1)
    if u < soft:
        return u * u / (2 * soft * (1 - soft))
    if u > 1 - soft:
        return 1 - (1 - u) ** 2 / (2 * soft * (1 - soft))
    return (u - soft / 2) / (1 - soft)


def put_cards(image, row, shares, masks):
    """The three small pictures as cards; shares = how far each one has come in, 0..1."""
    cover, edge, shadow = masks
    height, width = cover.shape[:2]
    margin = (shadow.shape[0] - height) // 2
    for k, share in enumerate(shares):
        if share < 0.004:
            continue
        x, y = k * 360 + 10, 20 - (1 - share) * (height + 60)
        shift = y - np.floor(y)
        y = int(np.floor(y))
        card = row[14 : 14 + height, k * 360 + 10 : k * 360 + 10 + width].astype(np.float32)
        card = card * (1 - 0.55 * edge) + WHITE * 0.55 * edge
        for picture, mask, px, py in ((None, shadow * 0.38 * share, x, y + 10), (card, cover * min(1, 1.6 * share), x, y)):
            off = margin if picture is None else 0
            top, left = py - off, px - off
            move = np.float32([[1, 0, 0], [0, 1, shift]])  # between two pixel rows: an even glide
            a = cv2.warpAffine(mask, move, mask.shape[1::-1])[..., None]
            c = 0 if picture is None else cv2.warpAffine(picture, move, picture.shape[1::-1], borderMode=cv2.BORDER_REPLICATE)
            v0, u0 = max(0, -top), max(0, -left)
            v1, u1 = min(a.shape[0], H - top), min(a.shape[1], W - left)
            if v1 <= v0:
                continue
            a = a[v0:v1, u0:u1]
            part = image[top + v0 : top + v1, left + u0 : left + u1]
            part[:] = (part * (1 - a) + (c if picture is None else c[v0:v1, u0:u1]) * a + 0.5).astype(KIND)
    return image


def album(front, row, share, turn, size=0.72):
    """The whole picture becomes the front card of a ring that turns sideways: real robot, dancer, skeleton, simulation.

    share = 0: the front picture fills the screen, 1: the ring is seen; turn = which card is in front (0 = robot)."""
    small = cv2.resize(front, (W // 12, H // 12), interpolation=cv2.INTER_AREA)
    image = cv2.resize(cv2.GaussianBlur(small, (0, 0), 7), (W, H), interpolation=cv2.INTER_CUBIC) * np.float32(0.42)
    cards = [front] + [row[:, k * 720 : (k + 1) * 720] for k in range(3)]
    grow = size**share
    angles = [np.pi / 2 * (k - turn) for k in range(4)]
    for k in sorted(range(4), key=lambda k: np.cos(angles[k])):  # the far ones first
        side, back = np.sin(angles[k]), 1 - np.cos(angles[k])
        lean, far = np.radians(50) * side, 4 / (4 + back)
        height, width = cards[k].shape[:2]
        corners = []
        for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            across, up = u * W / 2 * grow, v * H / 2 * grow
            near = 4 / (4 + back + across / 640 * np.sin(lean))  # the outer edge is farther away
            corners.append([W / 2 + 640 * side * far + across * np.cos(lean) * near, H / 2 + up * near])
        view = cv2.getPerspectiveTransform(np.float32([[0, 0], [width, 0], [width, height], [0, height]]), np.float32(corners))
        radius = int(0.055 * width * min(1, 4 * share))
        cover = np.zeros((height, width), np.uint8)
        if radius:
            for a, b in (((radius, 0), (width - radius, height)), ((0, radius), (width, height - radius))):
                cv2.rectangle(cover, a, b, 255, -1)
            for cx in (radius, width - radius - 1):
                for cy in (radius, height - radius - 1):
                    cv2.circle(cover, (cx, cy), radius, 255, -1, cv2.LINE_AA)
        else:
            cover[:] = 255
        warped = cv2.warpPerspective(cards[k], view, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        cover = cv2.warpPerspective(cover, view, (W, H), flags=cv2.INTER_LINEAR).astype(np.float32) / 255
        shade = cv2.resize(cv2.GaussianBlur(cv2.resize(cover, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 5), (W, H))
        image *= (1 - 0.45 * share * shade)[..., None]
        image += (warped * np.float32(1 - 0.35 * min(back, 1.3)) - image) * cover[..., None]
    return (image + 0.5).clip(0, PEAK).astype(KIND)


def plan(hits, drop, period, power):
    """[time of arrival, zoom, middle x, middle y] of every camera move; x, y as share of the picture"""
    strong = np.percentile([h[2] for h in hits], 45)
    shots = [[drop + 0.04, 1.06, 0.5, 0.5]]
    close, side = False, 1
    for number, (_, hit, strength, way, place) in enumerate(hits):
        if number == len(hits) - 1 or (strength >= strong and not close):
            shots.append([hit, 1 + (0.2 + 0.12 * strength) * power, 0.5 + 0.8 * (place[0] - 0.5), 0.36])
            close = True
        elif close and strength >= strong:
            shots.append([hit, 1.06, 0.5, 0.5])
            close = False
        else:
            side = np.sign(way[0]) if abs(way[0]) > 0.35 else -side
            shots.append([hit, 1 + 0.2 * power, 0.5 + 0.08 * side * power, 0.42])
            close = False
    filled = shots[:1]
    for shot in shots[1:]:  # small quick moves of the hands in between: the camera goes along on the beat
        while shot[0] - filled[-1][0] > 1.2:
            _, zoom, x, _ = filled[-1]
            wider = zoom > 1.15
            filled.append([filled[-1][0] + 2 * period, 1.06 if wider else 1 + 0.2 * power, 0.5 if wider else 1 - x, 0.5 if wider else 0.42])
        filled.append(shot)
    return filled


def main():
    parser = argparse.ArgumentParser()
    for name in ("robot", "sound", "out"):
        parser.add_argument(name)
    parser.add_argument("--drop", type=float, required=True)
    parser.add_argument("--tempo", type=float, required=True)
    parser.add_argument("--song-at", type=float, default=0.8)
    parser.add_argument("--length", type=float, default=14.7)
    parser.add_argument("--rate", type=int, default=60, help="pictures/s of the result: the camera moves at this rate")
    parser.add_argument("--plan", help="yaml: the camera on every beat")
    parser.add_argument("--soft", type=float, default=0.38, help="s of one camera move of the plan; 0 = the hard swing")
    parser.add_argument("--effects", action="store_true", help="also the picture effects of the plan")
    parser.add_argument("--ring", help="file of real_demo.py --ring: the pictures turn on a ring where the plan says so")
    parser.add_argument("--four", help="the four pictures, 9:16")
    parser.add_argument("--power", type=float, default=1.0)
    parser.add_argument("--hdr", type=float, help="robot = the HDR phone video itself, the song starts at this second; result: HDR (HLG, 10 bit), its own colours")
    parser.add_argument("--light", type=float, default=1.0, help="with --hdr: the robot gets this many times more light, the small pictures half of that step")
    args = parser.parse_args()
    count = int(args.length * FPS)
    if args.hdr is not None:
        global KIND, PEAK, WHITE
        KIND, PEAK, WHITE = np.uint16, 65535, 0.75 * 65535
        reader = frames_hdr(args.robot, args.hdr, False, args.light)
    else:
        reader = frames(args.robot, args.song_at)
    pictures = [next(reader) for _ in range(count)]
    reader.close()
    start, early, known, blocks = (1.45, 0.5, 0.27), EARLY, {}, [(8, 16), (24, 28)]
    if args.plan:
        script = yaml.safe_load(open(args.plan))
        start, early, known = script["start"], 0.07, script["beats"]  # fastest exactly on the beat
        shots = [[args.drop + k * 60 / args.tempo, 1 + (v[0] - 1) * args.power, 0.5 + (v[1] - 0.5) * args.power, v[2]] for k, v in known.items()]
        lengths = {s[0]: float(v[3].split()[1]) for s, v in zip(shots, known.values()) if v[3].startswith("snap ")}
    else:
        shots = plan(moves(pictures, args.drop, 60 / args.tempo), args.drop, 60 / args.tempo, args.power)
    period, cuts = 60 / args.tempo, []
    if args.four:
        reader = frames(args.four, args.song_at) if args.hdr is None else frames_hdr(args.four, args.song_at, True, args.light**0.5)
        rows = [next(reader)[:SMALL].copy() for _ in range(count)]
        reader.close()
    if args.ring:
        reader = frames(args.ring, args.song_at) if args.hdr is None else frames_hdr(args.ring, args.song_at, True, args.light**0.5)
        large = [next(reader)[:, :2160].copy() for _ in range(count)]
        reader.close()
    if known:
        changes = [k for k, v in known.items() if v[3].startswith("cut")]
        cuts = [args.drop + k * period for k in changes]
        blocks = []
        landings = [[args.drop + b * period for b, v in known.items() if f"card {k + 1}" in v[3]] for k in range(3)]
        leaving = [args.drop + b * period for b, v in known.items() if "away" in v[3]]
        with_card = {args.drop + b * period for b, v in known.items() if "card " in v[3]}
        masks = card_masks()
    elif args.four:
        cuts = [args.drop + beat * period for beat in CUTS]
        shots = [s for s in shots if s[0] > cuts[0] + 0.1 and all(abs(s[0] - c) > 0.1 for c in cuts)]
        shots = sorted(shots + [[c, *view] for c, view in zip(cuts, CUTS.values())])
    for when, zoom, x, y in shots:
        print(f"{when:5.2f} s  zoom {zoom:.2f}  at {x:.2f} {y:.2f}")
    height, width = pictures[0].shape[:2]

    effects = Effects(script["effects"], args.drop, period) if args.effects else None
    if effects:
        effects.white = WHITE

    def camera(t, tall_picture=H):
        now = np.array(start, float)
        now[0] = np.log(now[0])  # equal shares of the size in equal times: an even zoom
        value = now.copy()
        for when, *goal in shots:
            goal = np.array(goal)
            goal[0] = np.log(goal[0])
            value += (goal - now) * (float(t + 0.5 / args.rate >= when) if when in cuts else sigmoid(t - when + (0.05 if when in with_card else 0), lengths.get(when, args.soft)) if known and args.soft else swing(t - when + early))
            now = goal
        last = max([s[0] for s in shots if s[0] <= t], default=0)
        zoom = np.exp(value[0])
        if known and t + 0.5 / args.rate < args.drop:
            value = np.array(start) + (np.array(script["closer"]) - start) * sigmoid(t - 0.55 * args.drop, 0.9 * args.drop)
            zoom = value[0]
        elif not known:
            zoom *= 1 + 0.025 * min(t - last, 1.5)  # never quite still
        beat = (t + 0.5 / args.rate - args.drop) / period
        if cuts and 0 <= beat < 31 and not known:
            zoom *= 1 + 0.04 * np.exp(-(beat % 1) * period / 0.09)  # a small push on every beat
        zoom = max(zoom, 0.84)  # under 1: farther back than the phone was, the sides are filled softly
        wide, tall = width / zoom, width / zoom * tall_picture / W
        x = np.clip(value[1] * width - wide / 2, 0, width - wide) if wide < width else (width - wide) / 2
        y = np.clip(value[2] * height - tall / 2, 0, height - tall)
        return zoom * W / width, x, y

    path = np.array([camera(n / args.rate / 8)[0] for n in range(int(8 * args.length * args.rate))])
    near = np.array([min([abs(n / args.rate / 8 - c) for c in cuts], default=1) for n in range(int(8 * args.length * args.rate))]) < 0.03
    step = np.abs(np.diff(np.log(path)))[~near[1:]] * 8
    print(f"zoom between two pictures, without the cuts: largest {100 * step.max():.1f} %, change of it {100 * np.abs(np.diff(step)).max():.2f} %")
    command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(args.rate), "-i", "-", "-i", args.sound]
    command += ["-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-maxrate", "15M", "-bufsize", "30M", "-pix_fmt", "yuv420p"]
    command += ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", args.out]
    if args.hdr is not None:
        x265 = "colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc:range=limited:atc-sei=18:aq-mode=3:log-level=error"
        command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr48le", "-s", f"{W}x{H}", "-r", str(args.rate), "-i", "-", "-i", args.sound]
        command += ["-vf", "scale=out_color_matrix=bt2020:in_range=pc:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p10le", "-c:v", "libx265", "-preset", "medium", "-crf", "15"]
        command += ["-maxrate", "40M", "-bufsize", "60M", "-x265-params", x265, "-tag:v", "hvc1", "-color_range", "tv", "-colorspace", "bt2020nc", "-color_primaries", "bt2020"]
        command += ["-color_trc", "arib-std-b67", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart+write_colr", args.out]
    out = subprocess.Popen(command, stdin=subprocess.PIPE)
    for n in range(int(args.length * args.rate)):
        t = n / args.rate
        picture = pictures[min(int(t * FPS + 0.01), count - 1)]
        beat = (t + 0.5 / args.rate - args.drop) / period
        block = bool(args.four) and any(a <= beat < b for a, b in blocks)
        shares, room = [0.0] * 3, 0.0
        if known and args.four:  # one after the other
            gone = [sum(sigmoid(t - when - 0.05 * (k - 1), 0.5) for when in leaving) for k in range(3)]
            shares = [max(0.0, sum(steady(t - when, period) for when in landings[k]) - gone[k]) for k in range(3)]
            pushed = sum(steady(t - last, last - first + period) for first, last in zip(landings[0], landings[2]))
            room = SMALL * max(0.0, pushed - gone[1])  # the robot goes down in one even move while the three come
        tall = H - SMALL if block else H - room
        rows_out = H - SMALL if block else H
        a, b = np.array(camera(t, tall)), np.array(camera(t + 0.22 / args.rate, tall))
        if any(t + 0.5 / args.rate < c <= t + 0.72 / args.rate for c in cuts):
            b = a
        steps = int(np.clip(np.abs(a - b)[1:].max() / 0.8, 1, 24))  # open shutter of a real camera while it moves
        total = np.zeros((rows_out, W, 3), np.float32)
        for k in range(steps):
            scale, x, y = a + (b - a) * k / steps
            total += cv2.warpAffine(picture, np.float32([[scale, 0, -x * scale], [0, scale, room * (not block) - y * scale]]), (W, rows_out), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
        image = (total / steps + 0.5).clip(0, PEAK).astype(KIND)
        above = int(room - a[2] * a[0]) if room > 1 else 0  # rows over the top of the phone's picture: soft ceiling
        if above > 2:
            low = min(H, above + 90)
            small = cv2.resize(image[:low], (W // 8, max(low // 8, 8)), interpolation=cv2.INTER_AREA)
            soft = cv2.resize(cv2.GaussianBlur(small, (0, 0), 6), (W, low), interpolation=cv2.INTER_CUBIC)
            share = np.clip((low - np.arange(low)) / 90, 0, 1)[:, None, None]
            image[:low] = (image[:low] * (1 - share) + soft * share).astype(KIND)
        side = int(np.ceil(-a[1] * a[0]))  # columns beside the phone's picture: mirrored, a little soft
        if side > 0:
            small = cv2.resize(image, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
            soft = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3), (W, H), interpolation=cv2.INTER_CUBIC)
            at = np.arange(W)
            share = np.clip((side + 8 - np.minimum(at, W - 1 - at)) / 20, 0, 1)[None, :, None] * min(1, side / 12)
            image = (image * (1 - share) + soft * share).clip(0, PEAK).astype(KIND)
        if effects:
            image = effects.draw(image, t, a[0], a[1], a[2] - room / a[0])
        if args.ring:
            for r in script["ring"]:
                arrive = {name: t - args.drop - r[name][0] * period for name in ("open", "turn", "close")}
                seen = steady(arrive["open"], r["open"][1] * period) - steady(arrive["close"], r["close"][1] * period)
                turn = 4 * steady(arrive["turn"], r["turn"][1] * period, 0.14)  # once around at one even speed
                if seen > 0.001:
                    image = album(image, large[min(int(t * FPS + 0.01), count - 1)], seen, turn)
        if max(shares) > 0:
            image = put_cards(image, rows[min(int(t * FPS + 0.01), count - 1)], shares, masks)
        out.stdin.write((np.vstack([rows[min(int(t * FPS + 0.01), count - 1)], image]) if block else image).tobytes())
    out.stdin.close()
    raise SystemExit(out.wait())


if __name__ == "__main__":
    main()
