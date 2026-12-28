"""Run the original stdio transport and native schema adapter under fixed limits."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import struct
import subprocess
import sys

IMAGES = {
    "input": ("mcp-input-schema", "df9f29f6ba8a9251f1dbd406e1224c124fed221147759197058a34cdc7910a47",
              "8c7ff4d38b18dcc0313e996fc8cf271e3578e6f0625d107cb425ddc7cc51515b"),
    "response": ("mcp-response-schema", "4a2e900ef043f3d65ca262cb181d1b244088ef8de38610755a9a7be4808befca",
                 "a2bad22cf4367e8595af5b3d5d71c3452cd60280e502a30f5e118c1c6a7942e8"),
    "verify": ("mcp-proof-schema", "cbf19246a2a7d1b27a2de462cd2f35fa8acdb33aecced28fce8c1f90a9450964",
               "d0a0442154e2f1ac93c5690277b629ac28622699257aa20878df9f2b66d05a68"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def run(root, area, corpus, profile):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    sys.path.insert(0, str(root))
    from hepta.hia_module_import_scope import select_repository_namespaces
    select_repository_namespaces()
    from hepta.hia_agent_schema_native import NativeAgentSchema
    from hepta.hia_agent_store import wire
    from hepta.hia_agent_verify_response_schema_native import RETAINED_RECEIPT_ROLE
    from tools.generate_hia_controller_stdio_packer import INPUT_MAX, SCHEMA_HEADER
    from tests.hia_controller_stdio_fixture import sealed_reference_bytes
    from jsonschema import Draft202012Validator

    role, classic_sha, elf_sha = IMAGES[profile]
    target = area / ("hia-agent-" + role)
    classic = (area / (profile + ".classic.bin")).read_bytes()
    require(digest(classic) == classic_sha and digest(target.read_bytes()) == elf_sha,
            "admitted classic/packed image identity differs")
    schema = NativeAgentSchema(classic, classic_sha)
    raw_catalog = (root / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
    catalog_sha = digest(raw_catalog)
    catalog = json.loads(raw_catalog)
    tools = {t["name"]: (i, t) for i, t in enumerate(catalog["tools"], 1)}
    records = json.loads((corpus / "records.json").read_bytes())
    folder = area / ("cases-" + profile)
    folder.mkdir()
    counts, original_tools, rows = Counter(), set(), []

    def call(label, data, *, framed=True, sealed=True, extra=()):
        if sealed:
            with sealed_reference_bytes(data) as fd:
                os.lseek(fd, 0, os.SEEK_SET)
                process = subprocess.run([str(target), *extra], stdin=fd, capture_output=True,
                                         env={}, timeout=3, check=False)
        else:
            process = subprocess.run([str(target)], input=data, capture_output=True, env={}, timeout=3)
        require(process.stderr == b"", "unexpected controller stderr")
        tag = f"{len(rows):03d}-{label}"
        (folder / (tag + ".input.bin")).write_bytes(data)
        (folder / (tag + ".output.bin")).write_bytes(process.stdout)
        if framed:
            require(process.returncode == 0 and len(process.stdout) == 8, "controller failed: " + tag)
            result, = struct.unpack("<Q", process.stdout)
            require(result <= 0xffffffff, "Core status was not zero extended")
        else:
            require(process.returncode == 2 and not process.stdout, "transport refusal differs: " + tag)
            result = None
        rows.append({"case": tag, "input_sha256": digest(data), "exit": process.returncode,
                     "output_sha256": digest(process.stdout), "core_u32": result})
        counts[label] += 1
        return result

    def evaluate(label, raw, index, expected, pin=catalog_sha):
        payload = struct.pack("<Q64s", index, pin.encode("ascii")) + raw
        result = call(label, payload)
        try:
            accepted = schema.accepts_wire(raw, index, pin)
        except ValueError:
            accepted = None
        if expected is None:
            require(accepted is None and result == (0xffffffff if label == "malformed" else 0xfffffffd),
                    "malformed wire or catalog/role refusal differs")
        else:
            require(accepted is expected and result == int(not expected),
                    f"adapter/controller mismatch for {profile} {index} {label}: {accepted}, {result}, {expected}")

    for record in records:
        name = record["tool"]
        if profile != "input" and ((name == "hia_verify") != (profile == "verify")):
            continue
        index, tool = tools[name]
        original_tools.add(name)
        field, key = ("inputSchema", "arguments") if profile == "input" else ("outputSchema", "response")
        document = record[key]
        verifier = Draft202012Validator(tool[field])
        verifier.validate(document)
        evaluate("valid", wire(document), index, True)
        for kind, mutant in (("extra", {**document, "unexpected_field": True}),
                            ("missing", {k: v for k, v in document.items() if k != tool[field]["required"][0]})):
            require(not verifier.is_valid(mutant), "negative control admitted by independent validator")
            evaluate(kind, wire(mutant), index, False)
        if profile == "verify":
            result = document["result"]
            ref = result["verification_receipt"]
            stored = (corpus / "state/artifacts" / ref["sha256"]).read_bytes()
            require(digest(stored) == ref["sha256"], "verification receipt changed")
            receipt = json.loads(stored)
            checks = receipt["checks"]
            require(checks == result["checks"] and checks, "retained checks differ from the actual response")
            Draft202012Validator(tool[field]["properties"]["result"]["properties"]["checks"]).validate(checks)
            evaluate("receipt", stored, RETAINED_RECEIPT_ROLE, True)
            duplicate = deepcopy(receipt)
            duplicate["checks"] = [checks[0], checks[0]]
            evaluate("duplicate-claim", wire(duplicate), RETAINED_RECEIPT_ROLE, False)
            evaluate("missing-checks", b"{}", RETAINED_RECEIPT_ROLE, False)
    expected_tools = set(tools)
    if profile == "verify":
        expected_tools = {"hia_verify"}
    elif profile == "response":
        expected_tools.remove("hia_verify")
    require(original_tools == expected_tools, "incomplete tool coverage")
    index = 7 if profile == "verify" else 1
    evaluate("wrong-catalog", b"{}", index, None, "0" * 64)
    evaluate("wrong-role", b"{}", {"response": 7, "verify": 1, "input": 255}[profile], None)
    evaluate("malformed", b'{"bad":}', index, None)
    header = struct.pack("<Q64s", index, catalog_sha.encode("ascii"))
    require(len(header) == SCHEMA_HEADER == 72 and INPUT_MAX == 8 << 20, "original frame profile changed")
    call("short", header + b"{", framed=False)
    call("oversized", header + bytes(INPUT_MAX + 1), framed=False)
    call("unsealed", header + b"{}", framed=False, sealed=False)
    call("extra-argument", header + b"{}", framed=False, extra=("unexpected",))
    require(digest(target.read_bytes()) == elf_sha and digest((area / (profile + ".classic.bin")).read_bytes())
            == classic_sha, "executable input changed")
    encoded = json.dumps(rows, sort_keys=True, indent=2) + "\n"
    (folder / "records.json").write_text(encoded)
    summary = {"profile": profile, "tools": sorted(original_tools), "cases": dict(counts),
               "catalog_sha256": catalog_sha, "case_ledger_sha256": digest(encoded.encode()),
               "controller_calls": len(rows), "native_adapter_calls": len(rows) - 4}
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    require(sys.flags.isolated and sys.dont_write_bytecode, "use -I -B")
    run(*(Path(x).resolve(strict=True) for x in sys.argv[1:4]), sys.argv[4])
