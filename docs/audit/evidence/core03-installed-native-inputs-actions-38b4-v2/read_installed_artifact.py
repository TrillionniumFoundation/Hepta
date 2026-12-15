#!/usr/bin/env python3
"""Read the one fixed old1889 installed gate artifact; execute no product code."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import traceback
import zipfile

RUN_ID = 49498946263
JOB_ID = 152384158064
SOURCE_HEAD = "81635e24f56c18120f7430bece161452324a6718"
RUN_HEAD = "d9d317b7be3436d233242241ebbbceddb1956e5a"
INVENTORY_PIN = (478942, "d608d7e5763f3bbe03d05e2103568a443cdeafd1f08cdfbda81711a82663bff3")
PACKAGE_PIN = {"bytes":335966164,"sha256":"9b3ed9936cbbb4dc35b7cc92c2fb6e32cd7c857ed4d2530006e9b33a8c3da6ba"}
SOURCE_PREFIX = "native-source-export/run/source/"
INSTALLED = "work/installed/"
SMALL_EXACT = {
    "RESULT.json", "transport/UNPACK.json", "transport/PAYLOAD_AFTER.json",
    "outer-owner.py", "work/install-evidence/RESULT.json",
    "work/install-evidence/FAILURE.json", "work/installed/installation.json",
    "work/rebuild/RESULT.json", "work/rebuild/CHILD_RESULT.json",
    "work/rebuild/OWNER.json", "work/rebuild/OWNER_RETURNED.json",
    "work/rebuild/native-source-verify.isolation.json",
    "work/rebuild/native-source-verify.result.json",
    "work/rebuild/native-source-verify.stdout",
    "work/rebuild/native-source-verify.stderr",
    "work/rebuild/native-rebuild.isolation.json",
    "work/rebuild/native-rebuild.result.json",
    "work/rebuild/native-rebuild.stdout", "work/rebuild/native-rebuild.stderr",
    "work/rebuild/observer.stdout", "work/rebuild/observer.stderr",
}
def require(condition, message):
    if not condition:
        raise ValueError(message)
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def content_pin(value):
    return {key:value[key] for key in ("bytes","sha256")}
def document(raw):
    def unique(pairs):
        result={}
        for name,value in pairs:
            require(name not in result, "duplicate JSON key")
            result[name]=value
        return result
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
def identity(value):
    return tuple(getattr(value,name) for name in
                 ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns"))
def json_bytes(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def write(path, raw):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    path.chmod(0o400)
def file_pin(stream,size):
    stream.seek(0)
    sha=hashlib.sha256()
    git=hashlib.sha1(b"blob "+str(size).encode()+b"\0")
    count=0
    while block:=stream.read(1048576):
        count+=len(block);require(count<=size,"archive grew")
        sha.update(block);git.update(block)
    require(count==size,"archive short read")
    return {"bytes":count,"sha256":sha.hexdigest(),"git_blob":git.hexdigest()}
def owner_ok(value,seconds):
    require(value["status"]=="OWNED_PROCESS_COMPLETED"
            and value["returncode"]==0 and value["supervisor_returncode"]==0
            and value["qualification_seconds"]==seconds and value["cleanup_seconds"]==3
            and value["timed_out"] is False and value["exit_observed_before_deadline"] is True
            and value["cleanup"]["complete"] is True
            and value["cleanup"]["observed_echild"] is True,
            "original owner result/budget/cleanup differs")
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path,required=True)
    parser.add_argument("--archive-bytes",type=int,required=True)
    parser.add_argument("--archive-sha256",required=True)
    parser.add_argument("--inventory",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    require(args.archive_bytes>0 and len(args.archive_sha256)==64
            and all(c in "0123456789abcdef" for c in args.archive_sha256),"exact official artifact pin required")
    output=args.output.absolute()
    require(not output.exists(),"new data readback output required")
    output.mkdir(mode=0o700)
    result={"schema":"hepta.audit.old1889-installed-actions-artifact-readback.v1",
            "run_id":RUN_ID,"job_id":JOB_ID,"run_head":RUN_HEAD,"source_head":SOURCE_HEAD,
            "data_only":True,"product_executions":0,"original_materialization_state":"UNKNOWN",
            "original_namespace_failure_preserved":True,"current1913_qualification_granted":False,
            "production_activated":False,"status":"READBACK_STARTED","errors":[],"after_errors":[],
            "members":[],"checks":{},"product_pass_observed":None}
    captured={}
    observed={}
    descriptor=None
    initial=None
    def check(name, action):
        try:
            action()
            result["checks"][name]={"passed":True}
        except BaseException:
            result["checks"][name]={"passed":False,"error":traceback.format_exc()}
    def doc(name):
        require(name in captured,"required original report absent: "+name)
        return document(captured[name])
    def equal_file(name, expected):
        require(name in observed and content_pin(observed[name])==content_pin(expected),
                "complete actual artifact member differs: "+name)
    def check_transport(inventory):
        unpack=doc("transport/UNPACK.json")
        after=doc("transport/PAYLOAD_AFTER.json")
        require(unpack["passed"] is True and unpack["source_head"]==SOURCE_HEAD
                and unpack["file_count"]==1897 and unpack["source_count"]==1889
                and unpack["total_bytes"]==683934198,"original unpack proof differs")
        require(after["passed"] is True and after["expected_files"]==1897
                and after["observed_files"]==1897 and after["exact_file_set"] is True
                and not after["errors"] and set(after["files"])==set(inventory["files"]),
                "complete source transport postflight differs")
        for name,expected in inventory["files"].items():
            row=after["files"][name]
            require(row["passed"] is True and row["content_complete"] is True
                    and row["content_equal"] is True and row["physical_equal"] is True
                    and row["mode_equal"] is True and row["pin"]==content_pin(expected),
                    "transport postflight input differs: "+name)
    def check_install(inventory):
        value=doc("work/installed/installation.json")
        install=doc("work/install-evidence/RESULT.json")
        actual=pin(captured["work/installed/installation.json"])
        outer=doc("RESULT.json")
        require(install["passed"] is True and install["manifest"]==content_pin(actual)
                and outer["installation_manifest"]==content_pin(actual),
                "external installed manifest commitment differs")
        require(value["basis"]["source_head"]==SOURCE_HEAD and value["source_count"]==1889
                and value["source_root"]=="project/source"
                and value["ordinary_collection_member_limit"]==384
                and value["worker_package_byte_limit"]==536870912
                and value["qualification_seconds"]==1830 and value["cleanup_seconds"]==3,
                "original installed scope or bounds differ")
        require(content_pin(value["package"])==PACKAGE_PIN
                and value["package"]["members"]==len(value["members"])==373,
                "original 373-member package differs")
        expected_names={INSTALLED+"installation.json"}
        source_rows={name[len(SOURCE_PREFIX):]:row for name,row in inventory["files"].items()
                     if name.startswith(SOURCE_PREFIX)}
        require(len(source_rows)==1889,"complete original native source rows absent")
        for name,row in source_rows.items():
            path=INSTALLED+"project/source/"+name
            equal_file(path,row);expected_names.add(path)
        for role,row in value["controls"].items():
            path=INSTALLED+row["path"]
            equal_file(path,row);expected_names.add(path)
        controls={
            "compiler":"native-cold-storage/cold/qualification/base/B3.flat",
            "cold":"native-cold-storage/cold/final-cold.json",
            "source_manifest":"chain/source-bootstrap/source.manifest.hiasxm",
            "post_receipt":"chain/qualification.json",
            "construction_receipt":"construction/qualification.json",
            "exporter":"construction/toolchain/hia-cold-source-export",
        }
        require(set(value["controls"])==set(controls),"complete installed control domain differs")
        for role,original in controls.items():
            require(content_pin(value["controls"][role])==content_pin(inventory["files"][original]),
                    "installed control lost its original physical input binding: "+role)
        native_root="depot/"+PACKAGE_PIN["sha256"]
        require(value["native_root"]==native_root,"installed depot root differs")
        for name,row in value["members"].items():
            path=INSTALLED+native_root+"/"+name
            equal_file(path,row);expected_names.add(path)
        require({name for name in observed if name.startswith(INSTALLED)}==expected_names,
                "installed actual archive member inventory differs")
    def check_outer():
        value=doc("RESULT.json")
        require(value["passed"] is True and value["source_head"]==SOURCE_HEAD
                and value["source_count"]==1889 and value["qualification_seconds"]==1830
                and value["cleanup_seconds"]==3 and value["rebuild_observer"]=="host-owned-inputs"
                and value["current_1913_qualification_granted"] is False
                and value["production_activated"] is False,"outer pass scope differs")
        for key in ("complete_owned_installation","original_inputs_unavailable",
                    "actual_installed_native_rebuild","exact_package_rebuilt",
                    "installation_preserved","transport_preserved"):
            require(value[key] is True,"outer pass claim absent: "+key)
        require(not value["final_observation_errors"],"outer final observation failed")
        commands=value["commands"]
        require([row["label"] for row in commands]==["install","verify","rebuild"],"original stage sequence differs")
        for row,seconds in zip(commands,(600,180,1920),strict=True):
            require(row["outer_observer_timeout"]==seconds
                    and row["outer_observer_cleanup_seconds"]==3
                    and row["evidence_complete"] is True and not row["observation_errors"],
                    "outer stage observer evidence differs")
            owner_ok(row["owner"],seconds)
            for key,suffix in (("stdout",".stdout"),("stderr",".stderr"),("owner_receipt",".OWNER.json"),
                               ("owner_stdout",".OWNER.json.stdout.log"),("owner_stderr",".OWNER.json.stderr.log")):
                equal_file("logs/"+row["label"]+suffix,row[key])
    def check_rebuild():
        installed=doc("work/installed/installation.json")
        outer=doc("RESULT.json")
        result_raw=captured["work/rebuild/RESULT.json"]
        value=document(result_raw)
        child=doc("work/rebuild/CHILD_RESULT.json")
        require(value["passed"] is True and value["manifest_sha256"]==pin(captured["work/installed/installation.json"])["sha256"]
                and value["before"]==value["after"] and value["child"]==child,
                "complete installed rebuild binding or input preservation differs")
        owner_ok(value["owner"],1830)
        require(doc("work/rebuild/OWNER_RETURNED.json")==value["owner"],"returned product owner differs")
        require(child["passed"] is True and child["owned_inputs_only"] is True
                and child["source_count"]==1889 and child["member_count"]==373
                and child["installation_preserved"] is True and child["production_activated"] is False
                and child["package"]==PACKAGE_PIN,"native child proof differs")
        require(outer["result"]==content_pin(pin(result_raw)) and outer["package"]==PACKAGE_PIN,
                "outer result commitment differs")
        equal_file("work/rebuild/rebuilt/store.hiapack",PACKAGE_PIN)
        for label in ("native-source-verify","native-rebuild"):
            isolation=doc("work/rebuild/"+label+".isolation.json")
            command=doc("work/rebuild/"+label+".result.json")
            require(isolation["passed"] is True
                    and isolation["root_entries"]==["dev","installed","output","proc","tmp"]
                    and set(isolation["namespaces"])=={"mnt","pid","net"}
                    and isolation["original_inputs_unavailable"]==installed["origin_paths"]
                    and command["returncode"]==0 and command["isolation"]==isolation,
                    "original namespace/barrier observation differs")
            equal_file("work/rebuild/"+label+".stdout",command["stdout"])
            equal_file("work/rebuild/"+label+".stderr",command["stderr"])
            require(command["stderr"]=={"bytes":0,"sha256":hashlib.sha256(b"").hexdigest()},
                    "isolated native stderr is not empty")
        expected_command=["/installed/"+installed["native_root"]+"/hia-release-build",
                          "--output","/output/rebuilt","--compiler","/installed/inputs/B3.flat",
                          "--cold-report","/installed/inputs/final-cold.json",
                          "--source","/installed/project/source","--timeout-seconds","1800"]
        require(doc("work/rebuild/native-rebuild.result.json")["argv"][-len(expected_command):]==expected_command,
                "native rebuild used another source/compiler/cold input")
        native=doc("work/rebuild/native-rebuild.stdout")
        require(native==dict(schema="hepta.hia.release-set-finalize.v1",**PACKAGE_PIN,
                             files=373,volumes=installed["package"]["volumes"],
                             published=True,source_attested=True),"native finalize receipt differs")
    try:
        inventory_raw=args.inventory.read_bytes()
        require((len(inventory_raw),hashlib.sha256(inventory_raw).hexdigest())==INVENTORY_PIN,
                "complete frozen original inventory differs")
        inventory=document(inventory_raw)
        result["inventory"]=pin(inventory_raw)
        initial=args.archive.stat(follow_symlinks=False)
        require(stat.S_ISREG(initial.st_mode) and initial.st_nlink==1
                and initial.st_size==args.archive_bytes,"one complete regular artifact required")
        descriptor=args.archive.open("rb")
        require(identity(os.fstat(descriptor.fileno()))==identity(initial),"artifact descriptor identity differs")
        result["archive_before"]=file_pin(descriptor,initial.st_size)
        result["physical_before"]=[str(item) for item in identity(initial)]
        require(result["archive_before"]["sha256"]==args.archive_sha256,"official complete artifact SHA differs")
        with zipfile.ZipFile(descriptor) as archive:
            names=set()
            for member in archive.infolist():
                if member.is_dir():
                    continue
                name=member.filename
                row={"path":name,"declared_bytes":member.file_size,"compressed_bytes":member.compress_size,
                     "crc32":member.CRC,"zip_mode":member.external_attr>>16,"read_complete":False}
                result["members"].append(row)
                try:
                    path=PurePosixPath(name)
                    require(str(path)==name and not path.is_absolute() and ".." not in path.parts
                            and name not in names,"noncanonical or duplicate archive path")
                    names.add(name)
                    keep=name in SMALL_EXACT or name.startswith("logs/")
                    require(not keep or member.file_size<=67108864,"selected raw report exceeds original capture extent")
                    sha=hashlib.sha256();git=hashlib.sha1(b"blob "+str(member.file_size).encode()+b"\0")
                    count=0;raw=bytearray() if keep else None
                    with archive.open(member) as stream:
                        while block:=stream.read(1048576):
                            count+=len(block);require(count<=member.file_size,"archive member grew")
                            sha.update(block);git.update(block)
                            if keep:raw.extend(block)
                    require(count==member.file_size,"archive member incomplete")
                    row.update(bytes=count,sha256=sha.hexdigest(),git_blob=git.hexdigest(),read_complete=True)
                    observed[name]=row
                    if keep:
                        captured[name]=bytes(raw)
                        write(output/"raw"/name,bytes(raw))
                except BaseException:
                    row["error"]=traceback.format_exc()
                    result["errors"].append({"path":name,"error":row["error"]})
        outer=doc("RESULT.json")
        require(type(outer.get("passed")) is bool,"original outer product status absent")
        result["product_pass_observed"]=outer["passed"]
        result["original_outer_error"]=outer.get("error")
        if outer["passed"]:
            check("transport_all_1897_after",lambda:check_transport(inventory))
            check("installed_all_sources_controls_members",lambda:check_install(inventory))
            check("original_outer_stages",check_outer)
            check("actual_native_rebuild_and_namespace",check_rebuild)
        else:
            result["original_commands"]=[{key:row.get(key) for key in
                ("label","returncode","terminal_status","timed_out","error")} for row in outer.get("commands",[])]
        result["status"]=("DATA_READBACK_PASS_PRODUCT_PASS" if outer["passed"]
                          else "DATA_READBACK_PASS_ORIGINAL_PRODUCT_FAIL")
    except BaseException:
        result["errors"].append({"item":"original_artifact","error":traceback.format_exc()})
    finally:
        if descriptor is not None and initial is not None:
            try:
                result["archive_after"]=file_pin(descriptor,initial.st_size)
                final=os.fstat(descriptor.fileno())
                result["physical_after"]=[str(item) for item in identity(final)]
                require(result["archive_after"]==result.get("archive_before")
                        and identity(final)==identity(initial)==identity(args.archive.stat(follow_symlinks=False)),
                        "original artifact changed during data readback")
            except BaseException:
                result["after_errors"].append(traceback.format_exc())
            descriptor.close()
        if result["errors"] or result["after_errors"]:
            result["status"]="DATA_READBACK_INCOMPLETE"
        elif any(not row["passed"] for row in result["checks"].values()):
            result["status"]="ORIGINAL_PRODUCT_PASS_CLAIM_NOT_CONFIRMED"
        write(output/"RESULT.json",json_bytes(result))
        summary={key:value for key,value in result.items() if key!="members"}
        summary["observed_members"]=len(result["members"])
        summary["observed_bytes"]=sum(row.get("bytes",0) for row in result["members"])
        write(output/"SUMMARY.json",json_bytes(summary))
        print(json.dumps(summary,sort_keys=True),flush=True)
    return 0 if result["status"].startswith("DATA_READBACK_PASS_") else 1
if __name__=="__main__":
    raise SystemExit(main())
