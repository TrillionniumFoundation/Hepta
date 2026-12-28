"""Produce and verify the minimal three-file Android restart kit."""
import argparse
from pathlib import Path
import json
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native as n
from native import need, pin, canonical, compose

STATIC = HERE.parent/"hia_a64_static"
EARLIER = "d12176c0c96f8b8a91e239b072b33c71517b7799de49ac10518aa9f81a63cb99"
SOURCE = "4e24190bbe68e2bd6a4d33bfe8913b77f7d7c25f6a06add6bd917db67c3485e5"
EXECUTABLE = "cb3d940eb32cac8c45768108b7e923438edb3e4e0e8e31fda464806e1585152f"
FILES = ("start.o", "runtime.o", "native")
CODE = ("native.hepta", "native.py", "handoff.py", "compose.py", "wide.py", "encoding.py")


def basis():
    prior = (STATIC/"results.json").read_bytes()
    seed = (STATIC/"prepared.json").read_bytes()
    need(pin(prior) == EARLIER and pin(seed) == n.PREPARED, "reviewed linkage")
    for key, digest in json.loads(prior)["support"].items():
        need(pin((STATIC/key).read_bytes()) == digest, "predecessor "+key)
    return json.loads(seed)


def sources(root):
    seed = basis()
    src = (HERE/"native.hepta").read_bytes()
    need(pin(src) == SOURCE and src == compose.assembly() and n.evidence(root) == seed["inputs"], "exact source")
    return src, {key:pin((HERE/key).read_bytes()) for key in CODE}


def verify(folder, source):
    need({p.name for p in folder.iterdir()} == set(FILES) and
         all(not (folder/f).is_symlink() and (folder/f).is_file() for f in FILES), "three regular kit files")
    raw = {k:(folder/k).read_bytes() for k in FILES}
    seed = basis()
    pins = {k:pin(data) for k, data in raw.items()}
    need(pins == {"native":EXECUTABLE, **{k:seed["files"][k] for k in FILES[:2]}}, "kit content")
    stages, meta = n.stages(raw["start.o"], raw["runtime.o"], source)
    need(raw["native"] == stages[0], "independent Core-to-ELF oracle")
    return raw, stages, meta, pins


def create(root, manifest, seed_dir, output):
    need(not sys.flags.optimize and not output.exists() and not output.is_relative_to(root)
         and not output.is_relative_to(seed_dir), "new private path")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    seed, inputs = n.frozen(seed_dir)
    manifest_bytes = manifest.read_bytes()
    config = json.loads(manifest_bytes)
    tools = n.device_tools(config, seed)
    counts, git = n.process_audit(root, Path(tools["adb"]["resolved_binary"]))
    from tools.qualify_hia_android_arm64_scalar import require_shell_v2_feature
    source, files = sources(root)
    doc = dict(schema="hepta.hia.a64-native-handoff.v1", earlier=EARLIER,
               commit=seed["commit"], preparation=n.PREPARED, git_sha256=git,
               adb_sha256=tools["adb"]["sha256"], sources=files, device={})
    try:
        with tempfile.TemporaryDirectory(dir=output) as temp:
            tmp = Path(temp)
            with n.session(tools, config["device"], require_shell_v2_feature, tmp, doc["device"]) as batch:
                initial = n.install(tmp, batch, inputs, seed, source)
                successor = n.check(tmp, batch, inputs, initial, "successor", source)
                need(initial[1] != successor[1] and successor[2]["executable_sha256"] == EXECUTABLE,
                     "added depth guards")
                doc.update(initial=initial[2], successor=successor[2])
            kit = tmp/"kit"
            kit.mkdir(mode=0o700)
            for key in FILES[:2]:
                (kit/key).write_bytes(inputs[key])
            (kit/"native").write_bytes(successor[0].read_bytes())
            doc["files"] = verify(kit, source)[3]
            need(doc["device"]["cleanup_confirmed"] and doc["device"]["pin_rechecked"] and
                 sources(root) == (source, files) and manifest.read_bytes() == manifest_bytes and
                 n.frozen(seed_dir) == (seed, inputs) and tools == n.device_tools(config, seed), "unchanged inputs")
            kit.rename(output/"kit")
    except Exception as exc:
        doc["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_bytes(canonical(doc))
        raise
    doc["host_process_requests"] = dict(counts)
    raw = canonical(doc)
    (output/"handoff.json").write_bytes(raw)
    print("verified handoff", len(raw), pin(raw))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "manifest", "seed", "output"):
        parser.add_argument("--"+arg, type=Path, required=True)
    args = parser.parse_args()
    create(*(item.resolve() for item in vars(args).values()))
