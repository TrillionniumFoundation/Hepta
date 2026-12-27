"""Reject a genuine broken call and replay a minimal agent-supplied repair."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import cases, split, s

doc, pin, _ = cases()["general"]
parts = list(split(doc, 64))
entries = []
s.asm._parse_assembly_document(parts[0], locations=entries)
foreign = {f["name"] for f in doc["functions"][64:]}
target = next(x for x in entries if x["kind"] == "function_reference" and x["value"] in foreign)
start, end = target["byte_start"], target["byte_end"]
name = target["value"]
assert parts[0][start:end].decode() == name
edited = parts.copy()
edited[0] = parts[0][:start] + b"missing_provider" + parts[0][end:]
got = s.choices(edited, ["also_missing", name])
failed, restored = got["candidates"]
assert not failed["accepted"] and failed["code"] == "E_HIA_CALL"
assert restored["accepted"] and restored["review"]["ordinary_verifier"] == "E_HIA_LIMIT"
assert restored["review"]["core_sha256"] == pin and restored["review"]["checked_bodies"] == 310
assert got["failure"]["details"]["span"]["byte_start"] == start
assert got["original_spelling"] == "missing_provider" and got["selected"] is None and not got["applied"]
assert restored["revised_unit_sha256"] == s.digest(parts[0])
assert restored["review"]["package_sha256"] == json.loads((Path(__file__).parent/"observed.json").read_bytes())["general"][0]["package_sha256"]
print(json.dumps(got, sort_keys=True, indent=2))
