"""Optional producer step for the original, fixed paired benchmark."""

from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))


def build(out):
    path = HERE.parent / "hia_leaf_pairs/paired.py"
    if sha256(path.read_bytes()).hexdigest() != "8dc95c06ae6aa4c77136fc65e049871295ae0893eb87c6640cc21b948418b931":
        raise ValueError("unexpected historical emitter")
    from experiments.hia_leaf_pairs import paired
    from hepta.hia_agent_assembly import assemble_program

    source = (HERE.parent / "hia_state_workloads/tasks.hepta").read_bytes()
    if sha256(source).hexdigest() != "ff4ad7c1456d47ed0bb61ca5bb818fd36ac7b96cd6bb50c8a6b906c200c2be0a":
        raise ValueError("unexpected HIA workload")
    checked = assemble_program(source, source_name="tasks.hepta")
    if checked.sha256 != "fb52d2d9763e7ae54d515912e7eba3ab2260d469c14b2f400e087998443999b3":
        raise ValueError("unexpected Core")
    out.mkdir(mode=0o700)
    paired.build(checked, out, (("histogram", 1048576), ("json_marks", 1048576)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: rebuild.py NEW_DIRECTORY")
    build(Path(sys.argv[1]).absolute())
