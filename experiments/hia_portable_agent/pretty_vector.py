"""Qualify matched hand-vectorized renderers and freeze unseen, admitted display fixtures."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pretty_direct as pd
from pretty_direct import p, base, prior, ordered, trial, fixed, wire, oid, need, digest, ENGINES, paths, bind, CPU, ns
from time_source_stats import TREE, manifest, git

SCHEMA = "hepta.hia.pretty-vector.qualification.v1"
PREVIOUS = "446ea9af85e4f0ff4adf1bbb4983ffc0de0f328e2ee4b33985d40ac2f45de5ac"
PINS = {"pretty_direct.py": "1f7f6f44c5dae7e52ce86fc558522b3e1c61e1a4",
        "time_source_stats.py": "2ff7696edfb08fcb5782ed64584539cc13d761d6",
        "pretty_vector.cc": "72f1b82382a83a5257de8a0f8bfc0127607a9b6b",
        "pretty_vector.rs": "1fc648a68733820c09411dc6f7d0c5269e22e7b8"}
BANDS = {"small": [1, 16], "medium": [16, 64], "large": [64, 160]}
STAGES = ("material", "generate", "emit", "adapter", "control", "link", "readback")


def pinned(name):
    raw = (HERE/name).read_bytes()
    need(oid(raw) == PINS[name], "source "+name)
    return raw


def previous():
    raw = (HERE/"pretty-direct-qualified.json").read_bytes()
    proof = json.loads(raw)
    need(digest(raw) == PREVIOUS and wire(proof)+b"\n" == raw and
         all(wire(proof[k]) == wire(v) for k, v in pd.identity().items()), "previous qualification")
    return proof


def identity():
    proof = previous()
    return dict(schema=SCHEMA, script=digest(Path(__file__).read_bytes()), previous=PREVIOUS,
                files={k: digest(pinned(k)) for k in PINS}, tree=TREE, bands_kib=BANDS, per_band=10,
                tools=proof["tools"], flags=proof["flags"], stages=list(STAGES),
                scope="Fixed HIA object and matching hand-vectorized C++ and Rust. Fresh fixtures "
                      "are previously untimed for display, drawn from existing project sources.")


def blobs(root, rows):
    for start in range(0, len(rows), 32):
        chunk = rows[start:start+32]
        buf = git(root, ["cat-file", "--batch"], b"".join(x.encode()+b"\n" for _, x, _ in chunk))
        i = 0
        for path, key, n in chunk:
            end = buf.index(b"\n", i)
            need(buf[i:end] == f"{key} blob {n}".encode(), "tree object")
            raw = buf[end+1:end+1+n]
            i = end+2+n
            need(oid(raw) == key and buf[i-1] == 10, "blob identity")
            yield path, key, raw
        need(i == len(buf), "batch")


def select(root, host, work, old):
    from hepta.hia_program import HIAProgramRejected
    rows = sorted(manifest(root)["hepta"], key=lambda row: (row[1], row[0]))
    chosen, history, sizes = {}, [], Counter()
    seen = {item["compact"] for _, _, item in old.values()}
    excluded = {item["assembly"] for _, _, item in old.values()}
    unique = {}
    for row in rows:
        if 0 < row[2] <= 65536:
            unique.setdefault(row[1], row)
    for path, key, raw in blobs(root, list(unique.values())):
        if digest(raw) in excluded:
            history.append([key, "old"])
            continue
        try:
            checked = host[2](raw)
        except HIAProgramRejected:
            history.append([key, "not_admitted"])
            continue
        canonical = checked.canonical_bytes
        sig = digest(canonical)
        band = next((name for name, (lo, hi) in BANDS.items()
                     if lo*1024 <= len(canonical) < hi*1024), None)
        if not band or sizes[band] == 10 or sig in seen:
            history.append([key, "outside_or_full_or_seen"])
            continue
        name = f"{band}_{sizes[band]:02}"
        expected = p.reference(checked.as_dict())
        need(len(expected)+132 <= 1 << 20 and p.reference(json.loads(canonical), sort=False) == expected,
             "trusted display domain "+name)
        files = {}
        for action, payload in (("normalize", canonical), ("import-assembly", raw)):
            file = work/(name+"-"+action)
            file.write_bytes(payload)
            need(p.actual_cli(host, action, file) == expected, "unmodified CLI "+name)
            files[action] = file
        info = dict(blob=key, path=bytes.fromhex(path).decode(), assembly=digest(raw), compact=sig,
                    output=digest(expected), source_bytes=len(raw), compact_bytes=len(canonical),
                    display_bytes=len(expected))
        chosen[name] = files, expected, info
        sizes[band] += 1
        seen.add(sig)
        history.append([key, name])
        if len(chosen) == 30:
            break
    need(len(chosen) == 30, "insufficient admitted fixtures "+str(sizes))
    selection = dict(manifest=digest(wire(rows)), eligible=len(unique), prefix=history, sizes=sizes,
                     fixtures={k: v[2] for k, v in chosen.items()})
    return chosen, selection


def timing_inputs(root, host, work, receipt):
    entries = receipt["selection"]["fixtures"]
    rows = sorted(manifest(root)["hepta"], key=lambda row: (row[1], row[0]))
    need(digest(wire(rows)) == receipt["selection"]["manifest"], "tree manifest")
    fixtures = trial.fixtures(host, work, trial.qualification())
    wanted = [[v["path"].encode().hex(), v["blob"], v["source_bytes"]] for v in entries.values()]
    need(all(row in rows for row in wanted), "frozen members")
    for (name, info), (_, key, raw) in zip(entries.items(), blobs(root, wanted), strict=True):
        checked = host[2](raw)
        canonical = checked.canonical_bytes
        expected = p.reference(checked.as_dict())
        need(key == info["blob"] and digest(raw) == info["assembly"] and digest(canonical) == info["compact"]
             and digest(expected) == info["output"], "frozen example")
        files = {}
        for action, payload in (("normalize", canonical), ("import-assembly", raw)):
            file = work/(name+"-"+action)
            file.write_bytes(payload)
            need(p.actual_cli(host, action, file) == expected, "display control")
            files[action] = file
        fixtures[name] = files, expected, info
    need(len({x[2]["compact"] for x in fixtures.values()}) == 44, "distinct samples")
    return fixtures


def build(key, bins, work, compiler=None, reference=None):
    """Charge consecutive stages. Rebuild from reference only during qualification or replay."""
    def compile_(tool, flags):
        run = subprocess.run([bins[tool], *flags], cwd=folder, timeout=90, capture_output=True)
        need(run.returncode == 0, run.stderr.decode("utf-8", "replace")[:2400])
    t = ns()
    folder = work/key
    folder.mkdir()
    (folder/"main.c").write_bytes(base.source("pretty_main.c"))
    if key == "hia":
        if reference is None:
            source = fixed(HERE/"pretty_direct.hepta", pd.SOURCE, 1 << 16)
            driver = fixed(compiler, ordered.COMPILER, 2 << 20)
        a = ns()
        if reference is None:
            producer = ordered.invoke(driver, source, work)
            need(digest(producer) == pd.PRODUCER, "emitter")
            b = ns()
            obj = ordered.invoke(producer, pd.PACKET, work)
        else:
            b, obj = a, reference
        need(digest(obj) == pd.OBJECT, "render object")
        (folder/"test.o").write_bytes(obj)
        c = ns()
    else:
        ext = ".rs" if key == "rustc" else ".cc"
        (folder/("test"+ext)).write_bytes(pinned("pretty_vector"+ext))
        a = b = c = ns()
    compile_("gcc", base.MAIN)
    d = ns()
    if key == "hia":
        e = d
    else:
        compile_(key, base.RUST if key == "rustc" else base.CPP)
        e = ns()
    compile_("gcc", base.LINK)
    f = ns()
    image = (folder/"out").read_bytes()
    g = ns()
    fees = dict(zip(STAGES, (a-t, b-a, c-b, d-c, e-d, f-e, g-f), strict=True))
    need(sum(fees.values()) == g-t, "stage clock")
    return image, fees


def configure(cli):
    pd.configure(cli)
    cli.add_argument("--repo", type=Path, required=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    configure(cli)
    opts = cli.parse_args()
    pd.require_cpu()
    host = p.load(opts.source_root.resolve(strict=True))
    proof = previous()
    record = identity()
    bins, info = paths(opts)
    need(info == record["tools"], "toolchain")
    with TemporaryDirectory(prefix="pretty-vector-") as directory:
        work = Path(directory)
        old = trial.fixtures(host, work, trial.qualification())
        chosen, record["selection"] = select(opts.repo, host, work, old)
        reference, normalized, core = pd.reference_object(host, work)
        need(core == proof["core"], "same HIA source")
        if not opts.replay:
            need(pd.emit(opts.compiler.resolve(strict=True), work, (reference, normalized)) == reference,
                 "independent object")
        record["products"], record["objects"] = {}, {}
        for key in ENGINES:
            image, _ = build(key, bins, work, reference=reference if opts.replay else None,
                             compiler=opts.compiler.resolve(strict=True) if opts.compiler else None)
            record["objects"][key] = digest((work/key/"test.o").read_bytes())
            with ExitStack() as lifetime:
                expected = proof["products"]["hia"] if key == "hia" else None
                invoke, record["products"][key] = bind(image, work, lifetime, expected)
                need(p.synthetic(invoke) == proof["layout"] and pd.edges(invoke) == proof["events"],
                     "original and lane checks")
                for name, (files, output, _) in {**old, **chosen}.items():
                    need(invoke(files["normalize"].read_bytes()) == output, "exact native display "+name)
    raw = wire(record)+b"\n"
    if opts.replay:
        need(opts.replay.read_bytes() == raw, "reselected fixtures and regenerated objects")
    sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
