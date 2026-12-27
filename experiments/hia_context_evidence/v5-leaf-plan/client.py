"""Optional trusted bootstrap + stdio adapter outside the pure API. No server."""

import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEPTA = "1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636"


def bootstrap(paths):
    if not (
        __debug__
        and sys.flags.isolated
        and sys.flags.no_site
        and sys.dont_write_bytecode
        and len(paths) == 3
        and not any(k.startswith(("HIA_", "HEPTA_")) for k in os.environ)
    ):
        raise SystemExit(
            "Use python3 -I -S -B with trusted HEPTA_ROOT Z3_ROOT CVC5_ROOT and no selectors"
        )
    root, z, c = (str(Path(p).resolve(strict=True)) for p in paths)

    def git(*args):
        return subprocess.check_output(
            [
                "git",
                "--no-optional-locks",
                "-C",
                root,
                "-c",
                "core.fsmonitor=false",
                "-c",
                "core.hooksPath=/dev/null",
                *args,
            ],
            env={
                "PATH": "/usr/bin:/bin",
                "LC_ALL": "C",
                "GIT_ALLOW_PROTOCOL": "",
                "GIT_NO_LAZY_FETCH": "1",
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": "/dev/null",
            },
        )

    if git("rev-parse", "HEAD").decode().strip() != HEPTA or git(
        "status", "--porcelain", "--untracked-files=all"
    ):
        raise SystemExit("Hepta source or clean checkout mismatch")
    sys.path[:0] = [str(HERE), root, z, c]
    import hia_leaf_plan
    from hia_leaf_plan.model import z as solver, cvc5

    if (solver.get_version_string(), cvc5.__version__) != ("4.15.4", "1.3.1"):
        raise SystemExit("Solver version mismatch")
    return hia_leaf_plan


def main():
    api = bootstrap(sys.argv[1:])
    answer = api.handle_json(sys.stdin.buffer.read(api.REQ_LIMIT + 1))
    sys.stdout.buffer.write(answer + b"\n")
    return 0 if json.loads(answer)["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
