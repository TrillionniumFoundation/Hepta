"""Qualify two private immutable releases and the selected installed Worker."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import fcntl
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import runpy
import shutil
import struct
import subprocess
import sys
import zipfile

SOURCE = "15953e5f4ed37db5d45d226e5aab9745dd303d6c"
TREE = "6ff26137c02e554b2b3ea42755e97eb95d60aca7"
WHEEL = "hia_core-0.3.0-py3-none-any.whl"
COMPILER = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
PINS = {
    "selection/hia-select": "109cd418eec4b992e010af885e1d81cf99db29b0c22087ee2434cc2696a60556",
    "install/hia-release": "7e9308354b35debe06b440b4b2561d586c325c440c63c6dcfe1c6302a7cde7a9",
    "encoder/manifest.json": "099dc37105e3a98129531eabca739cad7431c4e1f06ae75ea314a8b2b6f2c0ed",
    "encoder/machine-encoding.image.bin": "3771c6f4674d24348bf135a631deadd49554cbca755d11d0a052f2585246ad20",
}
PAYLOAD = "32010849a35f278a9f3a3be405722cad00149db270f8a7050a9c96a07efca040"
CHILD = Path(__file__).resolve().with_name("run_installed.py")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def save(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


def read(path):
    return json.loads(path.read_bytes())


def args():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "compiler", "cold-report", "wheel", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--wheel-sha256", required=True)
    parsed = parser.parse_args()
    for k, v in vars(parsed).items():
        if isinstance(v, Path):
            setattr(parsed, k, v.resolve(strict=k != "output"))
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.prefix != sys.base_prefix, "use venv python -I -B")
    require(not any(k.startswith("HEPTA_HIA_") for k in os.environ), "ambient selectors")
    os.environ.pop("PYTHONPATH", None)
    os.environ.pop("PYTHONHOME", None)
    os.environ.update(PYTHONDONTWRITEBYTECODE="1", PIP_DISABLE_PIP_VERSION_CHECK="1", PIP_NO_INDEX="1")
    require(not parsed.output.is_relative_to(parsed.source), "use fresh private storage outside the checkout")
    os.umask(0o077)
    parsed.output.mkdir(parents=True, mode=0o700, exist_ok=False)
    return parsed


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
    require(len(files) == 4597 and digest(cfg.compiler.read_bytes()) == COMPILER, "source or compiler differs")
    cold = read(cfg.cold_report)
    require(cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and len(cold["checks"]) == 11
            and all(v is True for v in cold["checks"].values()) and cold["generation_sha256"] == [COMPILER] * 3,
            "cold qualification incomplete")
    for key, pin in cold["source_manifest"].items():
        require(files[key] == pin, "cold source differs")
    require(cfg.wheel.name == WHEEL and digest(cfg.wheel.read_bytes()) == cfg.wheel_sha256, "wheel digest differs")
    with zipfile.ZipFile(cfg.wheel) as z:
        require(len(z.namelist()) == len(set(z.namelist())), "duplicate wheel entry")
        package = {name: digest(z.read(name)) for name in z.namelist() if name.startswith("hepta/")}
        require(len(package) == 512 and digest(json.dumps(package, sort_keys=True, separators=(",", ":")).encode())
                == PAYLOAD, "unexpected wheel payload")
        for name, pin in package.items():
            require(files[name.removeprefix("hepta/_data/")] == pin, "wheel/source mismatch")
    return {"source_commit": SOURCE, "source_tree": TREE, "tree_files": len(files), "compiler_sha256": COMPILER,
            "cold_sha256": digest(cfg.cold_report.read_bytes()), "cold_checks": len(cold["checks"]),
            "cold_sources": len(cold["source_manifest"]), "wheel_sha256": cfg.wheel_sha256,
            "wheel_payload_sha256": PAYLOAD, "wheel_files": len(package),
            "scripts": {p.name: digest(p.read_bytes()) for p in (Path(__file__).resolve(), CHILD)}}


def build(cfg):
    out = cfg.output
    cold = read(cfg.cold_report)
    for tool, name, status in (
        ("machine_encoding", "encoder", "NATIVE_CANDIDATE_BUILT"),
        ("release_install", "install", "NATIVE_RELEASE_INSTALLER_BUILT"),
        ("release_selection", "selection", "NATIVE_RELEASE_SELECTION_BUILT"),
    ):
        print("Building", name, flush=True)
        command = [sys.executable, "-I", "-B", cfg.source / ("tools/build_hia_" + tool + ".py"),
                   "--compiler", cfg.compiler, "--cold-report", cfg.cold_report, "--output", out / name]
        proc = subprocess.run(command, stdin=subprocess.DEVNULL, cwd=out, capture_output=True, timeout=180)
        (out / (name + ".stderr")).write_bytes(proc.stderr)
        require(proc.returncode == 0, "original cold-bound builder failed for " + name)
        result = read(out / name / "build.json")
        require(result["status"] == status and result["source_manifest"] == cold["source_manifest"]
                and result["cold_report_sha256"] == digest(cfg.cold_report.read_bytes()), "build lineage differs")
        if name == "encoder":
            require(result["manifest"] == read(out / "encoder/manifest.json")
                    and result["manifest"]["compiler_sha256"] == COMPILER, "encoder compiler differs")
        else:
            require(result["compiler_sha256"] == COMPILER and result["executable_sha256"] ==
                    PINS[name + "/" + result["executable_path"]], "release binary differs")
    for name, pin in PINS.items():
        require(digest((out / name).read_bytes()) == pin, "build pin differs")
    client = out / "client"
    client.mkdir()
    for name in ("check_controls.py", "compare_installed.py"):
        shutil.copyfile(cfg.source / "experiments/hia_encoder_comparison" / name, client / name)
    for name, pin in runpy.run_path(str(client / "compare_installed.py"))["CLIENT"].items():
        target = client / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cfg.source / name, target)
        require(digest(target.read_bytes()) == pin, "client digest differs")


def install_venv(where, wheel):
    from importlib.metadata import distribution
    import shutil
    import sysconfig
    env = where / "venv"
    invoke([sys.executable, "-I", "-B", "-m", "venv", "--without-pip", env], where)
    py = env / "bin/python"
    libs = Path(invoke([py, "-I", "-B", "-c",
                       "import sysconfig;print(sysconfig.get_paths()['purelib'])"], where).decode().strip())
    require(libs.is_relative_to(env), "unexpected venv layout")
    base = Path(sysconfig.get_paths()["purelib"]).resolve()
    for dependency in ("attrs", "jsonschema", "jsonschema-specifications", "referencing", "rpds-py",
                       "typing-extensions", "z3-solver"):
        for path in distribution(dependency).files:
            if ".." in path.parts or path.suffix == ".pyc" or path.is_absolute():
                continue
            source = base / path
            require(source.is_file() and not source.is_symlink(), "unexpected dependency entry")
            (libs / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, libs / path)
    invoke([sys.executable, "-I", "-B", "-m", "pip", "--python", py, "install", "--no-index",
            "--no-deps", "--no-compile", wheel], where)
    return py


def invoke(command, where):
    result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, cwd=where, timeout=60)
    require(result.returncode == 0, result.stderr.decode(errors="replace")[-1200:])
    return result.stdout


def package(items):
    data = bytearray(b"HIAREL01" + struct.pack("<QQ", len(items), 0))
    for name, content in items.items():
        data += struct.pack("<3Q", len(name), 0o400, len(content)) + name.encode("ascii") + content
    require(0 < len(data) <= 64 << 20, "release exceeds native package bound")
    return bytes(data)


class Publisher:
    def __init__(self, cfg):
        self.base = cfg.output
        self.root = self.base / "releases"
        self.root.mkdir(mode=0o700)
        self.records = []
        wheel = cfg.wheel.read_bytes()
        require(digest(wheel) == cfg.wheel_sha256, "wheel changed")
        reference = {WHEEL: wheel}
        selected = dict(reference)
        for name in ("manifest.json", "machine-encoding.image.bin"):
            selected[name] = (self.base / "encoder" / name).read_bytes()
            require(digest(selected[name]) == PINS["encoder/" + name], "encoding component changed")
        self.packages = [package(reference), package(selected)]
        self.ids = [digest(wire) for wire in self.packages]
        for i, data in enumerate(self.packages):
            (self.base / (self.ids[i] + ".hiapack")).write_bytes(data)
        self.seq, self.current, self.previous = 0, None, None

    def raw(self, label, binary, command, data=b"", expected=0):
        path = self.base / binary
        require(digest(path.read_bytes()) == PINS[binary], "native publication executable changed")
        proc = subprocess.run([path, *command], input=data, capture_output=True, env={"PATH": ""},
                              timeout=30, cwd=self.base)
        log = self.base / f"{len(self.records):03d}-{label}"
        log.with_suffix(".stdout").write_bytes(proc.stdout)
        log.with_suffix(".stderr").write_bytes(proc.stderr)
        require(proc.returncode == expected and not proc.stderr and (not expected or not proc.stdout),
                f"unexpected native result for {label} [{proc.returncode}]")
        row = {"case": label, "exit": proc.returncode, "operation": command[0],
               "tool": path.name, "input_sha256": digest(data), "stdout_sha256": digest(proc.stdout)}
        self.records.append(row)
        if not expected:
            row["receipt"] = json.loads(proc.stdout)
            return row["receipt"]

    def installed(self, i, *, verify=False, root=None, code=0, label=None, data=None):
        op = "verify" if verify else "install"
        wire = self.packages[i] if data is None else data
        result = self.raw(label or op, "install/hia-release", [op, root or self.root, self.ids[i]], wire, code)
        if not code:
            require(result == {"schema": "hepta.hia.release-install.v1", "sha256": self.ids[i],
                               "files": 3 if i else 1, "bytes": len(wire), "published": not verify},
                    "installation receipt differs")

    def selected(self, op, i=None, *, code=0, label=None, sequence=None, data=None):
        command = [op, self.root]
        wire = b""
        if op != "status":
            command += [str(self.seq if sequence is None else sequence), self.current or "-"]
            wire = self.packages[i] if data is None else data
            if op != "verify":
                command.append(self.ids[i])
        result = self.raw(label or op, "selection/hia-select", command, wire, code)
        if code:
            return
        if op in ("activate", "rollback"):
            self.previous, self.current = self.current, self.ids[i]
            self.seq += 1
        require(result == {"schema": "hepta.hia.release-selection.v1", "operation": op,
                           "sequence": self.seq, "current": self.current, "previous": self.previous,
                           "release_verified": op != "status"}, "selection receipt differs")
        if op == "verify":
            require(self.current == self.ids[i], "wrong target verified")

    def setup(self):
        self.selected("status")
        for i in (0, 1):
            self.installed(i)
            self.installed(i, verify=True)
        # Wrong bytes with an otherwise valid header must not be installed.
        copy = self.base / "controls"
        copy.mkdir(mode=0o700)
        self.installed(1, root=copy, code=11, label="wrong-package-digest",
                       data=self.packages[1][:-1] + bytes([self.packages[1][-1] ^ 1]))
        require(not list(copy.iterdir()), "hash refusal wrote files")
        self.installed(1, root=copy)
        self.installed(1, root=copy, code=14, label="no-overwrite")
        # Corrupt only the disposable control copy. The two observed
        # release directories and every source input remain untouched.
        image = copy / self.ids[1] / "machine-encoding.image.bin"
        raw = image.read_bytes()
        image.chmod(0o600)
        image.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        image.chmod(0o400)
        self.installed(1, root=copy, verify=True, code=11, label="changed-installed-image")
        self.raw("deny-corrupt-activation", "selection/hia-select",
                 ["activate", copy, "0", "-", self.ids[1]], self.packages[1], 11)
        require(not (copy / ".hia-selection.current").exists(), "invalid activation published")
        self.selected("activate", 0)
        self.selected("activate", 0, code=19, label="reject-noop")
        self.selected("rollback", 1, code=20, label="reject-unknown-previous")

    @contextmanager
    def verified(self, index):
        self.selected("status")
        lock = self.root / ".hia-selection.lock"
        with lock.open("rb") as stream:
            fcntl.flock(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
            require(os.path.samestat(os.fstat(stream.fileno()), lock.lstat()), "selection lock differs")
            self.selected("verify", index)
            self.selected("activate", 1 - index, code=18, label="busy-selection")
            self.installed(index, verify=True)
            yield self.root / self.ids[index]
            self.selected("verify", index)
            require(os.path.samestat(os.fstat(stream.fileno()), lock.lstat()), "selection lock changed")
        self.selected("status")


def stale_worker(where, report, prior):
    case = where / ("depth4-" + report["operator"])
    request = next(case.glob("worker-0001-*"))
    command = read(request / "process.json")["command"]
    require(report["installation"]["backend_sha256"] != prior["installation"]["backend_sha256"],
            "transition did not change backend identity")
    state = where / "stale-pin-state"
    command[command.index("--expected-backend-sha256") + 1] = prior["installation"]["backend_sha256"]
    command[command.index("--state-root") + 1] = str(state)
    rejected = subprocess.run(command, cwd=where, input=(request / "stdin.json").read_bytes(),
                              capture_output=True, timeout=60)
    (where / "stale-pin.stderr").write_bytes(rejected.stderr)
    require(rejected.returncode == 2 and not rejected.stdout and not state.exists()
            and b"administrator source pin differs" in rejected.stderr, "stale backend pin did not fail before state")
    return rejected.returncode


def observe(cfg, pub, name, index, prior):
    where = cfg.output / name
    where.mkdir()
    print("Observing", name, "sequence", pub.seq, flush=True)
    with pub.verified(index) as release:
        wheel = release / WHEEL
        require(digest(wheel.read_bytes()) == cfg.wheel_sha256, "published wheel changed")
        py = install_venv(where, wheel)
        label = "hia" if index else "default"
        command = [py, "-I", "-B", CHILD, cfg.output / "client", release, where, label]
        subprocess.run(command, check=True, cwd=where, stdin=subprocess.DEVNULL)
        value = read(where / "report.json")
        require(value["status"] == "PASS" and value["wheel_payload_sha256"] == PAYLOAD
                and value["operator"] == label, "installed observer incomplete")
        if prior is not None:
            value["stale_backend_exit"] = stale_worker(where, value, prior)
        value["sequence"] = pub.seq
        value["release_sha256"] = pub.current
        value["observer_report_sha256"] = digest((where / "report.json").read_bytes())
        return value


def compare(runs):
    before, active, after = runs
    require(before["installation"] == after["installation"], "rollback installation differs")
    for key in ("catalog_sha256", "worker_sha256"):
        require(before["installation"][key] == active["installation"][key], "non-backend identity changed")
    for case in ("depth4", "repeated"):
        base, altered, recovered = (r["results"][case] for r in runs)
        require(base["implementation_sha256"] == recovered["implementation_sha256"]
                and base["implementation_sha256"] != altered["implementation_sha256"]
                and base["owner"] is recovered["owner"] is None
                and altered["owner"]["manifest_sha256"] == PINS["encoder/manifest.json"],
                "encoder selection did not make the round trip")
        for key in ("builds", "inputs", "workload_sha256", "oracle_output_sha256", "outcome", "lease_result",
                    "all_input_relation", "proof", "refutation", "rejections", "audit"):
            require(base[key] == altered[key] == recovered[key], "differential mismatch in " + key)


def main():
    cfg = args()
    original = inputs(cfg)
    build(cfg)
    pub = Publisher(cfg)
    print("Installing private releases", flush=True)
    pub.setup()
    before = observe(cfg, pub, "initial", 0, None)
    pub.selected("activate", 1)
    pub.selected("verify", 1, code=19, label="stale-sequence", sequence=1)
    pub.selected("verify", 1, code=11, label="swapped-package", data=pub.packages[0])
    pub.selected("rollback", 1, code=19, label="rollback-to-current")
    active = observe(cfg, pub, "selected", 1, before)
    pub.selected("rollback", 0)
    pub.selected("verify", 0, code=19, label="pre-rollback-sequence", sequence=2)
    after = observe(cfg, pub, "restored", 0, active)
    runs = [before, active, after]
    compare(runs)
    for i in (0, 1):
        pub.installed(i, verify=True)
        require(digest((cfg.output / (pub.ids[i] + ".hiapack")).read_bytes()) == pub.ids[i],
                "stored package differs")
    require(inputs(cfg) == original, "source, scripts or build inputs changed")
    cases = [item for run in runs for item in run["results"].values()]
    counts = {key: sum(item[key] for item in cases)
              for key in ("worker_calls", "distinct_execution_children", "execution_queries", "loaded_checks")}
    counts["worker_rejections"] = sum(sum(item["audit"]["rejections"].values()) for item in cases)
    counts["publication_refusals"] = sum(bool(row["exit"]) for row in pub.records)
    result = {"status": "PASS", "inputs": original, "build_pins": PINS, "release_ids": pub.ids,
              "native_calls": pub.records, "observations": runs, "totals": counts, "private_release_root": True,
              "production_activated": False, "default_changed": False, "runtime_mcp_qualified": False}
    save(cfg.output / "report.json", result)
    print("PASS", counts, flush=True)


if __name__ == "__main__":
    main()
