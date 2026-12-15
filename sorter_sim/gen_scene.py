import os
import sys
from pathlib import Path

import numpy as np

BOX_POS = (-0.05, 0.0)
BOX_SIZE = (0.20, 0.10, 0.05)
WALL = 0.006
LID = 0.006
ROW = float(os.environ.get("ROW", "0.001"))
LUZ = float(os.environ.get("LUZ", "0.0035"))
LC = float(os.environ.get("LUZ_CIRCLE", LUZ))
LS = float(os.environ.get("LUZ_SQUARE", LUZ))
LR = float(os.environ.get("LUZ_RECT", LUZ))

HOLES = [
    ("circle", -0.058, 0.0, (0.0215 + LC,)),
    ("square", 0.008, 0.0, (0.018 + LS, 0.018 + LS)),
    ("rect", 0.066, 0.0, (0.013 + LR, 0.031 + LR)),
]

BLOCKS = [
    ("circle", "cylinder", "0.0215 0.018", "0.9 0.15 0.15 1", (-0.25, 0.08)),
    ("square", "box", "0.018 0.018 0.018", "0.15 0.35 0.9 1", (-0.25, 0.0)),
    ("rect", "box", "0.013 0.031 0.018", "0.6 0.2 0.85 1", (-0.25, -0.08)),
]


def hole_span(kind, cx, cy, dims, y):
    if kind == "circle":
        r = dims[0]
        if abs(y - cy) >= r:
            return None
        w = np.sqrt(r * r - (y - cy) ** 2)
        return cx - w, cx + w
    hx, hy = dims
    if abs(y - cy) >= hy:
        return None
    return cx - hx, cx + hx


def lid_geoms():
    sx, sy, sz = BOX_SIZE
    x0, x1 = -sx / 2 + WALL, sx / 2 - WALL
    out = []
    ys = np.arange(-sy / 2 + WALL, sy / 2 - WALL, ROW)
    for i, y in enumerate(ys):
        yc = y + ROW / 2
        cuts = sorted(s for k, cx, cy, d in HOLES if (s := hole_span(k, cx, cy, d, yc)))
        a = x0
        for l, r in cuts + [(x1, x1)]:
            if l - a > 1e-4:
                out.append((a, l, yc))
            a = max(a, r)
    z = sz - LID / 2
    res = []
    for j, (a, b, yc) in enumerate(out):
        res.append(f'      <geom name="lid{j}" type="box" size="{(b - a) / 2:.4f} {ROW / 2:.4f} {LID / 2:.4f}" pos="{(a + b) / 2:.4f} {yc:.4f} {z:.4f}" material="lid"/>')
    return res


def walls():
    sx, sy, sz = BOX_SIZE
    h = sz / 2
    return [
        f'      <geom name="wall_n" type="box" size="{sx / 2:.4f} {WALL / 2:.4f} {h:.4f}" pos="0 {sy / 2 - WALL / 2:.4f} {h:.4f}" material="box"/>',
        f'      <geom name="wall_s" type="box" size="{sx / 2:.4f} {WALL / 2:.4f} {h:.4f}" pos="0 {-sy / 2 + WALL / 2:.4f} {h:.4f}" material="box"/>',
        f'      <geom name="wall_e" type="box" size="{WALL / 2:.4f} {sy / 2:.4f} {h:.4f}" pos="{sx / 2 - WALL / 2:.4f} 0 {h:.4f}" material="box"/>',
        f'      <geom name="wall_w" type="box" size="{WALL / 2:.4f} {sy / 2:.4f} {h:.4f}" pos="{-sx / 2 + WALL / 2:.4f} 0 {h:.4f}" material="box"/>',
    ]


def hole_sites():
    sz = BOX_SIZE[2]
    return [f'      <site name="hole_{k}" pos="{cx} {cy} {sz:.4f}" size="0.004" rgba="1 1 0 0"/>' for k, cx, cy, d in HOLES]


def blocks():
    res = []
    for name, typ, size, rgba, (x, y) in BLOCKS:
        res += [
            f'    <body name="{name}" pos="{x} {y} 0.018">',
            f'      <freejoint name="{name}"/>',
            f'      <geom name="{name}" type="{typ}" size="{size}" rgba="{rgba}" condim="3" friction="1 .03 .003"',
            '        contype="3" conaffinity="1" solref="0.01 1" mass="0.03"/>',
            "    </body>",
        ]
    return res


def main():
    bx, by = BOX_POS
    xml = f"""<mujoco model="sorter">
  <include file="scene.xml"/>

  <asset>
    <material name="box" rgba="0.55 0.38 0.22 1"/>
    <material name="lid" rgba="0.2 0.7 0.3 1"/>
  </asset>

  <worldbody>
    <camera name="front" pos="-0.15 -0.55 0.45" xyaxes="1 0 0 0 0.633 0.774" fovy="50"/>

    <body name="sorter" pos="{bx} {by} 0" quat="0.7071068 0 0 0.7071068">
{chr(10).join(walls())}
{chr(10).join(lid_geoms())}
{chr(10).join(hole_sites())}
    </body>

{chr(10).join(blocks())}
  </worldbody>
</mujoco>
"""
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "scene.xml"
    p.write_text(xml, encoding="utf8", newline="\n")
    print(p, len(lid_geoms()), "lid geoms")


if __name__ == "__main__":
    main()
