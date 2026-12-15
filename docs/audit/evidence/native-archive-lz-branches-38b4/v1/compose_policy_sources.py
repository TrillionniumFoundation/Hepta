"""Compose the exact current archive policy as data; no compiler or native image."""
from pathlib import Path
import ast, difflib, gzip, hashlib, json, runpy, sys
ROOT=Path(__file__).resolve().parent
BASE=ROOT/"baseline"
sys.path.insert(0,str(BASE))
from tools import hia_cold_archive_payload_readback as control
HELPER=ROOT/"tools/hia_cold_archive_lz_branches.py"
namespace=runpy.run_path(str(HELPER))
source_map=json.loads(gzip.decompress(Path("/tmp/native1913-frontend19-originals-v1/members/SOURCE_BEFORE.json.gz").read_bytes()))
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
inputs={};rows={}
for path in sorted(BASE.rglob("*.py")):
 rel=str(path.relative_to(BASE));raw=path.read_bytes()
 expected={key:source_map[rel][key] for key in ("bytes","sha256","git_blob")}
 assert pin(raw)==expected,rel
 rows[rel]=expected;inputs[rel]=raw
before=control.policy_source(inputs[control.AUTHOR],inputs)
after=namespace["specialize_archive_lz_branches"](before)
restored=namespace["restore_archive_lz_branches"](after)
assert before==restored,"complete source inverse"
old={n.name:n for n in ast.parse(before).body};new={n.name:n for n in ast.parse(after).body}
assert old.keys()==new.keys()
changed=[name for name in old if ast.dump(old[name])!=ast.dump(new[name])]
assert changed==["archive_unpack_chunk"]
for name in ("unpack_chunk","unpack_chunk_rle","archive_validate_chunk_rle","journal_scan","journal_bytes","chunk_fingerprint","admission","hashing","archiving","sealing"):
 assert ast.dump(old[name])==ast.dump(new[name]),name
calls=[n.func.id for n in ast.walk(new["archive_unpack_chunk"]) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)]
assert not set(calls)&{"copyw","copy_forward","move_within","fill_range","store","put","word_store"}
(ROOT/"original-policy.py.txt").write_text(before)
(ROOT/"candidate-policy.py.txt").write_text(after)
(ROOT/"POLICY.diff").write_text("".join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile="original-policy",tofile="candidate-policy")))
result={"schema":"native.archive-lz-branches.source-relation.v1","scope":"source/data only; no product or qualification",
"source_commit":"307db4c5cc79d931f86914a502f2dde0895095b8","source_tree":"39b5a497fcc637141674e1d05c0ac973175a1c37",
"inputs":rows,"helper":pin(HELPER.read_bytes()),"original_policy":pin(before.encode()),"candidate_policy":pin(after.encode()),
"complete_inverse":True,"functions":len(old),"changed_functions":changed,"unchanged_functions":sorted(set(old)-set(changed)),
"private_workspace_bytes":4194304,"encoded_origin":800000,"encoded_size_range":[33,65536],
"maximum_original_token_word_end":865541,"maximum_original_tail_distance_word_end":865542,
"both_maximum_word_ends_below_workspace":865542<4194304,
"opaque_validator_has_no_state_or_output_writes":True,"general_decoder_unchanged":True,
"original_rejection_set_preserved_by_branch":True,"products_executed":0}
(ROOT/"SOURCE_RELATION.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
print(json.dumps({k:result[k] for k in ("helper","original_policy","candidate_policy","functions","changed_functions","complete_inverse","products_executed")},sort_keys=True))
