"""Project an admitted private M3 chain into the existing public audit format."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[1] / "docs/evidence"


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def project(root, chain, head, expected):
    verify = runpy.run_path(str(HERE / "qualify.py"))["evidence"]
    _, receipts = verify(root, chain, head, expected)
    original = json.loads((chain / "chain.json").read_bytes())
    template = json.loads((DOCS / "hia-native-0bb03a5/m3.json").read_bytes())
    result = {k: original[k] for k in template if k not in ("private_chain_sha256", "steps")}
    result.update(private_chain_sha256=expected, steps=[])
    for row, schema in zip(original["steps"], template["steps"], strict=True):
        key = row["step"]
        require(key == schema["step"], "unexpected step")
        data = receipts[key].copy()
        if key == "generations":
            detail = chain / "generations/report.json"
            require(pin(detail) == data["report_sha256"], "generation detail digest")
            report = json.loads(detail.read_bytes())
            require(report["status"] == "PASS" and data["status"] == "EXPERIMENT_COMPLETED",
                    "generation report or outer admission failed")
            for field in ("completed_native_calls", "completed_transitions"):
                require(data[field] == report[field], "inconsistent generation result")
            data = dict(report, **data, stage_count=len(report["stages"]))
        if key.endswith("-worker"):
            data["compiler"] = {k: data["complete_compiler"][k] for k in schema["compiler"]}
            for field in ("checks", "tool_calls", "worker_calls"):
                data[field] = len(data[field])
        if key.endswith("-controls"):
            for field in ("native_cases", "package_rejections", "package_positives"):
                data[field] = len(data[field])
        if key in ("m3", "core", "json"):
            path = Path(data["manifest"])
            require(path.resolve().parent == chain / key / "installation-files"
                    and pin(path) == data["manifest_sha256"], "changed installed manifest")
        data.update(row)
        public = {field: data[field] for field in schema}
        for field, value in public.items():
            require(type(value) is type(schema[field]), "field type " + key + " " + field)
        result["steps"].append(public)
    require(pin(chain / "chain.json") == expected, "changed chain")
    encoded = json.dumps(result, sort_keys=True, indent=2) + "\n"
    require("/" not in encoded and "\\\\" not in encoded, "unexpected path")
    return encoded


if __name__ == "__main__":
    import argparse
    import tempfile
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "chain"):
        parser.add_argument("--" + name, required=True, type=Path)
    for name in ("head", "digest"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    body = project(args.root.resolve(strict=True), args.chain.resolve(strict=True), args.head, args.digest)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "m3.json"
        target.write_text(body)
        runpy.run_path(str(DOCS / "hia-native-f94386a/check.py"))["check_chain"](target, args.head)
    sys.stdout.write(body)
