"""Audit two cold Store builds against independently constructed requests and results."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
NATIVE = {"./direct": 1, "./journal":250, "./release/hia-agent-store-init":1, "./release/hia-agent-store":125}
HOST = {"cat","chmod","cmp","cp","dirname","install","mkdir","realpath","sha256sum","timeout"}
SOURCES = ("generate.py","journal.hepta","run.sh","prepare.py","trial.py")
CASES = dict(insert=56,rollback=1,absent=2,found=60,conflict=4,duplicate=2)


def need(ok, label):
    if not ok:
        raise ValueError(label)


def digest(value):
    return sha256(value).hexdigest()


def pin(path):
    need(path.is_file() and not path.is_symlink(), path.name)
    return digest(path.read_bytes())


def trace(path):
    hits = Counter()
    for line in path.read_text().splitlines():
        need("connect(" not in line and "execveat(" not in line, "unexpected transport")
        if "execve(" in line:
            found = re.match(r'^\s*\d+\s+execve\("([^"]+)",',line)
            need(found and " = -1" not in line, "execve failure")
            hits[found[1]] += 1
    allowed = set(NATIVE) | {"/bin/bash"} | {"/usr/bin/"+name for name in HOST}
    need(set(hits) == allowed and hits["/bin/bash"] == 1, "process vocabulary")
    need({k:hits[k] for k in NATIVE} == NATIVE and hits["/usr/bin/timeout"] == sum(NATIVE.values()),
         "native invocations")
    return dict(counts=dict(hits), sha256=pin(path))


def fields(raw):
    # Compare the entire protocol, separating only two 16-byte receipt fields.
    # No semantic claim is made for these fields. Keep the raw stream digest.
    buf, at = bytearray(raw), 0
    ids = Counter()
    while at < len(raw):
        magic = raw[at:at+8]
        if magic == b"HIATXR01":
            width = 80
        elif magic == b"HIAWTA01":
            width = 256
            ids["commit"] += 1
            buf[at+192:at+208] = bytes(16)
        elif magic == b"HIAQRF01":
            _, kind, table, _, _, size, _, reserved = struct.unpack_from("<8s7Q", raw, at)
            need(table == 4 and reserved == 0 and kind in (1,2,3,4), "query")
            width = 64+size
            if kind == 4:
                need(size == 416, "footer")
                ids["query"] += 1
                buf[at+224:at+240] = bytes(16)
        else:
            raise ValueError("unknown reply header")
        at += width
    need(at == len(raw) and ids["query"] == 1, "reply end")
    return bytes(buf), ids


def audit(root):
    reference = {}
    results = {}
    for k in ("first","second"):
        trial = root/("check3-"+k)
        cold = root/"cold"/k
        need(not (cold.parent/(k+".err")).read_bytes() and not (cold/"state/state.sqlite3").exists(), "host")
        observed = trace(cold.parent/(k+".log"))
        observed["checked_sha256"] = pin(cold/"checked.sha256")
        observed["suite"] = json.loads((root/("fresh3-"+k+".json")).read_bytes())
        streams = {}
        for owner,folder in (("oracle",trial/"observer"), ("native",cold/"runs")):
            need(len(list(folder.iterdir())) == 375, "number of files")
            totals = Counter()
            responses = []
            normalized = []
            checked = []
            for ext in ("request","verdict","reply"):
                for i in range(125):
                    label = f"{i:03d}."+ext
                    path = folder/label
                    raw = path.read_bytes()
                    if ext == "reply":
                        responses.append(pin(path))
                        raw, ids = fields(raw)
                        totals.update(ids)
                        normalized.append(digest(raw))
                    else:
                        checked.append(f"{pin(path)}  runs/{label}\n")
                    need(reference.setdefault(label, raw) == raw, "different " + label)
            need(totals == dict(commit=56,query=125) and
                 "".join(checked).encode() == (cold/"checked.sha256").read_bytes(), "request/decision ledger")
            streams[owner] = dict(raw=digest("".join(responses).encode()),
                                  projected=digest("".join(normalized).encode()))
        observed["responses"] = streams
        results[k] = observed
    return dict(builds=results, sources={p:pin(HERE/p) for p in SOURCES})


def validate(data):
    need(data["sources"] == {p:pin(HERE/p) for p in SOURCES}, "source pins")
    need(set(data["builds"]) == {"first","second"}, "complete")
    builds = list(data["builds"].values())
    for row in builds:
        need({k:row["counts"][k] for k in NATIVE} == NATIVE, "native")
        suite = row["suite"]
        need(suite["frames"] == 125 and suite["records"] == 56 and suite["counts"] == CASES, "journal")
        need(suite["checks"]["refused"] == 373 and suite["checks"]["accepted"] == 6, "boundaries")
        need(suite["client_sha256"] == "3349eedd17c93724c59fd8d1a7f6fd1001ab1f02df5ad7fd2b9abd0e5aab6d37"
             and suite["owner_sha256"] == "133d2faea38dca23389eaaa3e1616c8b3231cc93f3269738a9b35bd566e2041e",
             "image identities")
    need(len({x["sha256"] for x in builds}) == 2 and len({x["checked_sha256"] for x in builds}) == 1, "runs")
    need(len({r["projected"] for x in builds for r in x["responses"].values()}) == 1, "receipt comparison")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        data = audit(Path(sys.argv[1]).resolve(strict=True))
        validate(data)
        print(json.dumps(data,indent=2,sort_keys=True))
    elif len(sys.argv) == 1:
        saved = HERE/"observed.json"
        need(pin(saved) == "b911eb54f7f808e8006c7316dd84a30689affb582a05244392fd87839ca833dd", "retained summary")
        validate(json.loads(saved.read_bytes()))
        print("Two traced builds and two oracle runs. All 125 requests and decisions agree across runs.")
    else:
        raise SystemExit("usage: verify.py [WORK]")
