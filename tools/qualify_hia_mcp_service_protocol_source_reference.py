"""Run the frozen wire corpus with an explicitly source-qualified rebuild.

The historical executable, fixtures, and qualifier remain unchanged. Results
from this entry never qualify the unavailable historical executable.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import traceback

PROFILE = {
    "id": "d022-rust195-source-reference-20261213-v1",
    "source_commit": "d022649c64b48fb2a43263faf90103a9a8957b94",
    "source_tree": "d1fde2b0f5855dc20e9a0e5791ac88aef97a759d",
    "source_files": 5319,
    "source_map_sha256": "4b74e1ec90eb2277669b1ba72a2fef76f36e2947c85f11875dea3eba83a6eece",
    "cargo_lock_sha256": "b868d2529f17dfb78ba390e078eb281a98d9850e4eaa12245739fec43ec97823",
    "rustc_commit": "59807616e1fa2540724bfbac14d7976d7e4a3860",
    "rustc_version": "1.95.0",
    "rustc_binary_sha256": "bff349e72704ff70bc08a234a3847338e797065bbedde5e556808bc87b7bf7c6",
    "cargo_binary_sha256": "841072d1d92f9e841d9ba5b0814182a0adf064acf4527cd120967b7bc49dcb66",
    "compiled_registry_packages": 309,
    "registry_source_files": 11389,
    "registry_source_bytes": 147973467,
    "registry_custody_sha256": "4da8835d3b8ec3bcc20933a43c48fdd26624c105abbc4e79b50a422926d442ed",
    "reference_bytes": 24681616,
    "reference_sha256": "823dbf53e24e7317b6fa826ed0f426d973ea8888e5fbcd76f033274fc6405a21",
    "historical_reference_sha256": "beb253af13ab729bd8c25c96f2d4b80a2c931c905ad33559ef8997f4cabf43c7",
    "historical_binary_identity": False,
    "compiler_correctness_proved": False,
}
C703_PROFILE = {
    "id": "45ce-c703-native-rust195-source-reference-20261213-v1",
    "source_commit": "45cebfd39d0827ebcff129b039dd5678694bb39c",
    "source_tree": "0fb3fa389ba8811cc9eb96385f436d38aadb82ef",
    "source_files": 5369,
    "source_map_sha256": "5ac23faf4ae3ea70bdd89f2d2a1d355159a86f7a19d40bab1354587c7e24a845",
    "cargo_lock_sha256": "1509860cac0e7f26e6a845edfec1c87ae3bd92380ecaa357457e5263e861d631",
    "build_contract_profile": "c703-native-v1",
    "build_mode": "release with original default Cargo features",
    "target": "x86_64-unknown-linux-gnu",
    "rustc_commit": "59807616e1fa2540724bfbac14d7976d7e4a3860",
    "rustc_version": "1.95.0",
    "rustc_binary_sha256": "bff349e72704ff70bc08a234a3847338e797065bbedde5e556808bc87b7bf7c6",
    "cargo_binary_sha256": "841072d1d92f9e841d9ba5b0814182a0adf064acf4527cd120967b7bc49dcb66",
    "registry_source_packages": 319,
    "registry_source_files": 12338,
    "registry_source_bytes": 168131182,
    "registry_scope": "Linux target resolution source superset including dev dependencies",
    "registry_custody_sha256": "5825ae2a014e8cdc2c6cac988448041ee0cf62506b940451541e7822311bf157",
    "build_custody_sha256": "9dd16859eb91943b4cfff74725861489e13d15440a6288f8ce7f394722ccb879",
    "source_derived_mcp_metadata_sha256": "ca1384cc625f7dc8e5ac27eaee27f44e1f9f4891c1e89644c3b13ad5ef2723c3",
    "reference_bytes": 24339384,
    "reference_sha256": "f4b7fff53257283eed0b9d431a0b4a151d5f6be7dcede89dffcdda1226451306",
    "historical_reference_sha256": "beb253af13ab729bd8c25c96f2d4b80a2c931c905ad33559ef8997f4cabf43c7",
    "historical_binary_identity": False,
    "compiler_correctness_proved": False,
}
A041_PROFILE = {
    "id": "a041-d022-c703-controller-rust195-source-reference-20261213-v1",
    "source_commit": "a041bfc413a735db8e38e99ad57c9e36a2567e47",
    "source_tree": "cb154e95dc0b7a84f72f99ab9f23ec367d1ecd84",
    "source_files": 5323,
    "source_map_sha256": "d81b4c0bb59bfbd6bb9f12da1a10c592247892b425b58fef2ca5d938cca9b733",
    "post_build_source_map_sha256": "fc119a2d5122102635d10208b107b8296599a2052468e306f4301d69a1ceb8d2",
    "cargo_lock_sha256": "b868d2529f17dfb78ba390e078eb281a98d9850e4eaa12245739fec43ec97823",
    "build_contract_profile": "c703-native-v1",
    "build_mode": "release with original default Cargo features",
    "target": "x86_64-unknown-linux-gnu",
    "rustc_commit": "59807616e1fa2540724bfbac14d7976d7e4a3860",
    "rustc_version": "1.95.0",
    "rustc_binary_sha256": "bff349e72704ff70bc08a234a3847338e797065bbedde5e556808bc87b7bf7c6",
    "cargo_binary_sha256": "841072d1d92f9e841d9ba5b0814182a0adf064acf4527cd120967b7bc49dcb66",
    "registry_source_packages": 319,
    "registry_source_files": 12338,
    "registry_source_bytes": 168131182,
    "registry_scope": "same release default feature selection on Linux target; resolution includes dev/source superset",
    "build_and_registry_custody_sha256": "2f959a572ea8d3c90078c44a1948f8b7b82ab98e56f27ac570639a2e09cc447f",
    "build_result_sha256": "d2d1495dfdf64e60bc28ace33e729c8d69af878ada0fdb99e4fc0694f5577801",
    "build_terminal_sha256": "0902eff70dab83856b6f0f42d5edc695328462dec4e0b31b06646973a840a088",
    "reference_bytes": 24685872,
    "reference_sha256": "7a80482bf6fe2dde9a26d76bbc2cde2e32467e6c1f88d6f602f4998f70848db9",
    "historical_reference_sha256": "beb253af13ab729bd8c25c96f2d4b80a2c931c905ad33559ef8997f4cabf43c7",
    "historical_binary_identity": False,
    "compiler_correctness_proved": False,
    "source_derived_mcp_metadata_sha256": "10772b9ea9dea6a3b9bc0ecc7c40a8bcb39b851e56baa78ea80cd1303b864997"
}
PROFILES_BY_ID = {PROFILE["id"]: PROFILE, C703_PROFILE["id"]: C703_PROFILE,
                  A041_PROFILE["id"]: A041_PROFILE}


def selected_profile(identifier):
    require(identifier in PROFILES_BY_ID, "unknown fixed reference profile")
    return PROFILES_BY_ID[identifier]


ORIGINALS = {
    "tools/qualify_hia_mcp_service_protocol.py": "058266f4e6bde42896febc93bdb6aeccd232f3927e0821985f80437007425564",
    "tools/read_hia_mcp_service_protocol.py": "8313f775e0ed010561a4ed815dd6ee852c6709b7a5584ce8dabc6be2a1a1c706",
    "tests/hia_mcp_stream_cases.py": "6b524d259d0c5ce17cbd87cc33ea79a3075bab290e5d59b62cb37748b54012cc",
    "tests/fixtures/hia_mcp_sdk_wire_profiles.json": "c449aec12a7fd41d5b46af7cb4348ddf61a29743c2c635330633a25ca96348f3",
    "tests/fixtures/hia_mcp_sdk_wire_cases.json": "2b0b8b4d0df13384ee99d0809449748ef24c0c26931c9c8636b8892e2ca6b2e8",
}
QUALIFIER = "tools/qualify_hia_mcp_service_protocol.py"
READER = "tools/read_hia_mcp_service_protocol.py"
PROFILES = "tests/fixtures/hia_mcp_sdk_wire_profiles.json"
CASES = "tests/fixtures/hia_mcp_sdk_wire_cases.json"
STREAM = "tests/hia_mcp_stream_cases.py"

def require(value, message):
    if not value:
        raise ValueError("source-qualified protocol reference: " + message)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def exact_edits(original, edits):
    """Select exact declarations with a unique, complete byte inverse."""
    selected = original
    for before, after in edits:
        require(before != after and selected.count(before) == 1, "nonunique original declaration")
        selected = selected.replace(before, after, 1)
    inverse = selected
    for before, after in reversed(edits):
        require(inverse.count(after) == 1, "nonunique inverse declaration")
        inverse = inverse.replace(after, before, 1)
    require(inverse == original, "complete source inverse differs")
    return selected

def checked_originals(root):
    result = {}
    for name, expected in ORIGINALS.items():
        path = root / name
        require(path.is_file() and not path.is_symlink(), "not an ordinary original: " + name)
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == expected, "original source or fixture changed: " + name)
        result[name] = raw
    require(len(json.loads(result[CASES])) == 1050, "frozen wire corpus count differs")
    return result

HISTORICAL_FRAMING = {"id": "historical-frozen-framing-v1", "original_assertions_unchanged": True}
BOM_FRAMING = {
    "id": "mcp-stdio-single-leading-bom-00861-v1",
    "implementation_commit": "00861c39a8605743ecf26ff1420f57a519d64dc4",
    "implementation_date": "2026-11-29T06:03:01Z",
    "retained_implementation_commit": "c70309069c56a222cd08d1cea93c6a50d159deb7",
    "request_author_git_blob": "e41e29ca0833ded1c42fffdcff074e6351f9af98",
    "request_author_sha256": "addd7de5d829329222777e5b860ff81996e04ab5be163d786e3d821625c71830",
    "http_author_sha256": "d842c2dc49921c3d80add1dac9374f140024bbae06468d6deb572440c7b53665",
    "rfc8259_section": "8.1",
    "case_index": 1056,
    "case_count": 1146,
    "original_assertions_unchanged": False,
    "wire_input_bytes_unchanged": True,
    "historical_failed_gate_qualified": False,
    "change": "One existing BOM case label and expected IDs; add exact positive init/ping check only for that new label.",
    "scope": "Single leading BOM in stdio line parsing; no HTTP or Core JSON acceptance change.",
}
FRAMING_BY_ID = {HISTORICAL_FRAMING["id"]: HISTORICAL_FRAMING,
                 BOM_FRAMING["id"]: BOM_FRAMING}
BOM_CASE_BEFORE = b"    yield 'initial-utf8-bom-negotiation-refused', b'\\xef\\xbb\\xbf' + prefix + ping, ['init']\n"
BOM_CASE_AFTER = b"    yield 'initial-utf8-bom-negotiation-accepted', b'\\xef\\xbb\\xbf' + prefix + ping, ['init', 'ping']\n"
BOM_COMPARE_BEFORE = b"    compare = correlated_messages_equal if name.startswith('stream/') else messages_equal\n"
BOM_COMPARE_AFTER = b"    if name == 'initial-utf8-bom-negotiation-accepted':\n        return expected_ids == ['init', 'ping'] and left['returncode'] == 0 and all(side['messages'] == [\n            {'jsonrpc': '2.0', 'id': 'init', 'result': profiles[kind + '_initialization_profile']},\n            {'jsonrpc': '2.0', 'id': 'ping', 'result': {}}]\n            for kind, side in (('reference', left), ('native', right)))\n    compare = correlated_messages_equal if name.startswith('stream/') else messages_equal\n"

def selected_framing_profile(identifier):
    require(identifier in FRAMING_BY_ID, "unknown fixed framing profile")
    return FRAMING_BY_ID[identifier]

def select_sources(originals, profile=PROFILE, framing_profile=HISTORICAL_FRAMING):
    require(selected_profile(profile["id"]) is profile, "unregistered reference profile object")
    require(selected_framing_profile(framing_profile["id"]) is framing_profile,
            "unregistered framing profile object")
    require(framing_profile is HISTORICAL_FRAMING or profile is A041_PROFILE,
            "the explicit BOM framing profile requires the fixed a041 reference")
    old = profile["historical_reference_sha256"].encode()
    new = profile["reference_sha256"].encode()
    old_value = json.loads(originals[PROFILES])
    edits = [(old, new)]
    old_source = old_value["reference_source_commit"].encode()
    new_source = profile["source_commit"].encode()
    if old_source != new_source:
        edits.append((b'"reference_source_commit": "' + old_source + b'"',
                      b'"reference_source_commit": "' + new_source + b'"'))
    profiles = exact_edits(originals[PROFILES], edits)
    new_value = json.loads(profiles)
    require(old_value["reference_runtime_sha256"] == old.decode(), "historical profile identity differs")
    new_value["reference_runtime_sha256"] = old.decode()
    new_value["reference_source_commit"] = old_value["reference_source_commit"]
    require(new_value == old_value, "wire comparison profile changed")
    profile_hash = sha256(profiles).hexdigest().encode()
    gate = exact_edits(originals[QUALIFIER], [
        (b"REFERENCE_SHA256 = '" + old + b"'", b"REFERENCE_SHA256 = '" + new + b"'"),
        (b"PROFILES_SHA256 = '" + ORIGINALS[PROFILES].encode() + b"'", b"PROFILES_SHA256 = '" + profile_hash + b"'"),
        (b"'HIA_MCP_SERVICE_PROTOCOL_V1'", b"'HIA_MCP_SERVICE_PROTOCOL_SOURCE_REFERENCE_V1'"),
    ])
    if framing_profile is BOM_FRAMING:
        gate = exact_edits(gate, [(BOM_CASE_BEFORE, BOM_CASE_AFTER),
                                 (BOM_COMPARE_BEFORE, BOM_COMPARE_AFTER)])
    reader = exact_edits(originals[READER], [
        (b"'hepta.hia.mcp-protocol-independent-readback.v1'",
         b"'hepta.hia.mcp-protocol-source-reference-independent-readback.v1'"),
    ])
    return {**originals, QUALIFIER: gate, READER: reader, PROFILES: profiles,
            "tools/__init__.py": b"", "tests/__init__.py": b""}

def admit_reference(path, profile=PROFILE):
    require(selected_profile(profile["id"]) is profile, "unregistered reference profile object")
    require(path.is_file() and not path.is_symlink(), "reference is not an ordinary file")
    actual = pin(path.read_bytes())
    require(actual == {"bytes": profile["reference_bytes"], "sha256": profile["reference_sha256"]},
            "reference bytes differ from this explicit rebuild profile")
    return actual

def child_command(selection, relative, arguments):
    launcher = ("import runpy,sys;sys.path.insert(0,sys.argv[1]);"
                "p=sys.argv[2];sys.argv=sys.argv[2:];runpy.run_path(p,run_name='__main__')")
    return [sys.executable, "-I", "-B", "-c", launcher, str(selection),
            str(selection / relative), *arguments]


def successful_preflight(left, right, gate, profiles, expected_ids):
    """Require real successful responses; matching empty failures never qualify."""
    if expected_ids != ["init", "ping"] or left.get("returncode") != 0 or right.get("returncode") != 0:
        return False
    for kind, actual in (("reference", left), ("native", right)):
        expected = [
            {"jsonrpc": "2.0", "id": "init",
             "result": profiles[kind + "_initialization_profile"]},
            {"jsonrpc": "2.0", "id": "ping", "result": {}},
        ]
        if actual.get("messages") != expected:
            return False
    return gate["compare_case"]("startup-preflight", left, right, profiles, expected_ids)


def startup_preflight(selection, selected, *, service, service_sha256,
                      reference, reference_pin, config, manifest, manifest_sha256):
    """Run the unchanged initialize/ready/ping framing case before the full corpus."""
    from datetime import datetime, timezone
    import os
    import time

    paths = {"reference": reference, "native": service,
             "config": config, "manifest": manifest}
    before = {name: pin(path.read_bytes()) for name, path in paths.items()}
    require(before["reference"] == reference_pin, "preflight reference identity differs")
    require(before["native"]["sha256"] == service_sha256, "preflight service identity differs")
    require(before["manifest"]["sha256"] == manifest_sha256, "preflight manifest identity differs")
    gate = {"__name__": "source_reference_startup_preflight",
            "__file__": str(selection / QUALIFIER)}
    exec(compile(selected[QUALIFIER], str(selection / QUALIFIER), "exec"), gate)
    profiles = json.loads(selected[PROFILES])
    name, raw, expected_ids = next(item for item in gate["framing_cases"]()
                                   if item[0] == "crlf-frames")
    require(expected_ids == ["init", "ping"], "frozen startup message identities differ")
    out = selection / "STARTUP_PREFLIGHT"
    out.mkdir(mode=0o700)
    (out / "input.bin").write_bytes(raw)
    baseline = json.loads(config.read_bytes())
    env = {key: value for key, value in os.environ.items() if not key.startswith(
        ("HEPTA_HIA_", "HIA_LOCAL_MCP_", "HIA_TRANSPORT_", "HEPTA_EFFECT_OWNER_"))}
    env["RUST_LOG"] = "warn"
    report = {
        "schema": "hepta.hia.mcp-source-reference-startup-preflight.v1",
        "passed": False, "full_protocol_qualified": False,
        "historical_fixed_reference_gate_qualified": False,
        "business_calls_requested": False, "case": name,
        "started": datetime.now(timezone.utc).isoformat(),
        "input": pin(raw), "inputs": before, "expected_ids": expected_ids,
        "timeout_seconds_per_process": 15,
        "results": {},
    }
    try:
        for kind in ("reference", "native"):
            cfg = json.loads(json.dumps(baseline))
            cfg["state_dir"] = str(out / (kind + "-state"))
            cfg["controller_workspace_roots"] = [str(out)]
            private_config = out / (kind + "-config.json")
            private_config.write_text(json.dumps(cfg))
            private_config.chmod(0o600)
            cmd = ([str(reference), "mcp", "--path", str(out),
                    "--runtime-config", str(private_config),
                    "--hia-controller-manifest", str(manifest),
                    "--hia-controller-sha256", manifest_sha256] if kind == "reference" else
                   [str(service), str(private_config), pin(private_config.read_bytes())["sha256"],
                    str(manifest), manifest_sha256])
            row = {"command": cmd, "configuration": pin(private_config.read_bytes())}
            started = time.monotonic()
            stdout, stderr = b"", b""
            try:
                process = subprocess.run(cmd, input=raw, capture_output=True, timeout=15,
                    cwd=out, env={**env, "PATH": "/usr/bin" if kind == "reference" else ""})
                stdout, stderr = process.stdout, process.stderr
                row["returncode"] = process.returncode
                try:
                    messages = [json.loads(line) for line in stdout.splitlines()]
                    require(all(type(message) is dict for message in messages),
                            "startup stdout contains a non-object message")
                    row["messages"] = messages
                except (ValueError, UnicodeError):
                    row["parse_error"] = traceback.format_exc()
            except subprocess.TimeoutExpired as error:
                stdout, stderr = error.stdout or b"", error.stderr or b""
                row["timeout"] = True
            except OSError:
                row["launch_error"] = traceback.format_exc()
            finally:
                (out / (kind + ".stdout")).write_bytes(stdout)
                (out / (kind + ".stderr")).write_bytes(stderr)
                row.update(stdout=pin(stdout), stderr=pin(stderr),
                           seconds=time.monotonic() - started)
                report["results"][kind] = row
        report["inputs_unchanged"] = all(pin(path.read_bytes()) == before[name]
                                         for name, path in paths.items())
        report["comparison_passed"] = successful_preflight(
            report["results"]["reference"], report["results"]["native"],
            gate, profiles, expected_ids)
        report["passed"] = report["inputs_unchanged"] and report["comparison_passed"]
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        report["finished"] = datetime.now(timezone.utc).isoformat()
        (out / "RESULT.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return report

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-profile", choices=tuple(PROFILES_BY_ID), default=PROFILE["id"])
    parser.add_argument("--framing-profile", choices=tuple(FRAMING_BY_ID),
                        default=HISTORICAL_FRAMING["id"])
    parser.add_argument("--selection-dir", type=Path, required=True)
    parser.add_argument("--service", type=Path, required=True)
    parser.add_argument("--service-sha256", required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    profile = selected_profile(args.reference_profile)
    framing = selected_framing_profile(args.framing_profile)
    root = Path(__file__).resolve().parents[1]
    originals = checked_originals(root)
    reference = args.reference.resolve()
    reference_pin = admit_reference(reference, profile)
    selection, output = args.selection_dir.absolute(), args.output.absolute()
    require(not selection.exists() and not output.exists(), "fresh selection and output directories required")
    require(selection != output and selection not in output.parents and output not in selection.parents,
            "selection and output must be separate")
    require(root not in selection.parents and root not in output.parents,
            "qualification outputs must be outside the immutable source tree")
    selected = select_sources(originals, profile, framing)
    selection.mkdir(mode=0o700, parents=False)
    for name, raw in selected.items():
        path = selection / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open("xb") as handle:
            handle.write(raw)
    record = {
        "schema": "hepta.hia.mcp-protocol-source-reference-selection.v1",
        "profile": profile,
        "framing_profile": framing,
        "original_framing_assertions_unchanged": framing is HISTORICAL_FRAMING,
        "source_entry": pin(Path(__file__).read_bytes()),
        "originals": {name: pin(raw) for name, raw in originals.items()},
        "selected": {name: pin(raw) for name, raw in selected.items()},
        "full_source_inverse_checked": True,
        "original_wire_corpus_unchanged": True,
        "original_stream_corpus_unchanged": True,
        "comparison_profile_only_reference_artifact_changed": profile["source_commit"] == PROFILE["source_commit"],
        "comparison_profile_only_reference_artifact_and_source_identity_changed": True,
        "expected_wire_values_unchanged": framing is HISTORICAL_FRAMING,
        "all_original_wire_input_bytes_unchanged": True,
        "initialization_and_discovery_profiles_unchanged_except_reference_identity": True,
        "startup_preflight_required": True,
        "startup_preflight_full_protocol_claim": False,
        "expected_cases": 1146,
        "worker_threads": 4,
        "ordinary_case_timeout_seconds": 15,
        "stream_case_timeout_seconds": 90,
        "historical_fixed_reference_gate_qualified": False,
    }
    (selection / "SELECTION.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    result = {"schema": "hepta.hia.mcp-protocol-source-reference-result.v1",
              "profile_id": profile["id"], "framing_profile_id": framing["id"],
              "original_framing_assertions_unchanged": framing is HISTORICAL_FRAMING,
              "passed": False,
              "historical_fixed_reference_gate_qualified": False,
              "whole_worker_and_platform_qualified": False}
    try:
        result["startup_preflight"] = startup_preflight(
            selection, selected, service=args.service.resolve(),
            service_sha256=args.service_sha256, reference=reference,
            reference_pin=reference_pin, config=args.config.resolve(),
            manifest=args.manifest.resolve(), manifest_sha256=args.manifest_sha256)
        require(result["startup_preflight"]["passed"],
                "paired startup preflight failed; complete corpus was not launched")
        arguments = ["--service", str(args.service.resolve()), "--service-sha256", args.service_sha256,
                     "--reference", str(reference), "--config", str(args.config.resolve()),
                     "--manifest", str(args.manifest.resolve()), "--manifest-sha256", args.manifest_sha256,
                     "--output", str(output)]
        command = child_command(selection, QUALIFIER, arguments)
        result["qualifier_returncode"] = subprocess.run(command, cwd=selection, check=False).returncode
        status = json.loads((output / "status.json").read_bytes())
        require(status["schema"] == "HIA_MCP_SERVICE_PROTOCOL_SOURCE_REFERENCE_V1",
                "wrong selected report scope")
        require(status["expected_count"] == 1146, "complete frozen corpus was not selected")
        require(status["pins"]["reference"] == profile["reference_sha256"], "wrong executed reference")
        if status["phase"] == "completed":
            command = child_command(selection, READER, ["--evidence", str(output),
                                     "--output", str(selection / "INDEPENDENT_READBACK.json")])
            result["reader_returncode"] = subprocess.run(command, cwd=selection, check=False).returncode
        require(checked_originals(root) == originals, "original source changed during qualification")
        require(admit_reference(reference, profile) == reference_pin, "reference changed during qualification")
        require(all((selection / name).read_bytes() == raw for name, raw in selected.items()),
                "selected source changed during qualification")
        result.update(status=status, original_and_selected_sources_unchanged=True)
        result["passed"] = (result["qualifier_returncode"] == 0 and result.get("reader_returncode") == 0
                            and status["phase"] == "completed" and status["count"] == 1146
                            and status["failed"] == 0 and status["passed"] is True)
    except BaseException:
        result["error"] = traceback.format_exc()
        raise
    finally:
        (selection / "SOURCE_REFERENCE_RESULT.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
        print(json.dumps({k: v for k, v in result.items() if k != "status"}, sort_keys=True))
    return 0 if result["passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
