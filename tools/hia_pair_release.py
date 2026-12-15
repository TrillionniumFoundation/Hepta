"""Local paired release staging. Requires an administrator-provided manifest hash.

The operator owns the deployment root. A selection affects future launches;
old processes keep their existing interpreter, release and journal. No reuse
of mutable state across different Worker identities is implied.
"""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile


def digest(file):
    return sha256(Path(file).read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def run(argv, data=None):
    return subprocess.run([str(x) for x in argv], input=data, stdout=subprocess.PIPE,
                          check=True, timeout=120, env={"PATH":os.defpath,
                          "PIP_NO_INDEX":"1","PIP_DISABLE_PIP_VERSION_CHECK":"1",
                          "LC_ALL":"C.UTF-8"}).stdout


def check_pair(catalog, runtime):
    require(catalog == runtime, "catalog bytes differ")
    tools = json.loads(catalog)["tools"]
    names = [t["name"] for t in tools]
    expected = set("hia_describe hia_read hia_artifact hia_context hia_inspect hia_candidate hia_verify hia_emit hia_evaluate hia_adopt hia_rollback hia_slot_status".split())
    require(len(names) == len(expected) and set(names) == expected, "missing or duplicate tool")
    return {t["name"]: sha256(json.dumps(t, sort_keys=True, separators=(",",":")).encode()).hexdigest()
            for t in tools}


TYPED = {"graph": "core-module-graph.image.bin", "object": "scalar-module-object.image.bin",
         "linker": "elf-linker.image.bin"}
TYPED_PROFILE = "hepta.hia.agent.typed-scalar-workspace-elf.v1"


def typed_options(root):
    flags = ["--typed-scalar-workspace-profile", TYPED_PROFILE]
    for role in TYPED:
        path = Path(root).absolute() / f"typed-{role}.json"
        flag = f"--typed-scalar-workspace-{role}-manifest"
        flags.extend([flag, str(path), flag + "-sha256", digest(path)])
    return flags


def typed_pins(root):
    """Reconstruct only the six location fields of the release-bound producer."""
    root = Path(root).resolve(strict=True)
    pins = json.loads((root / "typed-pins.json").read_bytes())
    require(set(pins) == {"catalog_sha256", "worker_sha256", "producer"},
            "typed producer template differs")
    producer = pins.pop("producer")
    images = producer["native_images"]
    require(producer["profile"] == TYPED_PROFILE and len(images) == 3, "typed profile differs")
    for row, (role, image) in zip(images, TYPED.items(), strict=True):
        spec = f"typed-{role}.json"
        require(row["role"] == role and row["manifest_path"] == spec and row["image_path"] == image
                and row["manifest_sha256"] == digest(root / spec)
                and row["image_sha256"] == digest(root / image), "typed identity differs")
        row.update(manifest_path=str(root / spec), image_path=str(root / image))
    payload = {"producer": producer, "worker_source_sha256": pins["worker_sha256"]}
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")
    return {**pins, "backend_sha256": sha256(data).hexdigest()}


def manifest(root):
    wheels = list(root.glob("*.whl"))
    require(len(wheels) == 1, "one wheel required")
    wheel = wheels[0]
    files = ["hia-native","hia-core-json","compiler-manifest.json","hia_local_mcp.py",
             "hia_tool_catalog.json","pins.json",wheel.name]
    if (root/"selfhost-pins.json").is_file():
        files.append("selfhost-pins.json")
    if (root/"typed-pins.json").is_file():
        files.append("typed-pins.json")
        compiler = json.loads((root/"compiler-manifest.json").read_bytes())["compiler_sha256"]
        pins = typed_pins(root)
        direct = json.loads((root/"pins.json").read_bytes())
        require(all(pins[k] == direct[k] for k in ("worker_sha256", "catalog_sha256"))
                and pins["backend_sha256"] != direct["backend_sha256"], "typed worker mismatch")
        for role, filename in TYPED.items():
            name = f"typed-{role}.json"
            spec = json.loads((root/name).read_bytes())
            require(spec["image_path"] == filename and digest(root/filename) == spec["image_sha256"]
                    and spec["compiler_sha256"] == compiler, f"typed {role} image mismatch")
            files.extend([name, filename])
    with zipfile.ZipFile(wheel) as z:
        catalog = z.read("hepta/_data/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")
    surface = check_pair(catalog, (root/"hia_tool_catalog.json").read_bytes())
    require(json.loads((root/"pins.json").read_bytes())["catalog_sha256"] == sha256(catalog).hexdigest(),
            "installed pins differ")
    require(digest(root/"hia-core-json") == json.loads((root/"compiler-manifest.json").read_bytes())["executable_sha256"],
            "compiler identity differs")
    return {"schema":"hepta.paired.local-linux-x86-64.v1", "surface":surface,
            "files":{name:digest(root/name) for name in files}}


def check(root, pin):
    require(re.fullmatch("[0-9a-f]{64}",pin) and digest(root/"release.json") == pin, "release pin mismatch")
    require(manifest(root) == json.loads((root/"release.json").read_bytes()), "release file mismatch")


def prepare(bundle, dest, pin):
    check(bundle, pin)
    dest.mkdir()
    for name in ["release.json",*manifest(bundle)["files"]]:
        shutil.copyfile(bundle/name, dest/name)
    for name in ["hia-native","hia-core-json"]:
        (dest/name).chmod(0o700)
    check(dest, pin)
    run([sys.executable,"-I","-m","venv","--without-pip",dest/"env"])
    py = dest/"env/bin/python"
    run([sys.executable,"-I","-m","pip","--python",py,"install","--no-index",
         "--no-deps","--no-compile",next(dest.glob("*.whl"))])
    return probe(dest, pin, installing=True)


def probe(dest, pin, *, installing=False):
    """Validate the installed environment without recreating its typed identity."""
    check(dest, pin)
    py = dest / "env/bin/python"
    ids = json.loads(run([py,"-I","-B","-m","hepta.hia_agent_worker","--installation-manifest"]))
    require(ids == json.loads((dest/"pins.json").read_bytes()), "installed pin mismatch")
    if (dest/"selfhost-pins.json").is_file():
        compiler = dest/"compiler-manifest.json"
        selected = json.loads(run([py,"-I","-B","-m","hepta.hia_agent_worker","--installation-manifest",
                                   "--selfhost-compiler-manifest",compiler,
                                   "--selfhost-compiler-sha256",digest(compiler)]))
        require(selected == json.loads((dest/"selfhost-pins.json").read_bytes()),
                "selfhost pins differ")
    if (dest/"typed-pins.json").is_file():
        selected = json.loads(run([py, "-I", "-B", "-m", "hepta.hia_agent_worker",
                                   "--installation-manifest", *typed_options(dest)]))
        require(selected == typed_pins(dest), "typed module pins differ")
        installed = dest / "installed-typed.json"
        if installing:
            with installed.open("x") as stream:
                json.dump(selected, stream, sort_keys=True)
        else:
            require(json.loads(installed.read_bytes()) == selected, "recorded typed identity changed")
    caps = json.loads(run([dest/"hia-native","capabilities"]))
    require("assemble" in caps["operations"],"missing native assembler")
    test = b"""hia-asm.v1 hepta.hia.program.v8 release_probe
exports(inc)
fn inc(x:u8) -> (u8) effects() entry(start)
block start(x:u8)
  one:u8 = const() {"value":1}
  y:u8 = int.add.wrap(x,one)
  ret(y)
end
"""
    obj = run([dest/"hia-native","assemble"],test)
    require(obj.startswith(b"\x7fELF"),"native assembler did not emit ELF")
    return sha256(obj).hexdigest()


def activate(bundle, root, pin, previous, *, restore=None):
    """Change the selection under a local writer lock after a successful dry run."""
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (root/"lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        active = root/"selected.json"
        prior = json.loads(active.read_bytes()) if active.exists() else {"generation":0,"release":None}
        require(prior == previous, "stale release selection")
        check(bundle, pin)
        if restore is None:
            target = Path(tempfile.mkdtemp(prefix="release-", dir=root))
        else:
            require(type(restore) is dict and restore.get("release") == pin
                    and type(restore.get("generation")) is int
                    and 0 < restore["generation"] < prior["generation"]
                    and isinstance(restore.get("folder"), str)
                    and re.fullmatch("release-[a-z0-9_]+", restore["folder"]),
                    "expected a retained selection for this release")
            target = root / restore["folder"]
            require(target.name != prior.get("folder") and target.is_dir()
                    and target.resolve() == root.resolve() / target.name
                    and not (target / "bin").is_symlink(), "retained installation unavailable")
        try:
            if restore is None:
                test = prepare(bundle, target / "bin", pin)
            else:
                test = probe(target / "bin", pin)
                require(test == restore.get("probe_object"), "restored compiler probe differs")
            record = {"release":pin,"generation":prior["generation"]+1,"folder":target.name,
                      "prior_release":prior["release"],"probe_object":test}
            with tempfile.NamedTemporaryFile(dir=root,mode="w",delete=False) as temp:
                json.dump(record,temp,sort_keys=True)
                temp.flush()
                os.fsync(temp.fileno())
            os.replace(temp.name,active)
        except Exception:
            if restore is None:
                shutil.rmtree(target)
            raise
        fd = os.open(root,os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return record


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--sha256",required=True)
    p.add_argument("--previous",type=Path,help="file containing the entire previous selection")
    p.add_argument("--restore", type=Path,
                   help="reselect a retained installation using its saved selection record")
    a = p.parse_args()
    previous = json.loads(a.previous.read_bytes()) if a.previous else {"generation":0,"release":None}
    restore = json.loads(a.restore.read_bytes()) if a.restore else None
    if a.restore is not None and type(restore) is not dict:
        p.error("--restore requires a retained selection record")
    print(json.dumps(activate(a.bundle.absolute(), a.root.absolute(), a.sha256, previous,
                              restore=restore)))
