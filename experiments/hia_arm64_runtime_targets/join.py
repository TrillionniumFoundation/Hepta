# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Inputs 237 and 241 require project helpers and the original component groups."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from emit import TARGETS, IMAGE, catalog, check, call, need, digest


def main(exe, region, owned, runtime, prior, ledger):
    check(exe, IMAGE)
    check(region/"g3", "faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa")
    check(owned/"check_join.py", "f789e8b117beebbdecd5cd517aa73063959867ad85fd7cd66512bd7e8de40d0a")
    sys.path.insert(0, str(owned))
    import check_join
    src = check(owned/"join.hepta.inc", "e37fbeab0b2b03d486094d9387e491f630a8a9d600ce32d7c9e2adcc6044b226")
    original = check(owned/"joins.json", "5506181c310c4b055cdbca56a56b2ed309170539fea846389bfa44c8ffe0e402")
    expected = json.loads(original)
    image = call(region/"g3", src)
    need(digest(image) == check_join.JOIN == expected["tool"], "joiner")
    records, _ = catalog(prior, ledger)
    results = []

    def data(i):
        row = records[i]
        return check(runtime/row["path"], row["source"])

    with TemporaryDirectory() as folder:
        tool = Path(folder)/"join"
        tool.write_bytes(image)
        tool.chmod(0o500)
        for fragment, whole, count, components, helper in check_join.GROUPS:
            prefix, final = data(fragment), data(whole)
            at = prefix.count(b"\nfn ")+count
            end = final.index(f"\nfn f{at}(".encode())+1
            helpers = final[len(prefix):end]
            need(digest(helpers) == helper, "project helpers")
            parts = [data(i) for i in components]
            payload = prefix+helpers+b"".join(parts)
            info = expected["groups"][records[whole]["path"]]
            need(digest(payload) == info["input"], "group identity")
            joined = call(tool, payload)
            need(joined == final == check_join.reference(prefix+helpers, parts), "source identity")
            hashes = []
            for target in TARGETS:
                header = target.encode()+b"\n"
                call(exe, header+prefix, 75)
                hashes.append(digest(call(exe, header+joined)))
            need(hashes[0] == info["object"], "prior Linux ELF")
            results.append(dict(fragment=fragment, whole=whole, components=components, helpers=count,
                                source=digest(joined), objects=hashes, rejected_prefixes=5))
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
