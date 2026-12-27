"""Optional, static evidence review. No service, assembly, checkout or native objects."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from jsonschema import Draft202012Validator as Validator

HERE = Path(__file__).resolve().parent


def canonical(doc):
    return json.dumps(doc, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def identity(raw, path):
    return {"path": path, "bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def validate(doc):
    listing = doc["frames"][2]["response"]["result"]["tools"]
    specs = {item["name"]: item for item in listing}
    assert len(specs) == len(listing) == 8
    for item in specs.values():
        Validator.check_schema(item["inputSchema"])
        Validator.check_schema(item["outputSchema"])
    requests, results, errors = {}, {}, {}
    outputs = 0
    for frame in doc["frames"][3:]:
        label, request, response = frame["label"], frame["request"], frame["response"]
        assert label not in requests and request["id"] == response["id"] and request["method"] == "tools/call"
        name = request["params"]["name"]
        spec = specs[name]
        args = requests[label] = request["params"]["arguments"]
        valid = Validator(spec["inputSchema"]).is_valid(args)
        if "error" in response:
            assert not valid and response["error"]["code"] == -32602
            errors[label] = -32602
            continue
        assert valid
        result = response["result"]
        data = result["structuredContent"]
        Validator(spec["outputSchema"]).validate(data)
        assert result["content"] == [{"type": "text", "text": canonical(data).decode()}]
        assert result["isError"] is (not data["ok"])
        outputs += 1
        if data["ok"]:
            results[label] = data["result"]
        else:
            errors[label] = data["diagnostic"]["code"]
    assert errors == doc["negative"]
    assert requests["apply"] == {**requests["propose"], "proposal": results["propose"]["proposal"]}
    assert results["apply"]["candidate_source"] == results["expand"]["assembly"]
    assert results["expand"] == results["expand-after-repair"]
    assert results["map"] == results["recheck"]
    assert results["package"] == results["validate"]
    bundle = results["package"]["bundle"]
    assert requests["validate"] == {**requests["package"], "bundle": bundle}
    manifest, snapshot = bundle["manifest"], bundle["snapshot"]
    interface = manifest["modules"][0]["interface"]
    source = results["apply"]["candidate_source"].encode()
    assert requests["package"]["source"].encode() == source
    assert snapshot["sources"] == [{**identity(source, "module.hepta"), "format": "hia-asm.v2",
                                    "namespace": manifest["entry"]}]
    assert snapshot["package"] == identity(canonical(manifest), "hia.package.json")
    assert bundle["interface_sha256"] == sha256(canonical(interface)).hexdigest()
    assert snapshot["target"] == manifest["target"] == requests["package"]["target"]
    assert bundle["core_sha256"] == results["map"]["subject"]["core_sha256"] == doc["summary"]["core"]
    return {"schemas": len(specs)*2, "arguments": len(requests), "structured_responses": outputs,
            "protocol_rejections": len(requests)-outputs, "tool_rejections": outputs-len(results),
            "successful_calls": len(results), "source_package_interface_digests_recomputed": True}


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("Use -I -B without -O")
    print(json.dumps(validate(json.loads((HERE / "observed.json").read_bytes())), sort_keys=True, indent=2))
