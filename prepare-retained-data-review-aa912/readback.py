"""Pure data check of retained prepare graph author on exact public source bytes.
No compiler, native image, product installer, or execution qualification runs.
"""
import ast
import base64
from copy import deepcopy
import gzip
from hashlib import sha1, sha256
import json
from pathlib import Path
import struct
from types import SimpleNamespace

INPUT = Path("/tmp/platform-prepare-graph-38b4-v1/INPUTS.json")
OUTPUT = Path("/workspace/scratch/38b49c2e4241/platform-38b4/PREPARE_GRAPH_RETAINED_READBACK.json")
EXPECTED_INPUT_SHA = "5aa7410e39072c53291957b31b623976018c3ee80d27ff1a491cdcaa7c500802"
def require(ok, why):
    if not ok:
        raise ValueError(why)
def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
def bytes_of(row):
    raw = base64.b64decode(row["content"].replace("\n", "").replace("\r", ""), validate=True) if row["encoding"] == "base64" else row["content"].encode()
    require(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["sha"], "Git blob mismatch")
    return raw
raw = INPUT.read_bytes()
require(sha256(raw).hexdigest() == EXPECTED_INPUT_SHA, "complete input bundle differs")
data = json.loads(raw)
values = {name: bytes_of(data[name]) for name in (
    "metadata_old", "metadata_current", "graph_old", "graph_current",
    "report", "toolchain", "products", "previous")}
require(values["metadata_old"] == values["metadata_current"], "actual current metadata differs")
require(values["graph_old"] == values["graph_current"], "actual current graph differs")
require(sha256(values["graph_current"]).hexdigest() == data["declared_graph_sha"], "actual graph differs from current complete source map")
require(pin(values["report"]) == {"bytes": 139651, "sha256": "53b916a51e35c18a9ffa28a0c160744ed4d75235a84649db1b29bf843bc7c4c8"}, "original compressed report differs")
expanded = gzip.decompress(values["report"])
require(pin(expanded) == {"bytes": 1090999, "sha256": "dd1185210c82b055642523b359b52ffe2126735bf6fa1fe199d3f305504a57dd"}, "original complete report differs")
record = json.loads(expanded)

def literal(source, name):
    nodes = [node for node in ast.parse(source).body
             if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)]
    require(len(nodes) == 1, "ambiguous original literal " + name)
    return ast.literal_eval(nodes[0].value)
previous_source = values["previous"].decode()
previous = SimpleNamespace(CONSTANTS=literal(previous_source, "CONSTANTS"))
namespace = dict(struct=struct, sha256=sha256, json=json, deepcopy=deepcopy, previous=previous)
namespace["METADATA"] = literal(previous_source, "METADATA")
namespace["GRAPH"] = literal(previous_source, "GRAPH")
for name in ("REPORT", "REPORT_PIN", "EXPANDED_PIN", "OBSERVER", "OBSERVER_PIN", "PRODUCT", "PRODUCT_PIN"):
    namespace[name] = literal(values["products"].decode(), name)
functions = []
def select_original_functions(raw, names, filename):
    source = raw.decode()
    nodes = {node.name: node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)}
    for name in names:
        require(name in nodes, "original function missing " + name)
        text = ast.get_source_segment(source, nodes[name])
        functions.append({"source": filename, "name": name, **pin(text.encode())})
        exec(compile(text, filename, "exec", dont_inherit=True), namespace)
select_original_functions(values["toolchain"], ("parse_graph", "encode_graph"), "tools/hia_native_toolchain_binding.py")
select_original_functions(values["products"], (
    "require", "pin", "canonical", "metadata_value", "metadata_predecessor",
    "literal_changes", "transform_graph"), "tools/hia_prepare_compiler_release_successor.py")
metadata = values["metadata_current"]
graph = values["graph_current"]
old_metadata = namespace["metadata_predecessor"](metadata, record)
require(pin(old_metadata) == previous.CONSTANTS["after"][namespace["METADATA"]], "metadata intermediate is not original first admission")
require(namespace["canonical"](namespace["metadata_value"](old_metadata, record)) == metadata, "complete original metadata author differs")
old_graph = namespace["transform_graph"](graph, record, metadata, inverse=True)
require(pin(old_graph) == previous.CONSTANTS["after"][namespace["GRAPH"]], "graph intermediate is not original first admission")
replayed = namespace["transform_graph"](old_graph, record, metadata)
require(replayed == graph, "complete original graph author does not reproduce actual current graph")
publications, nodes = namespace["parse_graph"](graph)
edits = namespace["literal_changes"](record, metadata)
report = {
    "schema": "hepta.audit.retained-prepare-graph-actual-source-readback.v1",
    "passed": True,
    "old_source_commit": data["old_commit"],
    "current_source_commit": data["current_commit"],
    "input_bundle": pin(raw),
    "actual_metadata_equal_between_sources": True,
    "actual_graph_equal_between_sources": True,
    "current_complete_source_map_graph_sha_matches": True,
    "current_metadata": pin(metadata),
    "current_graph": pin(graph),
    "first_admission_metadata": pin(old_metadata),
    "first_admission_graph": pin(old_graph),
    "original_report_compressed": pin(values["report"]),
    "original_report_expanded": pin(expanded),
    "metadata_exact_inverse_and_forward": True,
    "graph_exact_inverse_and_forward": True,
    "graph_nodes": len(nodes),
    "graph_comparisons": sum(node[0] == 8 for node in nodes),
    "graph_publications": publications,
    "complete_literal_changes": len(edits),
    "source_files": {name: {**pin(values[name]), "git_blob": data[name]["sha"]} for name in values},
    "original_functions": functions,
    "selected_product_forward_requires_new_edge_for_these_bytes": False,
    "physical_capture_unchanged_by_this_review": True,
    "native_executed": False,
    "whole_installed_rebuild_qualified": False,
    "current_1913_full_product_qualified": False,
    "scope": "Only the two actual prepare metadata/graph buffers, exact original pinned report, and unmodified original pure data author functions. This is not whole ordinary factory or native execution qualification.",
}
out = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
with OUTPUT.open("xb") as f:
    f.write(out)
print(out.decode(), end="")
print(json.dumps({"report_path": str(OUTPUT), **pin(out)}))
