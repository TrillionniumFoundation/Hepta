"""Verify the retained app receipts. Optional private inputs replay the whole APK check."""
import argparse
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import BINDING, SOURCES, need, sha
from device import parse, validate

BUILD = "bb0f13d4f9d05ef5b443f156c65932c2b8fd3aa8711bb6f695f6377b424d5352"
REPORT = "b7036da034fe03ac83675752cd1f6a6f93ce5087e39151645fbd9ef4100b4cad"


def manifest(raw):
    root = ElementTree.fromstring(raw)
    ns = "{http://schemas.android.com/apk/res/android}"
    need(root.get("package") == "org.hepta.partition.run_ID" and
         [c.tag for c in root] == ["uses-sdk", "application", "instrumentation"], "closed package")
    app = root.find("application")
    need(app.get(ns+"testOnly") == "true" and app.get(ns+"allowBackup") == "false"
         and app.get(ns+"debuggable") == "false" and
         [c.tag for c in app] == ["activity", "service"] and
         all(c.get(ns+"exported") == "false" and not len(c) for c in app) and
         root.find("instrumentation").get(ns+"targetPackage") == root.get("package"),
         "test-only private components")


def verify(build, report, binding, runs):
    manifest((HERE / "AndroidManifest.xml").read_bytes())
    need(build["sources"] == {name: sha((HERE / name).read_bytes()) for name in SOURCES}
         and report["driver_sha256"] == sha((HERE / "device.py").read_bytes()), "source hashes")
    need(build["signature_schemes"] == [2, 3] and build["requested_permissions"] == [] and
         build["signing_key_removed"] is True and build["binding_sha256"] == BINDING, "signed package")
    old = (HERE.parent / "hia_v9_arm64/results.json").read_bytes()
    original = (HERE.parent / "hia_native_partition/records.json").read_bytes()
    need(sha(old) == binding["prior_sha256"] and sha(original) == binding["files"]["records.json"],
         "frozen references")
    standalone, records = json.loads(old), json.loads(original)
    need(standalone["build"]["images"]["planner"] == binding["image"] and
         binding["files"]["planner.o"] == binding["image"]["object_sha256"] and
         binding["image"]["text_bytes"] == 78156 and len(binding["image"]["calls"]) == 18,
         "same directly emitted HIA object")
    need(binding["roster"] == sorted(records, key=lambda x: -records[x]["bytes"]) and len(records) == 62
         and binding["roster"][0] == "agent_response_schema" and
         binding["request_bytes"] == 8210223 == 4+sum(5+r["bytes"] for r in records.values()) and
         sum(24+40*r["functions"]+r["functions"]**2 for r in records.values()) == 200888,
         "full real workload")
    need(build["members"]["assets/requests.bin"] == binding["inputs_sha256"] and
         build["members"]["assets/answers.bin"] == binding["files"]["answers.bin"], "signed assets")
    need(report["schema"] == "hepta.hia.partition.android.v1" and report["status"] == "PASS" and
         report["apk_sha256"] == build["apk_sha256"] and report["package_sha256"] == build["package_sha256"]
         and report["build_sha256"] == BUILD and report["adb_sha256"] == standalone["tools"]["adb"]
         and report["api"] == 36 and report["abi"] == "arm64-v8a" and
         all(report[key] is True for key in ("installation_checked", "package_removed", "staging_removed")),
         "installation and cleanup")
    need(len(runs) == len(report["runs"]) == 2, "two runs")
    for trial, raw in enumerate(runs, 1):
        result = report["runs"][trial-1]
        expected = parse(raw, trial, build)
        need(all(result[k] == v for k, v in expected.items()) and
             result["instrumentation_wall_ns"] > result["initial_ns"]+result["warm_ns"], "full phase timings")


def audit(apk=None, inputs=None):
    br, rr, binding = [(HERE / f).read_bytes() for f in ("build.json", "receipt.json", "binding.json")]
    need((sha(br), sha(rr), sha(binding)) == (BUILD, REPORT, BINDING), "retained digests")
    runs = [(HERE / f"trial-{i}.txt").read_text() for i in (1, 2)]
    verify(json.loads(br), json.loads(rr), json.loads(binding), runs)
    need((apk is None) == (inputs is None), "provide both --apk and --inputs")
    if apk:
        validate(apk.read_bytes(), inputs, br, BUILD)
        print("Verified all APK members, 62 inputs and answers, and 78156 linked HIA bytes.")
    print("Verified two app processes, four full passes, two activity samples and cleanup.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("apk", "inputs"):
        p.add_argument("--"+key, type=Path)
    args = p.parse_args()
    audit(args.apk, args.inputs)
