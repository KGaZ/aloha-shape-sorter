import sys

import mujoco.viewer

from sorter_sim.robot import AlohaSim, AlohaSimConfig

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else None
    r = AlohaSim(AlohaSimConfig(seed=seed))
    r.connect()
    mujoco.viewer.launch(r.model, r.data)
