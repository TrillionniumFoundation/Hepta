"""Derive private input fixtures from the published, redacted SSH observations."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parents[1]/"docs/evidence/hia-mcp-e61e613/compiler"


def digest(b):
    return sha256(b).hexdigest()


def need(ok, what):
    if not ok:
        raise ValueError(what)


def prepare(corpus, out):
    out.mkdir(mode=0o700)
    records = []
    for member in ("cross_worker", "local_worker"):
        path = corpus/(member+".json")
        need(digest(path.read_bytes()) == {
            "cross_worker":"0f507f64c2addcf5b9fb77a0002be2c3b50783064ce2806115eb19f9024c649d",
            "local_worker":"5ebbba8faba10ae901b1b7820fe093b1559be4df7c5b07ace6a045fe0f00f66b",
        }[member], "SSH report")
        report = json.loads(path.read_bytes())
        need(report["terminal_jobs"] == 28 and len(report["sequence"]) == 29, "inputs")
        ids = {}
        for row in report["sequence"]:
            record = json.dumps(row, sort_keys=True, separators=(",",":"))
            key = row["report_sha256"]
            tick = ids.setdefault(key, str(len(ids)+1))
            records.append((key, digest(record.encode()), row["tool"], record, tick))
    need(len(set(records)) == 56 and len({r[0] for r in records}) == 56, "coverage")

    retained = set()
    plan = []
    pins = []

    def case(cmd, row, result):
        idx = f"{len(plan):03d}"
        key, request, tool, response, tick = [s.encode("ascii") for s in row]
        body = cmd.encode("ascii") + struct.pack("<BBQ",len(tool),len(tick),len(response)) + key+request+tool+response+tick
        verdict = struct.pack("<3Q",result,len(retained),len(retained)+(result==1)) if result else b""
        plan.append(idx+" "+("0" if result else "2")+"\n")
        for suffix,raw in (("in",body),("out",verdict)):
            name = idx+"."+suffix
            (out/name).write_bytes(raw)
            pins.append(digest(raw)+"  "+name+"\n")

    case("Q",records[0],5)
    case("R",records[0],3)
    case("Q",records[0],5)
    for fields in records:
        case("I",fields,2 if fields[0] in retained else 1)
        retained.add(fields[0])
    for fields in sorted(set(records)):
        case("Q",fields,4)
    for i, value in enumerate(("0"*64,"hia_verify","changed","99"),1):
        other = list(records[0])
        other[i] = value
        case("I",other,0)
        case("Q",records[0],4)
    need(len(plan) == 125, "trial count")
    raw = "".join(plan).encode("ascii")
    (out/"plan").write_bytes(raw)
    pins.append(digest(raw)+"  plan\n")
    raw = "".join(pins).encode("ascii")
    (out/"checksums").write_bytes(raw)
    print(digest(raw))


if __name__ == "__main__":
    prepare(CORPUS, Path(sys.argv[1]).resolve())
