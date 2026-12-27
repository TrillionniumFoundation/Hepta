"""Check one textual HIA source and one register plan. No output object and no execution."""

import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from leaf import qualify, need, Reject  # noqa:E402

COMMIT = "1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636"


def bounded(path, size):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), "ordinary input file")
    with path.open("rb") as f:
        value = f.read(size + 1)
    need(0 < len(value) <= size, "input size")
    return value


def main():
    need(
        __debug__
        and sys.flags.isolated
        and sys.flags.no_site
        and sys.dont_write_bytecode,
        "use -I -S -B",
    )
    need(len(sys.argv) == 6, "Z3DIR CVC5DIR HEPTA SOURCE PLAN")
    need(
        not any(k.startswith(("HIA_", "HEPTA_")) and v for k, v in os.environ.items()),
        "selectors",
    )
    zdir, cdir, root = map(lambda p: str(Path(p).resolve()), sys.argv[1:4])

    def git(*args):
        return subprocess.check_output(
            ["git", "-C", root, *args],
            stderr=subprocess.DEVNULL,
            env={
                "PATH": "/usr/bin:/bin",
                "LC_ALL": "C",
                "GIT_NO_LAZY_FETCH": "1",
                "GIT_OPTIONAL_LOCKS": "0",
                "GIT_ALLOW_PROTOCOL": "",
                "GIT_NO_REPLACE_OBJECTS": "1",
            },
        )

    need(
        git("rev-parse", "HEAD").decode().strip() == COMMIT
        and not git("status", "--porcelain", "--untracked-files=all"),
        "checkout",
    )
    sys.pycache_prefix = os.devnull
    sys.path.extend([root, zdir, cdir])
    source = bounded(sys.argv[4], 65536)
    plan = bounded(sys.argv[5], 8192)
    _, receipt = qualify(source, plan)
    return {"accepted": True, "executed": False, "proof": receipt}


if __name__ == "__main__":
    try:
        answer = main()
    except Exception as error:
        detail = str(error) if isinstance(error, Reject) else type(error).__name__
        print(json.dumps({"accepted": False, "executed": False, "reason": detail}))
        raise SystemExit(1)
    print(json.dumps(answer, sort_keys=True, indent=2))
