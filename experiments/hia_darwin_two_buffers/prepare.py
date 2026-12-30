# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Create the fixed numeric test data, independent of Darwin CLI execution."""
from collections import Counter
import json
import lzma
from pathlib import Path
from struct import pack
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from merge import read, check, digest, mac_source, SOURCE, SINGLE


def main(root, expanded, region, two, mobile, runtime, dest):
    sys.path[:0] = [str(expanded), str(region), str(two), str(root)]
    read(two/"fixtures.py", "86e0afa324416b4690fccdf0dd77717ba0905649e33fbdfe6555a05669beba31")
    read(two/"tw_reference.py", "ff973d2dbfa083aaec9a152fb50ceca3923bb8b0b152efb656266261c8704fa5")
    from fixtures import PREP, EXAMPLES, RUNTIME, ORIGINAL
    from hepta.hia_agent_assembly import assemble_program
    import oracle
    ledger = json.loads(read(two/"results.json",
                            "131abae06ce8b3f89c13eae06659949bcb36a6582029c993e0a87b3bede39359"))
    source = read(two/"objects.hepta.inc", SOURCE)
    single = read(mobile/"single.hepta.inc", SINGLE)
    mac = mac_source(source, single)
    check(digest(mac) == "9aa92bf6788275919f1daee8270cc5cfa24fa8a1940f5d667e4028d278bf5bf3", "Darwin emitter")
    model = oracle.model(root)
    report = {"assemblers": {}, "cases": {}}
    for name, raw, key in [
        ("linux", source, "34413d50f011350ecbc45bddbdac8bb28deb14b5153a1bb01066676030a37c83"),
        ("macos", mac, "f3f291b01ac2435cfdcd8a841277651cedca8b6673b14797e2f30adc08a49f02"),
    ]:
        elf, code = model(raw)
        check(digest(elf) == key, "independent compiler model")
        report["assemblers"][name] = dict(source=digest(raw), elf=key, body=digest(code),
                                           core=assemble_program(raw).sha256)

    def trusted(name):
        return read(runtime/name, RUNTIME[name])

    programs = []
    for i, path in enumerate(EXAMPLES):
        item = ledger[path]
        raw = trusted(path)
        check(digest(raw) == item["source"] and item["object"] == ORIGINAL[i], "source/object")
        ref = ModuleType("independent_reference")
        exec(trusted(PREP[i]+"independent_reference.py"), vars(ref))
        sys.modules["independent_reference"] = ref
        samples = {}
        exec(trusted(PREP[i]+"fixed_fixtures.py"), samples)
        batch = samples["fixed_cases" if i else "cases"]()
        rows = []
        status_counts = Counter()
        for case, expected in zip(batch, item["cases"], strict=True):
            data = case["wire" if i else "input"]
            n = case["output_bytes"]
            status, body = ref.expected(data, n)
            if body is None:
                body = b"\xa5"*n
            receipt = pack("<I", status) + body + data
            row = dict(name=case["name"], input=digest(data), length=len(data), capacity=n,
                       status=status, receipt=digest(receipt))
            check(len(body) == n and row == expected, ("fixed reference", row["name"]))
            rows.append(dict(name=row["name"], data=data.hex(), capacity=n, expect=receipt.hex()))
            status_counts[status] += 1
        check(len(rows) == (36, 32)[i], "case count")
        report["cases"][path] = dict(source=digest(raw), object=ORIGINAL[i], statuses=status_counts)
        programs.append(dict(source=raw.decode(), object=ORIGINAL[i], cases=rows))
    data = json.dumps(dict(programs=programs), sort_keys=True, separators=(",", ":")).encode()
    report["corpus"] = digest(data)
    with dest.open("xb") as f:
        f.write(lzma.compress(data))
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
