"""Recheck the 57 registered HIA failures and predict their .text offsets."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PINS = {
    "inputs.py": "7c1ed5cc708b3882ad58946d75524db8903eaa1ff9e5871a33d51a8f8bb09a0a",
    "cases.py": "1f8f1bc0fd474bc72492669722dbdbcb8b123676de421ed174a56ac962913f7d",
    "check.py": "1bee3c42fb321ddf056a80cff9b4534fa43ec7aa2db46bb41a0491a2793c458a",
    "result.json": "241a401b67ec2355219e3bbfe55cfd8c90f93c309d08951d3a018467db7da4cd",
}
UD2 = b"\x0f\x0b"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def pinned(path, pin):
    raw = path.read_bytes()
    require(not path.is_symlink() and sha256(raw).hexdigest() == pin, path.name)
    return raw


def prior_cases(entry, cases):
    """Bind the ordered VM evaluations to the earlier complete native transcript."""
    import check
    h = sha256()
    counts = Counter()
    selected = []
    for i, case in enumerate(cases):
        args, data, after, ref = case
        outcome = ref.get("trap", "returned")
        value = "SIGILL" if "trap" in ref else int(ref["result"]) & check.U64
        event = dict(arguments=args, reference=ref, native=value)
        if data is not None:
            event.update(length=len(data), before=check.digest(data), after=check.digest(after))
        h.update(check.encode(event)+b"\n")
        if "trap" in ref or counts["returned"] == 0:
            selected.append((i, case))
        counts[outcome] += 1
    require(counts == entry["outcomes"] and len(cases) == entry["calls"] and
            h.hexdigest() == entry["observations_sha256"], "ordered transcript")
    return selected


def compare(site, source_guards, trace, code):
    """Match all in-line skip-UD2 predicates up to the first modelled trap."""
    off = trace["offset"]
    require(off in code and code[off][:2] == (UD2, "ud2"), "UD2 offset")
    gates, decisions = [], []
    for pc, end, dest, op, taken, alu, a, b in trace["branches"]:
        if dest == end+2 and code[end][0] == UD2:
            gates.append((op, taken, alu, a, b))
        elif site["op"] == "trap":
            require((op, alu) == ("je", "test") and a == b == int(not taken), "boolean branch")
            decisions.append(not taken)
    require(gates == source_guards, "machine and Core guard sequences")
    prev, ins = trace["preceding"]
    if site["op"] == "trap":
        require(site["cause"] == "user" and ins == "jmp" and
                all(g[1] for g in gates) and decisions and
                decisions == [edge[2] for edge in site["edges"]], "explicit branch decisions")
        disp = code[prev][0]
        require(prev+len(disp)+int.from_bytes(disp[1:], "little", signed=True) == off,
                "direct branch to trap block")
        return dict(jump=prev, conditions=decisions)
    pc, end, dest, jcc, taken, alu, a, b = trace["branches"][-1]
    require(site["cause"] == ("overflow" if site["reason"] == "narrow_u32" else "bounds")
            and gates and all(g[1] for g in gates[:-1]) and not gates[-1][1]
            and (prev, ins) == (pc, jcc) and not taken and off == end == dest-2,
            "first failed guard")
    return dict(branch=pc, skip=jcc, flags_from=alu, left=a, right=b)


def controls(site, guards, trace, code):
    # Only change evidence in memory. No modified object or input is executed.
    bad = [*trace["branches"]]
    pc, end, dest, op, taken, alu, a, b = bad[-1]
    bad[-1] = (pc, end, dest, op, taken, alu, a ^ 1, b)
    for altered, path in ((site, dict(trace, offset=trace["offset"]+1)),
                          (site, dict(trace, branches=bad)), (dict(site, cause="wrong"), trace)):
        try:
            compare(altered, guards, path, code)
        except ValueError:
            continue
        raise ValueError("inconsistent witness passed")


def prepare(work, corpus, old):
    import check, inputs, origin, machine
    bundles = []
    for index, (row, source, binary) in enumerate(corpus):
        previous = old["programs"][index]
        require(previous["path"] == row["path"] and previous["object_sha256"] == row["sha256"]
                and previous["source_sha256"] == row["source_sha256"], "prior binding")
        wanted = {e["name"]: e for e in previous["exports"] if set(e["outcomes"])-{"returned"}}
        if not wanted:
            continue
        image, pin = check.linked(work, index, row, binary)
        require(pin == previous["linked_sha256"], "DSO identity")
        listing = machine.listing(image, pin, binary)
        original, target, _ = inputs.programs(row, source)
        require(original.sha256 == previous["source_core"] and target.sha256 == previous["target_core"],
                "prior Core binding")
        _, exports = inputs.plan(row, source)
        calls = []
        for name, types, result, cases in exports:
            if name not in wanted:
                continue
            entry = wanted[name]
            require(list(types) == entry["params"] and result == entry["result"], "prior signature")
            for number, case in prior_cases(entry, cases):
                args, data, after, ref = case
                record = dict(export=name, case=number, args=args)
                if data is not None:
                    record.update(length=len(data), before=check.digest(data))
                if "trap" in ref:
                    site, guards = origin.locate(original, name, args, data, ref)
                    if original.sha256 != target.sha256:
                        require((site, guards) == origin.locate(target, name, args, data, ref),
                                "upgraded trap differs")
                    trace = machine.Replay(args, data).run(listing, name)
                    witness = compare(site, guards, trace, listing[1])
                    controls(site, guards, trace, listing[1])
                    record.update(source=site, gates=guards, witness=witness,
                                  predicted_ud2=trace["offset"], steps=trace["steps"],
                                  path_sha256=trace["path_sha256"])
                calls.append((case, record))
        bundles.append((image, pin, dict(path=row["path"], object_sha256=row["sha256"],
                                        linked_sha256=pin, calls=[r for _, r in calls]), calls))
    return bundles


def run(root, receipt, objects, calls):
    require(sys.flags.isolated and sys.dont_write_bytecode and platform.system() == "Linux"
            and platform.machine() == "x86_64" and sys.maxsize == 2**63-1, "Linux x64 Python -IB")
    require(not any(k.startswith(("HEPTA_", "LD_")) for k in os.environ), "clean environment")
    docs = {name: pinned(calls/name, pin) for name, pin in PINS.items()}
    old = json.loads(docs["result.json"])
    sys.path[:0] = [str(HERE), str(calls), str(root)]
    import check
    for stem, pin in check.SOURCES.items():
        pinned(root/"hepta"/(stem+".py"), pin)
    import inputs
    corpus = inputs.manifest(root, receipt, objects)
    require(inputs.PIN == old["receipt_sha256"], "prior product receipt")
    with TemporaryDirectory() as tmp:
        bundles = prepare(Path(tmp), corpus, old)
        events = [record for _, _, _, plans in bundles for _, record in plans]
        failures = [r for r in events if "source" in r]
        counts = Counter(r["source"]["cause"] for r in failures)
        exports = {(doc["path"], r["export"]) for _, _, doc, plans in bundles for _, r in plans}
        require(len(bundles) == 11 and len(exports) == 21 and len(events) == 77 and
                counts == Counter(bounds=49, overflow=1, user=7), "closed test set")
        # No target code is loaded until all pinned inputs and models agree.
        for image, pin, _, plans in bundles:
            for case, record in plans:
                record["observed"] = check.invoke(image, pin, record["export"], *case)
            pinned(image, pin)
        require(inputs.manifest(root, receipt, objects) == corpus, "inputs changed")
        docs = [doc for _, _, doc, _ in bundles]
    pcs = {(doc["object_sha256"], r["predicted_ud2"]) for doc in docs
           for r in doc["calls"] if "predicted_ud2" in r}
    source_sites = {(doc["path"], r["source"]["location"]) for doc in docs
                    for r in doc["calls"] if "source" in r}
    mapping = {((doc["path"], r["source"]["location"], r["source"]["reason"]),
                (doc["object_sha256"], r["predicted_ud2"]))
               for doc in docs for r in doc["calls"] if "source" in r}
    require(len(mapping) == len(pcs) == len({k for k, _ in mapping}) == 31 and
            len(source_sites) == 29, "site and reason correspondence")
    require(sum(r["observed"] == "SIGILL" for r in events) == 57, "SIGILL total")
    return dict(schema="hepta.hia.trap-locations.v1", products_sha256=inputs.PIN,
                calls_sha256=PINS["result.json"], programs=docs, trap_counts=counts,
                source_sites=len(source_sites), instruction_sites=len(pcs), exports=len(exports),
                operators=Counter(r["source"]["op"] for r in failures),
                reasons=Counter(r["source"]["reason"] for r in failures),
                negative_controls=3*len(failures), normal_controls=len(events)-len(failures),
                matched_guards=sum(len(r["gates"]) for r in failures),
                model_steps=sum(r["steps"] for r in failures),
                matched_decisions=sum(len(r["source"].get("edges", [])) for r in failures),
                machine_pc_observed=False, formal_proof=False, production_qualified=False,
                objdump=subprocess.check_output(["/usr/bin/objdump", "--version"], text=True).splitlines()[0])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("root", "receipt", "objects"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--calls", type=Path, default=HERE.parent/"hia_additional_calls")
    out = run(**{key: value.resolve() for key, value in vars(parser.parse_args()).items()})
    # Keep one JSON record per line inside each program's calls array.
    import check
    programs = out.pop("programs")
    print(json.dumps(out, sort_keys=True, indent=2)[:-2] + ',\n  "programs": [')
    for i, doc in enumerate(programs):
        rows = doc.pop("calls")
        head = check.encode(doc).decode()[:-1]
        print("    " + head + ',"calls":[')
        print(",\n".join("      " + check.encode(row).decode() for row in rows))
        print("    ]}" + ("," if i+1 < len(programs) else ""))
    print("  ]\n}")
