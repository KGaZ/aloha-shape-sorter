from dataclasses import dataclass

import numpy as np
from lerobot.lerobot_types import RobotAction
from lerobot.teleoperators import TeleoperatorConfig
from lerobot.teleoperators.keyboard import KeyboardTeleop, KeyboardTeleopConfig
from lerobot.utils.decorators import check_if_not_connected

from sorter_sim.robot import JOINTS, Q_START, clip_q, q_to_dict

KEYS = {
    "a": ("shoulder_pan", 1),
    "d": ("shoulder_pan", -1),
    "w": ("shoulder_lift", 1),
    "s": ("shoulder_lift", -1),
    "e": ("elbow_flex", 1),
    "c": ("elbow_flex", -1),
    "t": ("wrist_flex", 1),
    "g": ("wrist_flex", -1),
    "f": ("wrist_roll", 1),
    "h": ("wrist_roll", -1),
    "o": ("gripper", 1),
    "p": ("gripper", -1),
}
RESET_KEY = "x"

@TeleoperatorConfig.register_subclass("keyboard_joints")
@dataclass
class KeyboardJointsConfig(KeyboardTeleopConfig):
    step: float = 1.5

class KeyboardJoints(KeyboardTeleop):
    config_class = KeyboardJointsConfig
    name = "keyboard_joints"
    config: KeyboardJointsConfig

    def __init__(self, config: KeyboardJointsConfig):
        super().__init__(config)
        self.config = config
        self.target = self._q_start()

    @staticmethod
    def _q_start() -> np.ndarray:
        return np.array([Q_START[joint] for joint in JOINTS])

    def _reset_action(self) -> RobotAction:
        self.target = self._q_start()
        return {**q_to_dict(self.target), "reset": 1.0}

    @property
    def action_features(self) -> dict:
        return {
            "dtype": "float32",
            "shape": (len(JOINTS),),
            "names": {joint: index for index, joint in enumerate(JOINTS)},
        }

    @check_if_not_connected
    def get_action(self) -> RobotAction:
        self._drain_pressed_keys()
        pressed_keys = {key for key, held in self.current_pressed.items() if held}
        if RESET_KEY in pressed_keys:
            return self._reset_action()

        for key, (joint, direction) in KEYS.items():
            if key in pressed_keys:
                self.target[JOINTS.index(joint)] += direction * self.config.step
        self.target = clip_q(self.target)
        return q_to_dict(self.target)
