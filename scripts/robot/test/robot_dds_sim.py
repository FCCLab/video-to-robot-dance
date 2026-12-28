"""A G1 in MuJoCo that speaks the real robot's DDS, to test the robot's own programs before they meet a robot.

It runs dance, sonic_switch and dance_start against this robot:
  out  rt/lowstate, rt/secondary_imu        in  rt/user_lowcmd
  service "sport": 7001 FSM id, 7110 switch to user control, 7111 back to the internal controller
Unitree's own controller is played by the velocity policy of unitree_rl_lab standing still.

Run it only through test_in_sim.sh: that container has no network, so it can never meet a real robot.
"""

import argparse
import json
import subprocess
import threading
import time

import dance_sim as ds
import mujoco
import numpy as np
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.idl.default import (
    unitree_hg_msg_dds__IMUState_,
    unitree_hg_msg_dds__LowCmd_,
    unitree_hg_msg_dds__LowState_,
)
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import IMUState_, LowCmd_, LowState_
from unitree_sdk2py.idl.std_msgs.msg.dds_ import String_
from unitree_sdk2py.rpc.server import Server

MODES = {0: "unitree", 1: "damping", 2: "unitree"}


class Robot:
    def __init__(self, gap_ms, deaf=False, damp_ms=0, same_gains=False):
        self.same_gains = same_gains
        self.deaf = deaf
        self.fsm, self.damp_s, self.damp_at = 501, damp_ms / 1000, None
        self.told_deaf = 0
        self.gap_s = gap_ms / 1000
        self.owner, self.free_until = "unitree", 0.0
        self.cmd, self.cmd_wall, self.calls = None, 0.0, []
        self.sim = ds.Sim()
        folder = next((ds.DEPLOY / "config/policy/velocity").glob("*/params")).parent
        self.unitree = ds.WalkPolicy(folder)
        self.imu_torso = unitree_hg_msg_dds__IMUState_()
        self.low = unitree_hg_msg_dds__LowState_()
        self.low.mode_machine = 5
        self.pub = ChannelPublisher("rt/lowstate", LowState_)
        self.pub.Init()
        self.pub_torso = ChannelPublisher("rt/secondary_imu", IMUState_)
        self.pub_torso.Init()
        self.pub_motor = ChannelPublisher("rt/lowcmd", LowCmd_)
        self.pub_motor.Init()
        self.motor = unitree_hg_msg_dds__LowCmd_()
        self.sub = ChannelSubscriber("rt/user_lowcmd", LowCmd_)
        self.sub.Init(self.on_cmd, 1)
        self.server = Server("sport")
        self.server._SetApiVersion("1.0.0.0")
        self.server._RegistHandler(7001, self.on_fsm, False)
        self.server._RegistHandler(7101, self.on_set_fsm, False)
        self.server._RegistHandler(7110, self.on_user, False)
        self.server._RegistHandler(7111, self.on_internal, False)
        self.server.Start(False)
        self.pieces = []  # when a piece of the song came, on the clock of the simulation
        self.voice = Server("voice")  # the speaker
        self.voice._SetApiVersion("1.0.0.0")
        self.voice._RegistHandler(1003, self.on_play, False)
        self.voice._RegistHandler(1004, lambda _: (0, ""), False)
        self.voice.Start(False)

    def on_cmd(self, msg):
        self.cmd = np.array([(m.q, m.kp, m.kd) for m in msg.motor_cmd[:29]])
        self.cmd_wall = time.monotonic()

    def on_play(self, _):
        self.pieces.append(time.monotonic())
        return 0, ""

    def on_fsm(self, _):
        return 0, json.dumps({"data": self.fsm})

    def on_set_fsm(self, parameter):
        fsm = json.loads(parameter)["data"]
        self.calls.append((f"fsm {fsm}", self.t, time.monotonic() - self.cmd_wall))
        if fsm == 1:
            self.damp_at = self.t + self.damp_s
        return 0, ""

    def on_user(self, _):
        # like the real robot: always "ok", but only Zero Torque and Damping let the robot go
        # and a request replaces one that has not been carried out yet
        if self.owner == "user":
            return 0, ""
        if self.deaf or self.fsm not in (0, 1):
            self.told_deaf += 1
            self.damp_at = None
        else:
            self.calls.append(("user", self.t, time.monotonic() - self.cmd_wall))
            self.fsm = 1000
            self.change("user")
        return 0, ""

    def on_internal(self, parameter):
        mode = json.loads(parameter)["data"]
        self.calls.append((f"internal {mode}", self.t, time.monotonic() - self.cmd_wall))
        self.fsm = 1 if mode == 1 else 802
        self.damp_at = None
        self.change(MODES[mode])
        return 0, ""

    def change(self, owner):
        self.free_until = self.t + self.gap_s
        self.unitree.reset()
        self.owner = owner

    def publish(self):
        d, low = self.sim.d, self.low
        for i in range(29):
            low.motor_state[i].q = float(d.qpos[7 + i])
            low.motor_state[i].dq = float(d.qvel[6 + i])
        low.imu_state.quaternion = [float(x) for x in d.qpos[3:7]]
        low.imu_state.gyroscope = [float(x) for x in d.qvel[3:6]]
        low.tick = (low.tick + 1) % 2**31
        self.pub.Write(low)
        self.imu_torso.quaternion = [float(x) for x in d.xquat[self.sim.torso]]
        vel = np.zeros(6)
        mujoco.mj_objectVelocity(self.sim.m, d, mujoco.mjtObj.mjOBJ_BODY, self.sim.torso, vel, 1)
        self.imu_torso.gyroscope = [float(x) for x in vel[:3]]
        self.pub_torso.Write(self.imu_torso)

    def reset(self, yaw=0.6):
        m, d = self.sim.m, self.sim.d
        mujoco.mj_resetData(m, d)
        d.qpos[2] = 0.80
        d.qpos[3:7] = [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
        d.qpos[7:][self.unitree.ids] = self.unitree.default
        mujoco.mj_forward(m, d)
        self.unitree.reset()
        self.t, self.owner = 0.0, "unitree"

    def run(self, seconds, script):
        """Real time. script: list of (time, function) run once on another thread."""
        m, d = self.sim.m, self.sim.d
        log = {"t": [], "qpos": [], "owner": []}
        script, start, late = sorted(script, key=lambda x: x[0]), time.monotonic(), 0
        target = d.qpos[7:].copy()
        for k in range(int(seconds * 500)):
            self.t = k * 0.002
            while script and self.t >= script[0][0]:
                threading.Thread(target=script.pop(0)[1], daemon=True).start()
            if self.damp_at is not None and self.t >= self.damp_at:
                self.damp_at, self.fsm, self.owner = None, 1, "damping"
            if k % 10 == 0:
                target = self.unitree.step(self.sim.state(None))
                log["t"].append(self.t)
                log["qpos"].append(d.qpos.copy())
                log["owner"].append(self.owner)
            if self.t < self.free_until or self.owner == "damping":
                self.sim.gains(np.zeros(29), np.full(29, 8.0))
            elif self.owner == "user" and self.cmd is not None:
                q, kp, kd = self.cmd.T
                self.sim.gains(kp, kd)
                d.ctrl[:] = q
            else:
                self.sim.gains(self.unitree.kp, self.unitree.kd)
                d.ctrl[:] = target
            for i in range(29):
                self.motor.motor_cmd[i].kp = float(m.actuator_gainprm[i, 0])
                self.motor.motor_cmd[i].kd = float(-m.actuator_biasprm[i, 2])
                if self.same_gains and self.fsm == 802 and self.cmd is not None:
                    self.motor.motor_cmd[i].kp, self.motor.motor_cmd[i].kd = map(float, self.cmd[i, 1:])
                self.motor.motor_cmd[i].q = float(d.ctrl[i])
            self.pub_motor.Write(self.motor)
            mujoco.mj_step(m, d)
            self.publish()
            if self.sim.fallen():
                return round(self.t, 2), log, late
            ahead = start + (k + 1) * 0.002 - time.monotonic()
            late += ahead < -0.02
            if ahead > 0:
                time.sleep(ahead)
        return None, log, late


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--dance", default="hai_doa_hoa_mua_xuan")
    ap.add_argument("--seconds", type=float, default=36)
    ap.add_argument("--damp-ms", type=int, default=10, help="Unitree needs this long from the request to Damping")
    ap.add_argument("--freeze", action="store_true", help="freeze the dance program: the robot must go back to Unitree alone")
    args = ap.parse_args()
    ChannelFactoryInitialize(0, "lo")
    robot = Robot(0, damp_ms=args.damp_ms)
    robot.reset()
    script = [(4, lambda: subprocess.run(["/app/bin/dance_start", "lo", args.dance]))]
    if args.freeze:
        script.append((14, lambda: subprocess.run(["pkill", "-STOP", "-f", "/app/bin/dance lo"])))
    fall, log, late = robot.run(20 if args.freeze else args.seconds, script)
    q = np.array(log["qpos"])
    np.savez_compressed(args.out, t=log["t"], qpos=q, owner=np.array(log["owner"]))
    owners = [o for i, o in enumerate(log["owner"]) if i == 0 or o != log["owner"][i - 1]]
    good = fall is None and "user" in owners and owners[-1] == "unitree"
    print("RESULT", "GOOD" if good else "BAD", json.dumps({"fell_at_s": fall, "who_moved_the_robot": owners, "late_steps": int(late), "song_pieces": len(robot.pieces),
        "song_s": round(robot.pieces[-1] - robot.pieces[0], 1) if robot.pieces else 0}), flush=True)
    raise SystemExit(not good)


if __name__ == "__main__":
    main()
