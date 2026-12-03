"""Retain complete diagnostic reports and all output file hashes."""
import base64
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
ROOT = Path(sys.argv[1]).resolve(strict=True)
files = []
selected = {}
for path in sorted(ROOT.rglob("*")):
    before = path.lstat()
    if stat.S_ISDIR(before.st_mode):
        continue
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError("only owned regular diagnostic files are admitted")
    with path.open("rb") as stream:
        raw = stream.read()
        after = os.fstat(stream.fileno())
    def stamp(s):
        return s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns
    if stamp(before) != stamp(after) or stamp(before) != stamp(path.lstat()) or len(raw) != before.st_size:
        raise ValueError("diagnostic file changed during read")
    relative = path.relative_to(ROOT).as_posix()
    row = {"path":relative,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    files.append(row)
    if relative == "report.json" or relative.endswith("-owner/result.json") or relative.endswith("-owner/command.json") or relative.endswith("-owner/stderr.log"):
        selected[relative] = {**row,"text":raw.decode("utf-8")}
packet = {"schema":"hepta.vm.fixed-diagnostic-full-report-custody.v1",
          "all_output_files_complete_sha256":files,"selected_full_reports":selected,
          "full_case_raw_channels_remain_in_artifact":True,"whole_qualification":False}
raw = (json.dumps(packet,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode()
if len(raw) > 8 << 20:
    raise ValueError("complete diagnostic report packet exceeds explicit 8MiB bound")
out = ROOT / "complete-report-packet.json"
out.write_bytes(raw)

# Durable bounded copy of this newly observed packet; never update an existing ref.
import subprocess
import time
deadline = time.monotonic() + 300
REPO = "TrillionniumFoundation/Hepta"
BRANCH = "evidence/hia-d93-matched-profile-custody-20261203-a0c846c577cc-v1"
def require(value, reason):
    if not value:
        raise ValueError(reason)
def remaining():
    left = deadline - time.monotonic()
    require(left > 0, "profile custody absolute deadline")
    return left
def api(endpoint, body):
    result = subprocess.run(["gh", "api", "--method", "POST", "repos/" + REPO + "/" + endpoint,
                             "--input", "-"], input=json.dumps(body).encode(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            check=True, timeout=min(30, remaining()))
    remaining()
    return json.loads(result.stdout)
def p(value):
    return {"bytes":len(value),"sha256":hashlib.sha256(value).hexdigest()}
require(os.environ["GITHUB_REPOSITORY"] == REPO, "actual observer repository")
tree, chunks = [], []
for number, offset in enumerate(range(0, len(raw), 512 << 10)):
    piece = raw[offset:offset + (512 << 10)]
    ascii_bytes = base64.b64encode(piece) + b"\n"
    require(len(ascii_bytes) <= 700 << 10, "bounded Git chunk")
    sha = hashlib.sha1(b"blob " + str(len(ascii_bytes)).encode() + b"\0" + ascii_bytes).hexdigest()
    created = api("git/blobs", {"encoding":"utf-8","content":ascii_bytes.decode()})
    require(created["sha"] == sha, "actual Git chunk bytes")
    name = "packet/%04d.base64" % number
    tree.append({"path":name,"mode":"100644","type":"blob","sha":sha})
    chunks.append({"path":name,"index":number,"offset":offset,"raw":p(piece),"ascii":p(ascii_bytes),"git_blob":sha})
index = {"schema":"hepta.vm.same-run-profile-full-custody.v1","packet":p(raw),
         "original_D93":"93dc38752bc4300664d57aee58086a7c6d92fda8",
         "candidate2":"885267e7bdfb607b106e5f748cec19825a851a36",
         "actual_observer":os.environ["GITHUB_SHA"],"chunks":chunks,
         "original_1800_gates_rerun":False,"candidate_adoption":False,"whole_qualification":False}
index_raw = (json.dumps(index,sort_keys=True,separators=(",",":"))+"\n").encode()
index_sha = hashlib.sha1(b"blob "+str(len(index_raw)).encode()+b"\0"+index_raw).hexdigest()
require(api("git/blobs",{"encoding":"utf-8","content":index_raw.decode()})["sha"] == index_sha, "actual index bytes")
tree.append({"path":"index.json","mode":"100644","type":"blob","sha":index_sha})
tree_sha = api("git/trees",{"tree":tree})["sha"]
commit = api("git/commits",{"tree":tree_sha,"parents":[os.environ["GITHUB_SHA"]],
                          "message":"Preserve actual paired cProfile tables and original oracle channels"})["sha"]
ref = api("git/refs",{"ref":"refs/heads/"+BRANCH,"sha":commit})
require(ref["ref"] == "refs/heads/"+BRANCH and ref["object"]["sha"] == commit, "new data-only ref differs")
actual = json.loads(selected["report.json"]["text"])
summary = {"schema":"hepta.vm.same-run-profile-summary.v1","status":actual["status"],
           "observer_seconds":actual["seconds"],"children":len(actual["children"]),
           "complete_semantic_comparisons":len(actual["semantic_comparisons"]),
           "original_controls_receipt_only":actual.get("prior_controls_are_original_diagnostic_history_only"),
           "root_history_fix":actual.get("current_root_history_fixture_fix_not_reclassified"),
           "whole_qualification":False,"candidate_adoption":False,
           "whole_1800_cost_distribution_claimed":False,
           "custody":{"branch":BRANCH,"commit":commit,"tree":tree_sha,"index_git":index_sha,
                      "index":p(index_raw),"packet":p(raw),"chunks":len(chunks)},
           "profiles":{}}
for kind, arms in actual.get("actual_matched_profiles",{}).items():
    summary["profiles"][kind] = {}
    for arm, data in arms.items():
        stats = data["complete_stats"]
        top = [{k:v for k,v in row.items() if k!="callers"}
               for row in sorted(stats,key=lambda row:row["self_seconds"],reverse=True)[:30]]
        summary["profiles"][kind][arm] = {**{k:v for k,v in data.items() if k!="complete_stats"},
                                          "full_stats_rows":len(stats),"top_self":top}
summary_raw=(json.dumps(summary,sort_keys=True,separators=(",",":"))+"\n").encode()
require(len(summary_raw) <= 1 << 20, "small complete summary bound")
(ROOT/"profile-summary.json").write_bytes(summary_raw)
remaining()
print("HIA_MATCHED_PROFILE_SUMMARY "+json.dumps(p(summary_raw),sort_keys=True),flush=True)
payload=base64.b64encode(summary_raw).decode()
for offset in range(0,len(payload),16000):
    print("HIA_MATCHED_PROFILE_PART "+str(offset//16000)+" "+payload[offset:offset+16000],flush=True)
remaining()
require(actual["status"] == "MATCHED_PROFILE_COMPLETE_SEMANTICS_EQUAL",
        "original matched profile held; complete packet still retained")
