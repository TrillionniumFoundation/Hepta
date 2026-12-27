"""Two overlapping official HIA checks for a single, pinned full_handoff.

The whole wire is intentionally still rejected. This experiment never returns
a whole VerifiedProgram, issues a build request, or runs a HIA target.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha1, sha256
import json
import multiprocessing as mp
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCE = "181ebd24e25b8e59063e00f2077b8424c2cc218963bdc5b8cee4f03e71a4f02d"
ENTRY = "handoff"
STAGES = ("prepare_stage", "approve_stage")
POLICY_BLOBS = {
    "__init__.py": "e6552fb9c70e53bf50f4887bfc1cbaa1ee0c7d5e",
    "hia_capability_flow.py": "145fa7b3a79531f9db65527d60677cc5831ddb25",
    "hia_capability_renaming_native.py": "8ef23584c54ccfc6428f68ac111190ab1d177776",
    "hia_core_admission_native.py": "452cf200abf33871a9acbd7d573eee688cffa6da",
    "hia_function_shape_native.py": "17552169e6926ee31e4ebb56be20ea5aaebdf07a",
    "hia_instruction_policy_native.py": "0661c7dfeb093c5b1fded258a2addaaf077a9c88",
    "hia_json_canonical_native.py": "9f501e85533be956b67e9d0b2b53c24f1d8cd78c",
    "hia_json_decode.py": "065b32ce7d725fd92f537804b529975b6cf81851",
    "hia_json_preflight.py": "97797020b449b26675e75e309a75b4a8bdebf1d7",
    "hia_native_helpers.py": "6dc97715de4cb5ea5ed94766b6c45359a057dd2a",
    "hia_opcodes.py": "16dd0f0eb9c7d69cc0bbccc64ec28d4d85f58cf5",
    "hia_program.py": "1b6d74cd96378ee5a5c229cf9aef22a9df2113f8",
    "hia_program_shape_native.py": "9225668cc917645cc3b11f8306fbabf8812637b3",
    "hia_schema.py": "3454d218e6d7a6bf0e2c3819f0ff750a4e53f16b",
    "hia_sha256_native.py": "2ef1b301edd4ba5982ae0a914fa72e17f98acbba",
}
FIXTURES = {
    "aliases.py": "ea398e69826d75860461cfc5888054b5b01177b66df8940f369ab29f2fa4abdc",
    "compose.py": "4e530aca218e664beb127e82ba3cd741923948b8ef503a42f8a5990dd9c5b733",
    "model.py": "21f8dbca6f797c01127163fb0b876077e405fbf67ab49961d508244c488f1ffa",
    "offline.py": "ed5c146d9c531e18dfc59ccacefa35cc7b8a62f07e0472a1a3b5b9552bcd8531",
    "page-1.json.xz": "c2e181f6a98593b01e04fedf134ed90e160ed230628143f701f7b5cc8ea53f66",
    "page-2.json.xz": "f932ddb14bae674a45a16c0453d12285e91d8ec689636616cd247e694f8889a5",
}


class Refused(ValueError):
    pass


def need(test, reason):
    if not test:
        raise Refused(reason)


def wire(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def digest(b):
    return sha256(b).hexdigest()


def local(root, name):
    file = root / name
    need(file.resolve(strict=True) == file and file.is_file(), "local file required")
    return file.read_bytes()


def check_files(root, pins, *, blobs=False):
    current = {}
    for name, expected in pins.items():
        data = local(root, name)
        current[name] = digest(data)
        # Git object names identify the files in the fixed source commit.
        observed = (sha1(b"blob %d\0" % len(data) + data).hexdigest()
                    if blobs else current[name])
        need(observed == expected, "source identity: " + name)
    return current


def policy(root):
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__,
         "use python3 -I -S -B")
    need(not any(k.startswith(("HIA_", "HEPTA_")) for k in os.environ),
         "clear HIA and Hepta environment selectors")
    sys.pycache_prefix = os.devnull
    pins = check_files(root / "hepta", POLICY_BLOBS, blobs=True)
    sys.path.insert(0, str(root))
    from hepta import hia_program as core

    need(Path(core.__file__).resolve() == root / "hepta/hia_program.py", "policy import")
    need((core.MAX_NODES, core.MAX_BYTES, core.MAX_DEPTH, core.MAX_FUNCTIONS, core.MAX_BLOCKS)
         == (262144, 8388608, 64, 1024, 4096), "policy limits")
    return core, digest(wire(pins))


def fixtures(folder):
    check_files(folder, FIXTURES)
    sys.path.insert(0, str(folder))
    import aliases
    import compose
    import model
    import offline

    for module in (aliases, compose, model, offline):
        need(Path(module.__file__).resolve() == folder / (module.__name__ + ".py"),
             "fixture import")
    raw, old_pages = offline.load()
    need(type(raw) is bytes and len(raw) == 3405736 and digest(raw) == SOURCE,
         "whole source identity")
    return raw, old_pages, compose, aliases


def rejection(core, submitted, expected):
    try:
        core.verify_program(submitted)
    except core.HIAProgramRejected as exc:
        need(exc.code == expected, "unexpected rejection: " + exc.code)
        return exc.code
    raise Refused("unexpected official admission")


def verify_page(root, data):
    # No caller-supplied approval, cache hit, stub execution, or verifier fallback.
    core, before = policy(root)
    vp = core.verify_program(data)
    need(vp.canonical_bytes == data and vp.structured_bytes is None and
         vp.sha256 == digest(data), "official wire mismatch")
    again = core.verify_program(vp.as_dict())
    need(again.canonical_bytes == data and again.structured_bytes is None,
         "official dictionary mismatch")
    _, after = policy(root)
    need(after == before, "changed policy")
    return os.getpid(), before, vp.sha256


def verify_pair(root, pages, policy_id, serial):
    if serial:
        receipts = [verify_page(root, page) for page in pages]
    else:
        with ProcessPoolExecutor(max_workers=2, mp_context=mp.get_context("spawn")) as pool:
            jobs = [pool.submit(verify_page, root, page) for page in pages]
            receipts = [job.result() for job in jobs]
        pids = {pid for pid, _, _ in receipts}
        need(len(pids) == 2 and os.getpid() not in pids, "expected two workers")
    need([(p, h) for _, p, h in receipts] ==
         [(policy_id, digest(data)) for data in pages], "wrong worker result")


def sites(fn):
    for j, block in enumerate(fn["blocks"]):
        for k, op in enumerate(block["ops"]):
            if op["op"] == "call":
                yield j, block["id"], k, op["attrs"]["function"], op


def reach(graph, root):
    seen, pending = set(), [root]
    while pending:
        name = pending.pop()
        if name not in seen:
            need(name in graph, "unresolved callee")
            seen.add(name)
            pending.extend(graph[name])
    return seen


def topology(doc):
    fs = doc["functions"]
    index = {fn["name"]: i for i, fn in enumerate(fs)}
    need(len(index) == len(fs) == 310 and index.get(ENTRY) == 0, "owner inventory")
    graph = {fn["name"]: [t for _, _, _, t, _ in sites(fn)] for fn in fs}
    need(tuple(graph[ENTRY]) == STAGES, "entry calls")
    closures = [reach(graph, stage) for stage in STAGES]
    need([len(c) for c in closures] == [149, 210] and
         len(closures[0] & closures[1]) == 50 and
         set.union(*closures) == set(index) - {ENTRY}, "stage cover")
    for number, closed in enumerate(closures):
        need(STAGES[1-number] not in closed and ENTRY not in closed,
             "stage re-enters root or other stage")
        need(all(set(graph[f]) <= closed for f in closed), "open stage closure")
    return index, [c | {ENTRY} for c in closures]


def stub(fn):
    # Keep all declaration fields. This body is only an interface witness.
    need("trap" in fn["effects"], "cannot invent a trap effect")
    only = dict(id=fn["entry"], params=fn["params"], ops=[],
                term=dict(op="trap", code="user"))
    return dict(fn, blocks=[only])


def project(doc):
    index, covers = topology(doc)
    fs = doc["functions"]
    pages = []
    for i, cover in enumerate(covers):
        bodies = [f for f in fs if f["name"] in cover]
        witness = stub(fs[index[STAGES[1-i]]])
        pages.append(wire(dict(doc, functions=bodies + [witness])))
    return tuple(pages)


def header(doc):
    return {key: value for key, value in doc.items() if key != "functions"}


def declaration(fn):
    return {key: value for key, value in fn.items() if key != "blocks"}


def bind_page(raw, doc, index, cover, number):
    # Inputs at this boundary are locally generated from already pinned data.
    page = json.loads(raw)
    need(wire(page) == raw and wire(header(page)) == wire(header(doc)), "page envelope")
    fs = page["functions"]
    need(len(fs) == len(cover) + 1, "page inventory")
    real, witness = fs[:-1], fs[-1]
    expected = [f for f in doc["functions"] if f["name"] in cover]
    for got, wanted in zip(real, expected, strict=True):
        need(got["name"] == wanted["name"], "real order")
        need(wire(got) == wire(wanted), "real body")
    other = STAGES[1-number]
    provider = doc["functions"][index[other]]
    need(wire(declaration(witness)) == wire(declaration(provider)), "witness interface")
    need(wire(witness) == wire(stub(provider)), "witness body")
    outside = [(f["name"], target) for f in real for _, _, _, target, _ in sites(f)
               if target not in cover]
    need(outside == [(ENTRY, other)], "unbound import")
    return page


def bind(raw, pages, core, compose):
    need(type(raw) is bytes and digest(raw) == SOURCE, "whole source identity")
    need(len(pages) == 2 and all(type(p) is bytes for p in pages), "two immutable pages")
    doc = compose.snapshot(raw)
    index, covers = topology(doc)
    checked = [bind_page(p, doc, index, covers[i], i) for i, p in enumerate(pages)]
    local = []
    slots = []
    real = {}
    stats = []
    for i, page in enumerate(checked):
        fs, blocks = core._reference_primitive_structure(page)
        locations = {f["name"]: j for j, f in enumerate(page["functions"][:-1])}
        need(set(locations) == covers[i], "real owner inventory")
        slots.append(locations)
        local.append((fs, blocks, core._function_interfaces(fs)))
        for name in locations:
            prior = real.setdefault(name, fs[name])
            need(wire(prior) == wire(fs[name]), "duplicate real body")
        nodes, depth = compose.size(page)
        calls = sum(1 for f in fs.values() for _ in sites(f))
        need((len(locations), nodes, len(pages[i]), calls) ==
             [(150, 186502, 1722811, 1232), (211, 235850, 2182483, 2416)][i],
             "page sizes")
        stats.append(dict(stage=STAGES[i], sha256=digest(pages[i]), bytes=len(pages[i]),
                          real=len(locations), stub=STAGES[1-i], nodes=nodes, depth=depth,
                          calls=calls, calls_between_real_bodies=calls-1))

    # Reconstruct in ORIGINAL order. Iterating a union of page dictionaries
    # would give the wrong identity for many overlapping decompositions.
    need(set(real) == set(index), "real cover")
    need(wire(dict(doc, functions=[real[k] for k in index])) == raw, "reassembly")
    interfaces = core._function_interfaces(real)
    for _, _, observed in local:
        for name, record in observed.items():
            need(record == interfaces[name], "formal interface disagreement")

    bodies, calls = [], []
    for name, i in index.items():
        fn = real[name]
        positions = [where.get(name) for where in slots]
        # Local body and shape originate in an officially verified page.
        # This extra reference pass reads real interfaces, never a stub's
        # implementation, and cannot confer program admission.
        page = 0 if positions[0] is not None else 1
        core._verify_function(doc["schema"], fn, local[page][1][name], interfaces)
        bodies.append([i, name, digest(wire(fn)), digest(wire(declaration(fn))), positions])
        for j, block, k, target, op in sites(fn):
            need(target in index, "unresolved binding")
            need(set(real[target]["effects"]) <= set(fn["effects"]), "callee effects")
            bindings = []
            for h in (0, 1):
                if name not in slots[h] or target not in slots[h]:
                    continue
                caller_slot = slots[h][name]
                provider_slot = slots[h][target]
                pf = checked[h]["functions"]
                pb = pf[caller_slot]["blocks"][j]
                need(pb["id"] == block and wire(pb["ops"][k]) == wire(op),
                     "call-site mismatch")
                # bind_page already compared both complete bodies byte for byte.
                need(pf[provider_slot]["name"] == target and
                     local[h][2][target] == interfaces[target], "provider mismatch")
                bindings.append([h, caller_slot, provider_slot])
            need(bindings, "no page with both real endpoints")
            calls.append([i, j, block, k, index[target], digest(wire(op)), bindings])

    ledger = {
        "body_columns": ["ordinal", "name", "body_sha256", "declaration_sha256", "real_slots"],
        "bodies": bodies,
        "call_columns": ["caller", "block_index", "block_id", "operation", "callee",
                         "op_sha256", "real_page_caller_callee_slots"],
        "calls": calls,
    }
    repeated = sum(len(row[-1]) == 2 for row in calls)
    need(len(calls) == 3377 and repeated == 269 and
         len({(row[0], row[4]) for row in calls}) == 1061 and
         sum(s["calls_between_real_bodies"] for s in stats) == len(calls)+repeated,
         "real edge coverage")
    need([row[-1] for row in calls if row[0] == 0] ==
         [[[h, slots[h][ENTRY], slots[h][STAGES[h]]]] for h in (0, 1)],
         "entry edge binding")
    return stats, ledger


def supplement(raw, old_pages, ledger, compose, aliases):
    # Use the existing independent checker on its original disjoint ownership.
    # Compare complete call-site identities, ignoring traversal order.
    observed, _, rows = compose.analyze(raw, old_pages, compose.SIZES, ENTRY)
    names = [row[1] for row in ledger["bodies"]]
    actual = Counter((names[i], block, k, names[t]) for i, _, block, k, t, _, _ in ledger["calls"])
    previous = Counter((row["name"], *call) for row in rows for call in row["calls"])
    need(actual == previous and observed["whole"] == SOURCE, "call graph disagreement")
    need(observed["counts"]["calls"] == 3377 and observed["counts"]["edges"] == 5719
         and observed["counts"]["blocks"] == 4906 and observed["counts"]["instructions"] == 21579,
         "program counts")
    effects = observed["effects"]
    need(effects["recursive"] == ["B_182"] and effects["strict_supersets"] == 125 and
         effects["rounds"] == 4, "effect closure")
    alias = aliases.run()
    need(alias["whole"] == SOURCE and alias["sites"] == 3377 and
         alias["trace"] == "861046166e5c782cc2a914804ddf889bc6059b57add1a21080f048f3213e9ab6"
         and alias["states"]["shared_call_contexts"] == 45, "alias trace")
    return dict(effects=effects, aliases=alias, flow_sha256=observed["flow"],
                sites_sha256=observed["call_sites"])


def options(parser):
    parser.add_argument("--hepta", type=Path, default=HERE.parents[1],
                        help="trusted Hepta root containing the pinned policy files")
    parser.add_argument("--fixtures", type=Path,
                        default=HERE.parent / "hia_context_evidence/native-module-composition")
    parser.add_argument("--serial", action="store_true", help="same checks in one process")
    return parser


def run(args):
    root = args.hepta.resolve(strict=True)
    folder = args.fixtures.resolve(strict=True)
    core, policy_id = policy(root)
    raw, old, compose, aliases = fixtures(folder)
    doc = compose.snapshot(raw)
    nodes, depth = compose.size(doc)
    need((nodes, depth) == (368250, 9), "whole shape")
    whole = {"wire": rejection(core, raw, "E_HIA_LIMIT"),
             "dict": rejection(core, doc, "E_HIA_LIMIT")}
    pages = project(doc)
    need(pages[0] == old[0], "first page must remain identical")
    verify_pair(root, pages, policy_id, args.serial)
    stats, ledger = bind(raw, pages, core, compose)
    for record in stats:
        record["verify_program"] = {"wire": "PASS", "dict": "PASS"}
    extra = supplement(raw, old, ledger, compose, aliases)
    check_files(folder, FIXTURES)
    need(policy(root)[1] == policy_id, "policy changed during replay")
    summary = {
        "schema": "hia.overlap.review.v1", "policy_file_map_sha256": policy_id,
        "whole": dict(sha256=SOURCE, bytes=len(raw), nodes=nodes, depth=depth,
                      max_nodes=core.MAX_NODES, verify_program=whole),
        "pages": stats, "first_page_unchanged": True,
        "body_count": len(ledger["bodies"]), "duplicate_real_bodies": 51,
        "real_call_sites": len(ledger["calls"]), "duplicate_real_call_sites": 269,
        "distinct_caller_callee_pairs": 1061, "real_interface_body_rechecks": len(ledger["bodies"]),
        "ledger_sha256": digest(wire(ledger)), "independent_review": extra,
        "whole_verified_program_issued": False, "execution_authority": False,
        "backend_invoked": False, "target_executed": False,
    }
    return summary, ledger, pages


def main():
    parser = options(argparse.ArgumentParser(description=__doc__))
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--ledger", action="store_true", help="include all body and call records")
    output.add_argument("--page", type=int, choices=(1, 2), help="write canonical audit page")
    args = parser.parse_args()
    summary, ledger, pages = run(args)
    if args.page:
        sys.stdout.buffer.write(pages[args.page-1])
    else:
        if args.ledger:
            summary["ledger"] = ledger
        print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
