# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recompute the messages and independent layout. A fresh run is needed to observe memory."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from observe import BUILDER, MAX, OUTPUT, STATE, WINDOWS, describe, digest, need, prior, reference

RECORDS = "e06f713498cbd12782ad9e94b7f9bd42b58078f023d3a4f78b1620ac0a0e19d4"


class Review:
    def __init__(self, records, ledger, model):
        self.m = model
        self.carry = {}
        self.requests = Counter()
        self.roles = Counter()
        self.bytes = self.steps = self.native = 0
        self.lines = {}
        need([r["index"] for r in records] == list(model.TESTED),"list")
        for r in records:
            i = r["index"]
            row = ledger[i]
            need(all(r[k] == row[k] for k in ("path","source","core"))
                 and r["image"] == r["text"] == row["output"] and r["assemblies"] == 2
                 and r["abi"] == model.ABI and r["format"] == "flat",i)
            self.lines[i] = list(reversed(r["checks"]))

    def __call__(self,i,label,raw,answer,role="positive",stream=None,start=False):
        ctl = role == "control"
        capacity = 1024 if ctl else OUTPUT
        size = 65536 if ctl else self.m.SIZE[i]
        tag = i,label
        record = self.lines[i].pop()
        expected = role if i == 640 else "dependency"
        need(record["symbol"] == "f0" and record["case"] == label and record["role"] == expected
             and record["denied"] is False and record["capacity"] == [capacity,size]
             and record["packet"] == digest(raw) and record["payload"] == digest(answer)
             and record["output"] == digest(answer.ljust(capacity,b"\0"))
             and record["result"] == (64 if stream is not None or ctl else len(answer))
             and 0 < record["steps"] <= record["budget"] == 3000000,tag)
        if stream is not None:
            key = i,stream
            need((key not in self.carry) == start and record["stream"] == stream
                 and record["start"] is start
                 and record["prior_state"] == (digest(bytes(size)) if start else self.carry[key]),tag)
            if role == "handoff":
                self.carry[key] = record["state"]
            else:
                self.carry.pop(key,None)
        if i == 640 and not ctl:
            need(len(record["parts"]) == 2 and record["window_builder"] == BUILDER,tag)
            spans = record["ranges"]
            need(not start or not spans,tag)
            need(record["bytes_sent"] == 2*(len(raw)+sum(r[1] for r in spans)) <= 2*MAX,tag)
            for j,(offset,width) in enumerate(WINDOWS):
                p = record["parts"][j]
                need((p["offset"],p["size"]) == (offset,width)
                     and p["descriptor"] == digest(describe(len(raw),j,spans))
                     and p["code"] == digest(reference(len(raw),j,spans))
                     and p["compared"] == width+capacity+4 <= MAX,tag)
            need(record["bytes_compared"] == STATE+2*(capacity+4),tag)
            self.native += 2
        else:
            need(record["bytes_compared"] == capacity+size+4,tag)
            if stream is None:
                need(record["initial"] == digest(raw) and record["bytes_sent"] == len(raw),tag)
            self.native += 1
        self.steps += record["steps"]
        self.bytes += record["bytes_compared"]
        self.roles[expected] += 1
        self.requests[i] += 1
        return answer


def main():
    root,ledger,events = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
    m = prior(root)
    from compare import read, LEDGER
    reference_set = json.loads((root/"vm_only.json").read_bytes())
    r = Review(read(events,RECORDS),read(ledger,LEDGER),m)
    r(640,"capacity",m.packet(m.INFO,[1,0,1,41,5,6],b"title/title"),
      m.result(b"HINFR001",4,0,0,9442160),"control")
    cases = [m.chain(r,j,*sample) for j,sample in enumerate(m.SAMPLES)]
    need(cases == reference_set["cases"] and r.steps == reference_set["steps"]
         and sum(r.requests.values()) == reference_set["calls"]
         and not any(r.lines.values()) and not r.carry,"coverage")
    need(r.roles == {"positive":3,"control":1,"handoff":24,"dependency":44}
         and r.native == 99 and sum(n for _,n in WINDOWS) == STATE,"count")
    print(json.dumps(dict(added=[640],requests=r.requests,native_runs=r.native,roles=r.roles,
                          vm_steps=r.steps,bytes_compared=r.bytes,events=RECORDS,
                          requested=9442160,capacity=STATE,windows=WINDOWS,builder=BUILDER,
                          service=False,results=cases),sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
