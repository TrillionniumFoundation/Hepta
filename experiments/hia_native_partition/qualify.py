"""Compare every published MCP author source to the original Word64 consumer adapter."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from native_partition import ASSEMBLY, IMAGE, attempt, need, partition, pin


def run(root, compiler, agent, work):
    sys.path.insert(0, str(root))
    from experiments.hia_word64_consumers.word64_partition_binding import partition as reference
    source = (HERE / "partition.hepta").read_bytes()
    need(pin(source) == ASSEMBLY and source == subprocess.check_output(
        [sys.executable, "-IB", HERE / "generate.py", root], timeout=60), "generated source")
    work.mkdir(mode=0o700)
    image = work / "partition"
    for producer, digest, args in ((compiler, "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60", []),
                                   (agent, "66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2",
                                    ["assemble"])):
        need(pin(producer.read_bytes()) == digest, "producer")
        output = subprocess.run([producer, *args], input=source, capture_output=True, timeout=20,
                                env={"PATH": "", "LANG": "C"}, cwd=work, check=True)
        need(not output.stderr and pin(output.stdout) == IMAGE, "partition compiler")
        if image.exists():
            need(output.stdout == image.read_bytes(), "two producers")
        else:
            image.write_bytes(output.stdout)
            image.chmod(0o500)
    origin = json.loads((root / "docs/evidence/hia-native-f94386a/roles.json").read_bytes())
    observed = {}
    for row in sorted(origin["cases"], key=lambda r: (r["match"], r["path"])):
        path = root / row["path"]
        print(len(observed)+1, path.stem, flush=True)
        raw = path.read_bytes()
        need(pin(raw) == row["source_sha256"], "source pin")
        workspace, facts, proposal = partition(image, raw, path.stem)
        want = reference(raw, path.stem, 4)
        need(workspace == want[0] and facts == want[1], "different workspace or complete facts " + path.stem)
        doc = json.loads(facts)
        observed[path.stem] = {"source": pin(raw), "bytes": len(raw), "workspace": pin(workspace),
                               "facts": pin(facts), "native": pin(proposal), "functions": len(doc["body_sha256"]),
                               "components": len(doc["SCCs"]), "prior_scalar_refused": not row["match"]}
    need(len(observed) == 62, "complete domain")
    (work / "records.json").write_text(json.dumps(observed, sort_keys=True, indent=2) + "\n")
    print("PASS", len(observed), sum(r["functions"] for r in observed.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("root", "compiler", "agent", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    a = parser.parse_args()
    run(a.root.resolve(), a.compiler.resolve(), a.agent.resolve(), a.output.resolve())
