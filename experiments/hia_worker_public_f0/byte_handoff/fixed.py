"""Regenerate a four-stage HIA compiler from its own reviewed sources and one retained seed."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
GRAPH_DRIVER = "bf793f82458ada2f66d6c5dcde32e1ac8f9c7f79fa56fd622385bec6c0657ff5"
GRAPH_REPORT = "7c9248074dcc197be6dfdbfecb59ab573a0d5abc9d8898d3d5c753d1e26fa035"
SOURCES = {
    "entry.hepta.inc": "abc913ecd8636805e42a1084e4355f7c8614f2fbe009cafd4098dc49cda8bc6e",
    "identity.hepta.inc": "e41a413144200f6f98b60aa620dfcebd84a97241989be26844bf3eab8fe9bdfe",
    "station.hepta": "f52b44d5a69cd037e5131a36db0c9b98da67eb44b998d7070392613780ff8775",
    "handoff.hepta.inc": "925f65ebd7237d51fd1242abf58ca47d0642461cb09f286fc77f84bcb47451f1",
    "transforms.json": "9b4161db9a09ce4016637572d065c94fe05b494627990978c5fc4c8c06fbd70e",
}
STATION = "8dc44d632ba586ba443b389d17023a9c10a8c34a6e03cb4120de96ed0218067e"
HANDOFF = "51cf01cc95ce6aac00f20289aeeab6dd0b60a128f5f0f9c5804e400268355a3d"
PROBE = "931ef0d5d321e8aed7f67c6169a0733f3ce13bebf7e4850bf34bf8b76b2cc344"
PIPELINE = "4f5834e31ed959326f722c6abe4cb1271ba8002550de91cf38a74aef2b57818b"
CANONICAL = "87db549b5a30e30663363136319b98739533cdea08a810f3fe71a4a768a9e21c"
MEMBERS = {
    "front": "6a5c3d4ffec9ae322e2fcfa3987172eb831ec8804e95c8cbcc61509ad8808327",
    "core_admission": "b839d068e905c0eb0caf3e67e9a8172d15017057fbeb90c792bd0bae77f141e4",
    "core_json_frontend": "8e7065215283019cb0fed8ab1762582f479be3dbb638e457eeda18b479dc649f",
    "selfhost": "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60",
}
FRONT_BODY = "136a9973370df42263b9d11eec7f2a7714623ca8f5137b8e11789f5fd758bf9a"
SLOTS = [1563 + 41 * i for i in range(8)]


def digest(data):
    return sha256(data).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def checked(path, pin):
    data = path.read_bytes()
    require(digest(data) == pin, "changed " + path.name)
    return data


def load(root):
    graph = root / "experiments/hia_worker_public_f0/byte_graphs"
    checked(graph / "graphs.py", GRAPH_DRIVER)
    report = json.loads(checked(graph / "qualification.json", GRAPH_REPORT))
    sys.path.insert(0, str(graph))
    import graphs as g
    require(g.HERE == graph, "wrong previous driver")
    q, model, n, legacy = g.setup(root)
    old, v, prior = n.setup(root)
    return g, q, model, n, legacy, old, v, prior, report


def inputs(root, g, q, n, v):
    checked(g.HERE / "graphs.py", GRAPH_DRIVER)
    checked(g.HERE / "qualification.json", GRAPH_REPORT)
    incoming = {k: checked(HERE / k, pin) for k, pin in SOURCES.items()}
    return incoming, g.sources(root, q, n, v)


def check_self(source):
    """Audit only. No bytes from this routine enter any compiler process."""
    require(len(source) == 366771, "wrong total self-source size")
    masked = bytearray(source)
    embedded = bytearray()
    for offset in SLOTS:
        field = source[offset:offset+11]
        require(field.isdigit() and 0 <= int(field) - 10**10 < 2**32, "bad self identifier")
        embedded.extend((int(field) - 10**10).to_bytes(4, "little"))
        masked[offset:offset+11] = b"10000000000"
    require(digest(masked) == CANONICAL == embedded.hex(), "noncanonical self identity")


def prepare(call, retained, material, g, n, old, prior, *, controls):
    """Construct all tool source and all ABI requests inside HIA. Host input is whole files only."""
    incoming, (qfiles, graph, composition, (files, frames)) = material
    table = json.loads(incoming["transforms.json"])
    station = call(retained, old.SEED, incoming["station.hepta"])
    require(digest(station) == STATION, "changed HIA station")

    def transform(key, data):
        expected, size, pin, output_size = table[key]
        require(len(data) == size and digest(data) == expected, "wrong input for " + key)
        result = call(station, STATION, data)
        require(len(result) == output_size and digest(result) == pin, "changed HIA output " + key)
        if controls:
            call(station, STATION, mutate(data, len(data) // 2), refusal=True)
        return result

    join = call(retained, old.SEED, graph["join.hepta"])
    raw = b"".join((qfiles["entry.hepta.inc"], files["assembly_core_frontend"],
                    qfiles["policy.hepta.inc"], graph["graph.hepta.inc"]))
    require(digest(raw) == g.BUNDLE, "changed graph front end parts")
    graph_source = call(join, g.JOINER, raw)
    require(digest(graph_source) == g.PROGRAM, "changed graph front end")
    combined = b"".join((incoming["entry.hepta.inc"], graph_source, incoming["identity.hepta.inc"]))
    source = {"front": transform("front", combined)}
    check_self(source["front"])
    for key in ("core_admission", "core_json_frontend", "selfhost"):
        source[key] = transform(key, files[key])

    composer = call(retained, old.SEED, composition)
    auxiliary = {}
    for key in ("adapter", "exec_packer"):
        data, = frames[key]
        require(digest(data) == n.FRAMES[key], "different composition input")
        text = call(composer, n.COMPOSER, data)
        require(digest(text) == prior["source_sha256"][key], "different adapter source")
        auxiliary[key] = call(retained, old.SEED, text)
    transport_source = transform("source", incoming["handoff.hepta.inc"] + graph["join.hepta"])
    auxiliary["transport"] = call(retained, old.SEED, transport_source)

    def adapt(key, image, pin):
        request = transform(key, image)
        result = call(auxiliary["adapter"], old.PRODUCTS["core_admission_cli_packer"], request)
        require(digest(result) == pin, "different adapter result " + key)
        return result

    handoff = adapt("transport", auxiliary["transport"], HANDOFF)
    packer = adapt("exec_packer", auxiliary["exec_packer"], old.PROGRAMS["exec_packer"])
    return source, handoff, packer, adapt


def mutate(data, index):
    altered = bytearray(data)
    altered[index] ^= 1
    return bytes(altered)


def issue(call, compiler, pin, sources, v):
    from tools.qualify_hia_selfhost_cli import inspect_executable
    results = {}
    for key, expected in MEMBERS.items():
        image = call(compiler, pin, sources[key])
        require(digest(image) == expected, "different member " + key)
        inspect_executable(image)
        # Observation only. The complete ELF passes intact to the HIA handoff.
        body = FRONT_BODY if key == "front" else v.FLAT[key]
        require(digest(memoryview(image)[542:]) == body, "different code in " + key)
        results[key] = image
    return results


def package(call, tools, issued, table, old, *, controls):
    _, handoff, packer, adapt = tools
    probe = adapt("probe", issued["front"], PROBE)
    joined = b"".join(issued[k] for k in MEMBERS)
    body_id, n, frame_id, m = table["handoff"]
    require(len(joined) == n and digest(joined) == body_id, "wrong four-image set")
    if controls:
        base = 0
        for key in MEMBERS:
            call(handoff, HANDOFF, mutate(joined, base + 542), refusal=True)
            base += len(issued[key])
        call(handoff, HANDOFF, joined[:-1], refusal=True)
        call(handoff, HANDOFF, b"".join(reversed(issued.values())), refusal=True)
    request = call(handoff, HANDOFF, joined)
    require(len(request) == m and digest(request) == frame_id, "wrong HIA pipeline request")
    app = call(packer, old.PROGRAMS["exec_packer"], request)
    require(digest(app) == PIPELINE, "changed complete executable")
    # Verify all four body ranges after packaging. Slices never become build inputs.
    cursor = 855
    for key in MEMBERS:
        body = memoryview(issued[key])[542:]
        require(memoryview(app)[cursor:cursor+len(body)] == body, "missing body " + key)
        cursor += len(body)
    require(cursor == len(app), "unexpected appended bytes")
    return app, probe


def inspect_graphs(call, q, probe, source):
    from hepta.hia_agent_assembly import assemble_program
    rows = {}
    for key, raw in source.items():
        wire = call(probe, PROBE, raw)
        reference = assemble_program(raw)
        require(q.compact(json.loads(wire)) == q.compact(reference.as_dict()), "wrong Core " + key)
        rows[key] = [digest(raw), len(raw), reference.sha256, digest(wire), len(wire)]
    return rows


def negatives(call, app, source, raw, join, negatives):
    # Both the unmodified canonical body and each individual decimal field are mandatory.
    cases = {key + "_changed": mutate(unit, len(unit) // 2) for key, unit in source.items()}
    cases.update({key + "_raw": raw[key] for key in source if key != "front"})
    cases.update({key + "_truncated": unit[:-1] for key, unit in source.items()})
    for i, offset in enumerate(SLOTS):
        cases["anchor_" + str(i)] = mutate(source["front"], offset + 10)
    cases["graph_joiner"] = join
    cases.update(negatives)
    cases["undeclared"] = raw["sha256"]
    for unit in cases.values():
        call(app, PIPELINE, unit, refusal=True)
    return {k: digest(v) for k, v in cases.items()}


def exercise(call, app, probe, g, q, model, graph_report, legacy):
    cases = {**g.examples(q), **q.corpus()}
    formulas = {**model.functions(), **q.independent_examples()}
    inventory = {**graph_report["qualification"]["new_matrix"], **legacy["qualification"]["matrix"]}
    require(inventory.keys() == formulas.keys() == cases.keys(), "changed prior test roster")
    images = {}
    for key, raw in cases.items():
        image = call(app, PIPELINE, raw)
        wire = call(probe, PROBE, raw)
        row = inventory[key]
        require([digest(raw), digest(wire), digest(image), len(image)] == [row[0], row[2], row[4], row[5]],
                "user-facing compilation differs " + key)
        images[key] = image
    domain = bytes(range(256))
    outputs = {}
    for key, image in images.items():
        expected = bytes(map(formulas[key], domain))
        result = call(image, inventory[key][4], domain)
        require(result == expected, "wrong user behavior " + key)
        outputs[key] = digest(result)
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[2])
    parser.add_argument("--seed", type=Path, required=True)
    parser.add_argument("--approve-compiler-selftest", action="store_true", required=True)
    args = parser.parse_args()
    os.umask(0o077)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -I -B")
    require(not any(k.startswith("HEPTA_") for k in os.environ), "clear HEPTA_*")
    root = args.root.resolve(strict=True)
    g, q, model, n, legacy, old, v, prior, graph_report = load(root)
    from hepta.hia_program_selfhost import _read
    require(args.seed.resolve(strict=True) == args.seed, "canonical absolute seed path required")
    original = _read(args.seed, 1 << 20)
    old.validate_seed(original.raw, root)
    material = inputs(root, g, q, n, v)
    driver = digest(Path(__file__).read_bytes())
    table = json.loads(material[0]["transforms.json"])
    invocations = {}
    with tempfile.TemporaryDirectory(prefix="hia-fixed-") as work:
        def call(image, pin, data, *, refusal=False):
            result = n.call(work, image, pin, data, refusal=refusal)
            counts = invocations.setdefault(pin, [0, 0])
            counts[int(refusal)] += 1
            return result

        tools = prepare(call, original.raw, material, g, n, old, prior, controls=True)
        issued = issue(call, original.raw, old.SEED, tools[0], v)
        app, probe = package(call, tools, issued, table, old, controls=True)
        references = inspect_graphs(call, q, probe, tools[0])
        profile, typed = model.controls(g.examples(q))
        graph_cases = {name: profile[name] for name in ("self_call", "mutual_recursion", "late_cycle",
                                                        "self_jump", "two_block_cycle")}
        graph_cases["invalid_typed_call"] = typed["call_wrong_type"]
        cases = negatives(call, app, tools[0], material[1][3][0], material[1][1]["join.hepta"], graph_cases)
        stages = []
        for generation in (1, 2):
            # From here on the retained executable is not used. All four members come
            # from the preceding complete compiler. Its selfhost output builds the auxiliaries.
            fresh = issue(call, app, PIPELINE, tools[0], v)
            successor = fresh["selfhost"]
            old.validate_seed(successor, root)
            new_tools = prepare(call, successor, material, g, n, old, prior, controls=False)
            new_app, new_probe = package(call, new_tools, fresh, table, old, controls=False)
            require(fresh == issued and new_tools[0] == tools[0] and new_app == app and new_probe == probe,
                    "fixed point changed")
            stages.append({"generation": generation, "issuer_sha256": digest(app),
                           "members_sha256": {k: digest(img) for k, img in fresh.items()},
                           "new_tool_seed_sha256": digest(successor), "compiler_sha256": digest(new_app)})
            tools, issued, app, probe = new_tools, fresh, new_app, new_probe
        outputs = exercise(call, app, probe, g, q, model, graph_report, legacy)
    require(inputs(root, g, q, n, v) == material and driver == digest(Path(__file__).read_bytes())
            and _read(args.seed, 1 << 20) == original, "changed trial inputs")
    require(invocations[STATION][1] == 8 and invocations[HANDOFF][1] == 6
            and invocations[PIPELINE] == [2 * len(MEMBERS) + len(outputs), len(cases)], "call count mismatch")
    report = {"schema": "hia.public-f0.byte-fixed.v1", "status": "PASS", "driver_sha256": driver,
              "graph_report_sha256": GRAPH_REPORT, "seed_sha256": old.SEED, "inputs": SOURCES,
              "station_sha256": STATION, "handoff_sha256": HANDOFF, "probe_sha256": PROBE,
              "compiler_sha256": PIPELINE, "compiler_bytes": len(app), "self_canonical_sha256": CANONICAL,
              "self_decimal_offsets": SLOTS, "columns": ["source_sha256", "source_bytes", "core_sha256",
                  "wire_sha256", "wire_bytes"], "sources": references, "regeneration": stages,
              "counts_columns": ["accepted", "refused"], "counts_by_executable_sha256": invocations,
              "station_refusals": invocations[STATION][1], "handoff_refusals": invocations[HANDOFF][1],
              "compiler_refusals": cases,
              "program_outputs_sha256": outputs, "input_pairs": len(outputs)*256,
              "host_orchestration": True, "host_abi_frame_construction": False,
              "whole_language": False, "semantic_proof": False, "release_qualified": False,
              "execution_authority": False}
    print(q.compact(report).decode())


if __name__ == "__main__":
    main()
