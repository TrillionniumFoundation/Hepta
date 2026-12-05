"""Read-only syntax/whole-inverse check for the A5 author candidate."""
import ast
from hashlib import sha1, sha256
import difflib
import json
from pathlib import Path
import re
import time

root = Path(__file__).resolve().parent
started = time.monotonic_ns()
def read(path):
    return (root / path).read_bytes()
def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
def require(value, message):
    if not value:
        raise ValueError(message)
sources = {str(p.relative_to(root)): p.read_bytes() for p in (root / "source").rglob("*") if p.is_file()}
before = {p: pin(raw) for p, raw in sources.items()}
parsed = []
for name, raw in sources.items():
    if name.endswith(".py"):
        compile(raw, name, "exec", ast.PyCF_ONLY_AST)
        parsed.append(name)
workflow = sources["source/.github/workflows/hia-archive-reverse-fingerprint-source-authoring.yml"].decode()
lines = workflow.splitlines()
blocks = []
i = 0
while i < len(lines):
    if "<<'PY'" in lines[i]:
        indentation = len(lines[i]) - len(lines[i].lstrip())
        i += 1
        body = []
        while i < len(lines) and lines[i] != " " * indentation + "PY":
            require(lines[i].startswith(" " * indentation) or not lines[i], "embedded Python indentation")
            body.append(lines[i][indentation:])
            i += 1
        require(i < len(lines), "complete embedded Python delimiter")
        text = "\n".join(body) + "\n"
        compile(text, "<original-workflow-python-" + str(len(blocks)) + ">", "exec", ast.PyCF_ONLY_AST)
        blocks.append(pin(text.encode()))
    i += 1
require(len(blocks) == 4, "four original workflow Python blocks")
for item in ("timeout-minutes: 20", "len(seeds['invocations']) == 53",
             "prep['source_count'] == 1910", "prep['phase_count'] == 60",
             "prep['qualification_nodes'] == 479882", "len(new_files) == len(old_files) == 1909"):
    require(item in workflow, "retained original author constraint: " + item)
current = sources["source/tools/generate_hia_cold_master_archive.py"].decode()
original = read("original/author.py").decode()
added = "from tools.hia_cold_archive_reverse_fingerprint import specialize_archive_reverse_fingerprint\n"
old_return = " return specialize_archive_validated_backref(specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True)))))"
new_return = " return specialize_archive_reverse_fingerprint(specialize_archive_validated_backref(specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True))))))"
require(current.count(added) == current.count(new_return) == 1, "normal author two hunks")
require(current.replace(added, "", 1).replace(new_return, old_return, 1) == original, "normal author whole inverse")
imp = "from tools.hia_cold_archive_reverse_fingerprint import validated_component_author\n"
helper = sources["source/tools/hia_cold_archive_payload_readback.py"].decode()
require(helper.replace(imp, "", 1).replace("    raw = validated_component_author(raw)\n", "", 1)
        == read("original/readback.py").decode(), "complete readback helper inverse")
tests = sources["source/tests/test_hia_cold_archive_validated_backref.py"].decode()
require(tests.replace(imp, "", 1).replace(
    "    new_author = validated_component_author(inputs[AUTHOR]).decode()\n",
    "    new_author = inputs[AUTHOR].decode()\n", 1)
        == read("original/validated_test.py").decode(), "complete historical A4 test inverse")
old_tree, new_tree = ast.parse(read("original/validated_test.py")), ast.parse(tests)
methods = lambda tree: {n.name: ast.dump(n) for n in ast.walk(tree)
                       if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")}
require(methods(old_tree) == methods(new_tree) and len(methods(old_tree)) == 18,
        "all original eighteen test bodies exact")
projection = sources["source/tests/test_hia_cold_archive_component_projection.py"].decode()
require(projection.replace("b35dce6243cf5819d0f5578090e6ce4f469e5c0a",
                           "0c5b5e3f3da1130d899061bd3070be40bdf36930", 1)
        == read("original/projection_test.py").decode(), "projection only current OID")
runner = sources["source/tools/hia_archive_reverse_fingerprint_source_author.py"].decode()
require('qualification_seconds=120, cleanup_seconds=3' in runner,
        "original author owner 120+3")
tree = ast.parse(runner)
oids = next(ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SOURCE_OIDS" for t in n.targets))
checked = {}
for name, expected in oids.items():
    key = "source/" + name
    if key in sources:
        require(pin(sources[key])["git_blob"] == expected, "exact author source OID " + name)
        checked[name] = expected
require(set(checked) == {
    "tools/hia_cold_archive_reverse_fingerprint.py",
    "tests/test_hia_cold_archive_reverse_fingerprint.py",
    "tests/fixtures/hia_cold_archive_reverse_fingerprint_original.py.txt",
    "tools/generate_hia_cold_master_archive.py",
    "tools/hia_cold_archive_payload_readback.py",
    "tests/test_hia_cold_archive_validated_backref.py",
    "tests/test_hia_cold_archive_component_projection.py",
}, "all seven locally authored/fixture explicitly pinned inputs")
deltas = {
    "normal_author": ("original/author.py", "source/tools/generate_hia_cold_master_archive.py"),
    "normal_runner": ("original/runner.py", "source/tools/hia_archive_reverse_fingerprint_source_author.py"),
    "workflow": ("original/workflow.yml", "source/.github/workflows/hia-archive-reverse-fingerprint-source-authoring.yml"),
    "component_readback": ("original/readback.py", "source/tools/hia_cold_archive_payload_readback.py"),
    "historical_tests": ("original/validated_test.py", "source/tests/test_hia_cold_archive_validated_backref.py"),
    "historical_projection": ("original/projection_test.py", "source/tests/test_hia_cold_archive_component_projection.py"),
}
patch = ""
for label, (old, new) in deltas.items():
    patch += "".join(difflib.unified_diff(read(old).decode().splitlines(True),
        read(new).decode().splitlines(True), fromfile=old, tofile=new))
(root / "SOURCE.patch").write_text(patch)
after = {p: pin(read(p)) for p in sources}
require(before == after, "complete local source bytes before/after stable")
report = {"schema": "hepta.a5-source-author-static-relations.v1", "passed": True,
    "source_before": before, "source_after": after, "python_files_parsed": parsed,
    "embedded_workflow_python": blocks, "normal_author_whole_inverse": True,
    "original_eighteen_test_bodies_unchanged": True,
    "readback_and_projection_whole_inverse": True, "explicit_runner_inputs_checked": checked,
    "patch": pin(patch.encode()), "started_ns": started, "ended_ns": time.monotonic_ns(),
    "normal_author_executed": False, "native_executions": 0, "provider_calls": 0,
    "whole_cold_qualified": False}
(root / "SOURCE-RELATION.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
print(json.dumps({"passed": True, "source_files": len(sources), "embedded_python": len(blocks),
                  "patch": report["patch"], "whole_cold_qualified": False}))
