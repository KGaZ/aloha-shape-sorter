from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

import mujoco
import numpy as np
from lerobot.lerobot_types import RobotAction, RobotObservation
from lerobot.robots import Robot, RobotConfig

JOINTS = [
    "waist",
    "shoulder",
    "elbow",
    "forearm_roll",
    "wrist_angle",
    "wrist_rotate",
    "gripper",
]

ARM = "left"
OTHER = "right"
Q_START = {
    "waist": 0.0,
    "shoulder": -42.7,
    "elbow": 73.5,
    "forearm_roll": 0.0,
    "wrist_angle": -23.6,
    "wrist_rotate": 0.0,
    "gripper": 100.0,
}

DEFAULT_SCENE = Path(__file__).resolve().parents[1] / "assets/menagerie/aloha/sorter.xml"

BLOCKS = ["circle", "square", "rect"]
BLOCK_POS_MIN = (-0.32, -0.12)
BLOCK_POS_MAX = (-0.19, 0.12)
PARK_POS = np.array([2.0, -2.0])
YAW_SPREAD = {"circle": None, "square": (np.radians(35), np.pi / 2), "rect": (np.radians(60), np.pi)}

def jname(arm, j):
    return f"{arm}/left_finger" if j == "gripper" else f"{arm}/{j}"

def get_q_limits_radians(model: mujoco.MjModel) -> np.ndarray:
    return np.array([model.actuator(f"{ARM}/{joint}").ctrlrange for joint in JOINTS])

def convert_q_scaled_to_radians(model: mujoco.MjModel, q_scaled: np.ndarray) -> np.ndarray:
    min_, max_ = get_q_limits_radians(model).T
    fraction = (q_scaled + 100.0) / 200.0
    fraction[-1] = q_scaled[-1] / 100.0
    return min_ + fraction * (max_ - min_)

def convert_q_radians_to_scaled(model, q_radians: np.ndarray) -> np.ndarray:
    min_, max_ = get_q_limits_radians(model).T
    fraction = (q_radians - min_) / (max_ - min_)
    q_scaled = fraction * 200.0 - 100.0
    q_scaled[-1] = fraction[-1] * 100.0
    return q_scaled

def clip_q(q_scaled: np.ndarray) -> np.ndarray:
    limited = np.clip(q_scaled, -100.0, 100.0)
    limited[-1] = np.clip(q_scaled[-1], 0.0, 100.0)
    return limited

def q_to_dict(q_scaled: np.ndarray) -> dict[str, float]:
    return {f"{joint}.pos": float(value) for joint, value in zip(JOINTS, q_scaled, strict=True)}

@RobotConfig.register_subclass("aloha_sorter")
@dataclass
class AlohaSimConfig(RobotConfig):
    scene_path: str = str(DEFAULT_SCENE)
    width: int = 128
    height: int = 128
    fps: int = 30
    seed: int | None = None

class AlohaSim(Robot):
    config_class = AlohaSimConfig
    name = "aloha_sorter"

    cameras: ClassVar[dict[str, str]] = {"front": "front", "wrist": "wrist_cam_left"}

    model: mujoco.MjModel
    data: mujoco.MjData
    renderer: mujoco.Renderer

    def __init__(self, config: AlohaSimConfig):
        super().__init__(config)
        self.config = config
        self.connected = False
        self.rng = np.random.default_rng(config.seed)

    @property
    def _servo_features(self) -> dict[str, type]:
        return {f"{joint}.pos": float for joint in JOINTS}

    @property
    def _camera_features(self) -> dict[str, tuple[int, int, int]]:
        shape = (self.config.height, self.config.width, 3)
        return {name: shape for name in self.cameras}

    @property
    def observation_features(self) -> dict[str, type | tuple[int, int, int]]:
        return {**self._servo_features, **self._camera_features}

    @property
    def action_features(self) -> dict[str, type]:
        return self._servo_features

    @property
    def is_connected(self) -> bool:
        return self.connected

    @property
    def is_calibrated(self) -> bool:
        return True

    def calibrate(self) -> None:
        pass

    def configure(self) -> None:
        pass

    def connect(self, calibrate: bool = True) -> None:
        self.model = mujoco.MjModel.from_xml_path(self.config.scene_path)
        self.data = mujoco.MjData(self.model)
        self.renderer = mujoco.Renderer(self.model, self.config.height, self.config.width)

        self.arm_qposadr = np.array([self.model.joint(jname(ARM, j)).qposadr[0] for j in JOINTS])
        self.arm_ctrl = np.array([self.model.actuator(f"{ARM}/{j}").id for j in JOINTS])
        self.other_qposadr = np.array([self.model.joint(jname(OTHER, j)).qposadr[0] for j in JOINTS])
        self.other_ctrl = np.array([self.model.actuator(f"{OTHER}/{j}").id for j in JOINTS])
        self.finger2 = [self.model.joint(f"{a}/right_finger").qposadr[0] for a in (ARM, OTHER)]
        self.block_qposadr = {b: self.model.joint(b).qposadr[0] for b in BLOCKS}

        self.mujoco_steps_per_action = round(1 / self.config.fps / self.model.opt.timestep)

        self.model.opt.timestep = 1 / self.config.fps / self.mujoco_steps_per_action

        self.connected = True
        self.reset()

    def reset(self) -> None:
        mujoco.mj_resetData(self.model, self.data)
        q_start_rad = convert_q_scaled_to_radians(self.model, np.array([Q_START[j] for j in JOINTS]))
        self.data.qpos[self.arm_qposadr] = q_start_rad
        self.data.qpos[self.other_qposadr] = q_start_rad
        self.data.qpos[self.finger2] = q_start_rad[-1]
        self.data.ctrl[self.arm_ctrl] = q_start_rad
        self.data.ctrl[self.other_ctrl] = q_start_rad
        self.active = BLOCKS[self.rng.integers(len(BLOCKS))]
        for i, b in enumerate(BLOCKS):
            a = self.block_qposadr[b]
            g = self.model.geom(b).id
            if b == self.active:
                xy = self.rng.uniform(BLOCK_POS_MIN, BLOCK_POS_MAX)
                if YAW_SPREAD[b] is None:
                    yaw = self.rng.uniform(-np.pi, np.pi)
                else:
                    s, p = YAW_SPREAD[b]
                    yaw = np.pi / 2 + self.rng.uniform(-s, s) + p * self.rng.integers(int(2 * np.pi / p))
                self.model.geom_rgba[g, 3] = 1.0
            else:
                xy = PARK_POS + np.array([0.2 * i, 0.0])
                yaw = 0.0
                self.model.geom_rgba[g, 3] = 0.0
            self.data.qpos[a : a + 2] = xy
            self.data.qpos[a + 3 : a + 7] = [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
        mujoco.mj_forward(self.model, self.data)

    def get_observation(self) -> RobotObservation:
        q_radians = self.data.qpos[self.arm_qposadr]
        q_scaled = convert_q_radians_to_scaled(self.model, q_radians)
        observation: RobotObservation = q_to_dict(q_scaled)

        for name, camera in self.cameras.items():
            self.renderer.update_scene(self.data, camera=camera)
            observation[name] = self.renderer.render()

        return observation

    def send_action(self, action: RobotAction) -> RobotAction:

        if action.get("reset"):
            self.reset()

        target = clip_q(np.array([action[f"{joint}.pos"] for joint in JOINTS]))
        self.data.ctrl[self.arm_ctrl] = convert_q_scaled_to_radians(self.model, target)
        for _ in range(self.mujoco_steps_per_action):
            mujoco.mj_step(self.model, self.data)

        return q_to_dict(target)

    def disconnect(self) -> None:
        self.renderer.close()
        self.connected = False
