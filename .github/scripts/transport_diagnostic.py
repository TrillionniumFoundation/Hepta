#!/usr/bin/env python3
"""Read an original artifact and measure complete lossless packaging only."""
from __future__ import annotations
import hashlib, io, json, os, signal, stat, subprocess, sys, tarfile, time, zipfile
from pathlib import Path
from artifact_bytes import request_api, require, safe_name, pin

def owned_run(command, output, seconds=120):
    before=time.monotonic()
    with (output.with_suffix(output.suffix+".stdout")).open("xb") as stdout, (output.with_suffix(output.suffix+".stderr")).open("xb") as stderr:
        process=subprocess.Popen(command,stdout=stdout,stderr=stderr,start_new_session=True)
        try:
            code=process.wait(timeout=seconds)
        except BaseException:
            try: os.killpg(process.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            process.wait(timeout=3)
            raise
    require(code==0,"complete packaging process failed")
    return {"seconds":time.monotonic()-before,"returncode":code}

def main():
    config=json.loads(Path(sys.argv[1]).read_bytes())
    root=Path(sys.argv[2]); root.mkdir(mode=0o700,parents=True,exist_ok=False)
    record={"schema":"hepta.hia.evidence-transport-diagnostic.v1","passed":False,
            "original":config,"qualification_granted":False,"production_authority_changed":False}
    info=request_api(config["repository"],"actions/artifacts/"+str(config["artifact_id"]))
    require(info["size_in_bytes"]==config["bytes"] and info["digest"]=="sha256:"+config["sha256"]
            and info["workflow_run"]["id"]==config["run_id"] and info["workflow_run"]["head_sha"]==config["head"]
            and info["expired"] is False,"original artifact metadata differs")
    started=time.monotonic()
    raw=request_api(config["repository"],"actions/artifacts/"+str(config["artifact_id"])+"/zip",binary=True)
    require(pin(raw)=={key:config[key] for key in ("bytes","sha256")},"original ZIP bytes differ")
    (root/"original.zip").write_bytes(raw)
    record["download_seconds"]=time.monotonic()-started
    source=root/"source"; source.mkdir(mode=0o700)
    files,seen={},set()
    started=time.monotonic()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for member in archive.infolist():
            name=safe_name(member.filename)
            require(name not in seen,"duplicate ZIP path")
            seen.add(name)
            if member.is_dir():continue
            require(stat.S_IFMT(member.external_attr>>16) in (0,stat.S_IFREG),"non-regular diagnostic input")
            data=archive.read(member)
            require(len(data)==member.file_size,"incomplete original member")
            path=source/name
            path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            with path.open("xb") as stream: stream.write(data)
            path.chmod(0o600)
            files[name]=pin(data)
    del raw
    record.update(zip_crc_complete=True,files=len(files),logical_bytes=sum(row["bytes"] for row in files.values()),
                  original_read_and_copy_seconds=time.monotonic()-started,
                  distinct_payloads=len({row["sha256"] for row in files.values()}))
    print("ORIGINAL_READBACK "+json.dumps(record,sort_keys=True),flush=True)
    archive_path=root/"complete.tar.zst"
    record["zstd_pack"]=owned_run(["/usr/bin/tar","--sort=name","--format=posix","-I","/usr/bin/zstd -T2 --fast=1 -q",
                                  "-cf",str(archive_path),"-C",str(source),"."],root/"zstd-pack")
    started=time.monotonic(); received={}
    with (root/"zstd-readback.stderr").open("xb") as stderr:
        process=subprocess.Popen(["/usr/bin/zstd","-d","-q","-c",str(archive_path)],stdout=subprocess.PIPE,stderr=stderr,start_new_session=True)
        try:
            with tarfile.open(fileobj=process.stdout,mode="r|") as archive:
                for member in archive:
                    if member.isdir():continue
                    require(member.isfile(),"non-regular packaged input")
                    name=member.name.removeprefix("./")
                    require(name in files and name not in received,"extra or duplicate packaged file")
                    digest=hashlib.sha256(); count=0
                    stream=archive.extractfile(member)
                    while block:=stream.read(1024*1024):
                        count+=len(block); digest.update(block)
                    row={"bytes":count,"sha256":digest.hexdigest()}
                    require(row==files[name],"packaged bytes differ")
                    received[name]=row
            while process.stdout.read(1024*1024):pass
            require(process.wait(timeout=3)==0,"zstd decoder failed")
        except BaseException:
            try: os.killpg(process.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            process.wait(timeout=3)
            raise
        finally: process.stdout.close()
    require(received==files,"complete packaged path domain differs")
    record["zstd_readback_seconds"]=time.monotonic()-started
    record["zstd_archive"]=pin(archive_path.read_bytes())
    print("ZSTD_READBACK "+json.dumps({key:value for key,value in record.items() if key!="original"},sort_keys=True),flush=True)
    started=time.monotonic(); written={}
    object_path=root/"objects.zip"
    with zipfile.ZipFile(object_path,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
        for name,row in files.items():
            key=row["sha256"]
            if key in written:
                require(written[key]==row,"inconsistent distinct payload")
                continue
            data=(source/name).read_bytes()
            require(pin(data)==row,"original bytes changed before object packaging")
            entry=zipfile.ZipInfo("objects/"+key,date_time=(1980,1,1,0,0,0))
            entry.compress_type=zipfile.ZIP_DEFLATED
            entry.external_attr=(stat.S_IFREG|0o600)<<16
            entry._compresslevel=1
            archive.writestr(entry,data)
            written[key]=row
    record["objects_pack_seconds"]=time.monotonic()-started
    started=time.monotonic()
    with zipfile.ZipFile(object_path) as archive:
        require(len(archive.infolist())==len(written) and set(archive.namelist())=={"objects/"+key for key in written},
                "object archive member set differs")
        for key,row in written.items():
            require(pin(archive.read("objects/"+key))==row,"complete object readback differs")
    record["objects_readback_seconds"]=time.monotonic()-started
    record["objects_archive"]=pin(object_path.read_bytes())
    record["passed"]=True
    (root/"files.json").write_text(json.dumps(files,sort_keys=True)+"\n")
    (root/"diagnostic.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
    print("TRANSPORT_DIAGNOSTIC "+json.dumps(record,sort_keys=True),flush=True)

if __name__=="__main__":main()
