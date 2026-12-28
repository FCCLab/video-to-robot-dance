"""Isaac Lab task: the G1 learns to dance a motion of this folder while keeping its balance (motion tracking, PPO).

Same network, observations and disturbances as Unitree's own dance example (unitree_rl_lab, mimic). Ours: the motion, the
robot file, the number of iterations, and extra rewards for the parts that carry the dance (hands, hips, chest, feet).
"""

import os

import unitree_rl_lab.tasks.mimic.mdp as mdp
from foot_rewards import foot_lift
from isaaclab.managers import RewardTermCfg
from isaaclab.utils import configclass
from unitree_rl_lab.assets.robots.unitree import UNITREE_G1_29DOF_CFG
from unitree_rl_lab.tasks.mimic.agents.rsl_rl_ppo_cfg import BasePPORunnerCfg
from unitree_rl_lab.tasks.mimic.robots.g1_29dof.gangnanm_style.tracking_env_cfg import RobotEnvCfg


HANDS = ["left_wrist_yaw_link", "right_wrist_yaw_link"]
TRUNK = ["pelvis", "torso_link"]
FEET = ["left_ankle_roll_link", "right_ankle_roll_link"]


def closeness(error, weight, std, bodies):
    """Reward of 1 when the bodies are exactly as in the motion, 0.37 at an error of std (m or rad)."""
    return RewardTermCfg(func=error, weight=weight, params={"command_name": "motion", "std": std, "body_names": bodies})


@configclass
class DanceEnvCfg(RobotEnvCfg):
    def __post_init__(self):
        super().__post_init__()
        self.commands.motion.motion_file = os.environ["DANCE_MOTION"]
        self.commands.motion.debug_vis = False
        self.scene.contact_forces.debug_vis = False
        self.scene.robot.spawn = UNITREE_G1_29DOF_CFG.spawn.copy()  # the URDF; the USD file is not on this machine
        self.scene.terrain.visual_material = None
        # Unitree's rewards average 14 bodies with a wide tolerance (0.3 m, 23 deg): a palm that is 10 deg off costs nothing.
        self.rewards.hand_pos = closeness(mdp.motion_relative_body_position_error_exp, 1.0, 0.06, HANDS)
        self.rewards.hand_ori = closeness(mdp.motion_relative_body_orientation_error_exp, 1.0, 0.25, HANDS)
        self.rewards.trunk_pos = closeness(mdp.motion_relative_body_position_error_exp, 0.5, 0.03, TRUNK)
        self.rewards.trunk_ori = closeness(mdp.motion_relative_body_orientation_error_exp, 0.5, 0.12, TRUNK)
        self.rewards.foot_pos = closeness(mdp.motion_relative_body_position_error_exp, 1.5, 0.06, FEET)
        self.rewards.foot_ori = closeness(mdp.motion_relative_body_orientation_error_exp, 0.5, 0.3, FEET)
        self.rewards.foot_lift = closeness(foot_lift, 4.0, 0.04, FEET)


@configclass
class DancePlayEnvCfg(DanceEnvCfg):
    def __post_init__(self):
        super().__post_init__()
        self.scene.num_envs = 1
        self.episode_length_s = 1e9


@configclass
class DanceRunnerCfg(BasePPORunnerCfg):
    experiment_name = "g1_" + os.environ.get("DANCE_NAME", "hai_doa_hoa_mua_xuan")  # one log folder per dance
    max_iterations = 10000
    save_interval = 500
