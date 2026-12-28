"""Hips, chest and legs of a dance that walks, from a body plan with foot steps (than.yaml)."""

import choreograph as ch
import mujoco
import numpy as np
from balance import (
    AIR,
    FLAT,
    SIDES,
    carrying,
    foot_tracks,
    plan_weight,
    room,
    sink_where_short,
    smooth_step,
    stand,
    support_middle,
    true_zmp,
)
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter1d, maximum_filter1d


def body_curves(plan, times):
    """The seven columns of the plan at every frame; null in a row = that part has no key there."""
    rows = {float(k): v for k, v in plan["keys"].items()}
    curves = []
    for c in range(7):
        keys = [k for k in sorted(rows) if rows[k][c] is not None]
        curve = PchipInterpolator(keys, [float(rows[k][c]) for k in keys])(np.clip(times, keys[0], keys[-1]))
        curves.append(gaussian_filter1d(curve, plan.get("blur", 0.035) * ch.FPS, mode="nearest"))
    return np.array(curves).T


def weight_and_hips(model, q):
    data, out = mujoco.MjData(model), []
    for pose in q:
        data.qpos[:] = pose
        mujoco.mj_kinematics(model, data)
        mujoco.mj_comPos(model, data)
        out.append(data.subtree_com[0].copy())
    return np.array(out)


def move_body(model, plan, arms, rounds=8, verbose=True):
    """arms: n x 14 joint angles. Returns q, foot tracks and a table of what the balance needed."""
    times = np.arange(len(arms)) / ch.FPS
    tracks = foot_tracks(plan["feet"], times)
    body = body_curves(plan, times)
    height = ch.STAND + plan.get("higher", 0.0) - body[:, 1]
    planned = {s: tracks[s]["lift"].copy() for s in SIDES}
    fade = {}  # 0 where the sole lies flat, 1 from four frames before and after
    for side in SIDES:
        away = distance_transform_edt(tracks[side]["state"] != FLAT)
        fade[side] = smooth_step(away / 5)
    middle = support_middle(tracks)
    hips = np.c_[middle[:, 0] - 0.02, body[:, 0], height]
    need = gaussian_filter1d(sink_where_short(model, body, hips, tracks, arms), 2)
    hips[:, 2] -= need
    q, _, low = stand(model, body, hips, tracks, arms)
    shift = np.zeros((len(q), 2))
    for turn in range(rounds):
        weight = weight_and_hips(model, q)
        away = gaussian_filter1d(weight - q[:, :3], 1.5, axis=0)
        wanted = np.c_[middle[:, 0], body[:, 0] + away[:, 1]]
        path, point, slack = plan_weight(wanted, gaussian_filter1d(weight[:, 2], 1.5), tracks, shift)
        hips = np.c_[path - away[:, :2], height]
        need = sink_where_short(model, body, hips, tracks, arms)
        hips[:, 2] -= need
        for k, side in enumerate(SIDES):  # a tilted free foot: its low edge must not go into the floor
            extra = tracks[side]["lift"] - planned[side]
            into = np.where(tracks[side]["state"] == FLAT, 0, np.maximum(extra + 0.001 - low[:, k], 0))
            into = np.minimum(into, 0.03)
            tracks[side]["lift"] = planned[side] + gaussian_filter1d(maximum_filter1d(into, 7), 2.0) * fade[side]
        q, misses, low = stand(model, body, hips, tracks, arms)
        zmp, up, torque = true_zmp(model, q)
        rise = gaussian_filter1d(np.gradient(np.gradient(weight[:, 2])), 2) * ch.FPS**2
        lag = weight[:, 2] / (9.81 + rise)
        mass_point = path - lag[:, None] * np.gradient(np.gradient(path, axis=0), axis=0) * ch.FPS**2
        off = gaussian_filter1d(zmp - mass_point, 1.0, axis=0)
        shift = shift + 0.7 * (off - shift)
        if verbose:
            inside = room(tracks, zmp) * 1000
            firm = np.array([tracks[s]["state"] != AIR for s in SIDES]).T
            print(
                f"round {turn + 1}: hips moved from the wanted path by median {np.median(np.abs(hips[:, 1] - body[:, 0])) * 100:.1f} cm"
                f" (95% {np.percentile(np.abs(hips[:, 1] - body[:, 0]), 95) * 100:.1f}), plan needs {slack.max() * 1000:.0f} mm outside,"
                f" sinks up to {need.max() * 100:.1f} cm; ZMP of the full model inside the soles: worst {np.nanmin(inside):.0f} mm, 1% {np.nanpercentile(inside, 1):.0f},"
                f" 5% {np.nanpercentile(inside, 5):.0f}, outside {np.nanmean(inside < 0):.1%}; standing foot off by {misses[firm, 0].max() * 1000:.2f} mm"
            )
    info = dict(low=low, tracks=tracks, body=body, zmp=zmp, up=up, torque=torque, misses=misses, slack=slack, need=need, wanted=wanted, path=path, times=times)
    return q, info
