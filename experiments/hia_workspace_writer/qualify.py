"""Check every module against the reviewed graph and original Word64 workspace pins."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from writer import ASSEMBLY, WRITER, PLAN, planner, partition, need, digest

COMPILER = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
AGENT = "66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2"
HEAD = "135c62a1adedf3b6f5305546c867b4cdfa9aacbf"


def qualify(root, compiler, agent, work):
    def check():
        def git(*args):
            return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=root, text=True).strip()
        need(git("rev-parse", "HEAD") == HEAD and not git("status", "--porcelain"), "clean measured checkout")
        need(digest(compiler.read_bytes()) == COMPILER and digest(agent.read_bytes()) == AGENT, "producer")
    sys.path.insert(0, str(root))
    check()
    need(root not in work.parents, "fresh external output")
    work.mkdir(mode=0o700)
    for base, stem, assembly, image in ((PLAN, "partition", planner.ASSEMBLY, planner.IMAGE),
                                        (HERE, "writer", ASSEMBLY, WRITER)):
        source = (base / (stem+".hepta")).read_bytes()
        need(digest(source) == assembly and source == subprocess.check_output(
            [sys.executable, "-IB", base / "generate.py", root], timeout=60), "assembly drift")
        for program, args in ((compiler, []), (agent, ["assemble"])):
            child = subprocess.run([program, *args], input=source, capture_output=True, timeout=25,
                                   env={"PATH": "", "LANG": "C"}, cwd=work, check=True)
            need(not child.stderr and digest(child.stdout) == image, "compiler or agent output")
            target = work / stem
            if target.exists():
                need(target.read_bytes() == child.stdout, "producer agreement")
            else:
                target.write_bytes(child.stdout)
                target.chmod(0o500)
    records = json.loads((PLAN / "records.json").read_bytes())
    original = json.loads((PLAN / "original.json").read_bytes())
    roles = json.loads((root / "docs/evidence/hia-native-f94386a/roles.json").read_bytes())
    rows = {}
    for r in sorted(roles["cases"], key=lambda r: (r["match"], r["path"])):
        file = root / r["path"]
        raw, name = file.read_bytes(), file.stem
        ref = records[name]
        need(digest(raw) == r["source_sha256"] == ref["source"] == original[name]["source"], "source")
        workspace, facts, graph, parts = partition(work / "partition", work / "writer", raw, name)
        need(digest(workspace) == ref["workspace"] == original[name]["workspace"] and
             digest(facts) == ref["facts"] == original[name]["facts"] and digest(graph) == ref["native"],
             "original workspace, binding or graph")
        need(name not in rows, "duplicate")
        rows[name] = dict(source=digest(raw), workspace=digest(workspace), facts=digest(facts),
                          plan=digest(graph), size=len(workspace), segments=len(parts),
                          stream=digest(json.dumps(parts, separators=(",", ":")).encode()),
                          empty=sum(r[-1] == 0 for r in parts))
        print(len(rows), name, len(workspace), len(parts), flush=True)
    need(len(rows) == 62 and set(rows) == set(records), "incomplete domain")
    check()
    doc = dict(head=HEAD, compiler=COMPILER, agent=AGENT, planner=planner.IMAGE, writer=WRITER,
               sources={f: digest((HERE / f).read_bytes()) for f in ("writer.hepta", "writer.py", "generate.py",
                                                                     "qualify.py")}, rows=rows)
    final = json.dumps(doc, indent=2, sort_keys=True).encode() + b"\n"
    (work / "results.json").write_bytes(final)
    print("PASS", digest(final), sum(r["segments"] for r in rows.values()), sum(r["size"] for r in rows.values()))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for option in ("root", "compiler", "agent", "output"):
        p.add_argument("--"+option, type=Path, required=True)
    a = p.parse_args()
    qualify(a.root.resolve(), a.compiler.resolve(), a.agent.resolve(), a.output.resolve())
