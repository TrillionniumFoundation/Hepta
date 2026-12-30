"""Check registered bytes as data. Does not import the emitter, link or load ELF."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from decode import ENTRY, SLOW, END, TABLES, TEXT, Reader, digest, extract, need
from claims import finite, prove

ROOT = HERE.parents[1]
SOURCE = "ff4ad7c1456d47ed0bb61ca5bb818fd36ac7b96cd6bb50c8a6b906c200c2be0a"
CORE = "fb52d2d9763e7ae54d515912e7eba3ab2260d469c14b2f400e087998443999b3"
OBJECT = "c2ffa35fd1e3a775da106de9b6df9469386e8e6beae32f8e8a41db9d76c87448"
SHARED = "d00de53f618700f57b0799834f1e5cbe95417c0446db5d8bda4b89d0888c9adb"
STORE16 = "d1bd2de12fef67b576b6558dd627f1939bf96858afc9f367302fc56b07ad600b"
TRIAL = "20af602f8937d2205e8753a451b11db9c6171a2d5213ae83bc535116628e3e73"
CONFIRM = "139adc22e06a0cc8476fcb739a4aed1e78e947357af40e4f7543847da6ba971e"


def read(file):
    need(file.is_file() and not file.is_symlink(), "regular file required")
    with file.open("rb") as stream:
        raw = stream.read(131073)
    need(len(raw) <= 131072, "oversized file")
    return raw


def arguments(doc, export=False):
    parser = ArgumentParser(description=doc)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--short",type=Path,help="directory with the two retained measurements")
    if export:
        parser.add_argument("--queries",type=Path,help="new directory for independent SMT-LIB replay")
    return parser.parse_args()


def inputs(args):
    receipts = args.short or args.root/"experiments/hia_short_inputs"
    return (read(args.root/"experiments/hia_state_workloads/tasks.hepta"),
            read(receipts/"results.json"),read(receipts/"confirmed.json"),
            read(args.folder/"store16.o"),read(args.folder/"image.o"),read(args.folder/"hia_short.so"))


def verify(source, trial, confirmation, old, obj, so, queries=None):
    need(z.get_version_string() == "4.15.4", "solver version")
    need(digest(source) == SOURCE, "source identity")
    need(digest(trial) == TRIAL and digest(confirmation) == CONFIRM, "measurement identity")
    need(digest(old) == STORE16, "reference object")
    a,b = json.loads(trial)["build"],json.loads(confirmation)["build"]
    meta = a["candidate"]
    need(b["candidate"] == meta and meta["core"] == CORE and meta["entry"] == ENTRY and
         meta["text_bytes"] == TEXT and meta["guard_and_fast_path_bytes"] == SLOW-ENTRY,
         "measurement metadata")
    for record in (a,b):
        need(record["objects"]["hia_short"] == OBJECT and record["images"]["hia_short"] == SHARED
             and record["objects"]["hia_store16"] == STORE16, "registered images")

    text, first = extract(obj,False)
    linked, second = extract(so,True)
    ranges = []
    for begin,end in ((ENTRY,SLOW),*TABLES):
        need(text[begin:end] == linked[begin:end], "object and linked bytes disagree")
        ranges.append(dict(offset=begin,bytes=end-begin,sha256=digest(text[begin:end]),
                           object_file=first+begin,shared_file=second+begin))
    entry = Reader(text).decode()
    need(entry == Reader(linked).decode(), "different decoding")
    domain = finite(text)
    claims = prove(entry,queries)

    # The old wrapper is identical before linking. After linking its sole
    # private call has a different displacement, checked by extract().
    previous = old[64:64+0x11a20]
    need(text[SLOW:END] == previous[0x68f:0x7ed] and
         text[SLOW:0x961] == linked[SLOW:0x961] and text[0x965:END] == linked[0x965:END],
         "fallback wrapper differs")
    need(text[TABLES[0][0]:] == previous[0x800:], "reference tables differ")
    need(meta["entry_sha256"] == ranges[0]["sha256"], "entry identity")
    for observed,expected in zip(ranges[1:],meta["tables"]["json_marks"],strict=True):
        need({k:observed[k] for k in ("offset","bytes","sha256")} == expected, "table identity")
    need(digest(obj) == OBJECT, "whole object identity")
    need(digest(so) == SHARED, "whole DSO identity")
    return dict(schema="hepta.hia.experiment.short-entry-check.v1",
                source_sha256=SOURCE,core_sha256=CORE,trial_sha256=TRIAL,confirmation_sha256=CONFIRM,
                old_object_sha256=STORE16,object_sha256=OBJECT,shared_sha256=SHARED,
                entry=ranges[0],tables=ranges[1:],domain=domain,
                fallback_wrapper_object_sha256=digest(text[SLOW:END]),
                dispatch_nodes=len(entry.branches),lengths=list(range(16)),
                z3_version=z.get_version_string(),sat_premises=len(claims),unsat_negations=len(claims),
                obligations=claims,source_semantics="manual, scoped to frozen HIA",
                fast_path_footprint_and_return_checked=True,whole_program_proved=False,
                fallback_proved=False,production_qualified=False,producer_invoked=False,
                native_image_executed=False)


if __name__ == "__main__":
    args = arguments(__doc__,True)
    queries = []
    report = verify(*inputs(args),queries=queries)
    if args.queries:
        args.queries.mkdir(mode=0o700)
        for i,q in enumerate(queries):
            (args.queries/f"claim-{i:02}.smt2").write_text(q,encoding="ascii")
    print(json.dumps(report,indent=2,sort_keys=True))
