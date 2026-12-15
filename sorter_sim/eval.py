import argparse
import collections
import time
from pathlib import Path

import mujoco.viewer
import torch
from lerobot.common.control_utils import predict_action
from lerobot.policies import make_pre_post_processors
from lerobot.policies.act.modeling_act import ACTPolicy, ACTTemporalEnsembler
from lerobot.policies.utils import make_robot_action
from lerobot.utils.constants import ACTION, OBS_STR
from lerobot.utils.feature_utils import build_dataset_frame, hw_to_dataset_features

from sorter_sim.record_auto import is_in_box
from sorter_sim.robot import DEFAULT_SCENE, AlohaSim, AlohaSimConfig

TASK = "Put the block into the matching hole of the shape sorter"


class RzadkiLens(ACTTemporalEnsembler):
    def __init__(self, coeff, chunk_size, co_ile):
        super().__init__(coeff, chunk_size)
        self.co_ile = co_ile

    def reset(self):
        super().reset()
        self.klatka = 0

    def dodaj(self, plan):
        if self.ensembled_actions is None:
            self.ensembled_actions = plan.clone()
            self.ensembled_actions_count = torch.ones((plan.shape[1], 1), dtype=torch.long, device=plan.device)
            return
        w = self.ensemble_weights.to(plan.device)
        suma = self.ensemble_weights_cumsum.to(plan.device)
        ile = self.ensembled_actions_count
        n = len(ile)
        stare = (self.ensembled_actions * suma[ile - 1] + plan[:, :n] * w[ile]) / suma[ile]
        self.ensembled_actions = torch.cat([stare, plan[:, n:]], dim=1)
        self.ensembled_actions_count = torch.cat([ile + 1, torch.ones((plan.shape[1] - n, 1), dtype=torch.long, device=plan.device)])

    def akcja(self, policy, batch):
        if self.klatka % self.co_ile == 0:
            self.dodaj(policy.predict_action_chunk(batch))
        self.klatka += 1
        act = self.ensembled_actions[:, 0]
        self.ensembled_actions = self.ensembled_actions[:, 1:]
        self.ensembled_actions_count = self.ensembled_actions_count[1:]
        return act


def main():
    p = argparse.ArgumentParser()
    p.add_argument("ckpt", nargs="?", default="outputs/train/act-aloha-sorter-v3/checkpoints/150000/pretrained_model")
    p.add_argument("-n", type=int, default=30)
    p.add_argument("--seed", type=int, default=1000)
    p.add_argument("--steps", type=int, default=420)
    p.add_argument("--show", action="store_true")
    p.add_argument("--scene", default="sorter.xml")
    p.add_argument("--block", default=None)
    p.add_argument("--kroki", type=int, default=None)
    p.add_argument("--ensemble", type=float, default=None)
    p.add_argument("--co-ile", type=int, default=1)
    a = p.parse_args()

    dev = torch.device("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    policy = ACTPolicy.from_pretrained(a.ckpt).to(dev)
    if a.ensemble is not None:
        policy.config.temporal_ensemble_coeff = a.ensemble
        policy.config.n_action_steps = 1
        policy.temporal_ensembler = ACTTemporalEnsembler(a.ensemble, policy.config.chunk_size)
        if a.co_ile != 1:
            if not 1 <= a.co_ile <= policy.config.chunk_size:
                p.error(f"--co-ile musi byc od 1 do {policy.config.chunk_size}")
            lens = RzadkiLens(a.ensemble, policy.config.chunk_size, a.co_ile)
            policy.temporal_ensembler = lens
            policy.select_action = lambda batch: lens.akcja(policy, batch)
    elif a.kroki:
        policy.config.n_action_steps = a.kroki
    policy.eval()
    pre, post = make_pre_post_processors(policy.config, pretrained_path=a.ckpt, preprocessor_overrides={"device_processor": {"device": str(dev)}})

    px = policy.config.input_features["observation.images.front"].shape[-1]
    r = AlohaSim(AlohaSimConfig(seed=a.seed, scene_path=str(Path(DEFAULT_SCENE).parent / a.scene), width=px, height=px))
    r.connect()
    feats = {
        **hw_to_dataset_features(r.action_features, ACTION, True),
        **hw_to_dataset_features(r.observation_features, OBS_STR, True),
    }

    v = mujoco.viewer.launch_passive(r.model, r.data) if a.show else None
    if v:
        with v.lock():
            v.cam.lookat[:] = [-0.15, 0.0, 0.03]
            v.cam.distance = 0.9
            v.cam.azimuth = 0.0
            v.cam.elevation = -45.0

    res = collections.defaultdict(list)
    for ep in range(a.n):
        r.reset()
        while a.block and r.active != a.block:
            r.reset()
        policy.reset()
        pre.reset()
        post.reset()
        for _ in range(a.steps):
            t0 = time.time()
            obs = r.get_observation()
            frame = build_dataset_frame(feats, obs, prefix=OBS_STR)
            act = predict_action(frame, policy, dev, pre, post, False, TASK, r.name)
            r.send_action(make_robot_action(act, feats))
            if v:
                if not v.is_running():
                    break
                v.sync()
                time.sleep(max(0.0, 1 / 30 - (time.time() - t0)))
        ok = is_in_box(r)
        res[r.active].append(ok)
        print(f"ep {ep + 1}/{a.n} {r.active:7s} {'OK' if ok else 'fail'}", flush=True)
        if v and not v.is_running():
            break

    tot = sum(sum(x) for x in res.values())
    n = sum(len(x) for x in res.values())
    print(f"razem {tot}/{n}")
    for k, x in res.items():
        print(f"{k:7s} {sum(x)}/{len(x)}")
    if v:
        v.close()
    r.disconnect()


if __name__ == "__main__":
    main()
