"""Build the real MCP owner roster with both HIA compilers and compare the catalog ABI."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
FAMILY = runpy.run_path(str(HERE / "families.py"))
require, pinned, digest = (FAMILY[k] for k in ("require", "pinned", "digest"))
ROLES = "4b24802f00d5f07427a34c8aec4316dd78f6524b47ca36e97dd133be7bfd1291"
RECORDS = "d6d43c4c01556a392b01f808973c2feef8c1bb3324cc250604f29c0f9c279859"
PLANNER = "f0af5e6eeb6b7c4aa3ab3cc2b2bb004346884e695c2b9d4db3efc5ea5ed6e38e"
PROGRAM = "e1c81e4c6d01ba0ac483ae4aa2798b7512cb8bea3549b60c613f7ff5f4545c7f"
STOCK = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
CANDIDATE = "cbe4d7fa8fcd6245655dc5b7aeb17f5a3cbcf1f1ec504db1ccc956fe5ad6ef56"


def catalog_cases():
    from tests.test_hia_mcp_catalog_native import example, CATALOG, INVALID_ENVELOPE
    # The guarded flat/linked child has 1 MiB buffers. The original catalog
    # is separately required to succeed through the packed stdio profile.
    yield "registered-small-workspace", CATALOG.read_bytes(), 0xfffffffd
    wire = json.dumps(example(), ensure_ascii=True, indent=2).encode()
    tools = json.loads(wire)["tools"]
    yield "escaped", wire, {"tools": [dict(title=item["name"].replace("_", " ").upper(), **item) for item in tools]}
    duplicate = json.dumps(example()).replace('"schema":', '"schema":"x","schema":', 1)
    yield "duplicate", duplicate.encode(), 0xfffffffc
    for reason in ("profile", "short", "permutation", "field", "extra"):
        doc = example()
        tools = doc["tools"]
        if reason == "profile":
            doc["schema"] = "unowned"
        elif reason == "short":
            tools.pop()
        elif reason == "permutation":
            tools[0], tools[1] = tools[1], tools[0]
        elif reason == "field":
            tools[-1]["annotations"] = False
        else:
            tools[-1]["title"] = "not derived from the known name"
        yield reason, json.dumps(doc).encode(), INVALID_ENVELOPE


def compare_catalog(q, work, images):
    result = []
    require(len(images) == 4, "missing catalog products")
    for case, data, expected in catalog_cases():
        observed = []
        for name, form, file in images:
            label = "catalog-" + case + "-" + name + "-" + form
            with TemporaryDirectory(dir=work) as tmp:
                r, output = q.invoke(tmp, label, file, data, image_format=form)
                require(r["status"] == "returned" and r["abi_status"] == 0 and r["source_unchanged"] is True
                        and r["forbidden_compiler_modules_loaded"] == [] and r["input_sha256"] == digest(data)
                        and r["artifact_sha256"] == digest(file.read_bytes()), "catalog ABI " + label)
                code = r["core_u32"]
                if isinstance(expected, int):
                    require(code == expected, "catalog rejection " + case)
                else:
                    raw = output[:code]
                    require(0 < code <= len(output) and raw.endswith(b"\n") and raw.count(b"\n") == 1
                            and json.loads(raw) == expected, "catalog result " + case)
                    if case == "escaped":
                        require(rb"\ud83d\udd12" in raw and b"-1.25e-21" in raw and b"not for publication" not in raw,
                                "catalog escape or numeric result")
                observed.append((code, output))
                (work / (label + ".receipt.json")).write_bytes((Path(tmp) / (label + ".receipt.json")).read_bytes())
        require(all(pair == observed[0] for pair in observed), "catalog complete capacity bytes differ")
        code, output = observed[0]
        result.append(dict(case=case, accepted=not isinstance(expected, int), input_sha256=digest(data),
                           core_u32=code, output_capacity_sha256=digest(output),
                           result_sha256=digest(output[:code]) if code <= len(output) else None))
    return result


def inventory(root, backend, work, full):
    from hepta.hia_agent_assembly import assemble_program
    from experiments.hia_native_partition.native_partition import decode
    from experiments.hia_word64_consumers.word64_partition_binding import bind_partition, partition
    roles = json.loads(pinned(root / "docs/evidence/hia-native-f94386a/roles.json", ROLES))["cases"]
    records = json.loads(pinned(root / "experiments/hia_native_partition/records.json", RECORDS))
    require(len(roles) == len(records) == 62 and sum(len(r["roles"]) for r in roles) == 64, "roster")
    planner = pinned(backend / "fused.hepta", PLANNER)
    checked = assemble_program(planner).as_dict()
    require(checked["schema"] == "hepta.hia.program.v9" and len(checked["functions"]) == 11, "planner admission")
    binary = FAMILY["cli"](full, planner, work)
    require(digest(binary) == PROGRAM, "different planner")
    tool = work / "fused"
    tool.write_bytes(binary)
    tool.chmod(0o500)
    for r in roles:
        name = Path(r["path"]).stem
        expected = records.pop(name)
        raw = pinned(root / r["path"], expected["source"])
        require(r["source_sha256"] == digest(raw) and r["source_bytes"] == len(raw), "roster source")
        core = assemble_program(raw).as_dict()
        require(len(core["functions"]) == r["functions"], "function count")
        answer = FAMILY["cli"](tool, b"\x04" + raw, work)
        require(digest(answer) == expected["native"], "weighted partition " + name)
        _, groups, owners = decode(raw, core, answer, 4)
        workspace, facts = partition(raw, name, 4)
        require(digest(workspace) == expected["workspace"] and digest(facts) == expected["facts"]
                and json.loads(facts)["SCCs"] == groups, "workspace or facts " + name)
        modules = json.loads(workspace)["modules"]
        require(len(modules) == 4, "four modules")
        for i, module in enumerate(modules):
            require(module["core"]["functions"] == [f for f, p in zip(core["functions"], owners) if p == i],
                    "changed body or assignment")
        bind_partition(workspace, facts, name, 4)
        yield r, name, raw
    pinned(tool, PROGRAM)
    require(not records, "skipped sources")

def build(root, seed, backend, work):
    source = subprocess.check_output([sys.executable, "-I", "-B", backend / "backend.py", "--root", root,
                                      "--mode", "full"], timeout=30)
    require(digest(source) == "479fad52880345a82acf536f0205508acae01085094fc1465fbe94df5dc1defa", "full backend")
    program = source.replace(b" selfhost_exec\n", b" selfhost\n", 1)
    candidate = seed
    for i in range(1, 4):
        raw = FAMILY["cli"](candidate, source, work)
        candidate = work / f"full-command-{i}"
        candidate.write_bytes(raw)
        candidate.chmod(0o500)
    require((work / "full-command-2").read_bytes() == candidate.read_bytes()
            and digest(candidate.read_bytes()) == "8f71eb93ddbed6ea3a54b8f351af3110e2e51f53c5cfbb9fb04fefd77574ec66",
            "candidate CLI fixed point")
    original = (root / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
    drivers = {}
    for name, cli, src, expected in (("stock", seed, original, STOCK), ("full", candidate, program, CANDIDATE)):
        path = work / (name + "-compiler.bin")
        path.write_bytes(FAMILY["cli"](cli, src, work))
        pinned(path, expected)
        drivers[name] = cli, path
    return drivers


def product(q, tmp, raw, accepted, identity, driver):
    command, compiler = driver
    def emit(payload, suffix):
        p = subprocess.run([command], input=payload, cwd=tmp, env={"PATH": "", "LANG": "C"},
                           capture_output=True, timeout=30)
        require(p.returncode == (0 if accepted else 2) and not p.stderr, "CLI " + identity)
        if not accepted:
            result, _ = q.invoke(tmp, identity + suffix, compiler, payload)
            require(not p.stdout and result.get("status") == "returned" and result.get("core_u32") == q.INVALID
                    and result.get("output_unchanged") is True and result.get("source_unchanged") is True,
                    "guarded refusal " + identity)
            return None
        path, _ = q.compile_stage(tmp, identity + suffix, compiler, payload)
        require(path.read_bytes() == p.stdout, "CLI and guarded image differ")
        return path

    flat = emit(raw, "-flat")
    obj = emit(q.profile_source(raw, "selfhost_elf"), "-obj")
    if not accepted:
        return {"admitted": False}, []
    inventory = q.inspect_selfhost_object(obj.read_bytes())
    require(inventory["text_sha256"] == digest(flat.read_bytes()), "ELF text")
    linked = tmp / (identity + ".so")
    ld = q.observe_native_tool(tmp, identity + "-link", "ld",
                               ["-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
                                "-z", "relro", "-z", "now", "--build-id=none", obj, "-o", linked])
    require(ld["returncode"] == 0 and linked.is_file(), "link " + identity)
    return dict(admitted=True, flat_bytes=flat.stat().st_size, flat_sha256=inventory["text_sha256"],
                object_bytes=obj.stat().st_size, object_sha256=digest(obj.read_bytes()),
                linked_sha256=digest(linked.read_bytes())), [
                    (identity, "flat-x86-64", flat), (identity, "linked-selfhost", linked)]


def main():
    require(sys.flags.isolated and sys.dont_write_bytecode and len(sys.argv) == 5,
            "use -I -B with ROOT SEED BACKEND_DIRECTORY PRIVATE_OUTPUT")
    root, seed, backend, work = map(Path, sys.argv[1:])
    require(all(p.resolve() == p for p in (root, seed, backend, work))
            and all(not work.is_relative_to(p) for p in (root, backend, HERE)), "private paths")
    FAMILY["source_tree"](root)
    pinned(seed, FAMILY["SEED"])
    pinned(backend / "backend.py", FAMILY["BACKEND"])
    os.umask(0o077)
    work.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from tools import qualify_hia_selfhost as q
    _, snapshot = q.validated_snapshot()
    require(q._phase_manifest_digest(snapshot) == FAMILY["MANIFEST"], "source manifest")
    drivers = build(root, seed, backend, work)
    rows = []
    actual = []
    for r, name, raw in inventory(root, backend, work, drivers["full"][0]):
        print("Checking", name, flush=True)
        entry = dict(name=name, source_sha256=digest(raw), roles=len(r["roles"]))
        with TemporaryDirectory(dir=work) as home:
            tmp = Path(home)
            images = []
            for label, driver in drivers.items():
                output, products = product(q, tmp, raw, r["match"], label, driver)
                entry[label] = output
                images.extend(products)
            if r["match"]:
                require(entry["stock"]["flat_sha256"] == r["compiler"]["sha256"] == r["flat"]["sha256"]
                        and entry["stock"]["flat_bytes"] == r["compiler"]["bytes"], "recorded product")
            if name == "mcp_catalog_wire":
                actual = compare_catalog(q, work, images)
                for f in tmp.iterdir():
                    if f.is_file():
                        (work / ("catalog-" + f.name)).write_bytes(f.read_bytes())
        rows.append(entry)
    total = sum(r["stock"]["admitted"] for r in rows)
    require(total == 58 and len(rows) == 62 and len(actual) == 8 and q.source_manifest() == snapshot, "inventory")
    FAMILY["source_tree"](root)
    pinned(seed, FAMILY["SEED"])
    pinned(backend / "backend.py", FAMILY["BACKEND"])
    pinned(backend / "fused.hepta", PLANNER)
    out = dict(schema="hia.partition.owner-products.v1", status="PASS", source_manifest_sha256=FAMILY["MANIFEST"],
               script_sha256=digest(Path(__file__).read_bytes()), stock=STOCK, full=CANDIDATE,
               planner_source=PLANNER, planner_image=PROGRAM, roles_sha256=ROLES, records_sha256=RECORDS,
               workspaces=len(rows), modules=4 * len(rows), built_per_compiler=total, catalog=actual, products=rows)
    (work / "owners.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print("Verified workspaces", len(rows), "products per compiler", total, "catalog invocations", 4 * len(actual))


if __name__ == "__main__":
    main()
