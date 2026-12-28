"""Reward for lifting a foot when the dance lifts it.

Without it the model learns the whole dance with both feet glued to the floor: Unitree's position reward averages 14 bodies
with a tolerance of 0.3 m, so a foot that stays down costs 2 % of one reward (seen on 2026-12-27: 27 lifts wanted, 2 done).
"""

import torch

SWING = 0.03  # m, the ankle is this much above its lowest height: the dance has the foot in the air


def foot_lift(env, command_name, std, body_names):
    """Only while the dance has a foot up: 1 at the right height, 0.37 at an error of std."""
    command = env.command_manager.get_term(command_name)
    feet = [command.cfg.body_names.index(name) for name in body_names]
    lowest = command.motion.body_pos_w[:, feet, 2].min(dim=0).values
    wanted = command.body_pos_w[:, feet, 2] - env.scene.env_origins[:, None, 2]
    done = command.robot_body_pos_w[:, feet, 2] - env.scene.env_origins[:, None, 2]
    swing = (wanted > lowest + SWING).float()
    return (swing * torch.exp(-torch.square(wanted - done) / std**2)).sum(dim=-1)
