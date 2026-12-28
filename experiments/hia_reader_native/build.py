"""Build both HIA readers and eight native commands, then compare all frame bytes."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import signal
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FAST = HERE.parent/"hia_reader_fast"
X = runpy.run_path(str(FAST/"cross.py"))
M, A, F, pin, need, digest = (X[k] for k in ("M", "A", "F", "pin", "need", "digest"))
FAST_RUN = "44607980d480b293dab01ee81abddc5a923908ebf84d205a0c0b9ee8eb7942f3"
TRANSCRIPT = "66ffd3b83978a93ae6b9f0c9ac17d0440f0675a21abfa4435c20c20291892f70"
LANGUAGES = ("rust", "cpp")
ROUTES = {name:M["ROUTES"][name] for name in ("full", "combined")}
ROUTES.update({name:("plan_"+name, "reader_"+name, name, "writer_"+name) for name in LANGUAGES})


def inputs():
    pin(FAST/"build.sh", "78b44e79060a8569b404de1ff6c4d857f7735af35a7ebd7fc7ad217f89d97386")
    pin(FAST/"analyze.py", "90e6f1188b98aefaf640e8f6f0b609ba7163cbcc4ee4501a457c4e179305cf21")
    pin(FAST/"cross.py", "3bb3d281f39306866650c265ef57414ac062d4ce8f0944f81863de9615045c2c")
    fast = json.loads(pin(FAST/"results.json", FAST_RUN))
    inventory = A["validate"](fast)
    flow = json.loads(pin(M["FLOW"]/"build.json", M["BUILD"]))
    native = json.loads(pin(X["NATIVE"]/"native.json", A["NATIVE"]))
    pin(X["NATIVE"]/"measure.py", native["code"]["measure.py"])
    pin(M["COMPARE"]/"measure_records.py", F["BUILD"]["MEASURE"])
    for lang, ext in zip(LANGUAGES, ("rs", "cpp"), strict=True):
        need(list(ROUTES[lang]) == native["routes"][lang], "native route")
        for stage in ("reader.", "writer."):
            path = X["NATIVE"]/(stage+ext)
            pin(path, native["generated"][path.name])
        pin(M["COMPARE"]/("records."+ext), flow["record_sources"]["records."+ext])
    return fast, inventory, flow, native


def modules(root, flow):
    comp = runpy.run_path(str(M["COMPARE"]/"measure_records.py"))
    comp["validate"](root)
    m = runpy.run_path(str(root/"experiments/hia_partition_compare/measure.py"))
    need(m["source_files"]()==flow["planner_sources"] and comp["local"]()==flow["record_sources"], "sources")
    producer = root/"experiments/hia_workspace_frontend/producer.py"
    pin(producer, F["PRODUCER"])
    signal.signal(signal.SIGALRM, m["time_limit"])
    return comp, m, runpy.run_path(str(producer))


def reader_controls(tools, expected):
    check = M["CHECK"]
    previous = check["controls"]()
    cases = dict(limits=previous["limits"](), syntax=previous["controls"](),
                 lists=(("list", raw) for raw in check["extra"](previous["BASE"]["SIMPLE"])))
    result = {}
    for label, items in cases.items():
        transcript = sha256()
        counts = Counter()
        for index, item in enumerate(items):
            raw = item[1]
            for route, names in ROUTES.items():
                p = subprocess.run([tools/names[1]], input=raw, capture_output=True, timeout=8,
                                   cwd=tools, env={"LANG":"C", "PATH":""})
                if route == "full":
                    status, reply = p.returncode, p.stdout
                    need(status in (0, 2, 3) and bool(reply)==(status==0), "baseline status")
                    if label=="limits":
                        need(status==item[2], "resource status")
                need((p.returncode, p.stdout, p.stderr)==(status, reply, b""), (label, index, route))
            transcript.update(sha256(raw).digest()+sha256(reply).digest()+bytes([status]))
            counts[str(status)] += 1
        result[label] = dict(counts=dict(counts), transcript=transcript.hexdigest())
        need(result[label]==expected[label], "control digest")
        print("Verified", label, counts, flush=True)
    return result


def build(root, bootstrap, output):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "Python isolation")
    need(not any(output.is_relative_to(p) for p in (root, bootstrap, HERE.parent)), "private output")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    tools = output/"bin"
    tools.mkdir()
    fast, _, flow, native = inputs()
    comp, m, _ = modules(root, flow)
    driver = bootstrap/"tight/build-0/lanes-2"
    pin(driver, flow["driver"])
    (output/"results.json").write_bytes(pin(FAST/"results.json", FAST_RUN))

    def install(key, raw, sha):
        need(digest(raw)==sha, "binary "+key)
        (tools/key).write_bytes(raw)
        (tools/key).chmod(0o500)

    for key in M["REQUIRED"]:
        sha = flow["images"][key]["sha256"]
        install(key, pin(bootstrap/"bin"/key, sha), sha)
    sources = {"plan_opt":root/"experiments/hia_native_partition/partition.hepta",
               "reader_opt":bootstrap/"reader.hepta"}
    for key in ("plan_opt", "reader_opt", "full", "combined"):
        if key in sources:
            source = pin(sources[key], flow["sources"][key])
            sha = flow["images"][key]["sha256"]
        else:
            source = M["AUTHOR"]["generate"](root, key)
            need(digest(source)==M["PINS"][key][0], "assembly")
            sha = fast["images"][key]["sha256"]
        p = subprocess.run([driver], input=source, capture_output=True, cwd=output, env=m["ENV"], timeout=40)
        need(p.returncode==0 and not p.stderr, "compile "+key)
        install(key, p.stdout, sha)
    cross = {}
    for language in LANGUAGES:
        work = output/("check-"+language)
        work.mkdir()
        proof = X["run"](root, output, language, work)
        need(proof["transcript"]==TRANSCRIPT, "frame proof")
        cross[language] = proof
        for key in ROUTES[language]:
            install(key, (work/key).read_bytes(), proof["images"][key]["sha256"])
        print("Verified", language, proof["compiler"], proof["transcript"], flush=True)
    images = {path.name:m["binary_info"](path) for path in tools.iterdir()}
    need(len(set(v["sha256"] for v in images.values()))==len(images)==19, "unique executables")
    original = runpy.run_path(str(X["NATIVE"]/"measure.py"))
    controls = original["control"](root, tools, images, F, m, comp)
    print("Passed original native controls", flush=True)
    readers = reader_controls(tools, fast["controls"])
    need(all(m["binary_info"](tools/k)==v for k,v in images.items()), "build drift")
    pin(driver, flow["driver"])
    result = dict(schema="hia.reader.native-build.v1", images=images, cross=cross, routes=ROUTES,
                  code=digest(Path(__file__).read_bytes()), driver=flow["driver"], fast=FAST_RUN,
                  reference=A["NATIVE"], flow=M["BUILD"], controls=controls, readers=readers)
    (output/"build.json").write_text(json.dumps(result, sort_keys=True, indent=2)+"\n")
    print("Complete", F["stamp"](), flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("root", "bootstrap", "output"):
        parser.add_argument(key, type=Path)
    args=parser.parse_args()
    build(args.root.resolve(), args.bootstrap.resolve(), args.output.resolve())
