"""Compare compact v2 with the original v1 at the B3 native CLI boundary."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def main():
    root = Path.cwd().resolve()
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(root)]
    import native_census as native
    from short_view import compact
    flat, elf, dest = map(Path, sys.argv[1:])

    def clean():
        require(subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == native.PIN
                and not subprocess.check_output(["git", "status", "--porcelain"]), "source changed")

    clean()
    paths = sorted(subprocess.check_output(["git", "ls-files", "-z", "*.hepta"]).decode().rstrip("\0").split("\0"))
    counts = Counter()
    rows, changes, examples = [], [], []
    with TemporaryDirectory() as tmp:
        installations = {}
        for name, path in (("flat", flat), ("elf", elf)):
            data = (path / "hia-native").read_bytes()
            meta = json.loads((path / "build.json").read_bytes())
            require(meta["status"] == "NATIVE_AGENT_STDIO_BUILT" and meta["output_profile"] == name
                    and meta["executable"]["sha256"] == digest(data) and meta["compiler_sha256"] == native.COMPILER
                    and meta["executable"]["interpreter"] is None and not meta["executable"]["dynamic_loader"],
                    "B3 entry")
            installations[name] = {"cold": meta["cold_report_sha256"], "sha256": digest(data)}
            program = Path(tmp) / name
            program.write_bytes(data)
            program.chmod(0o500)
        require(len({row["cold"] for row in installations.values()}) == 1, "mixed origins")
        for path in paths:
            source = (root / path).read_bytes()
            profile, action, version = native.select(source)
            if action != "assemble":
                continue
            v2, summary = compact(source)
            outputs = []
            for data in (source, v2):
                p = subprocess.run([Path(tmp) / profile, "assemble"], input=data, cwd=tmp, timeout=20,
                                   env={"PATH": "", "LANG": "C"}, capture_output=True)
                require((p.returncode == 0 and p.stdout and not p.stderr)
                        or (p.returncode in (2, 3) and not p.stdout and json.loads(p.stderr)), path)
                outputs.append((p.returncode, p.stdout, p.stderr))
            before, after = outputs
            category = ("changed" if before != after else "identical_bytes" if not before[0]
                        else "same_refusal")
            counts[category] += 1
            row = [path, digest(source), digest(v2), profile,
                   digest(before[1]) if before[0] == 0 else before[0],
                   digest(after[1]) if after[0] == 0 else after[0]]
            rows.append(row)
            if category == "changed":
                changes.append(row)
            if path.endswith("/selfhost.hepta"):
                examples.append(row)
            if len(rows) % 50 == 0:
                print(len(rows), dict(counts), flush=True)
        for name, meta in installations.items():
            require(digest((Path(tmp) / name).read_bytes()) == meta["sha256"], "entry drift")
    clean()
    require(len(rows) == 338 and len(paths) == 391, "assembly population")
    doc = {"hepta": native.PIN, "compiler": native.COMPILER, "entries": installations,
           "inputs": len(rows), "calls": len(rows) * 2, "counts": dict(counts), "changes": changes,
           "examples": examples, "outputs_executed": False,
           "comparison_sha256": digest(json.dumps(rows, separators=(",", ":")).encode()),
           "scripts": {n: digest((here / n).read_bytes()) for n in
                       ("native_census.py", "short_view.py", Path(__file__).name)}}
    with dest.open("x") as f:
        json.dump(doc, f, sort_keys=True, indent=2)
        f.write("\n")
    print(dict(counts), digest(dest.read_bytes()))


if __name__ == "__main__":
    main()
