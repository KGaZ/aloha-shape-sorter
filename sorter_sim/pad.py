import sys
import time

import mink
import mujoco.viewer
import numpy as np
import pygame
from mink import SE3, SO3

from sorter_sim.robot import ARM, JOINTS, AlohaSim, AlohaSimConfig, convert_q_radians_to_scaled, jname, q_to_dict

TARGET_GRIPPER_ROT = SO3.from_matrix(np.column_stack([[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]]))
DAMPING = 1e-4
IK_ITERS = 10
FPS = 30
SPEED = 0.15
YAW_SPEED = 1.5
GRIP_SPEED = 150.0
DEAD = 0.15
YAW0 = 0.0
BASE = np.array([-0.469, -0.019])
REACH = 0.6
YAW_MAX = 2.5
CAM_SPEED = 90.0
PIP_W, PIP_H = 320, 240


class PadIK:
    def __init__(self, model):
        self.model = model
        self.conf = mink.Configuration(model)
        self.task = mink.FrameTask(frame_name=f"{ARM}/gripper", frame_type="site", position_cost=1.0, orientation_cost=0.02)
        self.limits = [mink.ConfigurationLimit(model)]
        self.arm = [model.joint(jname(ARM, j)).qposadr[0] for j in JOINTS]

    def sync(self, data):
        self.conf.update(data.qpos)

    def solve(self, pos, yaw):
        self.task.set_target(SE3.from_rotation_and_translation(SO3.from_z_radians(yaw + YAW0) @ TARGET_GRIPPER_ROT, pos))
        for _ in range(IK_ITERS):
            v = mink.solve_ik(self.conf, [self.task], 1.0, solver="daqp", damping=DAMPING, limits=self.limits)
            self.conf.integrate_inplace(v, 1.0)
        return convert_q_radians_to_scaled(self.model, self.conf.q[self.arm])


def dz(v):
    return 0.0 if abs(v) < DEAD else v


def read_pad(j):
    pygame.event.pump()
    lx, ly, rx, ry = (dz(j.get_axis(i)) for i in range(4))
    lt, rt = (j.get_axis(4) + 1) / 2, (j.get_axis(5) + 1) / 2
    yaw = j.get_button(4) - j.get_button(5)
    if j.get_numhats():
        hx, hy = j.get_hat(0)
    elif j.get_numbuttons() > 14:
        hx, hy = j.get_button(14) - j.get_button(13), j.get_button(11) - j.get_button(12)
    else:
        hx, hy = 0, 0
    return -ly, -lx, -ry, yaw, lt - rt, j.get_button(3), j.get_button(6), hx, hy


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else None
    pygame.init()
    pygame.joystick.init()
    j = pygame.joystick.Joystick(0)
    print("pad:", j.get_name())

    r = AlohaSim(AlohaSimConfig(seed=seed, fps=FPS))
    r.connect()
    ik = PadIK(r.model)

    def restart():
        r.reset()
        ik.sync(r.data)
        return np.array([-0.25, 0.0, 0.12]), 0.0, 100.0

    pos, yaw, grip = restart()
    dt = 1 / FPS
    pip = mujoco.Renderer(r.model, PIP_H, PIP_W)
    with mujoco.viewer.launch_passive(r.model, r.data) as v:
        with v.lock():
            v.cam.lookat[:] = [-0.15, 0.0, 0.03]
            v.cam.distance = 0.85
            v.cam.azimuth = 0.0
            v.cam.elevation = -55.0
        while v.is_running():
            t0 = time.time()
            fx, fy, fz, fyaw, fgrip, reset, quit_, hx, hy = read_pad(j)
            if quit_:
                break
            if reset:
                pos, yaw, grip = restart()
                time.sleep(0.3)
            c, s = np.cos(yaw), np.sin(yaw)
            pos += SPEED * dt * np.array([c * fx - s * fy, s * fx + c * fy, fz])
            pos[2] = np.clip(pos[2], 0.01, 0.3)
            rel = pos[:2] - BASE
            rr = np.linalg.norm(rel)
            if rr > REACH:
                pos[:2] = BASE + rel * REACH / rr
            yaw = float(np.clip(yaw + YAW_SPEED * dt * fyaw, -YAW_MAX, YAW_MAX))
            if hx or hy:
                with v.lock():
                    v.cam.azimuth -= CAM_SPEED * dt * hx
                    v.cam.elevation = float(np.clip(v.cam.elevation - CAM_SPEED * dt * hy, -89.0, -5.0))
            grip = float(np.clip(grip + GRIP_SPEED * dt * fgrip, 0.0, 100.0))
            q = ik.solve(pos, yaw)
            q[-1] = grip
            r.send_action(q_to_dict(q))
            vp = v.viewport
            if vp is not None:
                pip.update_scene(r.data, camera="wrist_cam_left")
                v.set_images((mujoco.MjrRect(vp.left + vp.width - PIP_W - 10, vp.bottom + 10, PIP_W, PIP_H), pip.render()))
            v.sync()
            time.sleep(max(0.0, dt - (time.time() - t0)))


if __name__ == "__main__":
    main()
