"""Compile every unmodified repository .hepta source with the B3-built native entry.

Select each output profile before running it. No elaboration, fallback,
code execution or application-specific export selection takes place.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

PIN = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
COMPILER = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"


def require(condition, why):
    if not condition:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def select(raw):
    if raw.lstrip().startswith((b"{", b"[")):
        d = json.loads(raw)
        schema, module, exports = d["schema"], d.get("module"), bool(d.get("exports"))
        mode = "compile"
    else:
        first, body = raw.decode("utf-8").split("\n", 1)
        version, schema, module = first.split()
        require(version == "hia-asm.v1", "unexpected assembly surface")
        exports = any(line.strip().startswith("exports(") for line in body.splitlines())
        mode = "assemble"
    profile = "elf" if exports or module == "selfhost_elf" else "exec" if module == "selfhost_exec" else "flat"
    return profile, mode, schema


def audit(root, installations):
    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args])

    require(git("rev-parse", "HEAD").decode().strip() == PIN and not git("status", "--porcelain"),
            "expected clean pinned checkout")
    paths = sorted(git("ls-files", "-z", "*.hepta").decode().rstrip("\0").split("\0"))
    require(len(paths) == 391, "source count")
    identities = {}
    with TemporaryDirectory() as tmp:
        for profile, location in installations.items():
            manifest = json.loads((location / "build.json").read_bytes())
            executable = (location / "hia-native").read_bytes()
            require(manifest["status"] == "NATIVE_AGENT_STDIO_BUILT" and manifest["output_profile"] == profile
                    and manifest["compiler_sha256"] == COMPILER
                    and manifest["executable"]["sha256"] == digest(executable)
                    and manifest["executable"]["interpreter"] is None
                    and not manifest["executable"]["dynamic_loader"], "wrong native compiler")
            tool = Path(tmp) / profile
            tool.write_bytes(executable)
            tool.chmod(0o500)
            identities[profile] = {"sha256": digest(executable), "cold": manifest["cold_report_sha256"]}
        require(len({v["cold"] for v in identities.values()}) == 1, "mixed cold reports")

        def test(path):
            data = (root / path).read_bytes()
            profile, mode, schema = select(data)
            record = {"path": path, "input_sha256": digest(data), "profile": profile,
                      "action": mode, "schema": schema}
            try:
                p = subprocess.run([str(Path(tmp) / profile), mode], input=data, cwd=tmp,
                                   capture_output=True, timeout=20, env={"PATH": "", "LANG": "C"})
            except subprocess.TimeoutExpired:
                return {**record, "status": "timeout"}
            if p.returncode == 0:
                require(p.stdout and not p.stderr and len(p.stdout) <= 1 << 20, "unexpected native result")
                if profile == "elf":
                    require(p.stdout[:6] == b"\x7fELF\x02\x01" and
                            p.stdout[16:20] == b"\x01\x00\x3e\x00", "unexpected ET_REL")
                elif profile == "flat":
                    require(not p.stdout.startswith(b"\x7fELF"), "unexpected flat result")
                return {**record, "status": "emitted", "size": len(p.stdout), "sha256": digest(p.stdout)}
            require(p.returncode in (2, 3) and not p.stdout, "unexpected refusal for " + path)
            diagnostic = json.loads(p.stderr)
            return {**record, "status": "rejected" if p.returncode == 2 else "capacity",
                    "exit": p.returncode, "diagnostic": diagnostic}

        with ThreadPoolExecutor(max_workers=2) as workers:
            rows = list(workers.map(test, paths))
        require(all(digest((Path(tmp) / k).read_bytes()) == v["sha256"] for k, v in identities.items()),
                "changed stdio bundle")
    require(not git("status", "--porcelain"), "source drift")
    groups = Counter((r["action"], r["schema"], r["profile"], r["status"]) for r in rows)
    return {"hepta": PIN, "compiler": COMPILER, "entries": identities,
            "driver_sha256": digest(Path(__file__).read_bytes()), "outputs_executed": False,
            "counts": dict(Counter(r["status"] for r in rows)),
            "groups": [[*k, n] for k, n in sorted(groups.items())], "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "flat", "elf", "exec"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = audit(args.root.resolve(), {k: getattr(args, k).resolve() for k in ("flat", "elf", "exec")})
    print(json.dumps(result, indent=2, sort_keys=True))
