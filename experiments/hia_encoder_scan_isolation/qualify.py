"""Check opt-in SIMD and pinned scalar authorization across a private release transition."""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import zipfile

SOURCE = "0833b58fbced0cbeac2c45b3349ad9474f9aa81d"
TREE = "d92769721a294831243b315194c05d2e5cf61d43"
PAYLOAD = "ac1ebd2022663e84d7ea61d10559ca18f04635e3bca8cd89900cacac29b58d9e"
COMPILER = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
WHEEL = "hia_core-0.3.0-py3-none-any.whl"
PRIOR = "497f30582a89431b1efa6435f7732747ed5cf052577d06b463a71a09c6a74ccd"
CHILD = Path(__file__).resolve().with_name("boundary.py")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    for item in ("source", "compiler", "cold-report", "independent", "wheel", "prior", "output"):
        parser.add_argument("--" + item, type=Path, required=True)
    parser.add_argument("--wheel-sha256", required=True)
    cfg = parser.parse_args()
    for key, path in vars(cfg).items():
        if isinstance(path, Path):
            setattr(cfg, key, path.resolve(strict=key != "output"))
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.prefix != sys.base_prefix,
            "use an isolated venv with -I -B")
    require(not any(k.startswith("HEPTA_HIA_") for k in os.environ), "ambient selection")
    require(digest(cfg.prior.read_bytes()) == PRIOR, "original publication helper changed")
    require(not cfg.output.is_relative_to(cfg.source), "keep results outside source")
    os.umask(0o077)
    os.environ.pop("PYTHONHOME", None)
    os.environ.pop("PYTHONPATH", None)
    os.environ.update(PYTHONDONTWRITEBYTECODE="1", PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    cfg.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    return cfg


def inputs(cfg):
    root = cfg.source
    inventory = subprocess.check_output(["git", "--no-replace-objects", "--no-optional-locks",
                                         "ls-tree", "-r", "-z", TREE], cwd=root)
    files = {}
    for row in inventory.rstrip(b"\0").split(b"\0"):
        header, name = row.split(b"\t", 1)
        mode, kind, blob = header.split()
        path = root / name.decode()
        require(mode in (b"100644", b"100755") and kind == b"blob" and path.resolve(strict=True) == path,
                "unexpected Git member")
        data = path.read_bytes()
        require(sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == blob.decode(), name)
        files[name.decode()] = digest(data)
    require(len(files) == 4644 and digest(cfg.compiler.read_bytes()) == COMPILER, "source or compiler differs")
    cold = read(cfg.cold_report)
    second = read(cfg.independent)
    require(cold["source_manifest"] == second["source_manifest"] and len(cold["source_manifest"]) == 2079
            and digest(cfg.cold_report.read_bytes()) != digest(cfg.independent.read_bytes()),
            "independent cold inputs missing or inconsistent")
    command = [sys.executable, "-I", "-B", "-c",
               "import sys,pathlib;sys.path.insert(0,sys.argv[1]);"
               "from tools.build_hia_json_preflight import admit_cold_build;"
               "p=pathlib.Path;admit_cold_build(p(sys.argv[2]).read_bytes(),p(sys.argv[3]).read_bytes())",
               root, cfg.compiler, cfg.independent]
    subprocess.run(command, check=True, cwd=cfg.output, timeout=30)
    require(cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and len(cold["checks"]) == 11
            and all(v is True for v in cold["checks"].values()) and cold["generation_sha256"] == [COMPILER] * 3,
            "cold qualification incomplete")
    for key, pin in cold["source_manifest"].items():
        require(files[key] == pin, "cold source differs")
    require(cfg.wheel.name == WHEEL and digest(cfg.wheel.read_bytes()) == cfg.wheel_sha256, "wheel digest differs")
    with zipfile.ZipFile(cfg.wheel) as z:
        require(len(z.namelist()) == len(set(z.namelist())), "duplicate wheel entry")
        package = {name: digest(z.read(name)) for name in z.namelist() if name.startswith("hepta/")}
        require(len(package) == 515 and digest(json.dumps(package, sort_keys=True, separators=(",", ":")).encode())
                == PAYLOAD, "unexpected wheel payload")
        for name, pin in package.items():
            require(files[name.removeprefix("hepta/_data/")] == pin, "wheel/source mismatch")
    return {"source_commit": SOURCE, "source_tree": TREE, "tree_files": len(files), "compiler_sha256": COMPILER,
            "cold_sha256": digest(cfg.cold_report.read_bytes()),
            "independent_cold_sha256": digest(cfg.independent.read_bytes()),
            "cold_elapsed_ns": [cold["wall_elapsed_ns"], second["wall_elapsed_ns"]], "cold_checks": len(cold["checks"]),
            "cold_sources": len(cold["source_manifest"]), "wheel_sha256": cfg.wheel_sha256,
            "wheel_payload_sha256": PAYLOAD, "wheel_files": len(package),
            "scripts": {p.name: digest(p.read_bytes()) for p in (Path(__file__).resolve(), CHILD)}}


def observe(cfg, lib, pub, stage, index, prior=None):
    out = cfg.output / stage
    out.mkdir()
    print("Observing", stage, flush=True)
    with pub.verified(index) as release:
        wheel = release / WHEEL
        require(digest(wheel.read_bytes()) == cfg.wheel_sha256, "published wheel changed")
        py = lib["install_venv"](out, wheel)
        subprocess.run([py, "-I", "-B", "-u", CHILD, cfg.output / "client", release, out, stage], check=True,
                       cwd=out, stdin=subprocess.DEVNULL)
        row = read(out / "report.json")
        require(row["status"] == "PASS" and row["stage"] == stage and row["wheel_payload_sha256"] == PAYLOAD,
                "installed boundary incomplete")
        if prior is not None:
            # Replay an actual current request with the preceding release's
            # administrator pin. The old state must never be opened.
            request_dir = next((cfg.output / "selected/depth4-hia").glob("worker-0001-*"))
            command = [py, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker",
                       "--scalar-call-execution-profile", "scalar-call-loaded-execution-v1"]
            if index:
                command.extend(["--scalar-call-encoding-manifest", release / "manifest.json",
                                "--scalar-call-encoding-manifest-sha256", lib["PINS"]["encoder/manifest.json"]])
            state = out / "stale-pin-state"
            command.extend(["--state-root", state, "--request-json-stdin"])
            for key in ("worker", "catalog", "backend"):
                command.extend(["--expected-" + key + "-sha256", prior["installation"][key + "_sha256"]])
            process = subprocess.run(command, cwd=out, capture_output=True, timeout=60,
                                     input=(request_dir / "stdin.json").read_bytes())
            (out / "stale-pin.stderr").write_bytes(process.stderr)
            require(process.returncode == 2 and not process.stdout and not state.exists()
                    and b"administrator source pin differs" in process.stderr, "stale pin granted authority")
            row["stale_backend_exit"] = process.returncode
        row["sequence"] = pub.seq
        row["release_sha256"] = pub.current
        row["subreport_sha256"] = digest((out / "report.json").read_bytes())
        return row


def main():
    cfg = options()
    admitted = inputs(cfg)
    # Reuse the original implementation of the cold builders, publication
    # transport, lock and fresh installation only. This driver admits the
    # complete newer source, cold evidence and wheel inventory independently.
    lib = runpy.run_path(str(cfg.prior))
    lib["build"](cfg)
    fixture = cfg.source / "benchmarks/hia_source_scan_plan/scan128.hepta"
    shutil.copyfile(fixture, cfg.output / "client/scan128.hepta")
    pub = lib["Publisher"](cfg)
    pub.selected("status")
    for i in (0, 1):
        pub.installed(i)
        pub.installed(i, verify=True)
    pub.selected("activate", 0)
    initial = observe(cfg, lib, pub, "initial", 0)
    pub.selected("activate", 1)
    pub.selected("verify", 1, code=19, label="stale-sequence", sequence=1)
    selected = observe(cfg, lib, pub, "selected", 1, initial)
    pub.selected("rollback", 0)
    pub.selected("verify", 0, code=19, label="stale-after-rollback", sequence=2)
    restored = observe(cfg, lib, pub, "restored", 0, selected)
    require(initial["installation"] == restored["installation"]
            and initial["installation"]["backend_sha256"] != selected["installation"]["backend_sha256"],
            "wrong rollback identity")
    for k in ("worker_sha256", "catalog_sha256"):
        require(initial["installation"][k] == selected["installation"][k], "unexpected identity change")
    for k in ("ordinary_sha256", "explicit_sse2_sha256"):
        require(initial[k] == selected[k] == restored[k], "specialization crossed release boundary")
    require(selected["simd"]["ordinary_object_sha256"] == initial["ordinary_sha256"]
            and selected["simd"]["modes"]["sse2"]["object_sha256"] == initial["explicit_sse2_sha256"],
            "staged scan mismatch")
    require(inputs(cfg) == admitted and digest(cfg.prior.read_bytes()) == PRIOR, "build inputs changed")
    report = {"status": "PASS", "inputs": admitted, "prior_publication_helper_sha256": PRIOR,
              "build_pins": lib["PINS"], "release_ids": pub.ids, "native_calls": pub.records,
              "stages": [initial, selected, restored], "private_root": True, "default_changed": False,
              "simd_worker_authorized": False, "runtime_mcp_qualified": False, "production_activated": False}
    with (cfg.output / "report.json").open("x") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print("PASS", flush=True)


if __name__ == "__main__":
    main()
