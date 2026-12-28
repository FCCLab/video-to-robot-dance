# video-to-robot-dance

Turn a dance video into a dance of a humanoid robot: from a phone or TikTok clip to a real **Unitree G1** (29 joints) dancing it, in time with the song.

![Dancer, skeleton, simulation and the real robot, side by side](assets/demo.gif)

*Left to right: the dancer, her skeleton, the dance in simulation, the real robot. The dance is "Hái đóa hoa mùa xuân".*

Finished videos (HDR): [LinkedIn / YouTube](assets/videos/linkedin_youtube.mp4), [Facebook](assets/videos/facebook.mp4), [TikTok](assets/videos/tiktok.mp4).

This repository is also a **skill for Claude Code**: with it, an AI agent can do the whole job step by step. See [SKILL.md](SKILL.md).

## How it works

| Step | What happens | Tools |
|---|---|---|
| 1. Skeleton | Body, hands and palms of the dancer are read from the video | `extract_skeleton.py`, `skeleton_3d.py` |
| 2. Meaning | Every move is described: what it imitates and what must survive on the robot | `analyse_moves.py` |
| 3. Retarget | The dance is moved to the robot's body, with its joint limits and no self-collision | `follow_dance.py`, `polish.py` |
| 4. Correct | Poses are corrected by their meaning; hips, chest and knees join in | `touch_up.py`, `whole_body.py`, `twist_wrists.py`, `lean_head.py` |
| 5. Train | A policy learns in simulation to dance this motion and keep its balance | `train/` (Isaac Lab, PPO) |
| 6. Test | The policy dances in another simulator, with noise and pushes | `dance_sim.py` (MuJoCo) |
| 7. Robot | The policy runs on the G1 beside Unitree's own controller, with the song in time | `scripts/robot/` |
| 8. Videos | Comparison videos, and videos for TikTok, Facebook and LinkedIn in HDR | `compare_video.py`, `real_demo.py`, `camera_moves.py`, `facebook_hdr.py`, `linkedin_hdr.py` |

Copying joint angles is not enough. The dance only looks like a dance when the robot keeps the *meaning* of each move. That is why step 2 comes before any correction.

## Results

"Hái đóa hoa mùa xuân", 18.6 s, feet on the floor, measured on 2026-12-28:

| Test | Result |
|---|---|
| MuJoCo, 20 runs with changed friction, weight and delay | 0 falls |
| MuJoCo, the same with pushes of 0.5 m/s | 0 falls in 20 runs |
| Real robot, mean joint error | 3.1° |
| Real robot, highest joint torque | about 60 % of the limit |

## Install

You need Linux, Python 3.10 or newer, ffmpeg with `zscale` and `libx265`, and for training an NVIDIA GPU.

```bash
git clone https://github.com/FCCLab/video-to-robot-dance.git
cd video-to-robot-dance/scripts
pip install -r requirements.txt
```

These projects are used from their own checkouts:

- [GMR](https://github.com/YanjieZe/GMR), for retargeting: `pip install -e GMR`
- [unitree_rl_lab](https://github.com/unitreerobotics/unitree_rl_lab) and [Isaac Lab](https://github.com/isaac-sim/IsaacLab), for training
- [RoboJuDo](https://github.com/humanoidintelligence/RoboJuDo), for the G1 model used in the MuJoCo test

```bash
export UNITREE_RL_LAB=/path/to/unitree_rl_lab
export G1_MODEL_XML=/path/to/RoboJuDo/assets/robots/g1/g1_29dof_rev_1_0.xml
export LAB_DIR=/path/to/folder/with/both/checkouts   # training only
export LAB_PYTHON=/path/to/isaaclab/bin/python       # training only
```

## Quick start

Run from `scripts/`. Results go to `scripts/out/`.

```bash
# video -> skeleton
python extract_skeleton.py dance.mp4 --out out/skeleton/mydance
python skeleton_3d.py dance.mp4 --boxes out/skeleton/mydance.npz --out out/skeleton/mydance_3d.npz

# skeleton -> robot motion
python follow_dance.py mydance
python polish.py mydance_g1_follow

# dancer and robot side by side
python compare_video.py dance.mp4 --skeleton mydance --robots "robot=mydance_g1_follow_polished" --out out/skeleton/mydance_compare.mp4
```

The next steps (corrections, training, tests, robot) are in [SKILL.md](SKILL.md). Dances with their analysis and plans (notes partly in Vietnamese):

- [Hái đóa hoa mùa xuân](references/hai_doa_hoa_mua_xuan): feet on the floor, danced by the real robot
- [Vạn sự như ý](references/van_su_nhu_y): small steps, tested in simulation
- [Gieo quẻ](references/gieo_que): many steps, tested in simulation

The `work/` folders hold the scripts written for one dance only. They are a record of the work: run them from their own folder; some need files that are not in this repository.

## Files

The repository is one skill folder, in the usual form:

```
video-to-robot-dance/
├── SKILL.md       instructions the agent reads, step by step
├── scripts/       the tools; train/ = training, robot/ = the program on the G1
├── references/    three dances: analysis and plans to learn from
├── assets/        picture for this page, videos/ = the finished videos
└── README.md      this page, for people
```

## Use it as a skill

```bash
git submodule add https://github.com/FCCLab/video-to-robot-dance.git .claude/skills/video-to-robot-dance
```

Then give Claude Code a dance video and ask for the robot dance.

## Safety

This moves a real robot of about 35 kg.

- Test in simulation first, with pushes.
- For the first runs, hang the robot on a safety line, keep people away, and keep a hand on the stop button.
- A person starts every dance. The software never starts one by itself.
- Dances with steps are harder than dances with both feet on the floor. Start with the easy one.

## Credits

- Choreography and song of the example: "Nụ Cười Xuân (Đại Mèo Remix)" by Hương Ly & YuniBoo, [original video](https://www.tiktok.com/@nguyenhuongly.official/video/7449582768335408402). The rights stay with them. The videos in `assets/` show the dancers and contain the song: **get their permission before this repository is made public or a video is posted.**
- Built on GMR, Isaac Lab, Unitree RL Lab, MuJoCo and RTMLib.
- FCC Lab, Future Communications R&D Programme (FCP), Singapore University of Technology and Design (SUTD).
