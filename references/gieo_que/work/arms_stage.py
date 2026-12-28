"""Arms of the dance on a new body: hand places, palms and elbows of a plan (tay.yaml) on top of a base motion.

Plan:  poses: named arm shapes, used by several keys
       keys:  time s: name | keep | {use: name, flip: 1, left: ..., right: ..., both: ..., held: 1, lag: s}
One arm = [place, fingers, palm, elbow] or {place, elbow, fingers, palm, upper, fore}. Every place and direction is
[forward, outward, up]; places in m from the middle of the shoulders. upper and fore are the directions of upper arm
and forearm: the robot's arms are shorter than the dancer's, so an open arm is given by its directions.
What is not given comes from the base motion.
  body: chest   the shape belongs to the chest (hands on the heart, fingers on the shoulders): it leans and turns with it
  body: hips    the hands rest on the hips: they go with the pelvis, the elbows with the chest
  held: 1   since the key before, the hands keep their place on the body: a real hold
  left: skip   this key does not count for the left arm (or right: skip): the two arms can arrive one after the other
  flip: 1   the named pose with left and right exchanged
  lag       the palm turns this much later than the arm moves: the wrist leads, the hand follows
  follow    0..1, how much the arm takes the dancer's own directions around this key (follow.py). Default: 1 for arms
            given by upper and fore and for keep, 0.4 for arms given by a place (contact with body or other hand)
  follow_hands  the same for the direction of the fingers, as a share of follow. Default: follow_hands of the plan
"""

import choreograph as ch
import numpy as np
import polish as po
from follow import dancer, follow_arm
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation, Slerp

SIDES = ("left", "right")
UPPER, FORE = 0.185, 0.184  # m, robot
WAIST = 0.291  # m, from the middle of the shoulders down to the pelvis when standing
FIELDS = ("place", "fingers", "palm", "elbow")


def arm_of(entry):
    if entry is None:
        return {}
    if isinstance(entry, list):
        return {k: v for k, v in zip(FIELDS, entry) if v is not None}
    return {k: v for k, v in entry.items() if v is not None}


def read_keys(plan):
    """Sorted times and for each the arms {side: {...}} with the marks body and held."""
    out = {}
    for time, key in plan["keys"].items():
        key = {} if key == "keep" else {"use": key} if isinstance(key, str) else dict(key)
        row = {"held": key.get("held", 0), "lag": key.get("lag", 0), "left": {}, "right": {}}
        named = key.get("follow")
        names = key.get("use", [])
        layers = [(plan["poses"][n], key.get("flip", 0)) for n in ([names] if isinstance(names, str) else names)]
        for layer, flipped in [*layers, (key, 0)]:
            for side, other in zip(SIDES, SIDES[::-1]):
                own = layer.get(other if flipped else side)
                if own == "skip":
                    row[side]["skip"] = True
                    continue
                new = arm_of(layer.get("both")) | arm_of(own)
                if new:
                    row[side]["body"] = layer.get("body", "world")
                if "upper" in new:
                    row[side].pop("place", None), row[side].pop("elbow", None)
                if "place" in new:
                    row[side].pop("upper", None), row[side].pop("fore", None)
                row[side] |= new
                for word in ("follow", "follow_hands"):
                    if new and word in layer:
                        share = layer[word]
                        row[side][word] = share.get(side) if isinstance(share, dict) else share
        for side in SIDES:
            arm = row[side]
            row[side]["follow"] = named if named is not None else arm.get("follow", 0.4 if "place" in arm else 1.0)
        out[float(time)] = row
    return dict(sorted(out.items()))


def look(model, q):
    """Per frame: middle of the shoulders, chest rotation, shoulders, elbows, hands."""
    bodies, rows = po.Bodies(model, 0.03), []
    d = bodies.data
    chest = model.body("torso_link").id
    for pose in q:
        bodies.pose(pose)
        middle = (d.body("left_shoulder_pitch_link").xpos + d.body("right_shoulder_pitch_link").xpos) / 2
        shoulders = [d.body(f"{s}_shoulder_roll_link").xpos.copy() for s in SIDES]
        elbows = [d.xpos[e].copy() for e in bodies.elbows]
        hips = (d.body("pelvis").xpos.copy(), d.body("pelvis").xmat.reshape(3, 3).copy())
        rows.append((middle, d.xmat[chest].reshape(3, 3).copy(), shoulders, elbows, bodies.hands(), hips))
    return rows


def frame_of(kind, row):
    """Where a shape sits: origin and rotation for the hand, and for the elbow (from the middle of the shoulders)."""
    if kind == "world":
        return np.zeros(3), Rotation.identity(), Rotation.identity()
    if kind == "chest":
        return np.zeros(3), Rotation.from_matrix(row[1]), Rotation.from_matrix(row[1])
    place, turn = row[5]
    return place + turn @ [0, 0, WAIST] - row[0], Rotation.from_matrix(turn), Rotation.from_matrix(row[1])


def arm_goals(model, q, base, plan, flow=0.04, base_elbow=0.35):
    """Wanted hands and elbows for every frame of q (new body), hands of base wherever the plan is silent."""
    all_keys, fps, n = read_keys(plan), ch.FPS, len(q)
    new, old = look(model, q), look(model, base)
    middle = np.array([r[0] for r in new])
    clock, strength = np.arange(n) / fps, plan.get("follow", 0.0)
    goals, elbows = [[None, None] for _ in range(n)], [[None, None] for _ in range(n)]
    for s, side in enumerate(SIDES):
        keys = {time: key for time, key in all_keys.items() if not key[side].get("skip")}
        times, near_keys = np.array(list(keys)), list(keys.values())
        inside = np.clip(clock, times[0], times[-1])
        holds = [(times[k - 1], times[k]) for k in range(1, len(times)) if near_keys[k]["held"]]
        seen = dancer(clock, holds)
        flip = np.array([1, 1 if side == "left" else -1, 1])
        rel = np.array([old[min(i, len(old) - 1)][4][s][0] - old[min(i, len(old) - 1)][0] for i in range(n)])
        bend = np.array([old[min(i, len(old) - 1)][3][s] - old[min(i, len(old) - 1)][0] for i in range(n)])
        face = Rotation.from_matrix([old[min(i, len(old) - 1)][4][s][1] for i in range(n)])
        places, spins, elbow, led, frames = [], [], [], [], []
        for time, key in keys.items():
            i, arm = min(round(time * fps), n - 1), key[side]
            origin, frame, chest = frame_of(arm.get("body", "world"), new[i])
            way = lambda v, turn: turn.apply(np.array(v, float) * flip)  # noqa: B023
            unit = lambda v: way(v, frame) / np.linalg.norm(v)  # noqa: B023
            if "upper" in arm:
                joint = new[i][2][s] - middle[i] + UPPER * unit(arm["upper"])
                place = joint + FORE * unit(arm["fore"])
            else:
                joint = way(arm["elbow"], chest) if "elbow" in arm else bend[i]
                place = origin + way(arm["place"], frame) if "place" in arm else rel[i]
            turn = face[i]
            if "fingers" in arm:
                turn = frame * ch.hand_rotation({"fingers": arm["fingers"], "palm": arm["palm"]}, side)
            places.append(place), spins.append(turn), elbow.append(joint), frames.append((origin, frame, chest))
            led.append(1.0 if "upper" in arm or "elbow" in arm else base_elbow)
        at = [min(round(t * fps), n - 1) for t in times]
        shift = PchipInterpolator(times, np.array(places) - rel[at])(inside)
        shift_elbow = PchipInterpolator(times, np.array(elbow) - bend[at])(inside)
        spin = Rotation.concatenate([a * b.inv() for a, b in zip(spins, face[at])])
        late = np.clip(inside - np.interp(inside, times, [k["lag"] for k in keys.values()]), times[0], times[-1])
        part = np.clip(np.searchsorted(times, late, side="right") - 1, 0, len(times) - 2)
        u = (late - times[part]) / (times[part + 1] - times[part])
        spin = Slerp(times, spin)(times[part] + (times[part + 1] - times[part]) * u * u * (3 - 2 * u))
        weight = np.interp(inside, times, led)
        place, turn, joint = middle + rel + shift, spin * face, middle + bend + shift_elbow
        place, joint, turn = place.copy(), joint.copy(), turn.as_matrix()
        for k, key in enumerate(keys.values()):
            if not key["held"]:
                continue
            ends = []
            for j in (k - 1, k):
                origin, frame, chest = frames[j]
                ends.append((frame.inv().apply(places[j] - origin), chest.inv().apply(elbow[j]), frame.inv() * spins[j]))
            for i in range(at[k - 1], at[k] + 1):
                v = np.clip((i - at[k - 1]) / max(at[k] - at[k - 1], 1), 0, 1)
                v = v * v * (3 - 2 * v)
                origin, frame, chest = frame_of(key[side].get("body", "world"), new[i])
                place[i] = middle[i] + origin + frame.apply(ends[0][0] * (1 - v) + ends[1][0] * v)
                joint[i] = middle[i] + chest.apply(ends[0][1] * (1 - v) + ends[1][1] * v)
                step = (ends[0][2].inv() * ends[1][2]).as_rotvec() * v
                turn[i] = (frame * ends[0][2] * Rotation.from_rotvec(step)).as_matrix()
        if strength > 0:  # between the keys the arm takes the way of the dancer
            share = strength * np.interp(clock, times, [k[side]["follow"] for k in near_keys])
            share *= np.interp(clock, [plan.get("dancer_until", 1e9) - 0.25, plan.get("dancer_until", 1e9)], [1, 0])
            share = gaussian_filter1d(share, 2.0)
            shoulder = np.array([r[2][s] for r in new])
            own = np.interp(clock, times, [k[side].get("follow_hands", plan.get("follow_hands", 0.6)) for k in near_keys])
            joint, place, turn = follow_arm(s, shoulder, joint, place, turn, seen, share, gaussian_filter1d(own, 2.0) * share)
            weight = np.maximum(weight, np.minimum(share, 1.0))
        # a soft path through the keys: relative to the shoulders, so the chest itself is not blurred
        width = max(flow, 1e-3) * fps
        near = np.clip(np.minimum(clock - times[0], times[-1] - clock) / 0.1, 0, 1)[:, None]
        ease = lambda v: v + near * (gaussian_filter1d(v, width, axis=0) - v)  # noqa: B023
        place, joint = middle + ease(place - middle), middle + ease(joint - middle)
        soft = gaussian_filter1d(turn, width, axis=0)
        a, _, b = np.linalg.svd(soft)
        a[:, :, 2] *= np.linalg.det(a @ b)[:, None]
        for i in range(n):
            goals[i][s] = (place[i], a[i] @ b[i] if near[i] > 0 else turn[i])
            elbows[i][s] = (joint[i], weight[i])
    return goals, elbows


def rest_arms(model):
    """Arms at rest: the first pose of the dance huongly_g1_v20, both sides alike (as add_ending.py)."""
    first = np.load(ch.OUT / "huongly_g1_v20.npz")["qpos"][0, po.ARM :]
    mirror = np.array([1, -1, -1, 1, -1, 1, -1])
    left = (first[:7] + mirror * first[7:]) / 2
    return np.r_[left, mirror * left]
