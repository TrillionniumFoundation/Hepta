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
payload=base64.b64encode(raw).decode()
parts=(len(payload)+15999)//16000
print("HIA_VM_PROFILE_PACKET "+json.dumps({"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"parts":parts},sort_keys=True),flush=True)
for i in range(parts):
    print("HIA_VM_PROFILE_PART "+str(i)+" "+payload[i*16000:(i+1)*16000],flush=True)
