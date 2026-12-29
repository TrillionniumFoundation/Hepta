"""Read-only map of the two explicit MCP packages and selected bootstrap authors.

No project import, generator execution, native invocation or qualification.
Paths in the report are relative to their corresponding repository.
"""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

CONTRACT = "docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json"
RUNTIME = "hia/native/public_hia_service_current_sources.json"
BOOT = "examples/hia_bootstrap/"
BINUTILS = {"as", "nm", "objdump", "objcopy"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()


def relative(name):
    path = Path(name)
    require(not path.is_absolute() and ".." not in path.parts and path.as_posix() == name,
            "relative package member required")
    return path


def verify_members(root, contract):
    require(contract["source_file_count"] == len(contract["files"]), "member count changed")
    for key, entry in contract["files"].items():
        path = root / relative(key)
        raw = path.read_bytes()
        require(len(raw) == entry["bytes"] and digest(raw) == entry["sha256"]
                and path.stat().st_mode & 0o777 == entry["mode"], "member differs: " + key)


def literal(tree, name):
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name):
            return ast.literal_eval(node.value)
    raise ValueError("missing literal: " + name)


def shape(raw):
    header = raw.splitlines()[0].split()
    require(len(header) == 3 and header[0] == b"hia-asm.v1", "unexpected assembly header")
    blocks = raw.count(b"\nblock ")
    terms = len(re.findall(rb"^  (?:ret\(|branch |jump |trap\b)", raw, re.M))
    require(terms == blocks and blocks > 0, "review block terminator syntax")
    return {"schema": header[1].decode().split(".")[-1],
            "functions": raw.count(b"\nfn "), "blocks": blocks,
            "operations": raw.count(b"\n  ") - terms}


def route(module, function="document"):
    return f"tools/generate_hia_{module}.py:{function}"


def mcp_routes(root, contract):
    domain = contract["author_closure"]
    tree = ast.parse((root / domain["entry"]).read_bytes())
    roles = literal(tree, "ROLE_PATHS")
    require(roles == domain["roles"] and len(roles) == domain["canonical_role_count"]
            and len(set(roles.values())) == domain["canonical_unique_sources"]
            and set(literal(tree, "SOURCE_FILES")) == set(contract["files"]),
            "author role or member declaration differs")
    function = next(x for x in tree.body if isinstance(x, ast.FunctionDef)
                    and x.name == domain["function"])
    # Read explicit renderers from the admitted Python AST. Resolve dynamic
    # source() imports from each family's declared component names.
    renderers, = [ast.literal_eval(node.iter) for node in function.body
                  if isinstance(node, ast.For) and ast.unparse(node.target) == "(name, author)"]
    result = {name: [route(author, "render")] for name, author in renderers}
    for family in ("mcp_service", "mcp_job_bridge", "mcp_request_audit"):
        tree = ast.parse((root / route(family).split(":")[0]).read_bytes())
        names = literal(tree, "COMPONENTS")
        lower = route("mcp_service" if family == "mcp_request_audit" else family)
        if family == "mcp_request_audit":
            names += ("index_tree",)
        for name in names:
            stem = family + "_" + name
            result[stem] = [route(stem, "source"), lower]
        decoder = [route("mcp_json_decode", "source_program")]
        if family == "mcp_job_bridge":
            decoder.append(route(family, "json_source"))
        result[family + "_json"] = [*decoder, lower]
        result[family + "_packer"] = [route(family, "packer_source"), lower]
    result.update({
        "mcp_input_diagnostic": [route("mcp_input_diagnostic", "source_program"), route("mcp_service")],
        "worker_config_json": [route("worker_config_json", "source_program"), route("worker_config_json")],
        "agent_response_schema": [route("agent_schema")],
        "sha256_stream": [route("sha256_stream")],
        "mcp_service_http_session": [route("mcp_service_session", "render")],
    })
    actual = {BOOT + name + ".hepta" for name in result}
    require(actual == set(roles.values()) | set(domain["supplemental_sources"])
            == {k for k in contract["files"] if k.endswith(".hepta")},
            "unmapped author or additional source")
    return result


def bootstrap_routes():
    usual = ("selfhost json_decode json_canonical json_preflight assembly_renderer "
             "assembly_core_frontend assembly_v2_frontend core_json_frontend core_admission "
             "machine_plan machine_encoding machine_instructions machine_state "
             "arm64_encoding arm64_object_container arm64_scalar_packet "
             "scalar_leaf_native scalar_leaf_immediates_native")
    result = {name: [route(name)] for name in usual.split()}
    for name in ("core_json_cli", "core_admission_cli", "native_filter", "native_observer"):
        result[name + "_packer"] = [route(name)]
    for suffix in ("table", "core", "bundle_packer"):
        result["selfhost_keyword_" + suffix] = [route("selfhost_keyword_modules")]
    for name in ("core_json_build", "leaf_build", "source_build_bootstrap"):
        result[name] = [route(name, "generate")]
    for name in ("policy", "packer"):
        result["source_build_" + name] = [route("source_build", name + "_source")]
    result["components"] = [route("bootstrap_components", "component_document")]
    result["arm64_scalar_lowering"] = []  # docs/HIA_ARM64_NATIVE_SCALAR_LOWERING.md
    return result


def authors(root, routes, limits, pins):
    rows, tools = {}, {}
    for name, entries in sorted(routes.items()):
        source = BOOT + name + ".hepta"
        body = (root / source).read_bytes()
        row = shape(body)
        direct = {}
        for entry in entries:
            filename, function = entry.split(":")
            if filename not in tools:
                raw = (root / filename).read_bytes()
                require(pins[filename] == digest(raw), "author outside the bound bytes: " + filename)
                tree = ast.parse(raw)
                functions = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
                programs = {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant)
                            and isinstance(node.value, str) and node.value in BINUTILS}
                tools[filename] = functions, digest(raw), programs
            functions, fingerprint, programs = tools[filename]
            require(function in functions, "missing direct author " + entry)
            direct[filename] = fingerprint
            if function == "packer_source" and programs == BINUTILS:
                row["template_tools"] = sorted(programs)
        if source in pins:
            require(pins[source] == digest(body), "source contract drift: " + source)
        row.update(author=entries, direct_author_sha256=digest(encoded(direct)) if direct else None,
                   assembly_sha256=digest(body), in_selfhost_source_contract=source in pins,
                   above_limits=[k for k, value in limits.items() if row[k] > value])
        rows[name] = row
    return rows


def unit_families(root, pins):
    families = {}
    for family in ("core_lowering", "core_emitter", "byte_wrapper", "machine_object",
                   "execution_observation"):
        abi = "docs/HIA_" + family.upper() + "_ABI.json"
        units = json.loads((root / abi).read_bytes())["units"]
        outputs = [BOOT + name + ".hepta" for name in [family + "_pool", *units]]
        require(len(outputs) == len(set(outputs))
                and set(outputs) == {p.relative_to(root).as_posix()
                                    for p in (root / BOOT).glob(family + "_*.hepta")},
                "ABI and unit files differ: " + family)
        author = route(family, "write")
        inputs = [author.split(":")[0], f"tools/hia_{family}_policy.py",
                  f"tools/hia_{family}_ir.py", abi]
        for name in inputs + outputs:
            require(pins[name] == digest((root / name).read_bytes()), "unit input differs: " + name)
        families[family] = {"author": author, "policy": inputs[1], "lowering": inputs[2],
                            "abi": abi, "units": len(units), "literal_pools": 1,
                            "inputs_sha256": digest(encoded({k: pins[k] for k in inputs})),
                            "outputs_sha256": digest(encoded({k: pins[k] for k in outputs}))}
    return families


def sealed_inputs(binding, root, current):
    adapter = "tools/generate_hia_mcp_service_sealed_config.py"
    source = BOOT + "mcp_service_sealed_config_bootstrap_v1.hepta"
    proof = json.loads((root / "docs/HIA_MCP_SEALED_CONFIG_BOOTSTRAP_V1.json").read_bytes())
    tree = ast.parse((root / adapter).read_bytes())
    pins = {k: {"bytes": n, "sha256": sha} for k, (n, sha) in literal(tree, "PINS").items()}
    require(proof["inputs"] == pins and proof["base_source"] == literal(tree, "BASE_SOURCE")
            == binding["reviewed_source"], "sealed configuration inputs changed")
    for name, row in [(adapter, proof["author"]), (source, proof["source"]), *pins.items()]:
        actual = binding["files"][name]
        require(row == {k: actual[k] for k in ("bytes", "sha256")}, "sealed pin differs: " + name)
    return {
        "input_count": len(pins),
        "mismatches_with_current_hepta": sorted(
            k for k, pin in pins.items() if current.get(k, {}).get("sha256") != pin["sha256"]),
        "public_worker_dispatch_qualified": proof["public_worker_dispatch_qualified"],
        "whole_cold_qualified": proof["whole_cold_qualified"],
    }


def catalog_relation(hepta, frozen):
    """Check whether only eight little-endian literals changed in the service bootstrap."""
    catalog = "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
    module = BOOT + "mcp_service_bootstrap.hepta"
    current, retained = [(root / module).read_bytes() for root in (hepta, frozen)]
    pins = [digest((root / catalog).read_bytes()).encode() for root in (hepta, frozen)]
    literal = re.compile(rb'(?<=:u64 = const\(\) \{"value":)[0-9]+(?=\})')
    replacements = {}
    for offset in range(0, 64, 8):
        target, old = [str(int.from_bytes(pin[offset:offset + 8], "little")).encode()
                       for pin in pins]
        replacements[old] = target
    observed = Counter(m.group() for m in literal.finditer(retained))
    if len(replacements) != 8 or any(observed[old] != 1 for old in replacements):
        return False
    replay = literal.sub(lambda m: replacements.get(m.group(), m.group()), retained)
    return current == replay


def counterpart(root, hepta, original):
    raw = (root / RUNTIME).read_bytes()
    binding = json.loads(raw)
    old_root = root / "hia" / relative(binding["retained_prefix"])
    verify_members(old_root, binding)
    retained = (old_root / CONTRACT).read_bytes()
    require(binding["current_author_contract"] == {
        "path": CONTRACT, "bytes": len(retained), "sha256": digest(retained)},
        "retained contract differs")
    old = json.loads(retained)
    verify_members(old_root, old)
    adapters = set(binding["runtime_adapters"])
    require(set(binding["files"]) == set(old["files"]) | {CONTRACT} | adapters
            and adapters == set(original["external_runtime_adapters"])
            and old["author_closure"] == binding["author_closure"], "Runtime binding differs")
    left, right = original["files"], old["files"]
    common = sorted(set(left) & set(right))
    changed = [x for x in common if left[x]["sha256"] != right[x]["sha256"]]
    return {
        "commit": subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"],
                                          text=True).strip(),
        "binding_sha256": digest(raw), "reviewed_hepta": binding["reviewed_source"],
        "retained_contract_sha256": digest(retained), "bound_files": len(binding["files"]),
        "retained_members": len(right), "external_adapters": sorted(adapters),
        "sealed_configuration": sealed_inputs(binding, old_root, left),
        "service_bootstrap_matches_after_catalog_literal_substitution": catalog_relation(hepta, old_root),
        "same_role_map": old["author_closure"]["roles"] == original["author_closure"]["roles"],
        "same_member_bytes": len(common) - len(changed), "changed": changed,
        "only_hepta": sorted(set(left) - set(right)), "only_retained": sorted(set(right) - set(left)),
        "changed_assembly": {key: {"hepta": shape((hepta / key).read_bytes()),
                                  "retained": shape((old_root / key).read_bytes())}
                             for key in changed if key.endswith(".hepta")},
    }


def inventory(root, pins):
    generators = {p.relative_to(root).as_posix()
                  for p in (root / "tools").rglob("generate_hia_*.py")}
    bootstrap = {p.relative_to(root).as_posix()
                 for p in (root / BOOT).rglob("*.hepta")}
    return {
        "python_generator_files": len(generators),
        "python_generators_outside_selfhost_contract": sorted(generators - pins.keys()),
        "bootstrap_assembly_files": len(bootstrap),
        "bootstrap_assembly_outside_selfhost_contract": sorted(bootstrap - pins.keys()),
    }


def report(root, runtime):
    raw = (root / CONTRACT).read_bytes()
    contract = json.loads(raw)
    verify_members(root, contract)
    support = json.loads((root / "docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())
    pins = support["source_identity"]["files"]
    require(all(pins.get(path) == item["sha256"] for path, item in contract["files"].items())
            and pins.get(CONTRACT) == digest(raw), "selfhost and MCP source identities differ")
    limit_tree = ast.parse((root / "tools/hia_selfhost_limits.py").read_bytes())
    limits = {key: literal(limit_tree, name) for key, name in (
        ("functions", "MAX_FUNCTIONS"), ("blocks", "MAX_BLOCKS"), ("operations", "MAX_INSTRUCTIONS"))}
    routes = mcp_routes(root, contract)
    roles = contract["author_closure"]["roles"]
    counts = Counter(Path(k).suffix for k in contract["files"])
    return {
        "schema": "hepta.hia.static-author-dependencies.v1",
        "scope": "Direct source authors and three structural limits. No native qualification.",
        "limits": limits, "mcp_contract_sha256": digest(raw),
        "member_extensions": dict(counts), "canonical_roles": len(roles),
        "inventory": inventory(root, pins),
        "canonical_sources": len(set(roles.values())), "supplemental": len(routes) - len(set(roles.values())),
        "mcp": authors(root, routes, limits, pins),
        "mcp_entrypoints": [contract["author_closure"]["entry"], "tools/qualify_hia_mcp_author_closure.py"],
        "shared_author_inputs": {name: digest((root / name).read_bytes()) for name in (
            "hepta/hia_agent_assembly.py", "tools/hia_selfhost_limits.py",
            "tools/hia_selfhost_keyword_delivery.py", "tools/hia_source_build_syscalls.S",
            "tools/hia_scalar_leaf_native_policy.py", "tools/hia_scalar_leaf_immediates_policy.py",
            "tools/generate_hia_selfhost.py", "tools/hia_selfhost_word_memory.py",
            "tools/hia_selfhost_names.py", "tools/generate_hia_artifact_publication.py")},
        "bootstrap": authors(root, bootstrap_routes(), limits, pins),
        "unit_families": unit_families(root, pins),
        "runtime": counterpart(runtime, root, contract),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--check", type=Path)
    options.add_argument("--since", type=Path)
    args = parser.parse_args()
    result = report(args.hepta, args.runtime)
    if args.check:
        require(encoded(result) == args.check.read_bytes(), "static report has changed")
        print("Static report matches")
        return
    if args.since:
        old = json.loads(args.since.read_bytes())
        require(result["schema"] == old["schema"], "report schema differs")
        delta = {}
        for key, current in result.items():
            if current != old.get(key):
                if isinstance(current, dict):
                    before = old.get(key, {})
                    delta[key] = sorted(k for k in set(before) | set(current)
                                        if before.get(k) != current.get(k))
                else:
                    delta[key] = current
        result = delta
    print(encoded(result).decode(), end="")


if __name__ == "__main__":
    main()
