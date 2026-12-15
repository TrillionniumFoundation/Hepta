"""Read the single original aa912 construct/export artifact; execute no product.

All ZIP members receive a complete CRC/size/SHA256/Git-blob read. Source maps,
original call receipts, seven stages, 48 products and 1,913 exported source
files are checked independently. This reader does not grant cold/delivery scope.
"""
import argparse, gzip, hashlib, io, json, os, stat, time, traceback, zipfile
from pathlib import Path, PurePosixPath
HEAD = "aa91273099b1b7e4b358d7e4e19bb2b3263753d3"
TREE = "4631ffb3b1c0f1459361e0c22c1bf33d5c4dc94b"
SOURCE_BYTES = 704286500
NATIVE_SOURCE_BYTES = 350589660
RUN_ID = 49472858864
JOB_ID = 152297281219
ARTIFACT_ID = 16848759119
EXPECTED_ARCHIVE = {"bytes":95792395,"sha256":"f927c6f05ddb7bd3e03545fce3c998d60bbdcdee5d5605f8c79532bc5bd7d37a"}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--archive", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
assert ARTIFACT_ID is not None and EXPECTED_ARCHIVE is not None, "unbound original artifact"
root=args.output.absolute()
assert not root.exists() and root.parent.is_dir()
assert not any(p.is_symlink() for p in (root, *root.parents))
root.mkdir(mode=0o700)
started=time.monotonic()
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}


def small_pin(p):return {k:p[k] for k in ("bytes","sha256")}


def canon(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()


def save(name,raw):
 p=root/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return pin(raw)


def tree(rows):
 base={}
 for row in rows:
  d=base;parts=row["path"].split("/")
  for part in parts[:-1]:d=d.setdefault(part,{})
  assert parts[-1] not in d and row["mode"] in ("100644","100755")
  d[parts[-1]]=(row["mode"],row["git_blob"])
 def walk(d):
  seq=[]
  for name,value in d.items():
   if isinstance(value,dict):mode,sha="40000",walk(value);key=name.encode()+b"/"
   else:mode,sha=value;key=name.encode()
   seq.append((key,mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha)))
  raw=b"".join(v for _,v in sorted(seq))
  return hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
 return walk(base)


selected={
"observation/RESULT.json","observation/SOURCE_BEFORE.json.gz","observation/SOURCE_AFTER.json.gz",
"observation/construct.stdout","observation/construct.stderr","observation/export.stdout","observation/export.stderr",
"build/qualification.json","export/qualification.json","inputs/preparation/report.json",
"inputs/preparation/source-manifest.json","inputs/preparation/source-manifest.hiasxm",
"inputs/preparation/after-source-pins.json","build/toolchain/source.manifest.hiasxm",
"build/toolchain/toolchain.manifest.hiasxm"
}
result={"schema":"hepta.audit.aa912-construct-export-original-data-readback.v1","status":"RUNNING",
 "run_id":RUN_ID,"job_id":JOB_ID,"artifact_id":ARTIFACT_ID,"source_reexecuted":False,
 "native_executed":False,"whole_cold_qualified":False,"whole_native_delivery_qualified":False}
try:
 archive_raw=args.archive.read_bytes()
 assert small_pin(pin(archive_raw))==EXPECTED_ARCHIVE
 result["archive"]=pin(archive_raw)
 result["archive_storage"]="Original immutable GitHub Actions artifact; local read-only transport copy."
 rows=[];members={};seen=set();unique={}
 with zipfile.ZipFile(io.BytesIO(archive_raw)) as z:
  infos=z.infolist()
  assert len(infos)==2037 and sum(i.file_size for i in infos)<2*1024*1024*1024
  for info in infos:
   path=PurePosixPath(info.filename)
   assert not path.is_absolute() and ".." not in path.parts and "\\" not in info.filename and not info.is_dir()
   assert info.filename not in seen and stat.S_IFMT(info.external_attr>>16) in (0,stat.S_IFREG)
   assert not info.flag_bits & 1 and info.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
   assert not any(part in ("", ".", "..") for part in info.filename.split("/"))
   seen.add(info.filename)
   sh=hashlib.sha256();gh=hashlib.sha1(b"blob "+str(info.file_size).encode()+b"\0");size=0;parts=[]
   with z.open(info) as f:
    while True:
     b=f.read(1048576)
     if not b:break
     size+=len(b);assert size<=info.file_size
     sh.update(b);gh.update(b)
     if info.filename in selected:parts.append(b)
   assert size==info.file_size
   row={"path":info.filename,"bytes":size,"sha256":sh.hexdigest(),"git_blob":gh.hexdigest(),"crc32":info.CRC,"zip_mode":info.external_attr>>16,"compressed_bytes":info.compress_size}
   rows.append(row);unique.setdefault((size,sh.hexdigest()),info.filename)
   if info.filename in selected:members[info.filename]=b"".join(parts)
 required=selected-{"build/toolchain/toolchain.manifest.hiasxm"}
 assert required<=members.keys(),sorted(required-members.keys())
 assert sum(map(len,members.values()))<8*1024*1024
 outer=json.loads(members["observation/RESULT.json"])
 assert outer["status"]=="PASS" and outer["source_head"]==HEAD
 assert outer["source_tree"]==TREE
 assert outer["source_unchanged"] is True and outer["source_modified"] is False and outer["source_state_unchanged"]
 assert outer["runner_unchanged"] and not outer["postflight_errors"] and not outer["changed_sources"]
 assert outer["captured_inputs_before"]==outer["captured_inputs_after"] and outer["all_captured_inputs_attempted"]
 for name in ("preparation_reexecuted","preseed_reexecuted","prior_qualification_transferred","whole_cold_qualified","whole_native_delivery_qualified"):
  assert outer[name] is False
 assert [r["label"] for r in outer["calls"]]==["construct","export"]
 for row,limit in zip(outer["calls"],(480,180)):
  assert row["returncode"]==0 and row["terminal"] and row["leader_terminal"] and row["process_group_terminal"]
  assert row["observer_timeout_seconds"]==limit and not row.get("observer_timeout",False)
  for stream in ("stdout","stderr"):
   assert small_pin(pin(members["observation/"+row["label"]+"."+stream]))==row[stream]
  inner_name=("build" if row["label"]=="construct" else "export")+"/qualification.json"
  assert small_pin(pin(members[inner_name]))==small_pin(row["original_qualification"])
 maps=[]
 for label,key in (("SOURCE_BEFORE","source_before"),("SOURCE_AFTER","source_after")):
  raw=gzip.decompress(members["observation/"+label+".json.gz"]);rr=json.loads(raw);maps.append(rr)
  assert len(rr)==11239 and len({r["path"] for r in rr})==11239
  assert all(r["matches_git"] and r["git_blob"]==r["expected_git_blob"] and r["actual_mode"]==(0o755 if r["mode"]=="100755" else 0o644) for r in rr)
  assert sum(r["bytes"] for r in rr)==SOURCE_BYTES
  assert tree(rr)==outer["source_tree"]
  assert not outer[key]["errors"] and not outer[key]["unknown"] and outer[key]["files"]==11239
  assert small_pin(pin(raw))==small_pin(outer[key])
 assert maps[0]==maps[1]
 build=json.loads(members["build/qualification.json"]);export=json.loads(members["export/qualification.json"])
 assert build["passed"] and export["passed"]
 assert build["source_head"]==export["source_head"]==outer["source_head"]
 assert build["source_count"]==export["current_source_count"]==1913 and len(build["stages"])==7
 assert build["native_qualification_limit_seconds"]==180 and build["native_cleanup_limit_seconds"]==3 and build["outer_observer_limit_seconds"]==360
 assert build["terminal"] and build["current_source_hashes_preserved"] and build["no_python_or_host_compiler_descendant"]
 assert [x["mode"] for x in export["cases"]]==[0,1]
 assert all(x["passed"] and x["returncode"]==0 for x in export["cases"])
 assert export["all_exported_files_exact"] and export["no_legacy_language_files"] and export["no_compiled_images"] and export["construction_input_sources_unchanged"]
 for r in (build,export):assert not r["whole_cold_qualified"] and not r["whole_native_delivery_qualified"]
 assert small_pin(pin(members["inputs/preparation/report.json"]))==small_pin(build["preparation"])
 assert small_pin(pin(members["build/qualification.json"]))==small_pin(export["build"])
 source_manifest=json.loads(members["inputs/preparation/source-manifest.json"])
 assert len(source_manifest)==1913
 rowmap={r["path"]:r for r in rows}
 prefix="export/run/source/"
 exported={p[len(prefix):]:r for p,r in rowmap.items() if p.startswith(prefix)}
 assert exported.keys()==source_manifest.keys()
 assert all(exported[n]["sha256"]==digest for n,digest in source_manifest.items())
 for name,expected in build["installed"].items():
  assert small_pin(rowmap["build/toolchain/"+name])==expected
 assert len(build["installed"])==48 and sum(r["bytes"] for r in exported.values())==NATIVE_SOURCE_BYTES
 assert small_pin(pin(members["inputs/preparation/report.json"]))=={"bytes":40458,"sha256":"2a917654a41fb84ede9d7c8621d1b93e481bf80811aee9c4c471c736f5436fdb"}
 for name,raw in members.items():save("members/"+name,raw)
 manifest={"archive":result["archive"],"members":rows}
 save("MANIFEST.json",canon(manifest))
 result.update(status="PASS",members=len(rows),expanded_bytes=sum(r["bytes"] for r in rows),
  unique_members=len(unique),unique_bytes=sum(k[0] for k in unique),
  original_outer=pin(members["observation/RESULT.json"]),
  original_build=pin(members["build/qualification.json"]),
  original_export=pin(members["export/qualification.json"]),
  source_head=HEAD,source_tree=TREE,source_files=11239,source_bytes=SOURCE_BYTES,
  source_maps_equal=True,independent_source_tree=tree(maps[0]),
  original_outer_wall_seconds=outer["wall_seconds"],
  original_calls=[{k:r[k] for k in ("label","returncode","terminal","elapsed_ns","observer_timeout_seconds")} for r in outer["calls"]],
  native_source_count=1913,native_source_bytes=NATIVE_SOURCE_BYTES,
  installed_products=len(build["installed"]),stages=build["stages"],
  all_zip_members_crc_size_sha_git_checked=True,
  all_native_export_bytes_match_original_manifest=True,
  all_installed_product_bytes_match_original_report=True,
  original_limits=outer["limits"],original_build_native_ns=build["native_nested_ns"],
  original_build_cleanup_ns=build["native_cleanup_ns"])
except BaseException as error:
 result.update(status="FAIL",error=repr(error),traceback=traceback.format_exc())
 raise
finally:
 result["reader_wall_seconds"]=time.monotonic()-started
 save("RESULT.json",canon(result))
 print(json.dumps(result,sort_keys=True),flush=True)
