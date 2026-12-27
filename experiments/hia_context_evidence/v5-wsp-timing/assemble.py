"""Rebuild frozen Linux WSP objects on the original Git commits. No target execution."""

from pathlib import Path
import gzip
import json
import os
import sys
import hashlib
import subprocess
import tempfile
import base64

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reference"))


def require(test, why):
    if not test:
        raise ValueError(why)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def b64(blob):
    return base64.b64encode(blob).decode()


PINS = {
    "gates.py": "f91eec217c3d747656e1a063106519254e7bc36d6b8a532a20566f39dedf64e4",
    "compare.py": "533447c6bcd519e6e545409a593dfccdcf49f5ac9766a679ae3daca27e61a0cb",
    "semantics.py": "3ec27bc8f65389dff9126735998f2bd5be40aec2106b177e03527add4c056ec8",
    "proof.json": "f59ecc5f2361e7a1b4f3047d48f35d34dce5537a03234d310f2b0e28556fe794",
}
H = "1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636"
R = "92c904ad19a899a29a84b2d2b1113ebe1b9437bf"
for name, digest in PINS.items():
    require(
        sha((HERE / "reference" / name).read_bytes()) == digest, "reference identity"
    )
OLD = {
    g["name"]: g
    for g in json.loads((HERE / "reference/proof.json").read_bytes())["gates"]
}


def main():
    require(
        __debug__
        and sys.flags.isolated
        and sys.flags.no_site
        and sys.dont_write_bytecode,
        "-I -S -B only",
    )
    require(
        len(sys.argv) in (3, 4) and sys.argv[3:] in ([], ["--emit"]),
        "Hepta Runtime [--emit]",
    )
    require(
        not any(v and k.startswith(("HIA_", "HEPTA_")) for k, v in os.environ.items()),
        "selectors",
    )
    for k in list(os.environ):
        if k.startswith("GIT_"):
            del os.environ[k]
    os.environ.update(
        GIT_OPTIONAL_LOCKS="0",
        GIT_NO_LAZY_FETCH="1",
        GIT_ALLOW_PROTOCOL="",
        GIT_NO_REPLACE_OBJECTS="1",
        LC_ALL="C",
    )
    sys.pycache_prefix = os.devnull
    tempfile.tempdir = str(HERE)

    def check():
        for root, rev in zip(sys.argv[1:3], [H, R]):

            def git(*args):
                return subprocess.check_output(["git", "-C", root, *args])

            require(
                git("rev-parse", "HEAD").decode().strip() == rev
                and not git(
                    "status",
                    "--porcelain",
                    "--untracked-files=all",
                    *(["--", "tools/wsp-quality"] if rev == R else []),
                ),
                "Hepta checkout or Runtime tools/wsp-quality drift",
            )

    check()
    import gates as g

    result = {"hepta": H, "runtime": R, "rules": {}}
    for path, rows in g.cases():
        source = (g.base / path).read_bytes()
        program = g.verify_program(source)
        text = g.render_assembly(program)
        workload = (
            g.base
            / Path(path).parent
            / (
                "WORKLOAD_NATIVE320.json"
                if path == "QUALITY_GATE.core.json"
                else "WORKLOAD.json"
            )
        ).read_bytes()
        require(json.loads(workload)["cases"] == rows, "original workload")
        samples = {
            "path": path,
            "core": b64(source),
            "assembly": text,
            "workload": b64(workload),
            "modes": {},
        }
        for mode in ("baseline", "stack", "placed"):
            fn, plan, obj, linked, dis, meta = g.assemble(path, mode)
            name = fn["name"]
            pin = OLD[name]["outputs"][mode]
            require(
                pin["object"] == sha(obj)
                and pin["sidecar"] == sha(plan)
                and pin["elf"] == sha(linked)
                and pin["core"] == program.sha256
                and fn["name"] == json.loads(source)["exports"][0],
                "known object",
            )
            if mode == "baseline":
                require(
                    g.p.emit_program_machine(program).object_bytes == obj,
                    "implicit default",
                )
            samples["modes"][mode] = {"object": b64(obj), "plan": plan.decode()}
        result["rules"][name] = samples
    check()
    packed = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
    dest = HERE / "bundle.json.gz"
    if len(sys.argv) == 4:
        with dest.open("xb") as f:
            f.write(gzip.compress(packed, mtime=0))
    require(gzip.decompress(dest.read_bytes()) == packed, "different bundle")
    print(sha(packed))


if __name__ == "__main__":
    main()
