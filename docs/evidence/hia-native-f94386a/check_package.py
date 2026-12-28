"""Join the 64-role author contract, classic products and three native MCP images."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DRIVER = ROOT / "experiments/hia_mcp_native_rebuild" / "build.py"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def verify(record):
    previous = json.loads((HERE / "roles.json").read_bytes())
    inputs = json.loads((ROOT / "experiments/hia_native_partition/original.json").read_bytes())
    origins = {v["path"]: v for v in previous["cases"]}
    compiled = json.loads((HERE / "modular.json").read_bytes())["consumers"]
    admit = record["admission"]
    check(record["source_commit"] == previous["head"] and record["source_tree"] == previous["tree"]
          and record["builder_sha256"] == sha256(DRIVER.read_bytes()).hexdigest(), "source identity")
    check(admit["all_62_complete_sources_admitted"] is True and admit["target_services_executed"] is False
          and admit["whole_product_native_complete"] is False and admit["full_cold_qualification_passed"] is False,
          "assembly scope")
    check(record["consumer_native_calls"] == 620 and record["bridge_native_calls"] == 1550
          and record["packaging_native_calls"] == admit["complete_native_call_count"] == 35,
          "native call counts")
    rows = record["sources"]
    check(len(rows) == 62 and set(rows) == set(origins), "complete domain")
    roles = {}
    for name, row in rows.items():
        old = origins[name]
        original = inputs[Path(name).stem]
        check(original["report"] == row["consumer_sha256"] and original["source"] == row["source_sha256"],
              "reported workspace source " + name)
        check(row["source_sha256"] == old["source_sha256"] == sha256((ROOT / name).read_bytes()).hexdigest()
              and row["roles"] == sorted(old["roles"]), "source drift " + name)
        for role in row["roles"]:
            check(role not in roles, "duplicate role")
            roles[role] = name
        if name in compiled:
            check(row["compiler_image_sha256"] == compiled[name]["linked_image_sha256"], "previous G3 mismatch")
        for k in ("consumer_sha256", "bridge_sha256", "compiler_image_sha256", "classic_sha256"):
            check(len(bytes.fromhex(row[k])) == 32, "missing digest")
    check(len(roles) == 64 and {k for k, o in origins.items() if not o["match"]} <= set(compiled),
          "supplementary modular inputs")
    check(set(record["families"]) == set(admit["products"]) == {"bridge", "audit", "service"}, "family set")
    used = set()
    for family, count in (("bridge", 4), ("audit", 27), ("service", 4)):
        product = record["families"][family]
        admitted = admit["products"][family]
        packer = family + ":packer"
        used.add(packer)
        check(product["complete_native_call_count"] == count and product["packer_source"] == roles[packer]
              and product["packer_image_sha256"] == rows[roles[packer]]["classic_sha256"]
              and product["bytes"] == admitted["bytes"] and product["sha256"] == admitted["sha256"],
              "packer result " + family)
        check(len(product["roles"]) == len(product["parts"])
              and set(product["roles"]) == set(product["parts"]), "family membership")
        for role, part in product["parts"].items():
            if family == "service" and role in ("bridge", "audit"):
                check(part == admit["products"][role], "embedded ELF")
                continue
            key = family + ":" + role
            used.add(key)
            module = rows[roles[key]]
            check(part == {"bytes": module["classic_bytes"], "sha256": module["classic_sha256"]},
                  "classic payload " + key)
    check(used == set(roles), "unused input")


def verify_discovery(doc):
    root = DRIVER.parent
    source = json.loads((HERE / "discovery.json").read_bytes())
    check(sha256((HERE / "package.json").read_bytes()).hexdigest() == source["admission_sha256"] ==
          "bc4ce2574a3ffd38cf70c7e7082f54b9a0e10ee50cd68443c7e3ebf2546f2d45" and
          sha256((HERE / "discovery.json").read_bytes()).hexdigest() ==
          "fbbb0d446dd19f284f246890a066c156c46075750967689c38c5c34f0db886e9" and
          source["driver"] == sha256((root / "discovery.py").read_bytes()).hexdigest(), "replay pins")
    check(source["service"] == doc["admission"]["products"]["service"]["sha256"]
          and source["version"] == "2025-06-18" and len(set(source["tools"])) == len(source["tools"]) == 15
          and source["tools"][-3:] == ["request_history", "request_archive", "usage_stats"], "service")
    rows = source["observations"]
    check([r["case"] for r in rows] ==
          ["no-args", "config-pin", "manifest-pin", "discover", "restart", "readbacks", "reopen"], "cases")
    for i, row in enumerate(rows):
        valid = int(i >= 3)
        check(row["execs"] == valid + 1 and row["native_audit"] == valid
              and row["stderr_bytes"] == row["connects"] == 0
              and row["returncode"] == (0 if valid else 65)
              and row["bytes"] == (0 if not valid else 158854 if i < 5 else 160292), "launch")
    for left, right in ((3, 4), (5, 6)):
        check(all(rows[left][key] == rows[right][key] for key in ("request_sha256", "sha256")), "reopen")


if __name__ == "__main__":
    doc = json.loads((HERE / "package.json").read_bytes())
    verify(doc)
    verify_discovery(doc)
    for fields in (("admission", "whole_product_native_complete"), ("admission", "target_services_executed"),
                   ("families", "bridge", "complete_native_call_count"), ("families", "audit", "packer_source"),
                   ("families", "service", "parts", "bridge", "bytes"),
                   ("families", "service", "parts", "audit", "sha256"),
                   ("sources", next(iter(doc["sources"])), "classic_sha256")):
        invalid = deepcopy(doc)
        row = invalid
        for name in fields[:-1]:
            row = row[name]
        row[fields[-1]] = True if fields[0] == "admission" else "01" * 32
        try:
            verify(invalid)
        except ValueError:
            continue
        raise ValueError("accepted changed record " + str(fields))
    print("62 full programs, 64 role bindings, 2,205 native calls and three images, discovery and readbacks agree.")
