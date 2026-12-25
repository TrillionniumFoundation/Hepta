"""Build all five HIA nominal lowering selectors from one admitted cold report."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN = "8fe14b8a3b27d7c304fea0ba8533b61c44a50f12"


def build(source, compiler, cold, out):
    import subprocess
    if (subprocess.check_output(["git","-C",source,"rev-parse","HEAD"]).decode().strip()!=PIN or
            subprocess.check_output(["git","-C",source,"status","--porcelain"])):
        raise ValueError("clean source")
    sys.path.insert(0,str(source))
    from tools.build_hia_json_preflight import build as kernel, admit_cold_build
    from tools.build_hia_composite_constructor import build as constructor
    from tools.build_hia_composite_functions import build as functions
    from tools.build_hia_composite_outer import build as outer
    orig = compiler.read_bytes()
    report = cold.read_bytes()
    inventory = admit_cold_build(orig,report)
    out.mkdir(mode=0o700)
    builders = {
        "composite_types":(kernel,dict(candidate="composite-types")),
        "task_helpers":(kernel,dict(candidate="task-helpers")),
        "composite_constructor":(constructor,{}),
        "composite_functions":(functions,{}),
        "composite_outer":(outer,{}),
    }

    def one(item):
        name, (builder, opts) = item
        path = builder(out/name,compiler,cold,**opts)
        return ("HEPTA_HIA_"+name.upper()+"_MANIFEST",
                dict(relative=path.relative_to(out).as_posix(), sha256=sha256(path.read_bytes()).hexdigest()))

    with ThreadPoolExecutor(max_workers=3) as pool:
        entries = dict(pool.map(one,builders.items()))
    if (orig!=compiler.read_bytes() or report!=cold.read_bytes()
            or admit_cold_build(orig,report)!=inventory):
        raise ValueError("inputs changed")
    data = dict(revision=PIN, cold=sha256(report).hexdigest(), compiler=sha256(orig).hexdigest(),
                entries=entries, driver=sha256(Path(__file__).read_bytes()).hexdigest())
    path = out/"bundle.json"
    path.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    print(sha256(path.read_bytes()).hexdigest(), "selectors", len(entries))


if __name__=="__main__":
    build(*(Path(name).resolve() for name in sys.argv[1:]))
