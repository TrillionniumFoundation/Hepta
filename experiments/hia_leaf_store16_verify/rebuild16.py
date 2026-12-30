"""Rebuild the private images. The independent verifier never imports this file."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))


def build(folder):
    for rel, expected in (
        ("hia_leaf_pairs/paired.py", "8dc95c06ae6aa4c77136fc65e049871295ae0893eb87c6640cc21b948418b931"),
        ("hia_leaf_store16/store16.py", "2495976e0dd43c2eb34175e89365937bff53127edf7cc00e1c8d8c133f0bb264"),
        ("hia_state_workloads/tasks.hepta", "ff4ad7c1456d47ed0bb61ca5bb818fd36ac7b96cd6bb50c8a6b906c200c2be0a"),
    ):
        if sha256((HERE.parent / rel).read_bytes()).hexdigest() != expected:
            raise ValueError("unexpected input " + rel)
    from experiments.hia_leaf_store16 import store16
    from hepta.hia_agent_assembly import assemble_program

    source = (HERE.parent / "hia_state_workloads/tasks.hepta").read_bytes()
    checked = assemble_program(source, source_name="tasks.hepta")
    if checked.sha256 != "fb52d2d9763e7ae54d515912e7eba3ab2260d469c14b2f400e087998443999b3":
        raise ValueError("unexpected Core")
    folder.mkdir(mode=0o700)
    store16.build(checked, folder, (("histogram", 1048576), ("json_marks", 1048576)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: rebuild16.py NEW_DIRECTORY")
    build(Path(sys.argv[1]).absolute())
