"""Compare the candidate against four independently compiled native commands."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent/"hia_records_native"
M = runpy.run_path(str(HERE/"measure.py"))
A = runpy.run_path(str(HERE/"analyze.py"))
F = M["F"]
pin, need, digest = M["pin"], M["need"], M["digest"]


def run(root, observation, language, work):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "Python isolation")
    native = json.loads(pin(NATIVE/"native.json", A["NATIVE"]))
    original = json.loads(pin(M["FLOW"]/"build.json", M["BUILD"]))
    result = json.loads((observation/"results.json").read_bytes())
    inventory = A["validate"](result)
    ext, cc = ("cpp","g++") if language=="cpp" else ("rs","rustc")
    planner = root/"experiments/hia_partition_compare"
    module = root/"experiments/hia_workspace_frontend/producer.py"
    pin(module, F["PRODUCER"])
    producer = runpy.run_path(str(module))
    m = runpy.run_path(str(planner/"measure.py"))
    args = original["flags"][language]
    tools, images = work, {}
    routes = {"combined": M["ROUTES"]["combined"], language:tuple(native["routes"][language])}
    paths = (planner/("partition."+ext), NATIVE/("reader."+ext),
             M["COMPARE"]/("records."+ext), NATIVE/("writer."+ext))
    pins = (original["planner_sources"], native["generated"], original["record_sources"], native["generated"])
    version = subprocess.check_output([cc, "--version"], text=True).splitlines()[0]
    for key, src, source_map in zip(routes[language], paths, pins, strict=True):
        pin(src, source_map[src.name])
        dest = tools/key
        subprocess.run([cc, *args, src, "-o", dest], cwd=work, check=True, timeout=120)
        dest.chmod(0o500)
        images[key] = m["binary_info"](dest)
        pin(src, source_map[src.name])
    for key in routes["combined"]:
        doc = result["images"][key]
        (tools/key).write_bytes(pin(observation/"bin"/key, doc["sha256"]))
        (tools/key).chmod(0o500)
        images[key] = doc
    need(len({i["sha256"] for i in images.values()}) == 8, "duplicate image")
    roles = M["bind"](F["roles"], ROUTES=routes)
    receipt = sha256()
    count = 0
    for row,(name,frame,plan,_) in zip(inventory, m["REF"]["corpus"](root), strict=True):
        need(name==row["name"] and digest(frame[1:])==row["source"], "source")
        answers = []
        for route in routes:
            observed = []

            def command(path, sha, data):
                reply = producer["command"](path, sha, data)
                observed.append((routes[route].index(path.name), data, reply))
                return reply

            produce, bound = roles(producer, route, tools, images, command)
            result_tuple = produce(frame[1:], name, *bound)
            need(result_tuple[1]==plan and digest(result_tuple[0])==row["workspace"], "workspace")
            need([[stage,len(a),len(b),digest(a),digest(b)] for stage,a,b in observed]==row["requests"],
                 "four-stage native transcript")
            answers.append((result_tuple, observed))
        need(answers[0]==answers[1], "different bytes")
        receipt.update(sha256(answers[0][0][0]).digest())
        for stage, a, b in answers[0][1]:
            receipt.update(bytes([stage])+sha256(a).digest()+sha256(b).digest())
            count += 1
    need(count == 460 and all(m["binary_info"](tools/k)==v for k,v in images.items()), "coverage or drift")
    return dict(schema="hia.workspace.compact-lists-native.v1", language=language, compiler=version,
                flags=args, commands_per_route=count, workspaces_per_route=len(inventory), routes=routes,
                images=images, native_reference=A["NATIVE"], transcript=receipt.hexdigest(),
                code=digest(Path(__file__).read_bytes()))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("observation",type=Path)
    parser.add_argument("language",choices=("cpp","rust"))
    options = parser.parse_args()
    os.umask(0o077)
    with TemporaryDirectory() as dest:
        report = run(options.root.resolve(), options.observation.resolve(), options.language, Path(dest).resolve())
    print(json.dumps(report, sort_keys=True, indent=2))
