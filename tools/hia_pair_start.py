"""Launch a selected local MCP release over stdio. Keep journals per profile."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re

if __package__:
    from .hia_pair_release import check, digest, typed_pins
else:
    from hia_pair_release import check, digest, typed_pins


def command(root, pin, profile):
    root = Path(root).absolute()
    record = json.loads((root / "selected.json").read_bytes())
    if (record["release"] != pin or not re.fullmatch("release-[a-z0-9_]+", record["folder"])
            or profile not in ("direct", "selfhost", "typed")):
        raise ValueError("requested release is not the current selection")
    release = root / record["folder"] / "bin"
    check(release, pin)
    state = root / "sessions" / pin / profile
    if profile == "typed":
        if not (release / "typed-pins.json").is_file():
            raise ValueError("typed production is absent from this release")
        typed = release / "installed-typed.json"
        expected = typed_pins(release)
        if json.loads(typed.read_bytes()) != expected:
            raise ValueError("typed installation binding changed")
        state = state / expected["backend_sha256"]
    state.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    argv = [str(release / "env/bin/python"), "-I", "-B", str(release / "hia_local_mcp.py"),
            "--state-root", str(state), "--pins"]
    if profile == "direct":
        return argv + [str(release / "pins.json")]
    if profile == "typed":
        manifests = [release / f"typed-{key}.json" for key in ("graph", "object", "linker")]
        return argv + [str(typed), "--typed", *[v for f in manifests for v in (str(f), digest(f))]]
    compiler = release / "compiler-manifest.json"
    return argv + [str(release / "selfhost-pins.json"), "--compiler", str(compiler),
                   "--compiler-sha256", digest(compiler)]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--sha256", required=True)
    p.add_argument("--profile", choices=["direct","selfhost","typed"], required=True)
    a = p.parse_args()
    argv = command(a.root,a.sha256,a.profile)
    os.execve(argv[0], argv, {"PATH":os.defpath,"LC_ALL":"C.UTF-8"})
