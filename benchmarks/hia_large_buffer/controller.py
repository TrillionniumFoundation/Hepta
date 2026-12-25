"""Prepare a private v26 controller fixture from 15 tested roles and three direct-assembly schemas.

The input directory must be the original controlled build. This experiment
does not install a controller, choose a default Worker, or issue remote jobs.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

from jsonschema import Draft202012Validator

PIN = "8fe14b8a3b27d7c304fea0ba8533b61c44a50f12"
SCHEMAS = {"input": "agent_schema", "response": "agent_response_schema",
           "proof": "agent_verify_response_schema"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def write(path, raw, mode=0o600):
    with path.open("xb") as out:
        out.write(raw)
    path.chmod(mode)
    require(path.read_bytes() == raw, str(path.name))


def main(args):
    os.umask(0o077)
    root = Path.cwd().resolve()
    base = args.base.resolve(strict=True)
    output = args.output.resolve()
    require(sys.flags.isolated and sys.dont_write_bytecode and root not in output.parents
            and root != output, "isolated observer and external output required")

    def clean():
        require(subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == PIN
                and not subprocess.check_output(["git", "status", "--porcelain"]), "source drift")

    clean()
    output.mkdir(mode=0o700, exist_ok=False)
    folder = output / "controller"
    folder.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from tools.generate_hia_controller_install import ROLES, ROLE_LIMITS
    from tools.generate_hia_controller_stdio_packer import MAGIC, SCHEMA_MODE, template
    from tools.qualify_hia_selfhost import invoke
    from tools.qualify_hia_selfhost_cli import inspect_executable
    from tests.hia_controller_stdio_fixture import sealed_reference_bytes
    sources = {}
    images = {}
    tests = {}
    traces = {}
    rows = []

    def capture(path, expected=None):
        raw = path.read_bytes()
        actual = digest(raw)
        require(expected is None or expected == actual, "input mismatch " + path.name)
        require(sources.setdefault(path, actual) == actual, "input changed")
        return raw

    def add(name, raw):
        require(name in ROLES and name not in images and 0 < len(raw) <= ROLE_LIMITS[name], name)
        if not name.endswith(".json"):
            inspect_executable(raw)
        images[name] = digest(raw)
        write(folder / name, raw, 0o400 if name.endswith(".json") else 0o500)

    catalog_name = "HIA_AGENT_NATIVE_TOOL_CATALOG.json"
    catalog = capture(root / "docs" / catalog_name)
    add(catalog_name, catalog)
    for label, expected_tests, count in (("stdio", 26, 7), ("stateful", 58, 9)):
        raw = capture(base / ("controllers-" + label) / "REPORT.json", getattr(args, label))
        doc = json.loads(raw)
        require(doc["complete"] is True and doc["tests"] == expected_tests
                and len(doc["products"]) == count and doc["source_root"] == str(root), label)
        for name, source in doc["source_inputs"].items():
            capture(root / name, source["sha256"])
        tests[label] = {"tests": doc["tests"], "report_sha256": digest(raw),
                        "products": count, "calls": doc.get("native_calls")}
        for key, item in doc["products"].items():
            if key == "controller-install":
                continue
            path = Path(item["path"])
            add(path.name, capture(path, item["sha256"]))
        if label == "stdio":
            packer = base / "controllers-stdio/compiled/controller_stdio_packer.image.bin"
            capture(packer, doc["compilation_receipts"]["controller_stdio_packer"]["produced_sha256"])
    from tools.build_hia_large import run_image, ENTRY, PROFILE, MODULE
    from tools.build_hia_json_preflight import admit_cold_build, current_sources
    from tools.qualify_hia_selfhost import compile_stage
    admitted = admit_cold_build(capture(args.compiler),capture(args.cold))
    large = json.loads(capture(args.stage/"manifest.json",args.manifest))
    exe = args.stage/ENTRY
    flat = args.stage/"compiler.bin"
    require(large["schema"]==PROFILE and large["source"]==admitted[MODULE]
            and large["compiler"]==sources[args.compiler] and large["cold"]==sources[args.cold]
            and digest(capture(exe,large["executable"]["sha256"]))==
            "5c331f5acbc740db8f3c2f9df61b3f29bbfc41047e004657a9ab76631e5f9a35"
            and digest(capture(flat,large["images"]["G4"]))==
            "ee33bf90bde3aa486dd40175f1930cca660a00167c081221c22938897e6b74bd","direct compiler")
    for key, source in SCHEMAS.items():
        role = "hia-agent-mcp-" + key + "-schema"
        relative = "examples/hia_bootstrap/"+source+".hepta"
        raw = capture(root/relative,admitted[relative])
        source_sha = digest(raw)
        payload = run_image(output,"large-"+key,exe,raw)
        image,_ = compile_stage(output,"flat-"+key,flat,raw,workspace_fill=165)
        require(image.read_bytes()==payload,"flat and standalone "+key)
        wire = struct.pack("<2Q", MAGIC, SCHEMA_MODE) + payload
        receipt, out = invoke(output, "pack-" + key, packer, wire, capacity=1 << 20, workspace_size=0)
        prefix, call = template(SCHEMA_MODE)
        size = len(prefix) + len(payload)
        expected = bytearray(prefix + payload)
        struct.pack_into("<QQ", expected, 96, size, size)
        struct.pack_into("<i", expected, call, len(prefix) - call - 4)
        require(receipt["status"] == "returned" and receipt["abi_status"] == 0
                and receipt["source_unchanged"] and receipt["forbidden_compiler_modules_loaded"] == []
                and receipt["core_u32"] == size and out[:size] == expected, role + " packing")
        add(role, out[:size])
        traces[key] = {"producer":large["executable"]["sha256"], "flat_sha256": digest(payload),
                       "source_sha256": source_sha, "flat_and_standalone":True,
                       "file": role, "bytes": size, "sha256": images[role], "native_bridge_calls":0}

    require(current_sources()==admitted,"source identity")
    require(set(images) == set(ROLES) and len(images) == 19, "controller role domain")
    manifest = encode({"schema": "hepta.hia.mcp.controller.v26", "files": images}) + b"\n"
    write(folder / "hia-controller.json", manifest, 0o400)
    tools = {t["name"]: (i, t) for i, t in enumerate(json.loads(catalog)["tools"], 1)}
    cases = json.loads(capture(base / "worker-m31/report.json", args.worker))
    inspection = json.loads(capture(args.inspection / "inspection.json", args.extra))
    require(cases["status"] == "ACTUAL_INSTALLED_CURRENT_V9_GENERATION_WORKER_TOOL_PATH_PASS"
            and inspection["status"] == "M3_INSPECT_READBACK_PASS" and inspection["readback"]
            and inspection["manifest_sha256"] == cases["manifest_sha256"]
            and inspection["installation"] == cases["installation"]
            and set(x["tool"] for x in cases["tool_calls"]) == set(tools) - {"hia_inspect"}
            and len(tools) == 12, "original installed Worker cases and inspected M3 installation")
    extra, = [x for x in inspection["tool_calls"] if x["tool"] == "hia_inspect"]
    records = [*cases["tool_calls"], extra]
    require({x["tool"] for x in records} == set(tools), "complete tool domain")
    for index, record in enumerate(records):
        name = record["tool"]
        number, tool = tools[name]
        for field, schema in (("arguments", "inputSchema"), ("response", "outputSchema")):
            key = "input" if field == "arguments" else "proof" if name == "hia_verify" else "response"
            validator = Draft202012Validator(tool[schema])
            for control, value in (("original", record[field]), ("wrong_type", [])):
                valid = validator.is_valid(value)
                require(valid == (control == "original"), "host schema control")
                wire = struct.pack("<Q", number) + digest(catalog).encode() + encode(value)
                with sealed_reference_bytes(wire) as fd:
                    os.lseek(fd, 0, os.SEEK_SET)
                    result = subprocess.run([folder / traces[key]["file"]], stdin=fd, capture_output=True,
                                            cwd=output, timeout=3, env={"PATH": ""})
                require(result.returncode == 0 and result.stderr == b"" and len(result.stdout) == 8,
                        f"schema process {index} {key} {control} {result.returncode}")
                received, = struct.unpack("<Q", result.stdout)
                rows.append({"record": index, "tool": name, "profile": key,
                             "control": control, "valid": valid, "native_status": received,
                             "wire_sha256": digest(wire)})
                require(received == int(not valid), f"schema result {index} {key} {name} {control} {received}")

    for path, pin in sources.items():
        require(digest(path.read_bytes()) == pin, "input changed at end")
    for name in images:
        require(digest((folder / name).read_bytes()) == images[name], name)
    require((folder / "hia-controller.json").read_bytes() == manifest, "manifest")
    clean()
    doc = {"hepta": PIN, "large_manifest_sha256":args.manifest, "driver_sha256": digest(Path(__file__).read_bytes()),
           "inspection": {"report_sha256": args.extra, "driver_sha256": inspection["driver_sha256"],
                          "processes": len(inspection["processes"]), "readback": inspection["readback"],
                          "manifest_sha256": inspection["manifest_sha256"]},
           "worker_report_sha256": args.worker, "tests": tests, "images": images, "traces": traces,
           "manifest_sha256": digest(manifest), "tools": sorted(tools), "schema_calls": len(rows),
           "profiles": dict(Counter(row["profile"] for row in rows)),
           "accepted": sum(x["valid"] for x in rows), "records_sha256": digest(encode(rows)),
           "rejected": sum(not x["valid"] for x in rows), "whole_controller_qualified": False,
           "default_changed": False, "system_installed": False}
    write(output / "schema-calls.json", encode(rows))
    write(output / "fixture.json", json.dumps(doc, indent=2, sort_keys=True).encode() + b"\n")
    print(len(images), doc["profiles"], doc["accepted"], doc["rejected"],
          digest((output / "fixture.json").read_bytes()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for param in ("base", "output", "inspection","stage","compiler","cold"):
        cli.add_argument("--" + param, type=Path, required=True)
    for selector in ("stdio", "stateful", "worker", "extra","manifest"):
        cli.add_argument("--" + selector, required=True, help="SHA-256 of the actual local report")
    main(cli.parse_args())
