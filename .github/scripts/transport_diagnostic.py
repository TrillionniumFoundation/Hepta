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
    record["hardware"]={"cpu_count":os.cpu_count(),"affinity":sorted(os.sched_getaffinity(0)),
                        "load_average":os.getloadavg(),"uname":list(os.uname()),
                        "cpu_model":next((line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),None),
                        "zstd_version":subprocess.check_output(["/usr/bin/zstd","--version"],text=True).strip()}
    record["variants"]={}
    for label,compressor in (("fast1","/usr/bin/zstd -T2 --fast=1 -q"),
                             ("level3","/usr/bin/zstd -T2 -3 -q"),
                             ("level3-long27","/usr/bin/zstd -T2 -3 --long=27 -q")):
        archive_path=root/(label+".tar.zst")
        result={"compressor":compressor}
        result["pack"]=owned_run(["/usr/bin/tar","--sort=name","--format=posix","-I",compressor,
                                  "-cf",str(archive_path),"-C",str(source),"."],root/(label+"-pack"))
        started=time.monotonic(); received={}
        with (root/(label+"-readback.stderr")).open("xb") as stderr:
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
        result["readback_seconds"]=time.monotonic()-started
        result["archive"]=pin(archive_path.read_bytes())
        result["all_original_files_equal"]=True
        record["variants"][label]=result
        print("COMPRESSION_VARIANT "+json.dumps({"label":label,**result},sort_keys=True),flush=True)
    record["passed"]=True
    (root/"files.json").write_text(json.dumps(files,sort_keys=True)+"\n")
    (root/"diagnostic.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
    print("TRANSPORT_DIAGNOSTIC "+json.dumps(record,sort_keys=True),flush=True)

if __name__=="__main__":main()
