import logging
from dataclasses import dataclass, field

import numpy as np

from lerobot.configs import parser
from lerobot.configs.dataset import DatasetRecordConfig
from lerobot.datasets import LeRobotDataset, VideoEncodingManager
from lerobot.utils.constants import ACTION, OBS_STR
from lerobot.utils.feature_utils import build_dataset_frame, hw_to_dataset_features
from lerobot.utils.rerun_visualization import init_rerun, log_rerun_data, shutdown_rerun
from lerobot.utils.utils import init_logging

from sorter_sim.expert import Expert
from sorter_sim.gen_scene import BOX_SIZE
from sorter_sim.robot import AlohaSim, AlohaSimConfig, q_to_dict

logger = logging.getLogger(__name__)

SZUM_ETAPY = ("above the block", "lift", "carry")

def is_in_box(robot) -> bool:
    box = robot.data.body("sorter")
    p = robot.data.body(robot.active).xpos
    local = box.xmat.reshape(3, 3).T @ (p - box.xpos)
    return bool(abs(local[0]) < BOX_SIZE[0] / 2 and abs(local[1]) < BOX_SIZE[1] / 2 and p[2] < 0.035)

@dataclass
class RecordAutoConfig:
    dataset: DatasetRecordConfig = field(default_factory=DatasetRecordConfig)
    seed: int | None = None
    display_data: bool = False
    szum: float = 0.0
    res: int = 128

class AutoRecorder:
    def __init__(self, cfg: RecordAutoConfig):
        self.cfg = cfg
        self.robot = AlohaSim(AlohaSimConfig(fps=cfg.dataset.fps, seed=cfg.seed, width=cfg.res, height=cfg.res))
        self.rng = np.random.default_rng(cfg.seed)
        self.dataset = self._create_dataset()
        self.robot.connect()
        self.expert = Expert(self.robot.model, cfg.dataset.fps)
        if cfg.display_data:
            init_rerun(session_name="recording")

    def _create_dataset(self) -> LeRobotDataset:
        dataset_cfg = self.cfg.dataset
        dataset_features = {
            **hw_to_dataset_features(self.robot.action_features, ACTION, dataset_cfg.video),
            **hw_to_dataset_features(self.robot.observation_features, OBS_STR, dataset_cfg.video),
        }

        dataset_cfg.stamp_repo_id()
        return LeRobotDataset.create(
            dataset_cfg.repo_id,
            dataset_cfg.fps,
            dataset_features,
            root=dataset_cfg.root,
            robot_type=self.robot.name,
            use_videos=dataset_cfg.video,
            rgb_encoder=dataset_cfg.rgb_encoder,
            streaming_encoding=dataset_cfg.streaming_encoding,
        )

    def record(self) -> None:
        num_episodes = self.cfg.dataset.num_episodes
        attempts = 0
        with VideoEncodingManager(self.dataset):
            while self.dataset.num_episodes < num_episodes and attempts < 2 * num_episodes:
                attempts += 1
                self.run_episode()
                if self.is_current_episode_successful():
                    self.dataset.save_episode()
                    logger.info(f"Attempt {attempts}: saved episode {self.dataset.num_episodes} of {num_episodes}.")
                else:
                    self.dataset.clear_episode_buffer()
                    logger.warning(f"Attempt {attempts}: discarded.")

    def run_episode(self) -> None:
        self.robot.reset()
        sigma = self.rng.uniform(0.0, self.cfg.szum)
        n = np.zeros(6)
        for q_target in self.expert.plan_trajectory(self.robot.data, self.robot.active):
            observation = self.robot.get_observation()
            action = q_to_dict(q_target)
            n += -n / 10 + (self.expert.etap in SZUM_ETAPY) * sigma * np.sqrt(0.2) * self.rng.standard_normal(6)
            q_noisy = q_target.copy()
            q_noisy[:6] += n
            self.robot.send_action(q_to_dict(q_noisy))

            self.dataset.add_frame({
                **build_dataset_frame(self.dataset.features, observation, prefix=OBS_STR),
                **build_dataset_frame(self.dataset.features, action, prefix=ACTION),
                "task": self.cfg.dataset.single_task,
            })

            if self.cfg.display_data:
                log_rerun_data(observation=observation, action=action)

    def is_current_episode_successful(self) -> bool:
        return is_in_box(self.robot)

    def close(self) -> None:
        self.robot.disconnect()
        if self.cfg.display_data:
            shutdown_rerun()

@parser.wrap()
def record_auto(cfg: RecordAutoConfig) -> LeRobotDataset:
    init_logging()
    recorder = AutoRecorder(cfg)
    recorder.record()
    recorder.close()

    if cfg.dataset.push_to_hub and recorder.dataset.num_episodes > 0:
        recorder.dataset.push_to_hub(tags=cfg.dataset.tags, private=cfg.dataset.private)
    return recorder.dataset

def main():
    record_auto()

if __name__ == "__main__":
    main()
