import subprocess
import sys
from pathlib import Path

from lerobot.scripts import lerobot_train


def last_link(d: Path):
    last = d.parent / "last"
    if last.is_junction() or last.is_symlink():
        last.rmdir()
    subprocess.run(["cmd", "/c", "mklink", "/J", str(last), str(d.resolve())], check=True, capture_output=True)


def main():
    if sys.platform == "win32":
        lerobot_train.update_last_checkpoint = last_link
    lerobot_train.main()


if __name__ == "__main__":
    main()
