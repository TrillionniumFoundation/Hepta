"""Read-only corroboration of published HIA classic cold evidence and catalog.
No repository programs, generated machine code, or services are executed.
Inputs: exact public Git checkouts of Hepta #2001 and Runtime #727.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_bytes())

def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()

def require(condition, label):
    if not condition:
        raise ValueError(label)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hepta", type=Path)
    parser.add_argument("runtime", type=Path)
    args = parser.parse_args()
    h, r = args.hepta.resolve(), args.runtime.resolve()
    expected = ((h, "3cec8de9a2a3f1245afde5c08ab95dbc131afeda"),
                (r, "16c29435cf2d38531b957485df17981f4264b716"))
    for path, head in expected:
        require(git(path, "rev-parse", "HEAD") == head, "wrong checkout")
        require(not git(path, "status", "--porcelain"), "dirty checkout")
    e = h / "evidence/hia_wave12-current-original-cold-20261224"
    report = load(e / "REPORT.json")
    index = load(e / "original-nested.json.gz.parts.json")
    parts = []
    for row in index["parts"]:
        require(Path(row["name"]).name == row["name"], "part name")
        part = (e / row["name"]).read_bytes()
        require(len(part) == row["bytes"] and sha(part) == row["sha256"], "part")
        parts.append(part)
    compressed = b"".join(parts)
    require(len(compressed) == index["complete_bytes"] and sha(compressed) == index["complete_sha256"], "assembled gzip")
    nested_bytes = gzip.decompress(compressed)
    outer_bytes = gzip.decompress((e / "original-outer.json.gz").read_bytes())
    require(sha(nested_bytes) == index["original_uncompressed_sha256"] == report["original_nested_sha256"], "nested digest")
    require(sha(outer_bytes) == report["original_outer_sha256"], "outer digest")
    n, o = json.loads(nested_bytes), json.loads(outer_bytes)
    require(o["nested_report_sha256"] == sha(nested_bytes), "nested join")
    require(n["source_manifest"] == o["source_manifest"], "manifest join")
    manifest = o["source_manifest"]
    total = 0
    for name, digest in manifest.items():
        file = (h / name).resolve()
        require(file.is_relative_to(h) and file.is_file(), "source member")
        data = file.read_bytes()
        require(sha(data) == digest, "source digest")
        total += len(data)
    require(len(manifest) == report["full_source_members"], "source member count")
    require(all(x is True for x in o["checks"].values()) and len(o["checks"]) == report["outer_checks_passed"], "outer checks")
    require(all(x is True for x in n["checks"].values()) and len(n["checks"]) == report["nested_checks_passed"], "nested checks")
    require(o["status"] == "COLD_SELFHOST_REPLAY_PASS" and n["status"] == "SELF_HOSTED_FIXED_CORE_PASS", "cold status")
    require(o["wall_elapsed_ns"] == report["actual_wall_elapsed_ns"] < o["qualification_wall_limit_seconds"] * 10**9, "original deadline")
    require(o["qualification_wall_limit_seconds"] == 180 and o["cleanup_wall_limit_seconds"] == 3, "original budgets")
    require(len(o["generation_sha256"]) == 3 and len(set(o["generation_sha256"])) == 1, "classic fixed point")
    require(len(o["modified_generation_sha256"]) == 3 and o["modified_generation_sha256"][1] == o["modified_generation_sha256"][2], "modified fixed point")
    independent = load(e / "independent-readback.json")
    require(sha((e / "phase-index.json").read_bytes()) == independent["phase_index_sha256"], "phase index")
    require(n["claims"]["whole_HIA_language_self_hosted"] is False and n["claims"]["compiler_correctness_formally_proved"] is False and report["full_native_delivery_qualified"] is False, "nonclaims")
    registry = load(h / "docs/HIA_LANGUAGE_REGISTRY.json")
    hc = (h / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
    rc = (r / "src/mcp/hia_tool_catalog.json").read_bytes()
    require(hc == rc and sha(hc) == registry["mcp"]["catalog_sha256"], "catalog identity")
    names = registry["mcp"]["tool_names"]
    require(len(names) == len(set(names)) == len(json.loads(hc)["tools"]) == 12, "catalog names")
    profiles = registry["build_profiles"]
    selected = ("native", "aarch64-direct", "android-arm64-scalar-module-object-hosted",
                "macos-arm64-scalar-module-object-hosted")
    common = sorted(set.intersection(*(set(profiles[k]["opcodes"]) for k in selected)))
    mobile = sorted(set(profiles[selected[2]]["scalar_types"]) & set(profiles[selected[3]]["scalar_types"]))
    output = {
        "scope": "independent byte and report consistency readback; not reexecution or proof certification",
        "hepta_head": expected[0][1], "runtime_head": expected[1][1],
        "cold": {"source_commit": report["source_head"], "parts_verified": len(parts), "source_members_verified": len(manifest),
                 "source_bytes_verified": total, "outer_checks_true": len(o["checks"]), "nested_checks_true": len(n["checks"]),
                 "wall_elapsed_ns": o["wall_elapsed_ns"], "deadline_seconds": o["qualification_wall_limit_seconds"],
                 "target": n["target"]["triple"], "classic_fixed_point": True, "modified_fixed_point": True,
                 "whole_language_self_hosted": False, "whole_native_delivery_qualified": False,
                 "compiler_correctness_formally_proved": False},
        "catalog": {"bytes": len(hc), "sha256": sha(hc), "tool_count": len(names), "exact_cross_repository_match": True,
                    "registered_live_mcp_verified": False},
        "registry": {"profile_count": len(profiles), "instruction_count": len(registry["versions"]["instruction_catalog"]["instructions"]),
                     "profiles": {k: {"producer": v["producer"], "target": v["target"], "native_execution_qualified": v["native_execution_qualified"], "whole_native_delivery_qualified": v["whole_native_delivery_qualified"]} for k, v in sorted(profiles.items())},
                     "four_profile_common_declared_opcodes": common, "mobile_common_declared_types": mobile,
                     "intersection_is_execution_guarantee": False, "canonical_header": registry["grammar"]["canonical_header"],
                     "accepted_headers": registry["grammar"]["accepted_headers"]}
    }
    print(json.dumps(output, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
