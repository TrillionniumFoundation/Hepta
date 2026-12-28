"""Bind a private copy of the observer to the exact tested store change on the original parent tree."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import runpy
import subprocess


HERE = Path(__file__).resolve().parent
BASE_REVISION = b"0833b58fbced0cbeac2c45b3349ad9474f9aa81d"
PATCHED_TREE = "22b6f2e5acc0b9cdeab02d6b50a56ecad90d6f8e"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--parallel", type=Path, default=HERE.parent / "hia_mcp_parallel")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    app = runpy.run_path(str(HERE / "reconcile.py"))
    require = app["require"]
    app["read_base"](args.parallel)

    def git(*params):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(args.hepta), *params],
                                       timeout=30).strip()

    commit = git("rev-parse", "HEAD")
    require(re.fullmatch(rb"[0-9a-f]{40}", commit) and git("rev-parse", "HEAD^{tree}").decode() == PATCHED_TREE
            and not git("status", "--porcelain"), "select the matching clean patched tree")
    scenario = (args.parallel / "qualify.py").read_bytes()
    require(scenario.count(BASE_REVISION) == 1, "unexpected source pin")
    selected = scenario.replace(BASE_REVISION, commit)
    before = sha256(scenario).hexdigest().encode()
    after = sha256(selected).hexdigest().encode()
    reader = (HERE / "reconcile.py").read_bytes()
    require(reader.count(before) == 1, "unexpected scenario pin")
    output = args.output
    output.mkdir(mode=0o700)
    (output / "base").mkdir(mode=0o700)
    (output / "base" / "qualify.py").write_bytes(selected)
    (output / "base" / "review.py").write_bytes((args.parallel / "review.py").read_bytes())
    (output / "reconcile.py").write_bytes(reader.replace(before, after))
    for name in ("qualify.py", "test_recovery.py"):
        (output / name).write_bytes((HERE / name).read_bytes())
    print(commit.decode(), PATCHED_TREE, after.decode())


if __name__ == "__main__":
    main()
