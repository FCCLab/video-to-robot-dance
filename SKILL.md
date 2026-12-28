---
name: video-to-robot-dance
description: Turn a dance video (TikTok, YouTube, phone clip) into a dance of the G1 robot - skeleton, analysis of what every move means (steps, essentials, palm directions), retarget, correction by meaning, smoothing without joint jumps, comparison video, then optional training of a balance policy. Use when the user gives a dance link or video for the robot, says retarget / retag a dance, asks to analyse a dance (phân tích động tác múa), or wants a robot dance made smoother, more beautiful or closer to the dancer.
---

# Dance video -> robot dance

All tools are in `scripts/` beside this file (run from there). Outputs go to `scripts/out/` (not in git). `python` below = `../.venv/bin/python`.
First time: if `.venv/` or `third_party/` is missing in this folder, run `./setup.sh` (some minutes, about 5 GB). Steps 1-7 need only the CPU.
This skill needs no other repository. Three finished dances (hai_doa_hoa_mua_xuan, van_su_nhu_y, gieo_que) are in `out/` after the setup, already analysed and trained: for these, do not analyse or train again; test with `dance_sim.py`, then step 9.
Example of finished work: `references/hai_doa_hoa_mua_xuan/` (analysis .md + plan .yaml); the plans build on each other: v22 -> v28 (arms) -> v29 (wrists) -> v30 (head).
Dances with steps: `references/van_su_nhu_y/`, `references/gieo_que/` (`work/` = scripts written for that dance only).

## Rules

- Order matters: skeleton first, then analysis, then correction. Never correct from the video alone.
- Every clip shown to the user has the original dancer beside the robot; for a new version also the old one.
- Look at your own result next to the dancer, fix it, then send. Send each dance as soon as it is ready.
- Left / right are the dancer's own. Check the side on the skeleton before writing a key.
- Videos with the original music or dancers are for internal viewing only. If a site refuses the download, ask the user for the file.
- The output is a motion reference: it says nothing about balance. Real robot only after simulation tests and the user's yes.

## Steps

1. **Video**: `out/source/NAME.mp4`, 30 fps. With several dancers, ask which one or pick the clearest.

2. **Skeleton**
   ```bash
   python extract_skeleton.py out/source/NAME.mp4 --out out/skeleton/NAME [--person X Y]   # X Y: 0..1, middle of the dancer in frame 1
   python skeleton_3d.py out/source/NAME.mp4 --boxes out/skeleton/NAME.npz --out out/skeleton/NAME_3d.npz
   ```
   Watch `NAME.mp4`: the skeleton must stay on the same dancer.

3. **Analysis**: find the beat (bpm, first beat), then
   ```bash
   python analyse_moves.py NAME out/source/NAME.mp4 --beat SECONDS --first SECONDS
   ```
   Read `NAME_moves.md` and the `NAME_moves_N.png` sheets, cut out close-ups of the hands for the palms, and write `NAME_phan_tich.md`:
   one row per step with time, move, what it imitates, the essentials that must survive, palm directions; plus which steps repeat.
   Say that the meaning is your reading.

4. **Retarget**
   ```bash
   python follow_dance.py NAME [--notes NAME.yaml]     # NAME_g1_follow
   python polish.py NAME_g1_follow                     # NAME_g1_follow_polished
   ```

5. **Correct by meaning**: write `NAME_v2.yaml` from the table, then
   ```bash
   python touch_up.py NAME_g1_follow_polished NAME_v2.yaml --name NAME_g1_v2 --sound NAME.wav \
     --route --steps 70 --accel 160 --jerk 4500 --flow 0.045
   ```
   - `keys:` time -> `keep` or `right:` / `left:` / `both:` `[place, fingers, palm, elbow]`, each `[forward, outward, up]`; place and elbow in m from the middle of the shoulders; `null` = as it is.
   - `waist:` time -> `[turn, lean, bend]` in deg, added (turn negative and lean positive = to the robot's right).
   - `mirror: [[start, end, good_side]]` when both arms do the same and one was read badly.
   - Few keys, only where the meaning is lost. Repeated steps reuse the same keys.
   - A hand that stands still in the dance must stand still here.

6. **Check**: the printed lines (arm touches the body in 0 frames, smallest distance about 30 mm), then a sheet dancer | robot at the key poses.
   - Jerk while a hand moves evenly = the arm changed to another joint solution. `--route` (route.py) chooses the solutions of the whole dance at once.
     If one is left, give that arm an elbow place in the keys just before it. A few cm of hand error there is fine.
   - Robot limits: the arm is 0.37 m to the wrist, hands may not touch (30 mm), so "palms together" = palms facing with a gap.

   **Whole body (what makes it look danced).** The hands alone are not enough. Give the analysis to an Agent with effort `max` (the user wants deep
   reasoning here): dense frames, dancer beside robot, for every beat: which side the hip is, chest and head against it, rise and sink, gaze, holds,
   when the palm curls and when it bursts open. First remove the camera motion from the skeleton. Then write a body plan and an arm plan:
   ```bash
   python whole_body.py NAME_g1_v2 --body NAME_v3_than.yaml --arms NAME_v3_tay.yaml --name NAME_g1_v3 --sound NAME.wav
   ```
   - Example: `references/hai_doa_hoa_mua_xuan/`: `..._v22_than.yaml`, `..._v22_tay.yaml`, `..._phan_tich_sau.md`.
   - Only the wrists turn, hand in line with the forearm: `twist_wrists.py`. The robot has no neck: its head follows the trunk, `lean_head.py`.
   - The hip moves at the dancer's own turning points, not evenly on every beat; hip out = that hip higher, chest leans the other way.
   - Crisp and fluid are both inside one beat: the hand curls (fluid), then the palm opens on the beat while knees and hip spring (crisp).
     Do not re-time the whole arm: it looked worse.
   - A clip that is cut in mid-move: end at the last finished move with `add_ending.py --cut S --dancer-until S --open-at 0 --rest-from DANCE`.
   - Dances with side steps or spread arms: `compare_video.py --wide`.

7. **Video for the user**: write `NAME_ten_buoc.yaml` from the table (start in s -> [name of the step, what it imitates]), then
   ```bash
   python compare_video.py out/source/NAME.mp4 --skeleton NAME --robots "cũ (v1)=NAME_g1_v1" "mới (v2)=NAME_g1_v2" \
     --steps NAME_ten_buoc.yaml --out out/skeleton/NAME_v2_co_ten.mp4 [--start S --end S --slow 2]
   ```
   Original | old | new with the original sound; the name of the current step is always on top (the user asked for it).
   `--start --end --slow 2` = one section at half speed, good for palms. Send with SendUserFile and name what is still weak.

8. **Training** (only when the user has approved the motion; uses a GPU for hours, so ask first): `train/train.sh npz | train | play`,
   `train/export_policy.py`, then tests in `dance_sim.py`. `DANCE_NAME` names the run, `DANCE_MOTION` is the motion .npz.
   - Put the motion in `out/DANCE/DANCE_60hz.csv` and the policy in `out/DANCE/policy`.
   - `python dance_sim.py DANCE --trials 20`, again with `--push 0.5`, then `--video`. Any fall without a push = not ready for the robot.
   - A dance with steps learns to keep its feet on the floor unless the foot is rewarded: `train/foot_rewards.py`.

9. **Real robot** (`robot/`, only after the user's yes; the user starts every dance, never you):
   - `python robot/prepare_dance.py DANCE` writes `robot/dances/DANCE/`. A file `song.*` in `out/DANCE/` becomes the song; second 0 of the song = first moment of the dance.
   - `robot/test/test_in_sim.sh --dance DANCE --seconds N` runs the robot's own programs against a simulated G1 in a container without network (N = dance + 18 s). It must say `RESULT GOOD`. Also once with `--freeze`: the dance program hangs and the robot must go back to Unitree.
   - The user copies `robot/` to the robot: `dance.sh build`, `dance.sh start` (standby, moves nothing), `dance.sh dance DANCE` (moves), `dance.sh give` (stop).
   - `sonic_switch.cpp` decides who moves the robot. When a dance ends or goes silent, Unitree's walk takes the robot back; when the robot falls or L2 + B is pressed, damping.
   - `dance_start.cpp` plays the song on the G1's speaker. If it is early or late in a filmed dance, change `SONG_LATE_S`.
   - `read_run.py` reads the recording of a run (`robot/runs/`): joint error, lean, torque.

10. **Videos for people**: `real_demo.py` finds the start of the song in a phone video by matching it with the robot's recording and makes the four pictures. Then:
   - TikTok, moving camera with a plan by meaning: `camera_moves.py --hdr SECOND --plan ...` (example: `..._v30_khong_hoa.yaml`).
   - Facebook, still camera with three small cards: `facebook_hdr.py`. LinkedIn / YouTube, wide with all four pictures: `linkedin_hdr.py`.
   - Write the finished videos to `../videos/`. Git ignores that folder: never push a video to GitHub.
   - Keep the phone's own HDR colours. Song and dancers belong to others: ask for permission before anything is posted.

Long runs take 2-6 min per dance: start them in the background, check at once that the log exists, and do not wait blind.
