"""Separate exact readback of static migration audit from its serialized evidence."""
import gzip, hashlib, json, pathlib, subprocess, sys, zipfile
repo,root,report,wheel=map(pathlib.Path,sys.argv[1:])
j=json.loads(gzip.decompress(report.read_bytes()))
tree=j["tree"]
lines=subprocess.check_output(["git","-C",str(repo),"ls-tree","-r","-z",tree]).split(b"\0")
index={r.split(b"\t")[1].decode():r.split(b"\t")[0].split()[-1].decode() for r in lines if r}
assert len(index)==j["tree_counts"]["all_leaves_metadata_only"]
m=j["package_module_inventory"]; h=j["hepta_source_inventory"]
assert set(m)=={k for k in index if k.startswith("hepta/") and k.endswith(".py")}
assert set(h)=={k for k in index if k.endswith(".hepta")}
for path,e in {**m,**h}.items():
 b=(root/path).read_bytes()
 assert hashlib.sha256(b).hexdigest()==e["sha256"] and len(b)==e["bytes"]
 assert e["git_oid"]==index[path] and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==index[path]
 if path in m:
  assert len(b.splitlines())==e["lines"]
  for child in e["static_package_dependencies"]: assert path in m[child]["static_package_callers"]
  for caller in e["static_package_callers"]: assert path in m[caller]["static_package_dependencies"]
assert sum(len((root/p).read_bytes().splitlines()) for p in m)==j["tree_counts"]["exact_package_python_lines"]
w=j["retained_installed_wheel"]
assert hashlib.file_digest(wheel.open("rb"),"sha256").hexdigest()==w["sha256"]
with zipfile.ZipFile(wheel) as z:
 assert z.testzip() is None and len(z.infolist())==w["members_crc_ok"]
 py={n for n in z.namelist() if n.startswith("hepta/") and n.endswith(".py")}
 assert py==set(m)|set(w["copied_tool_python_members"])
 for p in m: assert z.read(p)==(root/p).read_bytes()
 for p,r in w["copied_tool_python_members"].items(): assert z.read(p)==(root/r["origin"]).read_bytes()
 assert set(w["hepta_member_source_matches"])=={n for n in z.namelist() if n.endswith(".hepta")}
 for p,r in w["hepta_member_source_matches"].items():
  b=z.read(p)
  assert hashlib.sha256(b).hexdigest()==r["sha256"] and r["exact_source_paths"]
  assert set(r["exact_source_paths"])=={k for k,e in h.items() if e["sha256"]==r["sha256"]}
  assert all(b==(root/k).read_bytes() for k in r["exact_source_paths"])
 for p,b in w["actual_entry_points"].items(): assert z.read(p).decode()==b
print(json.dumps({"status":"EXACT_STATIC_AUDIT_READBACK_PASS","tree":tree,"leaves":len(index),"package_python":len(m),"hepta":len(h),"wheel_members":len(z.infolist()),"report_sha256":hashlib.sha256(report.read_bytes()).hexdigest()},sort_keys=True))
