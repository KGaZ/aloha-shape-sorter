from dataclasses import dataclass
from typing import Literal

import mink
import mujoco
import numpy as np
from mink import SE3, SO3

from sorter_sim.robot import ARM, JOINTS, Q_START, convert_q_radians_to_scaled, jname

TARGET_GRIPPER_ROT = SO3.from_matrix(np.column_stack([[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]]))
DAMPING = 1e-4
IK_ITERATIONS = 100
K_FIX = 0.5
FIX_STEPS = 9
PERIOD = {"circle": None, "square": np.pi / 2, "rect": np.pi}

@dataclass(frozen=True)
class Waypoint:
    name: str
    target_xy: Literal["block", "hole", "home"]
    target_z: float
    q_gripper: float
    duration: float

WAYPOINTS = [
    Waypoint("above the block", target_xy="block", target_z=0.10, q_gripper=100.0, duration=2.0),
    Waypoint("down", target_xy="block", target_z=0.02, q_gripper=100.0, duration=1.0),
    Waypoint("close", target_xy="block", target_z=0.02, q_gripper=0.0, duration=0.7),
    Waypoint("hold", target_xy="block", target_z=0.02, q_gripper=0.0, duration=0.25),
    Waypoint("lift", target_xy="block", target_z=0.13, q_gripper=0.0, duration=1.0),
    Waypoint("carry", target_xy="hole", target_z=0.13, q_gripper=0.0, duration=1.5),
    Waypoint("lower", target_xy="hole", target_z=0.08, q_gripper=0.0, duration=1.5),
    Waypoint("open", target_xy="hole", target_z=0.08, q_gripper=100.0, duration=0.5),
    Waypoint("up", target_xy="hole", target_z=0.13, q_gripper=100.0, duration=0.7),
    Waypoint("home", target_xy="home", target_z=0.0, q_gripper=100.0, duration=1.5),
    Waypoint("rest", target_xy="home", target_z=0.0, q_gripper=100.0, duration=0.5),
]

def yaw_z(m):
    return np.arctan2(m[1, 0], m[0, 0])

def wrap(a, p):
    return (a + p / 2) % p - p / 2

def grasp_yaw(block, xmat):
    p = PERIOD[block]
    if p is None:
        return 0.0
    return wrap(yaw_z(xmat) - np.pi / 2, p)

class Expert:
    def __init__(self, model: mujoco.MjModel, fps: int):
        self.model = model
        self.fps = fps

        self.mink_configuration = mink.Configuration(model)
        self.mink_task = mink.FrameTask(
            frame_name=f"{ARM}/gripper",
            frame_type="site",
            position_cost=1.0,
            orientation_cost=0.02,
            )
        self.limits = [mink.ConfigurationLimit(model)]

        self.arm_qposadr = [model.joint(jname(ARM, joint)).qposadr[0] for joint in JOINTS]
        self.q_start = np.array([Q_START[joint] for joint in JOINTS])

    def _solve_diff_ik(self, target_pose: SE3) -> np.ndarray:
        self.mink_task.set_target(target_pose)

        dt = 1.0
        for _ in range(IK_ITERATIONS):
            velocity = mink.solve_ik(self.mink_configuration, [self.mink_task], dt, solver="daqp", damping=DAMPING, limits=self.limits)
            self.mink_configuration.integrate_inplace(velocity, dt)

        return convert_q_radians_to_scaled(self.model, self.mink_configuration.q[self.arm_qposadr])

    def _calculate_target_pose(self, simulation_data: mujoco.MjData, waypoint: Waypoint, block: str) -> SE3:
        if waypoint.target_xy == "block":
            translation_xy = simulation_data.body(block).xpos[:2]
            yaw = grasp_yaw(block, simulation_data.body(block).xmat.reshape(3, 3))
        elif waypoint.target_xy == "hole":
            hole = simulation_data.site(f"hole_{block}").xpos[:2]
            b = simulation_data.body(block)
            e = 0.0 if PERIOD[block] is None else wrap(yaw_z(b.xmat.reshape(3, 3)) - np.pi / 2, PERIOD[block])
            if waypoint.name == "carry":
                g = simulation_data.site(f"{ARM}/gripper")
                g_yaw = yaw_z(g.xmat.reshape(3, 3) @ TARGET_GRIPPER_ROT.as_matrix().T)
                c, s = np.cos(e), np.sin(e)
                d = np.array([[c, s], [-s, c]]) @ (b.xpos[:2] - g.xpos[:2])
                self.hole_target = (hole - d, g_yaw - e)
            elif waypoint.q_gripper == 0.0:
                xy, yaw = self.hole_target
                self.hole_target = (xy + K_FIX * (hole - b.xpos[:2]), yaw - K_FIX * e)
            translation_xy, yaw = self.hole_target

        rot = SO3.from_z_radians(yaw) @ TARGET_GRIPPER_ROT
        return SE3.from_rotation_and_translation(rot, np.append(translation_xy, waypoint.target_z))

    def _build_trajectory(self, q_current: np.ndarray, q_goal: np.ndarray, duration: float) -> np.ndarray:
        frames_count = round(duration * self.fps)
        return np.linspace(q_current, q_goal, frames_count + 1)[1:]

    def _calculate_q_goal(self, waypoint: Waypoint, simulation_data: mujoco.MjData, block: str):
        if waypoint.target_xy == "home":
            q_goal = self.q_start.copy()
        else:
            target_pose = self._calculate_target_pose(simulation_data, waypoint, block)
            q_goal = self._solve_diff_ik(target_pose)
        q_goal[-1] = waypoint.q_gripper
        return q_goal

    def plan_trajectory(self, simulation_data: mujoco.MjData, block: str):
        self.mink_configuration.update(simulation_data.qpos)

        q_current = self.q_start
        z = 0.0
        for waypoint in WAYPOINTS:
            self.etap = waypoint.name
            if waypoint.name == "lower":
                for k in range(1, FIX_STEPS + 1):
                    zk = z + (waypoint.target_z - z) * min(1.0, k / (FIX_STEPS - 3))
                    w = Waypoint("fix", "hole", zk, 0.0, waypoint.duration / FIX_STEPS)
                    q_goal = self._calculate_q_goal(w, simulation_data, block)
                    yield from self._build_trajectory(q_current, q_goal, w.duration)
                    q_current = q_goal
                continue
            q_goal = self._calculate_q_goal(waypoint, simulation_data, block)
            yield from self._build_trajectory(q_current, q_goal, waypoint.duration)
            q_current = q_goal
            z = waypoint.target_z
