import os,pathlib,subprocess,sys,json,hashlib,stat,time
root=pathlib.Path("/dev/shm/hia-a79e-cloud-C2-inspection-r1")
root.mkdir(mode=0o700,exist_ok=False);os.umask(0o022)
env=dict(os.environ);env.update(GIT_TERMINAL_PROMPT="0",GIT_OPTIONAL_LOCKS="0",GIT_NO_LAZY_FETCH="1",GIT_SSL_CAINFO=os.environ["SSL_CERT_FILE"])
source=root/"source";started=time.monotonic()
print(json.dumps({"phase":"clone","source":str(source),"tls_verification":True}),flush=True)
argv=["git","-c","credential.interactive=false","clone","--depth=1","--no-tags","--single-branch","--branch","codex/hia-p1-current-main-integration-a79e-r1","https://github.com/TrillionniumFoundation/Hepta.git",str(source)]
r=subprocess.run(argv,env=env,capture_output=True,timeout=180)
(root/"clone.stdout").write_bytes(r.stdout);(root/"clone.stderr").write_bytes(r.stderr)
if r.returncode: print(json.dumps({"phase":"clone","returncode":r.returncode,"stderr":r.stderr.decode(errors="replace")}),flush=True);sys.exit(r.returncode)
def git(*args):return subprocess.check_output(["git","--no-replace-objects","-C",str(source),*args],env=env,stderr=subprocess.PIPE,timeout=30)
head=git("rev-parse","HEAD").decode().strip();tree=git("rev-parse","HEAD^{tree}").decode().strip()
assert head=="a323ea9b3d5ecbb4aa904b5a147e1d6c1f20b239" and tree=="c245ccb8249ba4fb4f6fc49593af4b07e55dac29"
raw=git("cat-file","commit",head);assert len(raw)==902 and hashlib.sha256(raw).hexdigest()=="a0a293511316b21f6e701b7c1b66587eded55878b1879bf3ea476631756f544f"
assert hashlib.sha1(b"commit "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==head
rows=[]
for entry in git("ls-tree","-r","-z",head).split(b"\0"):
 if not entry:continue
 descriptor,name=entry.split(b"\t",1);mode,kind,oid=descriptor.decode().split();rel=name.decode()
 assert kind=="blob" and mode in ("100644","100755")
 p=source/rel;before=p.lstat();assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and stat.S_IMODE(before.st_mode)==(int(mode,8)&0o7777)
 body=p.read_bytes();after=p.lstat()
 keys=("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")
 assert tuple(getattr(before,k) for k in keys)==tuple(getattr(after,k) for k in keys)
 assert hashlib.sha1(b"blob "+str(len(body)).encode()+b"\0"+body).hexdigest()==oid
 rows.append({"bytes":len(body),"git_blob":oid,"mode":mode,"path":rel,"sha256":hashlib.sha256(body).hexdigest()})
rows.sort(key=lambda x:x["path"]);rowsraw=(json.dumps(rows,sort_keys=True,indent=2)+"\n").encode()
assert len(rows)==7303 and sum(x["bytes"] for x in rows)==296144282
assert hashlib.sha256(rowsraw).hexdigest()=="0f464e7d2224ae1bf57c8fb78d7f9a64fdcf852579cc4ae7d7194cce924613ce"
assert not git("status","--porcelain=v1","-z","--untracked-files=all")
(root/"EXPECTED_ROWS.json").write_bytes(rowsraw);(root/"RAW_COMMIT.bin").write_bytes(raw)
report={"schema":"hepta.audit.cloud-C2-source-admission.v1","status":"PASS","source":str(source),"head":head,"tree":tree,"files":len(rows),"bytes":sum(x["bytes"] for x in rows),"rows_sha256":hashlib.sha256(rowsraw).hexdigest(),"elapsed_seconds":time.monotonic()-started,"python":sys.version,"project_tests_started":0,"remote_H_jobs_replaced":False,"native_or_device_qualification":False}
(root/"REPORT.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report,sort_keys=True),flush=True)