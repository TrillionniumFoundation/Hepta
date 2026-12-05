"""One bounded pure-source archive back-reference control episode.

No native binary, provider, private task, or old process request is executed.
All source inputs are whole Git-pinned public bytes. Generated policy is only
evaluated by the retained Python data adapter. The optional public recipe read
is separately scoped and cannot qualify any original native artifact.
"""
import ast
import base64
import hashlib
import io
import json
import resource
import signal
import struct
import sys
import time
import traceback
import types
import unittest
import urllib.request

EXPECTED = json.loads("{\"tools/generate_hia_cold_master_common.py\":{\"bytes\":7208,\"sha256\":\"8841e374540beffa5a2b1e9ea4e0db4bdd1b44ddbb543837738af989acb725b4\",\"git_blob\":\"a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2\"},\"tools/generate_hia_release_owner.py\":{\"bytes\":112044,\"sha256\":\"f2f4279f5e7e4b5487713ef362e9f693e3f4a33a3be5965a7d5f098cd89a56a2\",\"git_blob\":\"022855709d5ac3e1a2ffe6f7644f346ba0c1d65b\"},\"tools/hia_cold_byte_loops.py\":{\"bytes\":3626,\"sha256\":\"232d2549ca9f907b38ab48d55963ea9fe26b7fd3263dd34fb94628dbd6334700\",\"git_blob\":\"b6c5c59c996a47ba19e0318a8ea18993096cb57f\"},\"tools/hia_cold_codec_loops.py\":{\"bytes\":7401,\"sha256\":\"93c9a6dc6de904a96e3d1c351a516806c63446877ae89750570e16db481c6eb9\",\"git_blob\":\"5370387cef547eb3849965c32bdb91bb9253799e\"},\"tools/hia_cold_journal_backrefs.py\":{\"bytes\":1854,\"sha256\":\"53bdc1d73c9c79a6045e9eea072cdf7de7e42406bc724829ee5b5f703c68fffe\",\"git_blob\":\"761ff13fb2517dc0598c4a43c9a81ba6780b91d2\"},\"tools/hia_cold_archive_payload.py\":{\"bytes\":5847,\"sha256\":\"66b8b6207cf186e0a3e485a78b5f0ece3d74c9cb596b023dc4cea501d110ecb6\",\"git_blob\":\"210edef908a0b2f2d1e8bfaf563b5927fa94d823\"},\"tools/hia_cold_archive_lz_word.py\":{\"bytes\":4682,\"sha256\":\"37b3f97456256fe108770e4e15115fcc8eca1b6acade7de7181c0d137cb3f2d3\",\"git_blob\":\"1b99ae855d2bf28c0e9666f7852938eb23cddcc1\"},\"tools/hia_cold_archive_payload_readback.py\":{\"bytes\":11580,\"sha256\":\"69674c7dfb03185e8bb7664a3734d10f2c1c5f528cc44390e49f9de9e717d465\",\"git_blob\":\"1dc69ad60a2f12711910c5af40b9878655aa10a1\"},\"tests/fixtures/hia_cold_archive_validated_backref_original.py.txt\":{\"bytes\":22647,\"sha256\":\"8f12a2f018f16796803ceb2234e819a765920fe4a5b003d586b7183286be3396\",\"git_blob\":\"b68a8f9fca2a69b9e6ed68b082785dde0a71d298\"},\"tools/generate_hia_cold_master_archive.py\":{\"bytes\":22775,\"sha256\":\"5601e1a5f2a66037e7f5c442c2c9de02774cb4a1618c955ab88d2c2b930918f7\",\"git_blob\":\"0c5b5e3f3da1130d899061bd3070be40bdf36930\"},\"tests/test_hia_cold_archive_validated_backref.py\":{\"bytes\":16909,\"sha256\":\"59654af024468f374f5fe353568e2341a41512d881571935943b8dcdeaa0104f\",\"git_blob\":\"e69e2e5c39a2ae1436de830a12e409e30a4b9588\"},\"tools/hia_cold_archive_validated_backref.py\":{\"bytes\":4048,\"sha256\":\"5cc7f9332e465bb54c13805184ef84a07a6eb85a400d2379fbf75f780308e702\",\"git_blob\":\"282a96f7f302022cdb000b6592706e1a40f0b45e\"}}")
START = time.monotonic_ns()
DEADLINE = START + 60_000_000_000
signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError("original pure-source 60-second budget")))
signal.setitimer(signal.ITIMER_REAL, 60.0)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def require(value, label):
    if not value:
        raise ValueError(label)


def install(name, raw):
    module = types.ModuleType(name)
    module.__file__ = "/virtual/" + name.replace(".", "/") + ".py"
    sys.modules[name] = module
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    return module


def run_controls(module, *, original):
    module.POLICY_OVERRIDE = "original" if original else None
    if original:
        suite = unittest.TestSuite([module.ArchiveValidatedBackrefControls(
            "test_equal_and_greater_payload_threshold_reuse_checked_size")])
    else:
        suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    stream = io.StringIO()
    start = time.monotonic_ns()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    return {"tests_run": result.testsRun, "failures": len(result.failures),
            "errors": len(result.errors), "skipped": len(result.skipped),
            "successful": result.wasSuccessful(), "elapsed_ns": time.monotonic_ns() - start,
            "complete_stderr": stream.getvalue()}


report = {"schema": "hepta.hia.archive-validated-backref-source-controls.v1",
          "parent_source": "87a3cdc42a8dcefefa2f2ccfb1ed28b7126f5cb2",
          "intended_integration_parent": "a7f57465153a84749ded9855ce8b8f1858851e08",
          "native_executions": 0, "provider_calls": 0, "business_replays": 0,
          "file_writes": 0, "new_product_fds": 0, "new_product_workspace_bytes": 0,
          "cold_budget_seconds": 180, "cold_cleanup_seconds": 3,
          "phase_workers": 2, "archive_workers": 1, "phase_count": 60,
          "node_count": 479882, "whole_native_qualified": False, "passed": False,
          "started_ns": START, "deadline_ns": DEADLINE}
try:
    raw_request = sys.stdin.buffer.read(1_048_577)
    require(len(raw_request) <= 1_048_576, "bounded complete control request")
    report["original_request"] = pin(raw_request)
    request = json.loads(raw_request)
    require(set(request) == {"sources"}, "exact source-only request")
    sources = {path: value.encode() for path, value in request["sources"].items()}
    require(set(sources) == set(EXPECTED), "exact full source inventory")
    before = {path: pin(raw) for path, raw in sources.items()}
    require(before == EXPECTED, "complete public source bytes")
    report["sources_before"] = before
    print(json.dumps({"stage": "inputs_verified", "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}), file=sys.stderr, flush=True)

    package = types.ModuleType("tools")
    package.__path__ = []
    sys.modules["tools"] = package
    for name in ("hia_cold_codec_loops", "hia_cold_archive_payload",
                 "hia_cold_archive_lz_word", "hia_cold_archive_payload_readback"):
        install("tools." + name, sources["tools/" + name + ".py"])
    base = sys.modules["tools.hia_cold_archive_payload_readback"]
    codec = sys.modules["tools.hia_cold_codec_loops"]
    original_author = sources["tests/fixtures/hia_cold_archive_validated_backref_original.py.txt"]
    before_policy = base.policy_source(original_author, sources)
    print(json.dumps({"stage": "original_policy_derived", "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}), file=sys.stderr, flush=True)
    transform_source = sources["tools/hia_cold_archive_validated_backref.py"].decode()
    transform = install("tools.hia_cold_archive_validated_backref", transform_source.encode())
    shape_sha = transform._shape_digest(ast.parse(before_policy))
    require(shape_sha == transform.PARENT_POLICY_SHAPE_SHA256, "fixed complete original policy shape")
    report["transform_source_origin"] = "exact whole v2 normal source-author output, unchanged"
    after_policy = transform.specialize_archive_validated_backref(before_policy)
    print(json.dumps({"stage": "candidate_policy_derived", "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}), file=sys.stderr, flush=True)
    report["before_policy"] = pin(before_policy.encode())
    report["before_policy_shape_sha256"] = shape_sha
    report["after_policy"] = pin(after_policy.encode())
    report["transform"] = {"pin": pin(transform_source.encode()),
                                     "complete_source": transform_source}
    module = install("tests.test_hia_cold_archive_validated_backref",
                     sources["tests/test_hia_cold_archive_validated_backref.py"])
    module.SOURCE_INPUTS = sources
    report["original_duplicate_decode_control"] = run_controls(module, original=True)
    print(json.dumps({"stage": "original_negative_control_complete", "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}), file=sys.stderr, flush=True)
    report["candidate_controls"] = run_controls(module, original=False)
    print(json.dumps({"stage": "candidate_controls_complete", "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}), file=sys.stderr, flush=True)
    first, current = report["original_duplicate_decode_control"], report["candidate_controls"]
    require(first["tests_run"] == 1 and first["failures"] == 9 and first["errors"] == 0
            and first["skipped"] == 0, "expected actual original duplicate-decode failures")
    require(current["tests_run"] == 18 and current["successful"] and current["skipped"] == 0,
            "complete candidate finite controls")

    # Read only this already identified public source blob, with a complete
    # length/Git-OID check before parsing any topology. No executable is run.
    try:
        url = ("https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/"
               "87a3cdc42a8dcefefa2f2ccfb1ed28b7126f5cb2/"
               "examples/hia_bootstrap/cold_bundle_recipe.hiadat")
        with urllib.request.urlopen(url, timeout=min(8.0, max(0.001, (DEADLINE-time.monotonic_ns())/1e9))) as response:
            recipe = response.read(305633)
            require(response.read(1) == b"", "complete public recipe EOF")
        recipe_pin = pin(recipe)
        require(recipe_pin["bytes"] == 305632
                and recipe_pin["git_blob"] == "38a098eaa3b67bfc413079334bcfe07d61553529",
                "exact F3 recipe tree object")
        require(recipe[:8] == b"HIAQBT01", "original recipe magic")
        roots, phases, bindings = struct.unpack_from("<3Q", recipe, 16)
        require((roots, phases, bindings) == (55, 60, 907), "unchanged original topology counts")
        rows = []
        for index in range(phases):
            at = 256 + roots * 384 + index * 384
            name_n, path_n = struct.unpack_from("<2Q", recipe, at + 168)
            require(0 < name_n < 64 and 0 < path_n < 128, "phase name and source extent")
            rows.append({"index": index, "name": recipe[at:at+name_n].decode("ascii"),
                         "source_path": recipe[at+256:at+256+path_n].decode("ascii"),
                         "dependency_mask_decimal": str(struct.unpack_from("<Q", recipe, at + 160)[0]),
                         "declared_node_count": struct.unpack_from("<Q", recipe, at + 104)[0]})
        report["public_recipe_readback"] = {"complete": True, "pin": recipe_pin,
                                           "complete_bytes_base64": base64.b64encode(recipe).decode(),
                                           "phase_rows": rows}
    except Exception as exc:
        report["public_recipe_readback"] = {"complete": False, "error": {"type": type(exc).__name__, "message": str(exc)}}
    report["sources_after"] = {path: pin(raw) for path, raw in sources.items()}
    require(report["sources_before"] == report["sources_after"], "all source bytes unchanged")
    report["passed"] = True
except BaseException as exc:
    report["error"] = {"type": type(exc).__name__, "message": str(exc),
                       "traceback": traceback.format_exc()}
finally:
    report["ended_ns"] = time.monotonic_ns()
    report["elapsed_ns"] = report["ended_ns"] - START
    usage = resource.getrusage(resource.RUSAGE_SELF)
    report["usage"] = {"user_seconds": usage.ru_utime, "system_seconds": usage.ru_stime,
                       "maxrss_kib": usage.ru_maxrss}
    report["self_endpoint_excludes_final_serialization_and_exit"] = True
    print(json.dumps(report, sort_keys=True, ensure_ascii=True, separators=(",", ":")), flush=True)
sys.exit(0 if report["passed"] else 1)
