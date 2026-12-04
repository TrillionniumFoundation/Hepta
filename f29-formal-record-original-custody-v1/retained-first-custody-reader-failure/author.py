"""Pure data: verify five original ZIPs and retain every complete member once."""
from pathlib import Path, PurePosixPath
import base64, hashlib, json, os, stat, struct, time, zipfile, zlib
import zstandard as zstd

ROOT = Path("/tmp/f29-original-positive-workflows-v1")
OUT = Path("/tmp/f29-positive-independent-review-v1")
START = time.monotonic_ns()
DEADLINE = time.monotonic() + 300
FIELDS = ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def remaining():
    if time.monotonic() >= DEADLINE:
        raise TimeoutError("data-only complete custody 300-second deadline")
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def stamp(p):
    s=p.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1
    return {k:getattr(s,k) for k in FIELDS}
def write_json(path,obj):
    raw=(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode()
    with path.open("xb") as f:
        f.write(raw);f.flush();os.fsync(f.fileno())
    return pin(raw)
def whole(path):
    h=hashlib.sha256();n=0
    with path.open("rb") as f:
        while data:=f.read(1<<20):
            remaining();h.update(data);n+=len(data)
    return {"bytes":n,"sha256":h.hexdigest()}
def main():
    summary=json.loads((ROOT/"complete-readback-summary.json").read_bytes())
    plan=json.loads((ROOT/"download-plan.json").read_bytes())
    assert summary["all_decoded_bytes"] == 2036457946
    assert {a["head"] for a in summary["artifacts"]} == {"ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9"}
    extra_paths=sorted(list((ROOT/"api").glob("*.json"))+list((ROOT/"logs").glob("*.log"))+[ROOT/"read_all_originals.py",ROOT/"complete-readback-summary.json",OUT/"exact-source-tree-api.json"])
    extra_paths += [ROOT/a["label"]/"full-readback.json" for a in summary["artifacts"]]
    input_paths=[ROOT/a["label"]/"original.zip" for a in summary["artifacts"]]+extra_paths+[ROOT/"download-plan.json"]
    before={str(p):stamp(p) for p in input_paths}
    objects=[];seen={};aliases=[];offset=0
    packed=OUT/"all-original-members.zst"
    cp=zstd.ZstdCompressionParameters.from_level(9,window_log=27)
    with packed.open("xb") as target:
      with zstd.ZstdCompressor(compression_params=cp).stream_writer(target,closefd=False) as sink:
        sink.write(b"HIAF29RAW1\n");offset=11
        def add_bytes(raw,alias):
            nonlocal offset
            p=pin(raw);key=(p["bytes"],p["sha256"],p["git_blob"])
            if key not in seen:
                idx=len(objects);seen[key]=idx
                sink.write(struct.pack("<Q",len(raw)));sink.write(raw)
                objects.append(dict(p,index=idx,stream_offset=offset+8))
                offset+=8+len(raw)
            aliases.append(dict(alias,object_index=seen[key],**p))
        for art in summary["artifacts"]:
            path=ROOT/art["label"]/"original.zip"
            assert whole(path)==art["original_zip"]
            old=json.loads((path.parent/"full-readback.json").read_bytes())
            oldrows={r["path"]:r for r in old["all_members"]}
            with zipfile.ZipFile(path) as archive:
                infos=archive.infolist()
                assert len({i.filename for i in infos})==len(infos)
                actual_names=[]
                for info in sorted(infos,key=lambda i:i.filename):
                    remaining()
                    name=info.filename;mode=info.external_attr>>16
                    pp=PurePosixPath(name.rstrip("/"))
                    assert name and not name.startswith("/") and all(x not in ("",".","..") for x in name.rstrip("/").split("/")) and not stat.S_ISLNK(mode)
                    if info.is_dir():
                        assert info.file_size==0
                        aliases.append({"archive":art["label"],"member":name,"kind":"directory","zip_mode":mode})
                        continue
                    expected=oldrows[name];actual_names.append(name)
                    key=(expected["bytes"],expected["sha256"],expected["git_blob"])
                    fresh=key not in seen
                    if fresh:
                        idx=len(objects);seen[key]=idx
                        sink.write(struct.pack("<Q",info.file_size))
                    sha=hashlib.sha256();git=hashlib.sha1(b"blob "+str(info.file_size).encode()+b"\0")
                    crc=n=0
                    with archive.open(info) as stream:
                        while data:=stream.read(1<<20):
                            remaining();sha.update(data);git.update(data);crc=zlib.crc32(data,crc);n+=len(data)
                            if fresh:sink.write(data)
                    actual={"bytes":n,"sha256":sha.hexdigest(),"git_blob":git.hexdigest()}
                    assert all(actual[k]==expected[k] for k in actual), (art["label"],name)
                    assert crc==info.CRC==expected["crc32"] and mode==expected["zip_mode"] and n==info.file_size
                    if fresh:
                        objects.append(dict(actual,index=idx,stream_offset=offset+8));offset+=8+n
                    aliases.append(dict(actual,archive=art["label"],member=name,kind="file",zip_mode=mode,crc32=crc,object_index=seen[key]))
                assert set(actual_names)==set(oldrows)
            print(json.dumps({"complete_archive":art["label"],"members":len(actual_names),"all_bytes":sum(r["bytes"] for r in oldrows.values()),"unique_objects":len(objects)}),flush=True)
        for p in extra_paths:
            remaining()
            name=("evidence/"+p.relative_to(ROOT).as_posix()) if p.is_relative_to(ROOT) else "evidence/exact-source-tree-api.json"
            add_bytes(p.read_bytes(),{"member":name,"kind":"evidence"})
        safe_plan={k:v for k,v in plan.items() if k!="files"}
        safe_plan["files"]=[{k:v for k,v in row.items() if k!="url"} for row in plan["files"]]
        safe_plan["download_url_credentials_omitted"]=True
        safe_plan["original_local_plan_pin"]=pin((ROOT/"download-plan.json").read_bytes())
        add_bytes((json.dumps(safe_plan,sort_keys=True,indent=2)+"\n").encode(),{"member":"evidence/download-plan-no-credentials.json","kind":"evidence"})
      target.flush();os.fsync(target.fileno())
    assert packed.stat().st_size<=512<<20
    # Read every retained object's actual reconstructed bytes; never execute members.
    with packed.open("rb") as raw:
      with zstd.ZstdDecompressor(max_window_size=131072).stream_reader(raw) as stream:
        def exact(n):
            out=bytearray()
            while len(out)<n:
                q=stream.read(n-len(out));assert q;out.extend(q)
            return bytes(out)
        assert exact(11)==b"HIAF29RAW1\n"
        for item in objects:
            remaining();size=struct.unpack("<Q",exact(8))[0];assert size==item["bytes"]
            sha=hashlib.sha256();git=hashlib.sha1(b"blob "+str(size).encode()+b"\0")
            count=0
            while count<size:
                chunk=exact(min(1<<20,size-count));sha.update(chunk);git.update(chunk);count+=len(chunk);remaining()
            assert sha.hexdigest()==item["sha256"] and git.hexdigest()==item["git_blob"]
        assert stream.read(1)==b""
    parts=[];partdir=OUT/"carrier";partdir.mkdir()
    with packed.open("rb") as f:
        n=0
        while chunk:=f.read(491520):
            remaining();encoded=base64.b64encode(chunk)+b"\n";name=f"carrier/{n:04d}.b64"
            with (OUT/name).open("xb") as d:d.write(encoded);d.flush();os.fsync(d.fileno())
            assert base64.b64decode(encoded,validate=False)==chunk
            parts.append({"name":name,"raw":pin(chunk),"encoded":pin(encoded)});n+=1
    after={str(p):stamp(p) for p in input_paths};assert before==after
    index={"schema":"hepta.f29.complete-five-workflow-member-custody.v1","head":"ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9","tree":"2333c1f60b154adc8512c117bd6ca19e76b72ccf","scope":"Data only; retain every original member's full raw bytes, names, modes, CRC and hash. Original ZIP container bytes remain at their pinned official locators; this pack is not a container-byte reconstruction.","compressed_stream":whole(packed),"stream_format":"zstd(window_log=27) of HIAF29RAW1 newline followed by repeated uint64_le size + raw complete object bytes","parts":parts,"objects":objects,"aliases":aliases,"originals":summary["artifacts"],"input_before":before,"input_after":after,"complete_decoded_original_members":sum(a.get("kind")=="file" for a in aliases),"complete_decoded_original_bytes":sum(a.get("bytes",0) for a in aliases if a.get("kind")=="file"),"all_objects_reconstructed_full_sha256_git_equal":True,"native_or_product_executed":False,"elapsed_ns":time.monotonic_ns()-START,"budget_seconds":300}
    ip=write_json(OUT/"member-custody-index.json",index)
    iz=zstd.ZstdCompressor(level=9).compress((OUT/"member-custody-index.json").read_bytes())
    assert zstd.ZstdDecompressor().decompress(iz)==(OUT/"member-custody-index.json").read_bytes()
    index_carriers=[]
    for n,start in enumerate(range(0,len(iz),491520)):
        chunk=iz[start:start+491520];data=base64.b64encode(chunk)+b"\n";name=f"index-{n:04d}.b64"
        with (OUT/name).open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        index_carriers.append({"name":name,"raw":pin(chunk),"encoded":pin(data)})
    capsule={"schema":"hepta.f29.complete-five-workflow-custody-index-carrier.v1","index":ip,"index_compressed":pin(iz),"index_parts":index_carriers,"member_parts":parts,"members":index["complete_decoded_original_members"],"decoded_bytes":index["complete_decoded_original_bytes"],"unique_objects":len(objects),"unique_raw_bytes":sum(i["bytes"] for i in objects),"elapsed_ns":time.monotonic_ns()-START,"budget_seconds":300,"status":"PASS_COMPLETE_BYTES_AND_RECONSTRUCTION_ONLY","semantic_review_pending":True}
    write_json(OUT/"custody-capsule.json",capsule);remaining()
    print(json.dumps({"status":capsule["status"],"members":capsule["members"],"decoded_bytes":capsule["decoded_bytes"],"unique_objects":len(objects),"compressed":packed.stat().st_size,"parts":len(parts),"index_pin":ip,"elapsed_ns":capsule["elapsed_ns"]}),flush=True)
if __name__=="__main__":main()

