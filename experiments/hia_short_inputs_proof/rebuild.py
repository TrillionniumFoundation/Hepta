"""Optional separate build from a trusted checkout. Never run the generated images."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def match(data, expected):
    if sha256(data).hexdigest() != expected:
        raise ValueError("unregistered input or build")


def rebuild(root, short, out):
    workload = (root/"experiments/hia_state_workloads/tasks.hepta").read_bytes()
    match(workload,"ff4ad7c1456d47ed0bb61ca5bb818fd36ac7b96cd6bb50c8a6b906c200c2be0a")
    match((short/"lower.py").read_bytes(),"c293e1ea9b8f034e45f06b37dc6e6e14e19c35f7ce3e7652674fce94e92cad3e")
    match((root/"experiments/hia_leaf_store16/store16.py").read_bytes(),
          "2495976e0dd43c2eb34175e89365937bff53127edf7cc00e1c8d8c133f0bb264")
    match((root/"experiments/hia_leaf_pairs/paired.py").read_bytes(),
          "8dc95c06ae6aa4c77136fc65e049871295ae0893eb87c6640cc21b948418b931")
    sys.path[:0] = [str(short),str(root)]
    import lower
    from experiments.hia_leaf_store16 import store16
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_leaf_stream import FLAGS

    program = assemble_program(workload,source_name="tasks.hepta")
    if program.sha256 != "fb52d2d9763e7ae54d515912e7eba3ab2260d469c14b2f400e087998443999b3":
        raise ValueError("unexpected Core")
    obj,_ = lower.emit(program)
    old,_ = store16.emit(program,lower.EXPORTS)
    match(obj,"c2ffa35fd1e3a775da106de9b6df9469386e8e6beae32f8e8a41db9d76c87448")
    match(old,"d1bd2de12fef67b576b6558dd627f1939bf96858afc9f367302fc56b07ad600b")
    out.mkdir(mode=0o700)
    (out/"image.o").write_bytes(obj)
    (out/"store16.o").write_bytes(old)
    subprocess.run(["cc",*FLAGS,"image.o","-o","hia_short.so"],cwd=out,check=True,timeout=60,
                   env=dict(os.environ,TMPDIR=str(out),LC_ALL="C"))
    match((out/"hia_short.so").read_bytes(),"d00de53f618700f57b0799834f1e5cbe95417c0446db5d8bda4b89d0888c9adb")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--short",type=Path)
    args = parser.parse_args()
    rebuild(args.root.resolve(),(args.short or args.root/"experiments/hia_short_inputs").resolve(),
            args.folder.absolute())
