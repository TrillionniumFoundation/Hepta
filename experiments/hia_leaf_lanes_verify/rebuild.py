"""Recreate the measured pair of histogram artifacts, independently of the checker."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))


def build(out):
    emitter = (HERE.parent/'hia_leaf_lanes/lanes.py').read_bytes()
    source = (HERE.parent/'hia_state_workloads/tasks.hepta').read_bytes()
    if sha256(emitter).hexdigest() != '069f5a2ac9c74273ed630d2eda40b4f0961667aa90da574a4b8ff295c85d5502':
        raise ValueError('unexpected histogram emitter')
    if sha256(source).hexdigest() != 'ff4ad7c1456d47ed0bb61ca5bb818fd36ac7b96cd6bb50c8a6b906c200c2be0a':
        raise ValueError('unexpected HIA workload')
    from experiments.hia_leaf_lanes import lanes
    from hepta.hia_agent_assembly import assemble_program
    core = assemble_program(source, source_name='tasks.hepta')
    out.mkdir(mode=0o700)
    lanes.build(core, out, (('histogram', 1048576), ('json_marks', 1048576)))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: rebuild.py NEW_DIRECTORY')
    build(Path(sys.argv[1]).resolve())
