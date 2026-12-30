"""Generate SDK test input from reviewed HIA and the portable kit on Linux x86-64."""
from base64 import b64encode
from collections import Counter
from hashlib import sha256
import argparse
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import types
import zlib

PIN = "5097662b793ccc8d4b56ade8a129d837e04fff9d71db7444f329f3bde1738bba"
TARGETS = {"android": "aarch64-linux-android", "macosx": "arm64-apple-macos13",
           "iphoneos": "arm64-apple-ios16.0"}
ALL = {*TARGETS.values(), "aarch64-unknown-linux-gnu", "x86_64-unknown-linux-gnu"}
PROFILES = ("scalar", "flow", "buffer", "mutable")


def need(test, msg):
    if not test:
        raise ValueError(msg)


def digest(data):
    return sha256(data).hexdigest()


def encode(doc):
    return json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("ascii")


def module(folder, name="fixtures"):
    spec = importlib.util.spec_from_file_location(folder.name, folder/(name+".py"))
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def corpus(args):
    from tools.qualify_hia_macos_arm64_scalar import fixtures
    from hepta.hia_agent_assembly import render_assembly, assemble_program
    exp = args.hepta/"experiments"
    for row in fixtures():
        d = row["document"]
        d["exports"] = [row["name"]]
        yield "scalar", render_assembly(d).encode(), [
            (r["arguments"], r["expected"]) for r in row["cases"]]
    flow = module(exp/"hia_portable_flow", "cases")
    for raw in flow.corpus():
        fn, = assemble_program(raw).as_dict()["functions"]
        yield "flow", raw, [(list(a), None) for a in flow.vectors(len(fn["params"]))]
    for profile in ("buffer", "mutable"):
        mutable = profile == "mutable"
        src = module((args.mutable or exp/"hia_portable_mutable") if mutable else exp/"hia_portable_buffer")
        for raw in (src.corpus() if mutable else src.corpus(args.hepta)):
            fn, = assemble_program(raw).as_dict()["functions"]
            name = fn["name"]
            vectors = []
            for vector in src.vectors(name):
                *roots, scalars = vector
                expected = src.expected(name, *vector)
                if not mutable:
                    expected = (expected, None)
                vectors.append(([buf.hex() for buf in roots] + list(scalars), expected))
            yield profile, raw, vectors


def custom(args):
    raw = args.source.read_bytes()
    rows = json.loads(args.vectors.read_bytes())
    need(type(rows) is list and 1 <= len(rows) <= 256, "provide 1..256 calls")
    yield args.profile, raw, [(r, None) for r in rows]


def spellings(src, doc):
    from hepta.hia_agent_assembly import render_assembly, assemble_program
    canonical = render_assembly(doc).encode()
    if src.lstrip().startswith(b"hia-asm.v2"):
        other = canonical
    else:
        other = re.sub(rb'const\(\) \{"value":(\d+)\}', rb'const \1',
                       canonical.replace(b"hia-asm.v1", b"hia-asm.v2", 1))
    need(assemble_program(other).as_dict() == doc, "source round trip")
    return src, other


def emit(kit, profile, raw, dest):
    subprocess.run([kit/"hia-portable", "build", "--profile", profile, "--all-targets",
                    "--out", dest, "-"], check=True, timeout=90, stdout=subprocess.DEVNULL, input=raw)
    info = json.loads((dest/"manifest.json").read_bytes())
    name = info["interface"]["name"]
    need(info["source_sha256"] == digest(raw) and info["profile"] == profile, "manifest source")
    paths = {f"include/{name}.h", *(f"{target}/{name}.o" for target in ALL)}
    need(set(info["targets"]) == ALL and set(info["files"]) == paths, "manifest inventory")
    files = {p: (dest/p).read_bytes() for p in paths}
    need({p:digest(b) for p,b in files.items()} == info["files"], "kit product digest")
    return info, files


def observe(prog, api, row):
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_agent_buffers import reference_observation, buffer_observation
    need(type(row) is list and len(row) == len(api["params"]), "vector arity")
    args, roots, scalars, images = [], [], [], []
    for typ, val in zip(api["params"], row):
        if typ in ("readbuf", "mutbuf"):
            need(type(val) is str and len(val) <= 131070 and bytes.fromhex(val).hex() == val,
                 "expected at most 65535 bytes as lowercase hex")
            roots.append(val)
            args.append(dict(bytes_hex=val))
        else:
            need(type(val) is int and 0 <= val < (1 << int(typ[1:])), "unsigned scalar domain")
            args.append(val)
            scalars.append(val)
    name = api["name"]
    if not roots:
        outcome = execute_program(prog, name, args, max_steps=4_000_000)
    else:
        # Capture the external root bytes at the existing digest boundary, including
        # writes before a trap. Never replace a VM operation or mutate module globals.
        def capture(index, kind, data):
            images.append(bytes(data))
            return buffer_observation(index, kind, data)
        ref = reference_observation
        observer = types.FunctionType(ref.__code__, dict(ref.__globals__, buffer_observation=capture),
                                      ref.__name__, ref.__defaults__, ref.__closure__)
        case = dict(function=name, arguments=args)
        outcome = observer(prog, case, ((name, 65535),), steps=4_000_000, heap=4 << 20)
        need(len(images) == len(roots) and images[0].hex() == roots[0], "read root")
        need([digest(x) for x in images] == [r["sha256"] for r in outcome["buffers"]],
             "VM root snapshots")
    need(outcome["status"] in ("returned", "trapped"), "no result within VM budget")
    value = outcome["trap_code"] if outcome["status"] == "trapped" else outcome["values"][0]
    return scalars, roots, value, images[1] if len(images) > 1 else None


def evaluate(profile, raw, vectors, work, kit, packet, index):
    from hepta.hia_agent_assembly import assemble_program
    prog = assemble_program(raw)
    doc = prog.as_dict()
    fn, = doc["functions"]
    name = fn["name"]
    print(index, profile, name, file=sys.stderr, flush=True)
    need(name not in {"main", "kit_example"} and name+".h" not in packet["files"], "caller symbol collision")
    src1, src2 = spellings(raw, doc)
    info, products = emit(kit, profile, src1, work/f"original{index}")
    other, more = emit(kit, profile, src2, work/f"alternate{index}")
    api = info["interface"]
    need(api == dict(name=name, params=[p["type"] for p in fn["params"]], result=fn["returns"][0],
                     schema=doc["schema"]), "VM / kit signature mismatch")
    need(info["core_sha256"] == other["core_sha256"] and products == more, "v1/v2 disagreement")
    need(products[f"aarch64-unknown-linux-gnu/{name}.o"] == products[f"aarch64-linux-android/{name}.o"],
         "ARM ELF disagreement")
    packet["files"][name+".h"] = products[f"include/{name}.h"].hex()
    for sdk, target in TARGETS.items():
        packet["files"][sdk+"-"+name+".o"] = products[f"{target}/{name}.o"].hex()

    calls, skipped, changed, largest = [], Counter(), 0, 0
    for row, oracle in vectors:
        args, roots, value, post = observe(prog, api, row)
        if oracle is not None:
            actual = (value, post) if roots else value
            need(actual == oracle, (name, "VM/direct model disagreement"))
        if isinstance(value, str):
            skipped[value] += 1
            continue
        if post is not None:
            need(len(post)*2 == len(roots[1]), "mutable extent")
            changed += post.hex() != roots[1]
            roots.append(post.hex())
        largest = max(largest, *(len(x)//2 for x in roots), 0)
        calls.append(dict(args=args, value=value, bytes=roots))
    need(calls, name+" has no returning vectors")
    packet["programs"].append(dict(api=api, profile=profile, calls=calls,
                                   sources=[digest(src1),digest(src2)]))
    # Keep one small replayable example with the actual input and postimage.
    # Prefer changed output when the function writes to a buffer.
    examples = [c for c in calls if all(len(b) <= 32 for b in c["bytes"])]
    changed_examples = [c for c in examples if len(c["bytes"]) == 3 and c["bytes"][1] != c["bytes"][2]]
    example = (changed_examples or examples or [None])[-1]
    ops = sorted({op["op"] for block in fn["blocks"] for op in block["ops"]})
    return dict(**api, profile=profile, effects=fn["effects"], blocks=len(fn["blocks"]), operations=ops,
                returns=len(calls), vm_only_traps=dict(skipped), writes_changed=changed,
                max_root_bytes=largest, cases_sha256=digest(encode(calls)), source_sha256=digest(raw),
                second_sha256=digest(src2), products_sha256=digest(encode(info["files"])),
                example=example)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hepta", type=Path, required=True)
    p.add_argument("--kit", type=Path, required=True)
    p.add_argument("--mutable", type=Path, help="override mutable fixture directory")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--source", type=Path)
    p.add_argument("--vectors", type=Path)
    p.add_argument("--profile", choices=PROFILES)
    a = p.parse_args()
    need(bool(a.source) == bool(a.vectors) == bool(a.profile), "provide source, vectors and profile together")
    sys.path.insert(0, str(a.hepta.resolve()))
    blob = a.kit.read_bytes()
    need(digest(blob) == PIN, "kit identity")
    packet = dict(files={}, programs=[], kit_sha256=PIN)
    rows = []
    with tempfile.TemporaryDirectory(prefix="hia-prepare-") as base:
        work = Path(base).resolve()
        with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
            tar.extractall(work, filter="data")
        kit = work/"hia-portable-kit"
        subprocess.run(["sha256sum", "--quiet", "--strict", "--check", "SHA256SUMS"],
                       cwd=kit, check=True)
        subprocess.run([kit/"hia-portable", "--verify"], stdout=subprocess.DEVNULL, check=True)
        for idx, (profile, raw, vectors) in enumerate(custom(a) if a.source else corpus(a), 1):
            rows.append(evaluate(profile, raw, vectors, work, kit, packet, idx))
    counts = Counter(r["profile"] for r in rows)
    if not a.source:
        need(counts == dict(scalar=11, flow=15, buffer=12, mutable=11), "fixture count changed")
    data = encode(packet)
    wire = b64encode(zlib.compress(data, level=9))
    need(len(data) <= 32 << 20 and len(wire) <= 2 << 20, "packet too large")
    report = dict(packet_sha256=digest(data), kit_sha256=PIN, programs=rows, counts=dict(counts),
                  targets=sorted(ALL), source_spellings=2, bytes=len(data), wire_bytes=len(wire),
                  object_builds=len(rows)*2*len(ALL),
                  returning_cases=sum(r["returns"] for r in rows),
                  vm_only_traps=sum(sum(r["vm_only_traps"].values()) for r in rows),
                  changed_outputs=sum(r["writes_changed"] for r in rows))
    a.out.mkdir(mode=0o700)
    (a.out/"packet.b64").write_bytes(wire+b"\n")
    (a.out/"prepared.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k != "programs"}, sort_keys=True))


if __name__ == "__main__":
    main()
