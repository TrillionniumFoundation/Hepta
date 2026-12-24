"""Independently admit valid Core mutants and reject their resource interpretation."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

if not __debug__:
    raise SystemExit("qualification requires active assertions")

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program


def main():
    source = HERE / "selected_plan_native_resource_segmented.hepta"
    descriptor = ROOT / "docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json"
    raw = source.read_bytes()
    expected = assemble_program(raw)
    out = Path(sys.argv[1]).resolve()
    out.mkdir(exist_ok=False)
    mutations = (
        ("wrong-word", rb'(\n  w0:u64 = const\(\) \{"value":)(\d+)(\})'),
        ("wrong-partition", rb'(\n  pivot_0:u64 = const\(\) \{"value":)(\d+)(\})'),
        ("wrong-invalid-result", rb'(\nblock invalid\(\)\n  zero:u64 = const\(\) \{"value":)(\d+)(\})'),
    )
    report = []
    for name,pattern in mutations:
        def mutate(match):
            n=int(match.group(2));return match.group(1)+str(n^1).encode()+match.group(3)
        mutant,n = re.subn(pattern,mutate,raw,count=1)
        assert n == 1 and mutant != raw
        checked = assemble_program(mutant)
        assert checked.canonical_bytes != expected.canonical_bytes
        target = out/(name+".hepta");target.write_bytes(mutant)
        diagnostic = out/(name+".json")
        child = subprocess.run([sys.executable,"-B",str(HERE/"check_source_resource_shape.py"),
            str(ROOT),str(descriptor),str(target),str(diagnostic)],
            capture_output=True,timeout=20)
        assert child.returncode==1 and b"AssertionError" in child.stderr and not diagnostic.exists()
        report.append({"name":name,"valid_core_sha256":checked.sha256,"source_sha256":sha256(mutant).hexdigest(),
                       "independent_shape_refused":True,"exit":child.returncode})
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
