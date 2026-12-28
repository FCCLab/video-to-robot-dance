# Video to Robot Dance

<p align="center">
  <img src="assets/demo.gif" width="800" alt="Dancer, skeleton, simulation and the real robot, side by side"><br>
  <em>Left to right: the dancer, the skeleton, the dance in simulation, the real robot. The dance is "Hái đóa hoa mùa xuân".</em>
</p>

<div align="center">

**Watch the full video:** [YouTube](https://youtu.be/D7HybhgRiPk) · [LinkedIn](https://www.linkedin.com/feed/update/urn:li:activity:7543218408625209344/) · [TikTok](https://www.tiktok.com/@tuannv.tiktok/video/7724258439127502087) · [Facebook](https://www.facebook.com/reel/1533525938885542/)

**More like this:** [Subscribe on YouTube](https://www.youtube.com/@vantuanngo6049) · [Follow on LinkedIn](https://www.linkedin.com/in/tuannv98/)

</div>

Turn a dance video into a dance of a humanoid robot: from a phone or TikTok clip to a real **Unitree G1** (29 joints) dancing it, in time with the song.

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

This repository works on its own. `setup.sh` fetches everything else (public projects, at fixed versions) into this folder.

You need Linux, Python 3.10, git and ffmpeg (with `zscale` and `libx265` for the HDR videos), and about 5 GB of disk. A GPU is needed only for training.

```bash
git clone https://github.com/FCCLab/video-to-robot-dance.git
cd video-to-robot-dance
./setup.sh              # everything but training
./setup.sh training     # also the parts for training; Isaac Sim itself is installed by hand
```

Three trained dances are included (`hai_doa_hoa_mua_xuan`, `van_su_nhu_y`, `gieo_que`), so you can see the result at once:

```bash
source .venv/bin/activate
cd scripts
python dance_sim.py hai_doa_hoa_mua_xuan --video        # writes out/hai_doa_hoa_mua_xuan.mp4
python dance_sim.py hai_doa_hoa_mua_xuan --trials 20 --push 0.5
```

## Your own dance

Run from `scripts/`, with the environment active. Results go to `scripts/out/`. The first run downloads the pose models.

```bash
# video -> skeleton
python extract_skeleton.py dance.mp4 --out out/skeleton/mydance
python skeleton_3d.py dance.mp4 --boxes out/skeleton/mydance.npz --out out/skeleton/mydance_3d.npz

# skeleton -> robot motion
python follow_dance.py mydance
python polish.py mydance_g1_follow

# dancer and robot side by side
# mydance_steps.yaml = the names of the steps, written after watching; form: references/*/*_ten_buoc.yaml
python compare_video.py dance.mp4 --skeleton mydance --robots "robot=mydance_g1_follow_polished" \
  --steps mydance_steps.yaml --out out/skeleton/mydance_compare.mp4
```

The next steps (corrections, training, tests, robot) are in [SKILL.md](SKILL.md). Dances with their analysis and plans (notes partly in Vietnamese):

- [Hái đóa hoa mùa xuân](references/hai_doa_hoa_mua_xuan): feet on the floor, danced by the real robot
- [Vạn sự như ý](references/van_su_nhu_y): small steps, tested in simulation
- [Gieo quẻ](references/gieo_que): many steps, tested in simulation

The `work/` folders hold the scripts written for one dance only. They are a record of the work: run them from their own folder; some need files that are not in this repository.

## On the real robot

The robot needs only Docker. The folder `scripts/robot/` holds everything: it is copied to the robot's own computer.

```bash
# on the PC: a file song.* (sound or video) in scripts/out/<dance>/ becomes the song
python robot/prepare_dance.py hai_doa_hoa_mua_xuan
robot/test/test_in_sim.sh --dance hai_doa_hoa_mua_xuan     # the robot's programs with a simulated robot, no network
scp -r robot USER@ROBOT:robot-dance

# on the robot
cd robot-dance
./dance.sh build
G1_DDS_INTERFACE=eth0 ./dance.sh start      # loads the dances, moves nothing
./dance.sh dance hai_doa_hoa_mua_xuan       # THE ROBOT DANCES, with its song
./dance.sh give                             # stop: Unitree's controller takes the robot back
```

Read [Safety](#safety) first.

## Files

The repository is one skill folder, in the usual form:

```
video-to-robot-dance/
├── SKILL.md       instructions the agent reads, step by step
├── setup.sh       fetches what the skill needs
├── scripts/       the tools; train/ = training, robot/ = the programs on the G1
├── references/    three dances: analysis and plans to learn from
├── assets/        picture for this page, dances/ = three trained dances to try
└── README.md      this page, for people
```

## Use it as a skill

```bash
git submodule add https://github.com/FCCLab/video-to-robot-dance.git .claude/skills/video-to-robot-dance
```

Run `setup.sh` in that folder once. Then give Claude Code a dance video and ask for the robot dance.

## Safety

This moves a real robot of about 35 kg.

- Test in simulation first, with pushes.
- For the first runs, hang the robot on a safety line, keep people away, and keep a hand on the stop button.
- A person starts every dance. The software never starts one by itself.
- Dances with steps are harder than dances with both feet on the floor. Start with the easy one.

## Credits

- Choreography and song of the example: "Nụ Cười Xuân (Đại Mèo Remix)" by Hương Ly & YuniBoo, [original video](https://www.tiktok.com/@nguyenhuongly.official/video/7449582768335408402). The rights stay with them.
- Built on GMR, Isaac Lab, Unitree RL Lab, MuJoCo and RTMLib.
- FCC Lab, Future Communications R&D Programme (FCP), Singapore University of Technology and Design (SUTD).
