"""Recheck the fast-path fixtures, independent inventory and complete workspace trial."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
c = runpy.run_path(str(HERE/"check.py"))
pin, require = c["pin"], c["require"]


def audit():
    require(pin(HERE/"result.json") == "cf9fd749a3da8de08aa40ba62310e8d3026b533f39ba2bda3f04be974e8de7d4"
            and pin(HERE/"stream.json") == "a85156bca4dd44a80eeabefa59ae1e4eb26cad6fbbdb75477b96a8e88ab0da1d"
            and pin(HERE/"stream.sh") == "0124a6894bcdb4b0baf0fb485276d70b4550a7d38e4716c14da55469207101f8",
            "observations")
    a = json.loads((HERE/"result.json").read_bytes())
    b = json.loads((HERE/"stream.json").read_bytes())
    comp = HERE.parent/"hia_record_compare"
    m = runpy.run_path(str(comp/"measure_records.py"))
    r = json.loads((comp/"receipt.json").read_bytes())
    require(pin(HERE/"check.py") == a["script"] and pin(HERE/"generate.py") == c["GENERATOR"] == a["generator"]
            and pin(HERE/"bulk.hepta") == c["SOURCES"]["bulk"] and a["sources"] == c["SOURCES"]
            and a["tools"] == c["TOOLS"] and pin(comp/"measure_records.py") == c["MEASURE"] == a["measure"],
            "driver or assembly")
    require(a["root"] == m["HEAD_ID"] == r["source"] and a["compiler"] == r["compiler"]
            and a["inventory"] == sha256(m["wire"](r["inventory"])).hexdigest()
            and (a["frames"], a["input_bytes"], a["output_bytes"]) == (71, 20418048, 20427125), "corpus")
    counts, vm, transcript = Counter(), Counter(), sha256()
    for k, raw, expected in c["fixtures"](m):
        transcript.update(sha256(raw).digest()+sha256(expected or b"").digest()+bytes([0 if expected else 2]))
        if counts[k] in (0, 1, 10, 40, 90) and len(raw) < 5000:
            vm[k] += 1
        counts[k] += 1
    require(a["controls"] == counts and a["vm"] == vm and transcript.hexdigest() == a["transcript"]
            and sum(vm.values()) == 32 and sum(counts.values()) == 1930, "fixture coverage")
    stream = HERE.parent/"hia_workspace_stream"
    prev = runpy.run_path(str(stream/"audit.py"))["read"]("first")
    old = prev["commands"]["records"]
    prev["commands"]["records"] = a["tools"]["bulk"]
    for k in ("observe.py", "stream.sh"):
        data = (stream/k).read_text().replace(old, a["tools"]["bulk"])
        if k == "stream.sh":
            data = data.replace(pin(HERE.parent/"hia_workspace_frontend/batch.hepta"), pin(HERE/"bulk.hepta"))
        prev["scripts"][k] = sha256(data.encode()).hexdigest()
    require(b["trace"].pop("trace_sha256") != prev["trace"].pop("trace_sha256")
            and b == prev and len(b["rows"]) == 62 and sum(b["trace"]["native"].values()) == 856,
            "changed stream")
    print("Two writers, 1,930 controls, 32 VM cases and 62 full workspaces verified.")


if __name__ == "__main__":
    audit()
