"""Run the original checked-release comparison inside a fresh wheel venv."""
from __future__ import annotations

from argparse import Namespace
from hashlib import sha256
from importlib.metadata import distribution, version
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import sysconfig

PAYLOAD = "32010849a35f278a9f3a3be405722cad00149db270f8a7050a9c96a07efca040"
MANIFEST = "099dc37105e3a98129531eabca739cad7431c4e1f06ae75ea314a8b2b6f2c0ed"
ORIGINALS = {
    "compare_installed.py": "bd74e3c6b47a342cb8b57e3e513d649a8277ca553785d03e9c31ac47a5421a58",
    "check_controls.py": "500cc8866e466de7901a698796508682e2a42d4b0b46387898af7d24818882aa",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def check_wheel():
    root = Path(sysconfig.get_paths()["purelib"]).resolve()
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.prefix != sys.base_prefix
            and root.is_relative_to(Path(sys.prefix).resolve()), "use isolated wheel venv")
    require(not any(k.startswith("HEPTA_HIA_") for k in os.environ), "ambient selector")
    dist = distribution("hia-core")
    files = {str(p): digest((root / p).read_bytes()) for p in dist.files
             if str(p).startswith("hepta/") and p.suffix != ".pyc"}
    actual = {str(p.relative_to(root)) for p in (root / "hepta").rglob("*")
              if p.is_file() and p.suffix != ".pyc"}
    require(len(files) == 512 and actual == set(files) and dist.version == "0.3.0"
            and digest(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()) == PAYLOAD,
            "installed wheel payload differs")
    import hepta.cli
    import hepta.hia_agent_worker
    for name, mod in tuple(sys.modules.items()):
        if name == "hepta" or name.startswith("hepta."):
            require(Path(mod.__file__).resolve().is_relative_to(root), "non-wheel product import")
    cli = Path(sys.executable).with_name("hia")
    require(cli.read_text().splitlines()[0] == "#!" + sys.executable, "CLI interpreter differs")
    return cli


def run():
    client, release, out = (Path(p).resolve(strict=True) for p in sys.argv[1:4])
    label = sys.argv[4]
    require(label in ("default", "hia"), "unrecognized operator selection")
    selected = label == "hia"
    cli = check_wheel()
    for name, pin in ORIGINALS.items():
        require(digest((client / name).read_bytes()) == pin, "original comparison driver differs")
    original = runpy.run_path(str(client / "compare_installed.py"))
    audit = runpy.run_path(str(client / "check_controls.py"))["audit"]
    for name, pin in original["CLIENT"].items():
        require(digest((client / name).read_bytes()) == pin, "client input differs")
    require(not (client / "hepta").exists(), "checkout on Worker import path")
    os.chdir(client)
    sys.path.insert(0, str(client))
    manifest = release / "manifest.json"
    require((manifest.exists() and digest(manifest.read_bytes()) == MANIFEST) if selected
            else not manifest.exists(), "release kind differs")
    args = Namespace(manifest=manifest, sha256=MANIFEST, cli=cli, output=out)
    worker = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker"]
    profile = ["--scalar-call-execution-profile", "scalar-call-loaded-execution-v1"]
    owner = ["--scalar-call-encoding-manifest", str(manifest)]
    pin = ["--scalar-call-encoding-manifest-sha256", MANIFEST]
    command = worker + profile + (owner + pin if selected else [])
    statuses = {}

    def invoke(name, flags, code, *, env=None):
        proc = subprocess.run(worker + flags, input=b"", capture_output=True, timeout=60, env=env)
        (out / (name + ".stdout")).write_bytes(proc.stdout)
        (out / (name + ".stderr")).write_bytes(proc.stderr)
        require(proc.returncode == code and (not proc.stdout if code else not proc.stderr),
                "unexpected Worker status for " + name)
        statuses[name] = code
        return proc.stdout

    identity = json.loads(invoke("identity", command[len(worker):] + ["--installation-manifest"], 0))
    if selected:
        for name, flags in (
            ("wrong-pin", profile + owner + [pin[0], "0" * 64]),
            ("missing-pin", profile + owner), ("missing-manifest", profile + pin), ("missing-profile", owner + pin),
            ("missing-path", profile + [owner[0], str(out / "absent.json")] + pin),
            ("mixed-producer", profile + owner + pin + ["--selfhost-compiler-manifest", str(manifest)]),
        ):
            invoke(name, flags + ["--installation-manifest"], 2)
        invoke("ambient", profile + owner + pin + ["--installation-manifest"], 2,
               env=dict(os.environ, HEPTA_HIA_MACHINE_ENCODING_MANIFEST=str(manifest)))
        source = client / "examples/hia_safe_core/scalar_calls_repeated.core.hepta"
        refused = out / "refused.o"
        proc = subprocess.run([cli, "build", source, "--output", refused], capture_output=True, timeout=60,
                              env=dict(os.environ, HEPTA_HIA_MACHINE_ENCODING_MANIFEST=str(out / "absent.json")))
        require(proc.returncode == 2 and json.loads(proc.stdout)["ok"] is False and not refused.exists(),
                "CLI did not refuse missing encoder")
        statuses["cli-missing"] = 2
    results = {}
    for case in ("depth4", "repeated"):
        print(label, case, flush=True)
        item = original["one_run"](args, case, selected)
        folder = out / (case + "-" + label)
        require(item["installation"] == identity and item["worker_calls"] == 40
                and item["distinct_execution_children"] == 3 and item["execution_queries"] == 45,
                "incomplete installed execution")
        item["audit"] = audit(folder, item, command)
        results[case] = item
    require(check_wheel() == cli, "installed product changed")
    report = {"status": "PASS", "operator": label, "wheel_payload_sha256": PAYLOAD, "installation": identity,
              "python": sys.version.split()[0], "z3": version("z3-solver"), "jsonschema": version("jsonschema"),
              "selector_exits": statuses, "results": results}
    with (out / "report.json").open("x") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    run()
