"""Measure additional object reach under a separately requested borrowed-byte ABI."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import subprocess
import sys


def inspect(item):
    root, row = item
    sys.path.insert(0, str(root))
    from hepta.hia_program import verify_program, SCALARS
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    sys.path.pop(0)
    raw = (root / row["path"]).read_bytes()
    if sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != row["blob"]:
        raise ValueError("source changed")
    checked = assemble_program(raw) if row["format"].startswith("hia-asm.") else verify_program(raw)
    if checked.sha256 != row["core"]:
        raise ValueError("Core changed")
    program = checked.as_dict()
    loans = {"readbuf", "mutbuf"}
    eligible = []
    if checked.structured_bytes is None and "exports" not in program:
        for fn in program["functions"]:
            types = [p["type"] for p in fn["params"]]
            if (fn["returns"] == ["u32"] and 1 <= sum(t in loans for t in types) <= 8
                    and set(types) <= (SCALARS - {"unit"}) | loans):
                eligible.append(fn["name"])
    result = {"path": row["path"], "eligible": len(eligible)}
    if not eligible:
        return result
    # This only asks an object-format question. Never publish this selection
    # as the application's public API and never invoke any program entry.
    exports = ((eligible[0], 1 << 20),)
    result["test_export"] = exports
    for label, producer in (("x64", emit_program_machine), ("a64", emit_program_aarch64_direct)):
        if isinstance(row[label], str) or "entrypoint" not in row[label][1]:
            continue
        try:
            image = producer(checked, foreign_buffer_exports=exports)
        except Exception as error:
            result[label] = [type(error).__name__, str(error)[:160]]
            continue
        if (image.core_sha256 != row["core"] or image.foreign_buffer_exports != exports
                or image.sha256 != sha256(image.object_bytes).hexdigest() or eligible[0] not in image.exports):
            raise ValueError("export binding mismatch")
        result[label] = image.sha256
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("census", type=Path)
    args = parser.parse_args()
    root = args.source.resolve()
    census = json.loads(args.census.read_bytes())
    if (subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"]).decode().strip() != census["source"]
            or subprocess.check_output(["git", "-C", root, "status", "--porcelain"])
            or any(k.startswith("HEPTA_HIA_") for k in os.environ)):
        raise ValueError("clean checkout and environment required")
    jobs = [(root, row) for row in census["rows"] if any(
        isinstance(row.get(k), list) and "entrypoint" in row[k][1] for k in ("x64", "a64"))]
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(inspect, jobs))
    print(json.dumps({"source": census["source"], "execution_observed": False,
                      "input_sha256": sha256(args.census.read_bytes()).hexdigest(),
                      "extra_objects": {k: sum(isinstance(r.get(k), str) for r in rows)
                                        for k in ("x64", "a64")}, "rows": rows},
                     sort_keys=True, separators=(",", ":")))
