"""Run the seven large-offset roles using the phone-produced compiler and a sparse caller."""
import argparse
import json
from pathlib import Path
from struct import pack
import sys
import tempfile

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent/"hia_a64_native"
sys.path[:0] = [str(HERE), str(NATIVE)]
import prepare_arena
import handoff
import native as n
import resume
import evaluate
import sparse
import receipts
from native import Case, pin, need, canonical, wide

PRIOR = "d9fe6387e4fbdb1afb75f2428874bdaec15f5045f36639abd5fa5caf4d747d4c"
PREPARED = "08ac4466a625e2f1fb69ad5179546aab04195e7b955bf1c5dbbd6eb76144cd03"
ROOM = 256 << 20
SECTOR = 65536


def frozen(root, kit, support):
    previous = receipts.combine(NATIVE)
    need(pin(canonical(previous)) == PRIOR, "historical native results")
    data = (HERE/"prepared.json").read_bytes()
    need(pin(data) == PREPARED and (support/"prepared.json").read_bytes() == data, "support preparation")
    manifest = json.loads(data)
    obj = (support/"arena.o").read_bytes()
    need(pin(obj) == manifest["object_sha256"] and pin(prepare_arena.source()) == manifest["source_sha256"],
         "observer identity")
    source, files = handoff.sources(root)
    for k, v in previous["support"].items():
        need(pin((NATIVE/k).read_bytes()) == v, "fixed native runtime")
    raw, stages, meta, pins = handoff.verify(kit, source)
    need(pins == previous["files"] and files == previous["sources"], "identical restart kit")
    corpus, digest = resume.roster(root)
    names = sorted(set(r["key"] for r in previous["device"]["runs"][46:] if r["status"] == 86))
    need(len(names) == 7 and digest == previous["roles_sha256"], "original trap set")
    subjects = {k:corpus[k] for k in names}
    sources = {name:pin((HERE/name).read_bytes()) for name in ("arena.py", "arena.c", "prepare_arena.py", "sparse.py")}
    return previous, subjects, raw, stages[2], meta, obj, sources


def cases(unit):
    requests, expected, records = [], [], []
    for i, payload in enumerate(evaluate.INPUTS):
        status, _, _, bad = sparse.evaluate(unit, payload, area=1 << 20)
        need(status is None and bad and bad[2]+bad[3] > 1 << 20, "earlier workspace guard")
        value, out, observations, fault = sparse.evaluate(unit, payload, area=ROOM)
        need(fault is None and 0 <= value <= 64 and len(out) == value, "bounded action result")
        pages = {k//SECTOR:bytearray(SECTOR) for k in observations}
        order = sorted(pages)
        need(1 <= len(order) <= 14 and 0 <= order[0] and order[-1] < ROOM//SECTOR, "bounded observed pages")
        for k, v in observations.items():
            pages[k//SECTOR][k%SECTOR:k%SECTOR+64] = v
        src = pack("<2I", len(payload), len(order))+b"".join(pack("<I", p) for p in order)+payload
        data = b"".join(bytes(pages[p]) for p in order)
        result = pack("<Q", value)+out+data
        label = "probe"+str(i)
        requests.append(Case(label, src, result))
        expected.append(Case(label, payload, trap=True))
        records.append(dict(label=label, first_guard=list(bad), input_sha256=pin(payload), value=value,
                            sectors=order, touched_windows=len(observations), output_sha256=pin(out),
                            observed_workspace_bytes=len(data), workspace_sha256=pin(data),
                            response_sha256=pin(result)))
    return requests, expected, records


def execute(root, manifest, kit, support, output):
    need(not output.exists() and not sys.flags.optimize and
         all(not output.is_relative_to(p) for p in (root, kit, support)), "new external directory")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    seed = handoff.basis()
    config_raw = manifest.read_bytes()
    config = json.loads(config_raw)
    tools = n.device_tools(config, seed)
    counts, git = n.process_audit(root, Path(tools["adb"]["resolved_binary"]))
    from tools.qualify_hia_android_arm64_scalar import require_shell_v2_feature
    before = frozen(root, kit, support)
    previous, subjects, raw, code, meta, obj, sources = before
    doc = dict(schema="hepta.hia.a64-arena.v1", predecessor=PRIOR, preparation=PREPARED, commit=seed["commit"],
               adb_sha256=tools["adb"]["sha256"], git_sha256=git, sources=sources, room=ROOM, sector=SECTOR,
               kit=previous["files"], device={}, records={}, images={})
    try:
        with tempfile.TemporaryDirectory(dir=output) as temp:
            tmp = Path(temp)
            for name in ("limited", "sparse"):
                (tmp/name).mkdir(mode=0o700)
            with n.session(tools, config["device"], require_shell_v2_feature, tmp, doc["device"]) as batch:
                tool = n.image(tmp, "kit", raw["native"], code, meta)
                ordinary = resume.check_all(tmp/"limited", batch, raw, tool, subjects)
                extended = resume.check_all(tmp/"sparse", batch, {**raw, "runtime.o":obj}, tool, subjects, fill=165)
                for k, source in subjects.items():
                    a, b = ordinary[k], extended[k]
                    need(a[2] == previous["images"][k] and a[1] == b[1] and a[2]["executable_sha256"] !=
                         b[2]["executable_sha256"], "identical native code, new observer")
                    doc["images"][k] = b[2]
                    requests, negatives, rows = cases(wide.admit(source))
                    for negative in negatives:
                        batch(a, [negative])
                    batch(b, requests)
                    doc["records"][k] = rows
                    for image in (a, b):
                        need(pin(image[0].read_bytes()) == image[2]["executable_sha256"], "post-run identity")
            need(doc["device"]["cleanup_confirmed"] and doc["device"]["pin_rechecked"] and
                 pin(tool[0].read_bytes()) == previous["files"]["native"], "kit and cleanup")
        need(frozen(root, kit, support) == before and config_raw == manifest.read_bytes() and
             n.device_tools(config, seed) == tools, "unchanged inputs")
    except Exception as exc:
        doc["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_bytes(canonical(doc))
        raise
    doc["host_process_requests"] = dict(counts)
    result = canonical(doc)
    (output/"results.json").write_bytes(result)
    print("verified", pin(result), len(result), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "manifest", "kit", "support", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    execute(*(v.resolve() for v in vars(parser.parse_args()).values()))
