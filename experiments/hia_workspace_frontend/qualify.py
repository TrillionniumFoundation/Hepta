"""Verify two independent compiler outputs and all 62 workspaces on Linux x86-64."""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from producer import need, sha, produce, BATCH, READER, PLANNER, WRITER

HEAD = "f94386a753e5812a18f73afab68d749010ac271d"
COMPILER = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
AGENT = "66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2"
REFERENCE = "9b439c24196da23c26345862f08dfd267b7ec5e0b75da52d232f264569dbee5a"
SOURCE = "645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e"
SHIFTED = "01f207047541f9b9b91abdcc29fc34c67721fa2a9621d9d1fee8e6d87dec7e30"
RECORDS = "bea68b98eca276771d245dd48a216ed0b7155da6e7b1c0d1c9d8d72540692585"


def pin(path):
    return sha(path.read_bytes())


def compile_pair(data, expected, compiler, agent, output):
    for cmd in ([compiler], [agent, "assemble"]):
        result = subprocess.run(cmd, input=data, capture_output=True, timeout=25, check=True,
                                env={"PATH": "", "LC_ALL": "C"}, cwd=output.parent)
        need(not result.stderr and sha(result.stdout) == expected, "compilation drift")
        if output.exists():
            need(output.read_bytes() == result.stdout, "compiler disagreement")
        else:
            output.write_bytes(result.stdout)
            output.chmod(0o500)


def verify(root, compiler, agent, planner, writer, work):
    original = HERE.parent / "hia_workspace_writer/results.json"
    path = root / "examples/hia_bootstrap/assembly_core_frontend.hepta"
    def inputs():
        def git(*args):
            return subprocess.check_output(["git", "--no-replace-objects", *args], text=True, cwd=root).strip()
        need(git("rev-parse", "HEAD") == HEAD and not git("status", "--porcelain"), "source identity")
        need(pin(path) == SOURCE and pin(original) == REFERENCE and pin(HERE / "batch.hepta") == RECORDS,
             "source changed")
        need(pin(compiler) == COMPILER and pin(agent) == AGENT and pin(planner) == PLANNER
             and pin(writer) == WRITER, "tool identity")
    inputs()
    need(root not in work.parents and HERE.parents[1] not in work.parents, "external directory")
    work.mkdir(mode=0o700)
    line, split, rest = path.read_bytes().partition(b"\n")
    source = line.removesuffix(b"assembly_core_frontend") + b"selfhost_exec" + split + rest
    need(sha(source) == SHIFTED, "reader profile")
    need(subprocess.check_output([sys.executable, "-IB", HERE / "generate.py", root], timeout=55)
         == (HERE / "batch.hepta").read_bytes(), "authoring disagreement")
    reader, batch = work / "reader", work / "batch"
    compile_pair(source, READER, compiler, agent, reader)
    compile_pair((HERE / "batch.hepta").read_bytes(), BATCH, compiler, agent, batch)
    expected = json.loads(original.read_bytes())
    rows = {}
    for name, record in expected["rows"].items():
        raw = (path.parent / (name+".hepta")).read_bytes()
        need(sha(raw) == record["source"], "input " + name)
        output, graph, chunks, frames = produce(raw, name, planner, reader, batch, writer)
        wire = json.dumps(frames, separators=(",", ":")).encode()
        need(sha(output) == record["workspace"] and len(output) == record["size"]
             and sha(wire) == record["stream"] and len(frames) == record["segments"]
             and sha(graph) == record["plan"], "writer comparison " + name)
        raw_frames = json.dumps(chunks, separators=(",", ":")).encode()
        n, = struct.unpack_from("<Q", graph)
        need(chunks[-1][1] == n, "function count")
        rows[name] = dict(functions=n, batches=len(chunks), batch_sha256=sha(raw_frames),
                          bytes=sum(c[5] for c in chunks), workspace=sha(output), frames=sha(wire))
    need(len(rows) == 62 and sum(r["functions"] for r in rows.values()) == 2112
         and sum(r["batches"] for r in rows.values()) == 71, "incomplete domain")
    inputs()
    d = dict(source=HEAD, reader=READER, batch=BATCH, reference=REFERENCE,
             files={name:pin(HERE/name) for name in ("generate.py", "producer.py", "qualify.py", "batch.hepta")},
             rows=rows, compiler=COMPILER, agent=AGENT)
    (work/"results.json").write_bytes(json.dumps(d, sort_keys=True, indent=2).encode()+b"\n")
    print("WORKSPACE_FRONTEND_PASS", pin(work/"results.json"), sum(r["bytes"] for r in rows.values()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "compiler", "agent", "planner", "writer", "work"):
        p.add_argument("--"+key, type=Path, required=True)
    a = p.parse_args()
    verify(**{k:v.resolve() for k,v in vars(a).items()})
