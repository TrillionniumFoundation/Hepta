"""Independently decode one retained original native-cold owner receipt as data."""
from pathlib import Path
import hashlib
import json
import stat
import struct

ROOT = Path(__file__).resolve().parent
ORIGINAL = Path("/tmp/runtime-private-header-cold1919-result-49869637611")


def pin(b):
    return {"bytes":len(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),
            "sha256":hashlib.sha256(b).hexdigest()}


def snap(p):
    b=p.read_bytes()
    s=p.lstat()
    assert stat.S_ISREG(s.st_mode)
    return b, {"pin":pin(b),"physical":[s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]}


paths = [ORIGINAL/"selected/chain/cold/process-owner.receipt",
         ORIGINAL/"selected/chain/qualification.json",
         ORIGINAL/"reader-inputs/generate_hia_cold_replay_owner.py",
         ROOT/"public/coldOwnerAuthor.json",
         Path(__file__).resolve()]
loaded = [snap(p) for p in paths]
raw, chain_raw, author, public_raw = [x[0] for x in loaded[:4]]
assert pin(raw)["git_blob"] == "3ea0beb2410a0996215c0832d2b3b085c9789934"
public = json.loads(public_raw)
assert author == public["content"].encode()
assert pin(author)["git_blob"] == public["sha"] == "66381098f066c542fa45d2f014547269ca998a63"
h = struct.unpack_from("<32Q",raw)
assert raw[:8] == b"HIACOR01" and h[28] == 1 and h[29:] == (0,0,0)
assert len(raw) == 256+h[18]*48+h[16]*40 == 848
identities = [struct.unpack_from("<6Q",raw,256+i*48) for i in range(h[18])]
events = [struct.unpack_from("<5Q",raw,256+h[18]*48+i*40) for i in range(h[16])]
assert len(set((x[0],x[1]) for x in identities)) == len(identities)
assert h[1] == 2 and h[6] == 180 and h[7] == 3000000000
assert h[5]-h[4] == 180000000000 and h[20]-h[19] == 3000000000
assert h[9] == 124 and h[10] == 1 and h[11] == 0
assert h[12] == h[13] == h[22] == 1
assert h[14] == h[15] == h[17] == h[21] == h[24] == 0
assert h[19] >= h[5] and h[19] <= h[23] <= h[20]
assert any(e[0] == 5 and e[2] == h[8] and e[4] == 124 for e in events)
chain = json.loads(chain_raw)
assert chain["source_head"] == "352d4edc034859c31fc18eb33c47b36e7d79ee65"
assert chain["qualification_wall_limit_seconds"] == 180 and chain["cleanup_wall_limit_seconds"] == 3
assert not chain["passed"] and not chain["whole_cold_qualified"] and not chain["production_activated"]
assert len(chain["commands"]) == 1
command = chain["commands"][0]
assert command["label"] == "full-cold" and command["returncode"] == 1
assert command["observer_timeout_seconds"] == 360 and command["elapsed_ns"] == 200826424589
assert command["elapsed_ns"] < 360000000000 and command["terminal"]
assert not command["native_descendants_only"]  # Earlier rc==0 check prevented this certification.
assert {str(p):x[1] for p,x in zip(paths,loaded)} == {str(p):snap(p)[1] for p in paths}
report = {"schema":"hepta.root.cold-original-owner-readback.v1","passed":True,
          "original_run":49869637611,"original_job":153676067273,
          "raw_receipt":pin(raw),"original_chain":pin(chain_raw),"full_public_author":pin(author),
          "status":2,"leader_returncode":124,"original_cold_passed":False,
          "work_budget_ns":h[5]-h[4],"observed_stop_minus_start_ns":h[19]-h[4],
          "cleanup_budget_ns":h[7],"cleanup_ns":h[23]-h[19],
          "original_leader_reaped":True,"kernel_echild":True,"final_empty_scan":True,
          "outer_elapsed_ns":command["elapsed_ns"],"outer_limit_seconds":360,
          "outer_timeout_expired":False,"later_chain_stages_executed":False,
          "native_descendants_only_certified":False,"slow_semantic_node_identified":False,
          "identity_record_order":["pid","starttime_ticks","pgrp","session","parent_pid","flags"],
          "raw_header":list(h),"raw_identities":[list(x) for x in identities],"raw_events":[list(x) for x in events],
          "inputs_before_and_after":{str(p):x[1] for p,x in zip(paths,loaded)},
          "root_complete_239584296_byte_artifact_read":False,
          "scope":"Complete selected original receipt and chain, decoded against complete fixed public author. Original full ZIP custody is separate. No new project import, native execution, process probe, or changed budget."}
out = ROOT/"COLD_OWNER_ROOT_READBACK.json"
assert not out.exists()
out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
(ROOT/"COLD_ORIGINAL_RECEIPT.hex").write_text(raw.hex()+"\n")
print(json.dumps({k:report[k] for k in ["passed","original_cold_passed","observed_stop_minus_start_ns","cleanup_ns","outer_elapsed_ns","native_descendants_only_certified"]}))

