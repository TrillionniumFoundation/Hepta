#!/usr/bin/env python3
"""Read the one fixed v3 environment/install artifact; execute no product code."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import traceback
import zipfile

RUN_ID = 49507872047
JOB_ID = 152414640760
SOURCE_HEAD = "81635e24f56c18120f7430bece161452324a6718"
RUN_HEAD = "97298963a067d6c19771e44b4fcbee6710143404"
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
PRODUCT_ARTIFACT_PREFIX = "core03-installed-inputs-full/"
ENVIRONMENT_ARTIFACT_PREFIX = "core03-environment-preflight/"
PREFLIGHT_SELF = ".github/scripts/check_hia_installed_namespace_environment.py"
PREFLIGHT_SHA = "649031c09deed8a5cdbd4f6d0b204664e551130df7315b0bf62433dd98025aaa"
FROZEN_ENVIRONMENT_SOURCES = {
    ".github/scripts/qualify_hia_installed_native_inputs.py":
        (24809, "920622c94f62fdb3efaa97f8817f2bc809e0eb92601761d92bab36a6aab78747"),
    "tools/hia_installed_native_inputs.py":
        (46058, "375423c86654bbb0dca405469769bd6e1c038201b93f17c4764361478a813c2e"),
    "tools/hia_selfhost_process_owner.py":
        (17601, "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"),
    "tools/hia_reference_fixture_process_owner.py":
        (7382, "65a4e0454f6cc873f7ba45964cb790381ff7199a118e2c132123a771fc884544"),
    PREFLIGHT_SELF: (20236, PREFLIGHT_SHA),
}
RETAINED_ORIGIN = "/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4/frozen-81635e24-v1"
OUTER_ROOT_ENTRIES = ["candidate", "dev", "home", "lib", "lib64", "proc", "tmp", "usr", "work"]
INNER_ROOT_ENTRIES = ["dev", "installed", "output", "proc", "tmp"]
OUTER_MARKER = b"HIA-NAMESPACE-PYTHON-PROBE-V1\n"
INNER_MARKER = b"HIA-NAMESPACE-ELF-PROBE-V1\n"
MARKER_PIN = {"bytes":241,"sha256":"31a379edee2393e7176cbf1f5d8ca7dd3d2dd016855ee1f6b615f4892facefcd",
              "git_blob":"c8562052df9fbbe6c6c1c18ab5d26f553ba37b7c"}
SELECTED_OWNER_PIN = {"bytes":17613,"sha256":"df0ae62457868e494cbaa764c615ebcbb844ec27f89f7ff99f92903cfb1f3c41",
                      "git_blob":"558b682e208edb4c904f0a4d49d37b33b9448108"}
FROZEN_RELATION_PINS = {"isolated_run_complete_original_bytes":{"bytes":2177,"git_blob":"2de4dd606a99af70959cc835d68ffb8e9c480142","sha256":"bd1682cfe09b74fb22bd9ce3eac7a354aeeb1fd764b7843077061104a099d3af"},"original_observe":{"bytes":2956,"git_blob":"b007fb5737df3a904aa1668e78b701e151d43d63","sha256":"a62d1cd7f408677054d7f4d2a69abe4fbb3f85d2a7bc0aeb3ec4598ffdea0799"},"selected_observe":{"bytes":3014,"git_blob":"06dd14b6d495ddf2f29a519c8c1f838109ac268c","sha256":"21b769a231db174b5108ee57b89656ce7430d5900e0dcbf191b704fcd08485db"}}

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
def observed_pin(value):
    return {key:value[key] for key in ("bytes","sha256","git_blob")}

def environment_document(captured,name):
    require(name in captured,"required original environment report absent: "+name)
    return document(captured[name])

def check_environment_sources(snapshot):
    require(snapshot["passed"] is True and not snapshot["errors"]
            and set(snapshot["files"])==set(FROZEN_ENVIRONMENT_SOURCES),
            "complete five frozen environment sources absent")
    roots=set()
    for name,(size,digest) in FROZEN_ENVIRONMENT_SOURCES.items():
        row=snapshot["files"][name]
        require(row["pin"]["bytes"]==size and row["pin"]["sha256"]==digest,
                "actual environment source pin differs: "+name)
        path=row["path"]
        require(path.endswith("/"+name) and PurePosixPath(path).is_absolute()
                and ".." not in PurePosixPath(path).parts and str(PurePosixPath(path))==path,
                "actual environment source path differs")
        roots.add(path[:-len(name)-1])
        physical=row["physical"]
        require(len(physical)==9 and all(type(item) is str for item in physical)
                and stat.S_ISREG(int(physical[2])) and int(physical[6])==size,
                "complete source physical observation differs")
    require(len(roots)==1,"actual environment sources have different roots")
    return roots.pop()

def check_environment_snapshot(snapshot):
    require(snapshot["passed"] is True and not snapshot["errors"],
            "complete environment capture absent")
    value=snapshot["values"]
    require(set(value)=={"bwrap","python","os_release","bubblewrap_version","python_version",
                         "python_version_info","platform","machine","kernel","uid","euid"},
            "complete environment field domain differs")
    require(value["bubblewrap_version"]=="0.6.1-1ubuntu0.3"
            and value["python_version_info"]==[3,10,12] and value["machine"]=="x86_64"
            and type(value["euid"]) is int and value["euid"]!=0,
            "selected unprivileged namespace environment differs")
    for name in ("bwrap","python","os_release"):
        row=value[name];physical=row["physical"]
        require(len(physical)==9 and all(type(item) is str for item in physical)
                and stat.S_ISREG(int(physical[2])) and int(physical[6])==row["pin"]["bytes"],
                "complete environment binary/file physical observation differs")
        require(row["pin"]["bytes"]>0 and len(row["pin"]["sha256"])==64
                and len(row["pin"]["git_blob"])==40,"environment actual file pin absent")
    require(int(value["bwrap"]["physical"][2]) & 0o6000==0,
            "environment uses a setuid/setgid namespace tool")
    return value

def check_namespace_preflight(captured,observed):
    def doc(name):
        return environment_document(captured,name)
    def actual(name,expected):
        require(name in observed and observed_pin(observed[name])==observed_pin(expected),
                "complete original environment member differs: "+name)
    report=doc("RESULT.json")
    require(report["schema"]=="hepta.audit.installed-namespace-environment.v1"
            and report["passed"] is True and report["qualification_seconds"]==180
            and report["cleanup_seconds"]==3 and report["product_qualification_seconds"]==1830
            and report["product_cleanup_seconds"]==3 and report["product_inner_timeout_seconds"]==1800
            and report["hia_product_executions"]==0
            and report["current1913_qualification_granted"] is False,
            "preflight scope or original product budgets differ")
    root=check_environment_sources(report["source_before"])
    check_environment_sources(report["source_after"])
    values=check_environment_snapshot(report["environment_before"])
    check_environment_snapshot(report["environment_after"])
    require(report["source_before"]==report["source_after"]
            and report["environment_before"]==report["environment_after"]
            and report["inputs_preserved"] is True,"preflight inputs changed")
    rows=report["commands"]
    require(len(rows)==1 and rows[0]["label"]=="namespace-preflight",
            "the one original environment owner command differs")
    row=rows[0]
    require(row["outer_observer_timeout"]==180 and row["outer_observer_cleanup_seconds"]==3
            and row["evidence_complete"] is True and not row["observation_errors"],
            "original preflight owner evidence or budget differs")
    owner_ok(row["owner"],180)
    for key,suffix in (("stdout",".stdout"),("stderr",".stderr"),("owner_receipt",".OWNER.json"),
                       ("owner_stdout",".OWNER.json.stdout.log"),("owner_stderr",".OWNER.json.stderr.log")):
        require(content_pin(observed["namespace-preflight"+suffix])==content_pin(row[key]),
                "preflight original owner stream differs: "+key)
    argv=row["argv"]
    require(len(argv)==10 and argv[:5]==["/usr/bin/python3","-I","-S","-B",root+"/"+PREFLIGHT_SELF]
            and argv[5:10]==["--child","--source-sha256",PREFLIGHT_SHA,"--output",argv[-1]],
            "preflight owner child command differs")
    child_output=argv[-1]
    require(PurePosixPath(child_output).is_absolute()
            and str(PurePosixPath(child_output))==child_output
            and ".." not in PurePosixPath(child_output).parts
            and child_output.endswith("/core03-environment-preflight/child"),
            "preflight child output path differs")
    relation=report["retained_owner_relation"]
    require(relation["schema"]=="hepta.audit.installed-inputs-observer-owner.v1"
            and relation["original_source"]=={"bytes":17601,"sha256":
                "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"}
            and relation["selected_source"]==content_pin(SELECTED_OWNER_PIN)
            and relation["complete_byte_inverse_verified"] is True
            and relation["changed_declarations"]==["SCHEMA","QUALIFICATION_SECONDS"]
            and relation["stage_seconds"]==[600,180,1920] and relation["cleanup_seconds"]==3
            and relation["product_qualification_seconds"]==1830
            and relation["product_cleanup_seconds"]==3 and relation["product_profile_changed"] is False,
            "complete retained environment owner relation differs")
    actual("outer-owner.py",SELECTED_OWNER_PIN)
    child=doc("child/CHILD_RESULT.json")
    actual("child/CHILD_RESULT.json",report["child"])
    require(child["schema"]=="hepta.audit.installed-namespace-preflight-child.v1"
            and child["passed"] is True and child["hia_product_executions"]==0
            and child["inputs_preserved"] is True
            and child["source_before"]==child["source_after"]==report["source_before"]
            and child["environment_before"]==child["environment_after"]==report["environment_before"],
            "actual child source/environment or scope differs")
    require([r["label"] for r in child["probes"]]==["transport","installed"]
            and all(r["passed"] is True for r in child["probes"]),
            "both actual namespace probes are required")
    outer_relation=child["outer_view_relation"]
    for key,expected in FROZEN_RELATION_PINS.items():
        require(outer_relation[key]==expected,"complete retained isolation function differs: "+key)
    require(outer_relation["complete_observe_inverse"] is True
            and outer_relation["changed_root_literals"]==2
            and outer_relation["namespace_prefix_source"]==".github/scripts/qualify_hia_installed_native_inputs.py"
            and outer_relation["product_module_modified"] is False,
            "outer private root observation relation differs")
    retained_outer=["/usr/bin/bwrap","--unshare-all","--die-with-parent","--new-session",
        "--ro-bind","/usr","/usr","--ro-bind","/lib","/lib","--ro-bind","/lib64","/lib64",
        "--proc","/proc","--dev","/dev","--dir","/tmp","--ro-bind",root,"/candidate",
        "--ro-bind",child_output+"/transport-payload",RETAINED_ORIGIN,
        "--bind",child_output+"/transport-output","/work","--chdir","/candidate","--clearenv",
        "--setenv","PATH","/usr/bin","--setenv","PYTHONDONTWRITEBYTECODE","1",
        "/usr/bin/python3","-I","-S","-B","/candidate/tools/hia_installed_native_inputs.py"]
    require(len(outer_relation["command_relations"])==1,"unique outer command relation absent")
    selected=outer_relation["command_relations"][0]
    require(selected["retained_full_argv"]==retained_outer
            and selected["unchanged_namespace_mount_environment_prefix"] is True
            and selected["only_appended_options"]==["--info-fd","--block-fd"]
            and selected["terminal_marker_only"] is True,
            "retained complete outer command differs")
    def fd_value(command,name):
        require(command.count(name)==1,"one actual namespace barrier descriptor required")
        value=command[command.index(name)+1]
        require(type(value) is str and value.isdigit() and int(value)>0,
                "actual namespace barrier descriptor absent")
        return value
    probe_commands={}
    for probe in child["probes"]:
        label=probe["label"]
        directory="child/transport-output/" if label=="transport" else "child/installed-output/"
        files=probe["streams"]
        require(files["complete"] is True and not files["errors"]
                and set(files["files"])=={label+s for s in (".stdout",".stderr",".isolation.json",".result.json")},
                "complete original namespace streams absent")
        for name,capture in files["files"].items():
            actual(directory+name,capture["pin"])
        isolation=doc(directory+label+".isolation.json")
        command=doc(directory+label+".result.json")
        entries=OUTER_ROOT_ENTRIES if label=="transport" else INNER_ROOT_ENTRIES
        origins=[root,child_output] if label=="transport" else [root,child_output,RETAINED_ORIGIN]
        require(isolation["passed"] is True and isolation["root_entries"]==entries
                and set(isolation["namespaces"])=={"mnt","pid","net"}
                and all(type(v) is str and v for v in isolation["namespaces"].values())
                and type(isolation["child_pid"]) is int and isolation["child_pid"]>1
                and isolation["original_inputs_unavailable"]==origins
                and command["isolation"]==isolation and command["returncode"]==0,
                "actual namespace/root/origin barrier observation differs: "+label)
        marker=OUTER_MARKER if label=="transport" else INNER_MARKER
        require(captured[directory+label+".stdout"]==marker
                and captured[directory+label+".stderr"]==b""
                and command["stdout"]==content_pin(pin(marker))
                and command["stderr"]==content_pin(pin(b"")),
                "actual isolated marker stream differs: "+label)
        arguments=command["argv"]
        info,block=fd_value(arguments,"--info-fd"),fd_value(arguments,"--block-fd")
        if label=="transport":
            expected=retained_outer[:-5]+["--info-fd",info,"--block-fd",block,
                "/usr/bin/python3","-I","-S","-B","/candidate/"+PREFLIGHT_SELF,"--outer-marker"]
            require(selected["probe_argv"]==arguments,"actual outer probe differs from its relation")
        else:
            expected=["/usr/bin/bwrap","--unshare-all","--die-with-parent","--new-session",
                "--cap-drop","ALL","--ro-bind",child_output+"/installed-probe","/installed",
                "--bind",child_output+"/installed-output","/output","--proc","/proc","--dev","/dev",
                "--dir","/tmp","--chdir","/installed","--clearenv","--setenv","PATH","",
                "--setenv","HOME","/tmp","--setenv","TMPDIR","/tmp",
                "--info-fd",info,"--block-fd",block,"/installed/namespace-probe"]
        require(arguments==expected,"complete isolated command differs: "+label)
        probe_commands[label]={"isolation":isolation,"command":command}
    actual("child/installed-probe/namespace-probe",MARKER_PIN)
    require(child["standalone_marker"]["pin"]==MARKER_PIN
            and child["standalone_marker"]["not_hia_product"] is True,
            "the fixed standalone capability marker differs")
    return {"passed":True,"owner":row["owner"],"environment":values,
            "actual_probes":probe_commands,"hia_product_executions":0,
            "capability_result":pin(captured["RESULT.json"])}

def check_environment_preservation(captured):
    report=environment_document(captured,"RESULT.json")
    require(report["passed"] is True,"the actual capability preflight did not pass")
    expected=pin(captured["RESULT.json"])
    for phase in ("BEFORE_NATIVE","AFTER_NATIVE"):
        value=environment_document(captured,phase+".json")
        require(value["schema"]=="hepta.audit.installed-environment-preservation.v1"
                and value["phase"]==phase and value["passed"] is True
                and value["preflight_result"]==expected
                and value["source"]==report["source_after"]
                and value["environment"]==report["environment_after"],
                "actual pre/post product environment differs: "+phase)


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
    result={"schema":"hepta.audit.old1889-installed-actions-artifact-readback.v3",
            "run_id":RUN_ID,"job_id":JOB_ID,"run_head":RUN_HEAD,"source_head":SOURCE_HEAD,
            "data_only":True,"product_executions":0,"original_materialization_state":"UNKNOWN",
            "original_namespace_failure_preserved":True,"current1913_qualification_granted":False,
            "production_activated":False,"status":"READBACK_STARTED","errors":[],"after_errors":[],
            "members":[],"checks":{},"product_pass_observed":None,
            "product_result_state":"ABSENT_UNTIL_OBSERVED","environment_pass_observed":None,
            "environment_verification":None,"environment_continuity_observed":{}}
    captured={}
    observed={}
    environment_captured={}
    environment_observed={}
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
                    if name.startswith(PRODUCT_ARTIFACT_PREFIX):
                        domain="product"
                        relative=name[len(PRODUCT_ARTIFACT_PREFIX):]
                        selected_captured,selected_observed=captured,observed
                        keep=relative in SMALL_EXACT or relative.startswith("logs/")
                    elif name.startswith(ENVIRONMENT_ARTIFACT_PREFIX):
                        domain="environment"
                        relative=name[len(ENVIRONMENT_ARTIFACT_PREFIX):]
                        selected_captured,selected_observed=environment_captured,environment_observed
                        keep=True
                    else:
                        raise ValueError("archive member is outside both fixed v3 domains: "+name)
                    require(relative and relative not in selected_observed,
                            "empty or repeated domain-relative archive path")
                    row["domain"]=domain
                    row["domain_relative_path"]=relative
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
                    selected_observed[relative]=row
                    if keep:
                        selected_captured[relative]=bytes(raw)
                        write(output/"raw"/name,bytes(raw))
                except BaseException:
                    row["error"]=traceback.format_exc()
                    result["errors"].append({"path":name,"error":row["error"]})
        if "RESULT.json" in environment_captured:
            environment=environment_document(environment_captured,"RESULT.json")
            require(type(environment.get("passed")) is bool,"original environment status absent")
            result["environment_pass_observed"]=environment["passed"]
            result["original_environment_error"]=environment.get("error")
            result["environment_result"]=pin(environment_captured["RESULT.json"])
            if environment["passed"]:
                def record_environment_check():
                    result["environment_verification"]=check_namespace_preflight(
                        environment_captured,environment_observed)
                check("both_actual_namespace_domains",record_environment_check)
        for phase in ("BEFORE_NATIVE","AFTER_NATIVE"):
            if phase+".json" in environment_captured:
                value=environment_document(environment_captured,phase+".json")
                result["environment_continuity_observed"][phase]={
                    "pin":pin(environment_captured[phase+".json"]),
                    "passed":value.get("passed"),"error":value.get("error")}
        if "RESULT.json" in captured:
            outer=doc("RESULT.json")
            require(type(outer.get("passed")) is bool,"original outer product status absent")
            result["product_pass_observed"]=outer["passed"]
            result["product_result_state"]="PRESENT_PASS" if outer["passed"] else "PRESENT_FAIL"
            result["original_outer_error"]=outer.get("error")
            if outer["passed"]:
                check("environment_was_verified",lambda:require(
                    result["environment_verification"] is not None
                    and result["environment_verification"]["passed"] is True,
                    "product PASS has no complete actual environment capability proof"))
                check("environment_preserved_before_after_product",
                      lambda:check_environment_preservation(environment_captured))
                check("transport_all_1897_after",lambda:check_transport(inventory))
                check("installed_all_sources_controls_members",lambda:check_install(inventory))
                check("original_outer_stages",check_outer)
                check("actual_native_rebuild_and_namespace",check_rebuild)
            else:
                result["original_commands"]=[{key:row.get(key) for key in
                    ("label","returncode","terminal_status","timed_out","error")} for row in outer.get("commands",[])]
            result["status"]=("DATA_READBACK_PASS_PRODUCT_PASS" if outer["passed"]
                              else "DATA_READBACK_PASS_ORIGINAL_PRODUCT_FAIL")
        else:
            result["product_result_state"]="ABSENT"
            result["product_execution_state"]="UNKNOWN_FROM_ARTIFACT"
            result["status"]="DATA_READBACK_PASS_PRODUCT_RESULT_ABSENT"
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
            result["status"]="OBSERVED_PASS_CLAIM_NOT_CONFIRMED"
        write(output/"RESULT.json",json_bytes(result))
        summary={key:value for key,value in result.items() if key!="members"}
        summary["observed_members"]=len(result["members"])
        summary["observed_bytes"]=sum(row.get("bytes",0) for row in result["members"])
        write(output/"SUMMARY.json",json_bytes(summary))
        print(json.dumps(summary,sort_keys=True),flush=True)
    return 0 if result["status"].startswith("DATA_READBACK_PASS_") else 1
if __name__=="__main__":
    raise SystemExit(main())
