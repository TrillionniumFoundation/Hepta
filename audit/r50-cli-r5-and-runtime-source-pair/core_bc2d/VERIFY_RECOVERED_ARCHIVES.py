from __future__ import annotations
import hashlib, json, os, platform, stat, sys, time, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUTS = [
    (18448168079, "Hepta_bc2d_Compiler_Object_Service_Attempt1_Original.zip", 97570663, "65a3b486eb43b7c461b7c41dd688d1d21074d9d8216052e0f71597048d3c5a1f", 4622, 598860859),
    (18448704488, "Hepta_bc2d_Current_MCP_Author_Replay_Attempt1_Original.zip", 1694799, "74f29ba1841fbe3066e8b83d8b04d3dc75b5f298d9a5e0f72a687b062d42b7a6", 64, 8543796),
    (18449445166, "Hepta_bc2d_Runtime_Catalog_Replay_Attempt1_Original.zip", 790, "58808e78c8edb9c552a302d92c81a783b6f58b2bf98bbfa6e1de0f3d2b63b5bf", 1, 1274),
]
def native(s):
    return dict(zip(("dev","ino","mode","nlink","uid","gid","size","mtime_ns","ctime_ns"),
                    (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)))
def stream_hash(f):
    h=hashlib.sha256()
    while b:=f.read(1048576): h.update(b)
    return h.hexdigest()
def save(path, value):
    raw=(json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
    with path.open("xb") as f: f.write(raw)
    return {"path":path.name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
started=time.monotonic()
exe=Path(sys.executable).resolve()
with exe.open("rb") as f:
    exebefore=native(os.fstat(f.fileno()))
    exesha=stream_hash(f)
    exeafter=native(os.fstat(f.fileno()))
assert exebefore==exeafter
reports=[]
for aid,name,size,sha,count,expanded in INPUTS:
    p=ROOT/name
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as f:
        before=native(os.fstat(f.fileno()))
        assert stat.S_ISREG(before["mode"]) and before["size"]==size
        digest=stream_hash(f)
        assert digest==sha,(aid,"zip-sha")
        f.seek(0)
        members=[]
        with zipfile.ZipFile(f) as z:
            infos=z.infolist()
            assert len(infos)==count,(aid,"member-count",len(infos))
            assert len({i.filename for i in infos})==len(infos),(aid,"duplicate-member")
            assert sum(i.file_size for i in infos)==expanded,(aid,"expanded-size")
            for info in infos:
                h=hashlib.sha256()
                gh=hashlib.sha1(b"blob "+str(info.file_size).encode()+b"\0")
                got=0
                with z.open(info,"r") as member:
                    while b:=member.read(1048576):
                        h.update(b); gh.update(b); got+=len(b)
                assert got==info.file_size,(aid,info.filename,"size")
                members.append({"path":info.filename,"bytes":got,"sha256":h.hexdigest(),"git_blob":gh.hexdigest(),"crc32":format(info.CRC,"08x"),"compressed_bytes":info.compress_size,"zip_mode":info.external_attr>>16,"create_system":info.create_system,"compression":info.compress_type,"is_directory":info.is_dir()})
        f.seek(0)
        afterdigest=stream_hash(f)
        after=native(os.fstat(f.fileno()))
        assert after==before and afterdigest==sha,(aid,"zip-bookend")
    assert native(p.lstat())==before,(aid,"path-bookend")
    idx={"schema":"hia.bc2d.original-archive-copy-index.v1","head":"bc2d5b987a10075e98cf156ad229f16d6574cf72","run_id":53254953491,"attempt":1,"artifact_id":aid,"original_zip":{"filename":name,"bytes":size,"sha256":sha},"scope":"Independent metadata read of an already-saved original ZIP in a replacement local executor; no product execution or old local inode recovery.","observed_before":before,"observed_after":after,"all_member_crc_verified":True,"members":members}
    ip=save(ROOT/(str(aid)+".INDEX.json"),idx)
    reports.append({"artifact_id":aid,"zip":idx["original_zip"],"member_count":count,"expanded_bytes":expanded,"index":ip,"bookends_equal":True,"crc_complete":True})
with exe.open("rb") as f:
    assert native(os.fstat(f.fileno()))==exebefore
    assert stream_hash(f)==exesha
report={"schema":"hia.bc2d.original-archives-replacement-reader.v1","status":"PASS","python":platform.python_version(),"python_executable":{"path":str(exe),"sha256":exesha,"before":exebefore,"after":exeafter},"archives":reports,"elapsed_seconds":time.monotonic()-started,"limitations":["Prior executor local member indices and inode bookends were not externally retained before replacement.","These fresh indices verify content against retained original ZIP SHA; they do not recreate those lost inode observations.","No product or CI run was restarted.","Library receipt locations are kept in separate private local records."]}
rp=save(ROOT/"RECOVERY_REVIEW.json",report)
print(json.dumps({"status":"PASS","report":rp,"archives":reports,"elapsed_seconds":report["elapsed_seconds"]},ensure_ascii=False))

