import importlib.util,json,os,sys,traceback
from pathlib import Path
spec=importlib.util.spec_from_file_location("installed_profile",sys.argv[1]);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
base=Path("/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4/frozen-81635e24-v1")
out=Path("/home/qq/hia-audit-38b4-20261213/core03-profile-real-admission-v1");out.mkdir(mode=0o700)
r={"schema":"hepta.audit.installed-native-inputs-actual-admission.v1","passed":False,"complete_installation_performed":False,"complete_release_rebuilt":False}
try:
 post_raw=m.capture(base/"chain/qualification.json",1048576)[0];construct_raw=m.capture(base/"construction/qualification.json",1048576)[0]
 assert m.pin(post_raw)["sha256"]=="01fae7a860c21fb8a087f45774e489f3850b2d34db03eb2a71bc5f70799eaa2c"
 assert m.pin(construct_raw)["sha256"]=="c9a2799b968863e09794264f43b8cc914d1018fbbc01926a4c072f6310ef248c"
 post,construct=m.read_json(post_raw),m.read_json(construct_raw);source=Path(post["native_source"])
 packet=m.capture(Path(post["post_bootstrap"]["path"])/"source.manifest.hiasxm",m.MAX_FILE,mode=0o400)[0]
 cold=m.capture(Path(post["cold"]["path"]),m.MAX_FILE,mode=0o400)[0];compiler=m.capture(Path(post["cold_storage"])/"cold/qualification/base/B3.flat",m.MAX_FILE,mode=0o400)[0]
 authority=m.capture(source/m.AUTHORITY,m.MAX_FILE,mode=0o400)[0];contract=m.capture(source/m.CONTRACT,m.MAX_FILE,mode=0o400)[0]
 rows=m._admit_links(post,construct,packet,cold,compiler,authority,contract)
 before=m._check_files(source,rows)
 controls=[]
 altered=m.read_json(cold);first=next(iter(altered["source_manifest"]));altered["source_manifest"][first]="1"*64
 try:m._admit_links(post,construct,packet,m.json_bytes(altered),compiler,authority,contract)
 except ValueError:controls.append({"id":"foreign_cold_source_pin_rejected","passed":True})
 else:raise AssertionError("foreign cold source accepted")
 altered=m.read_json(cold);altered["generation_sha256"]=["1"*64]*3
 try:m._admit_links(post,construct,packet,m.json_bytes(altered),compiler,authority,contract)
 except ValueError:controls.append({"id":"foreign_compiler_generations_rejected","passed":True})
 else:raise AssertionError("foreign compiler accepted")
 assert m._check_files(source,rows)==before
 fs=os.statvfs(out);r.update(passed=True,profile_source=m.pin(Path(sys.argv[1]).read_bytes()),post_receipt=m.pin(post_raw),construction_receipt=m.pin(construct_raw),source_manifest=m.pin(packet),source_count=len(rows),source_bytes=sum(x["bytes"] for x in rows.values()),source_physical_sha256=m.sha256(m.json_bytes(before)).hexdigest(),compiler=m.pin(compiler),cold=m.pin(cold),authority=m.pin(authority),contract=m.pin(contract),source_preserved=True,controls=controls,available_bytes=fs.f_bavail*fs.f_frsize)
except BaseException:r["error"]=traceback.format_exc();raise
finally:m.create(out/"RESULT.json",m.json_bytes(r));print(json.dumps(r,sort_keys=True),flush=True)
