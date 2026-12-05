"""Single bounded source-only projection and author-workflow relation check."""
import ast, hashlib, io, json, resource, signal, sys, time, traceback, types, unittest
from pathlib import Path
EXPECTED = json.loads("{\"tools/generate_hia_cold_master_common.py\":{\"bytes\":7208,\"sha256\":\"8841e374540beffa5a2b1e9ea4e0db4bdd1b44ddbb543837738af989acb725b4\",\"git_blob\":\"a5ebb4e05b9f32cbfc50b879a3bfb2afa37f25a2\"},\"tools/generate_hia_release_owner.py\":{\"bytes\":112044,\"sha256\":\"f2f4279f5e7e4b5487713ef362e9f693e3f4a33a3be5965a7d5f098cd89a56a2\",\"git_blob\":\"022855709d5ac3e1a2ffe6f7644f346ba0c1d65b\"},\"tools/hia_cold_byte_loops.py\":{\"bytes\":3626,\"sha256\":\"232d2549ca9f907b38ab48d55963ea9fe26b7fd3263dd34fb94628dbd6334700\",\"git_blob\":\"b6c5c59c996a47ba19e0318a8ea18993096cb57f\"},\"tools/hia_cold_codec_loops.py\":{\"bytes\":7401,\"sha256\":\"93c9a6dc6de904a96e3d1c351a516806c63446877ae89750570e16db481c6eb9\",\"git_blob\":\"5370387cef547eb3849965c32bdb91bb9253799e\"},\"tools/hia_cold_journal_backrefs.py\":{\"bytes\":1854,\"sha256\":\"53bdc1d73c9c79a6045e9eea072cdf7de7e42406bc724829ee5b5f703c68fffe\",\"git_blob\":\"761ff13fb2517dc0598c4a43c9a81ba6780b91d2\"},\"tools/hia_cold_archive_payload.py\":{\"bytes\":5847,\"sha256\":\"66b8b6207cf186e0a3e485a78b5f0ece3d74c9cb596b023dc4cea501d110ecb6\",\"git_blob\":\"210edef908a0b2f2d1e8bfaf563b5927fa94d823\"},\"tools/hia_cold_archive_lz_word.py\":{\"bytes\":4682,\"sha256\":\"37b3f97456256fe108770e4e15115fcc8eca1b6acade7de7181c0d137cb3f2d3\",\"git_blob\":\"1b99ae855d2bf28c0e9666f7852938eb23cddcc1\"},\"tools/hia_cold_archive_payload_readback.py\":{\"bytes\":12840,\"sha256\":\"1c434777863c5a860d6363a718da92c8e4a7372bb2d2727d2847f071d83dc9fb\",\"git_blob\":\"bd01345b34d3640fd7824cefcb3b4510bb0b6e4d\"},\"tests/fixtures/hia_cold_archive_validated_backref_original.py.txt\":{\"bytes\":22647,\"sha256\":\"8f12a2f018f16796803ceb2234e819a765920fe4a5b003d586b7183286be3396\",\"git_blob\":\"b68a8f9fca2a69b9e6ed68b082785dde0a71d298\"},\"tools/generate_hia_cold_master_archive.py\":{\"bytes\":22775,\"sha256\":\"5601e1a5f2a66037e7f5c442c2c9de02774cb4a1618c955ab88d2c2b930918f7\",\"git_blob\":\"0c5b5e3f3da1130d899061bd3070be40bdf36930\"},\"tests/test_hia_cold_archive_validated_backref.py\":{\"bytes\":16909,\"sha256\":\"59654af024468f374f5fe353568e2341a41512d881571935943b8dcdeaa0104f\",\"git_blob\":\"e69e2e5c39a2ae1436de830a12e409e30a4b9588\"},\"tools/hia_cold_archive_validated_backref.py\":{\"bytes\":4048,\"sha256\":\"5cc7f9332e465bb54c13805184ef84a07a6eb85a400d2379fbf75f780308e702\",\"git_blob\":\"282a96f7f302022cdb000b6592706e1a40f0b45e\"},\"tests/fixtures/hia_cold_archive_payload_original_author.py.txt\":{\"bytes\":22451,\"sha256\":\"93d7ed9ff35244e67ed78233026ae5d44f71713fed01585cdaa338960c8a5bee\",\"git_blob\":\"7a853f3113e8c924d3b1d45f402f28679e1a3c47\"},\"tests/test_hia_cold_archive_component_projection.py\":{\"bytes\":2570,\"sha256\":\"2a96adff2d3e300cd2332ae284d293ec8c7834e3570379356e4962b203049f72\",\"git_blob\":\"d5519ad6b2513eef6d556d2d56cf3ee9dbde48b2\"},\"original-component-reader.py.txt\":{\"bytes\":11580,\"sha256\":\"69674c7dfb03185e8bb7664a3734d10f2c1c5f528cc44390e49f9de9e717d465\",\"git_blob\":\"1dc69ad60a2f12711910c5af40b9878655aa10a1\"},\"original-normal-author.py.txt\":{\"bytes\":10342,\"sha256\":\"d1d125b11710e47930ce389d55a822a759b026489c27f6e436f58abe52ade9be\",\"git_blob\":\"d3d4586fd7f26ca921f816eeaa6d686eb02b2b73\"},\"original-authoring.yml.txt\":{\"bytes\":23875,\"sha256\":\"c9d53a150cb7e64f48c1f6772c5662b153678d70466ade5412811d8b355ed62c\",\"git_blob\":\"67ac518661f73579f4f92bc1678e500c48aecb03\"},\"tools/hia_archive_validated_backref_source_author.py\":{\"bytes\":11098,\"sha256\":\"2bd15d075dfb247522ac7921b2a255dce2853ed9ff006c5c1e8aa6a157e3d7c5\",\"git_blob\":\"f867d3cd3812feae0aa813c20a8a42c6f8afe390\"},\".github/workflows/hia-archive-validated-backref-source-authoring.yml\":{\"bytes\":26678,\"sha256\":\"2a2bb1294bc4046194b6f48fa9dae7a52acd26d7b335905c504a2235eac2e170\",\"git_blob\":\"121e93e863846c1651bac97ab8fb6e16b1313aee\"},\"tests/test_hia_cold_archive_payload.py\":{\"bytes\":16406,\"sha256\":\"569874f660348b3c79afaf1e924a432367e54a1abdb71704e64ddd2ee344dc48\",\"git_blob\":\"1b49b1bfcbd4c9817a8b438f4f6f8667b2efd960\"},\"tests/test_hia_cold_archive_lz_word.py\":{\"bytes\":14202,\"sha256\":\"272ec69e758f8ac21c64d6ac8530d9e04f5bb759c23d4a70c0c4b0b293e6ad63\",\"git_blob\":\"c73daac53c0fd612df61be8aa2facb014f6c35dc\"}}")
START = time.monotonic_ns()
signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError("source-only 60 seconds")))
signal.setitimer(signal.ITIMER_REAL, 60.0)
def require(value, message):
    if not value:
        raise ValueError(message)
def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
def install(name, raw):
    module = types.ModuleType(name)
    module.__file__ = "/virtual/" + name.replace(".", "/") + ".py"
    sys.modules[name] = module
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    return module
def whole_relation(original, current, edits):
    forward = original
    for row in edits:
        require(forward.count(row["old"]) == row["count"], "forward exact occurrence")
        forward = forward.replace(row["old"], row["new"])
    require(forward == current, "whole forward bytes")
    inverse = current
    for row in reversed(edits):
        require(inverse.count(row["new"]) == row["count"], "inverse exact occurrence")
        inverse = inverse.replace(row["new"], row["old"])
    require(inverse == original, "whole inverse bytes")
    return {"groups": len(edits), "forward": True, "inverse": True,
            "before": pin(original.encode()), "after": pin(current.encode())}
def controls(module, original):
    stream = io.StringIO()
    suite = (unittest.TestSuite([module.ArchiveHistoricalComponentProjectionTests(
             "test_bound_inputs_retain_current_bytes_while_component_policy_matches_f3")])
             if original else unittest.defaultTestLoader.loadTestsFromModule(module))
    start = time.monotonic_ns()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    return {"tests_run": result.testsRun, "failures": len(result.failures),
            "errors": len(result.errors), "skipped": len(result.skipped),
            "passed": result.wasSuccessful(), "elapsed_ns": time.monotonic_ns()-start,
            "complete_stderr": stream.getvalue()}
report = {"schema": "hepta.hia.archive-component-projection-controls.v1",
          "passed": False, "native_executions": 0, "provider_calls": 0,
          "file_writes": 0, "network_requests": 0, "old_controls_reexecuted": False,
          "whole_cold_qualified": False, "started_ns": START,
          "source_parent": "a7f57465153a84749ded9855ce8b8f1858851e08"}
try:
    request_raw = sys.stdin.buffer.read(1048577)
    require(len(request_raw) <= 1048576, "complete bounded request")
    report["request"] = pin(request_raw)
    request = json.loads(request_raw)
    require(set(request) == {"sources", "workflow_edits", "runner_edits", "reader_added"},
            "fixed pure source request shape")
    sources = {name: text.encode() for name, text in request["sources"].items()}
    before = {name: pin(raw) for name, raw in sources.items()}
    require(before == EXPECTED, "complete exact public source bytes")
    report["sources_before"] = before
    for name in ("tools", "tests"):
        package = types.ModuleType(name)
        package.__path__ = []
        sys.modules[name] = package
    for stem in ("hia_cold_codec_loops", "hia_cold_archive_payload", "hia_cold_archive_lz_word"):
        install("tools." + stem, sources["tools/" + stem + ".py"])
    current = install("tools.hia_cold_archive_payload_readback",
                      sources["tools/hia_cold_archive_payload_readback.py"])
    original = install("original_component_reader", sources["original-component-reader.py.txt"])
    tests = install("tests.test_hia_cold_archive_component_projection",
                    sources["tests/test_hia_cold_archive_component_projection.py"])
    tests.SOURCE_BYTES = sources
    tests.reader = original
    negative = controls(tests, True)
    report["original_reader_negative_control"] = negative
    require(negative["tests_run"] == 1 and negative["errors"] == 1 and
            negative["failures"] == 0 and "NameError" in negative["complete_stderr"] and
            "specialize_archive_validated_backref" in negative["complete_stderr"],
            "original unchanged reader failed at the expected missing source composition")
    tests.reader = current
    actual = controls(tests, False)
    report["current_component_controls"] = actual
    require(actual["passed"] and actual["tests_run"] == 3 and actual["skipped"] == 0,
            "three strict component controls")
    added = request["reader_added"]
    readback_new = sources["tools/hia_cold_archive_payload_readback.py"].decode()
    require(readback_new.count(added) == 1, "reader one added function")
    restored = readback_new.replace(added, "", 1).replace(
        "    after = policy_source(component_author(inputs[AUTHOR]), inputs)\n",
        "    after = policy_source(inputs[AUTHOR], inputs)\n", 1)
    require(restored.encode() == sources["original-component-reader.py.txt"],
            "reader complete byte inverse")
    report["reader_complete_inverse"] = True
    runner = sources["tools/hia_archive_validated_backref_source_author.py"].decode()
    report["normal_runner_relation"] = whole_relation(
        sources["original-normal-author.py.txt"].decode(), runner, request["runner_edits"])
    node = ast.parse(runner)
    child = next(ast.literal_eval(n.value) for n in node.body
                 if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CHILD" for t in n.targets))
    compile(child, "<unchanged-normal-child>", "exec")
    compile(runner, "<new-normal-author>", "exec")
    workflow = sources[".github/workflows/hia-archive-validated-backref-source-authoring.yml"].decode()
    report["workflow_relation"] = whole_relation(
        sources["original-authoring.yml.txt"].decode(), workflow, request["workflow_edits"])
    lines = workflow.splitlines()
    blocks = []
    i = 0
    while i < len(lines):
        if lines[i].strip() == "python -I -B - <<'PY'":
            i += 1
            body = []
            while i < len(lines) and lines[i].strip() != "PY":
                require(lines[i].startswith("          "), "fixed workflow Python indentation")
                body.append(lines[i][10:])
                i += 1
            require(i < len(lines), "complete embedded Python footer")
            text = "\n".join(body) + "\n"
            compile(text, "<workflow-block-" + str(len(blocks)) + ">", "exec")
            blocks.append(pin(text.encode()))
        i += 1
    require(len(blocks) == 4, "four complete unchanged-boundary Python workflow blocks")
    report["embedded_python_blocks"] = blocks
    old_methods = {}
    for name in ("tests/test_hia_cold_archive_payload.py", "tests/test_hia_cold_archive_lz_word.py"):
        tree = ast.parse(sources[name])
        old_methods[name] = [n.name for n in ast.walk(tree)
                             if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    require(sum(map(len, old_methods.values())) == 30, "thirty original methods retained")
    report["original_thirty_methods_retained"] = old_methods
    report["sources_after"] = {name: pin(raw) for name, raw in sources.items()}
    require(report["sources_after"] == before, "all original inputs unchanged")
    report["passed"] = True
except BaseException as error:
    report["error"] = {"type": type(error).__name__, "message": str(error),
                       "traceback": traceback.format_exc()}
finally:
    signal.setitimer(signal.ITIMER_REAL, 0)
    report["ended_ns"] = time.monotonic_ns()
    report["elapsed_ns"] = report["ended_ns"] - START
    usage = resource.getrusage(resource.RUSAGE_SELF)
    report["usage"] = {"maxrss_kib": usage.ru_maxrss, "user_seconds": usage.ru_utime,
                       "system_seconds": usage.ru_stime}
    report["self_endpoint_excludes_final_serialization_and_exit"] = True
    print(json.dumps(report, sort_keys=True, separators=(",", ":")), flush=True)
sys.exit(0 if report["passed"] else 1)
