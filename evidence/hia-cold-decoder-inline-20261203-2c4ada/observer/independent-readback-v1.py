"""Independent data-only closure of the original decoder component and ABBA."""
import argparse
import copy
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import stat
import struct
import tarfile
import time
import traceback
import zipfile

SOURCE_COMMIT="f053de4c188778484d1f7ca890c49f8186dab534"
SOURCE_TREE="7d0909b46d22241972ed244d0f4aaccf1c9f3fb7"
BASE="b58405d7742b7f132a28ed4a63209724acd85dbc"
BASE_TREE="dc539c850b1f93a195c61864f49145c72d8df635"
TASK="/home/qian-qi/HeptaRuntimeTasks/hia-cold-decoder-inline-20261203-2c4ada-v1/"
ARCHIVE_SHA="540ff6ece6faf857d85b86305e0c6410a153e39e6c1ce848ebd24f17811d4c01"
INDEX_SHA="3e2d8b6b587cb64e33bd3df1313f00b9acf348fa6b348b3cbe85c823a73bd2e4"
PLAN_SHA="d55b7ff909f1faff3f11e90ac494bd9affe55922d9f5580afb35c4341a8d1bf4"
INVENTORY_SHA="03604df29f85290742909b4453eba7a0f041cd3af33c1d8685295715a9fa83d1"
CORPUS_SHA="198755cdbe8206202e35beaade0246881a926f6239ad8ca17867b8f66cb01f3c"
NATIVE_SHA="bef62cc3424fd71f3530c618e84cebd273657d3aa78bd6e4bc10ca4476e2eb8c"
ABBA_SHA="a3b6ab9ac09fa82d98f1e9af11e74af1dc8f2bd1b8b9ed7326bb791cca0cf6e5"
OLD=b"HIAQAZ01";NEW=b"HIAQAZ02";MAX_ENCODED=65536;MAX_RAW=65504;WORK=4194304
ROOT_PINS={
"hia-seed-assembly":"671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c",
"hia-seed-projector":"bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369",
"hia-seed-backend":"d7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb",
"hia-seed-filter-pack":"bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0"}
PATCH={
"tools/hia_cold_codec_loops.py":("0fa2aaa428041a380bbed4ff3b67b3be48e15077","8a09b23cced963a91d4cb12d36069022f3dc591e4bf1cf0a7665f2fc65f0f244"),
"tests/test_hia_cold_decoder_inline.py":("00287d2d82bfef816eb8b1a460da70510698717b","a7506792b4306d258a1d34ce6ca2d6e2ca9e6a40d051121871c471d29752cf5d"),
"tests/test_hia_cold_codec_loops.py":("d627cfbe54895733e4256023561f6a14d8a9fdab","3d74239b0c7dcdf863e93be7c9068dc114da4ddfcc790b982916cafbfcf30d70"),
"tools/qualify_hia_cold_decoder_inline.py":("115d7e7d9015f31271c324e4c1d0b3b445a520e7","4133e838b7b363672429bd7b46d589562adbd10903aaf7c929637c34178565d9"),
"examples/hia_bootstrap/cold_master_archive.hepta":("31eb2410da8bc81fc63856b9f8b25ee3f9a31378","031bd0e843e763f289e3b6570350331c8b27cb3e1f8916bb7c13731e497ab9dc"),
"examples/hia_bootstrap/cold_qualification_driver.hepta":("0a4e92fde72fb4f72724ae321a541974206beb66","ab4fab184e2794c3e7b34bd09bd694284d945de1e423472a84435a9142732bb4")}

def need(value, reason):
    if not value:
        raise ValueError(reason)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def js(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()

def git_tree(entries):
    root={}
    for path,mode,oid in entries:
        parts=PurePosixPath(path).parts
        need(parts and not path.startswith("/") and ".." not in parts and "." not in parts and "\0" not in path,"tree path")
        need(mode in ("100644","100755") and len(oid)==40,"tree leaf")
        node=root
        for part in parts[:-1]:
            node=node.setdefault(part,{})
            need(isinstance(node,dict),"tree branch collision")
        need(parts[-1] not in node,"duplicate tree path")
        node[parts[-1]]=(mode,oid)
    def finish(node):
        raw=b""
        for name,value in sorted(node.items(),key=lambda x:(x[0]+("/" if isinstance(x[1],dict) else "")).encode()):
            if isinstance(value,dict):
                mode="40000";oid=finish(value)
            else:
                mode,oid=value
            raw+=mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(oid)
        return hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    return finish(root)

def inventory_gate(value, baseline):
    need(value["head"]==BASE and value["tree"]==BASE_TREE,"local Git identity")
    rows=value["files"]
    need(type(rows) is list and len(rows)==8594,"complete inventory count")
    by_path={r["path"]:r for r in rows}
    need(len(by_path)==8594,"unique inventory")
    old={r["path"]:r for r in baseline}
    need(len(old)==8592,"complete original inventory")
    need(set(by_path)==set(old)|set(PATCH),"complete source membership")
    need(git_tree((r["path"],r["git_mode"],r["git_blob"]) for r in baseline)==BASE_TREE,"original Git tree")
    entries=[]
    for path,r in by_path.items():
        mode=r["stat"]["st_mode"]
        need(stat.S_ISREG(mode) and stat.S_IMODE(mode) in (0o644,0o755),"physical source mode")
        need(r["stat"]["st_uid"]==1000 and r["stat"]["st_nlink"]==1,"physical source ownership")
        git_mode="100755" if mode & 0o111 else "100644"
        need(type(r["bytes"]) is int and r["bytes"]==r["stat"]["st_size"],"source extent")
        if path in PATCH:
            need((r["git_blob"],r["sha256"])==PATCH[path],"published changed source")
        else:
            need(r["git_blob"]==old[path]["git_blob"] and r["sha256"]==old[path]["sha256"]
                 and r["bytes"]==old[path]["bytes"] and git_mode==old[path]["git_mode"],"unchanged base source")
        entries.append((path,git_mode,r["git_blob"]))
    actual=git_tree(entries)
    need(actual==SOURCE_TREE,"complete published candidate tree")
    return {"files":len(rows),"computed_tree":actual,"original_files":len(old),"original_tree":BASE_TREE}

def source_gate(plan_raw, inventory_raw, baseline):
    # These independent constants are the exact bytes published before timing.
    need(sha(plan_raw)==PLAN_SHA,"frozen pre-measurement plan")
    need(sha(inventory_raw)==INVENTORY_SHA,"frozen complete inventory")
    plan=json.loads(plan_raw);value=json.loads(inventory_raw)
    need(plan["source_commit"]==SOURCE_COMMIT and plan["source_tree"]==SOURCE_TREE,"published source identity")
    need(plan["source_inventory_sha256"]==INVENTORY_SHA,"fixed inventory relation")
    need(plan["slot_order"]==["archive-old","archive-new","archive-new","archive-old"]
         and plan["rounds_per_slot"]==64 and plan["calls_per_slot"]==4096 and plan["warmup_calls"]==0,"frozen sample order")
    return inventory_gate(value,baseline)

def decode(raw: bytes):
    """Independent specification decoder, with no encoder dictionary or state."""
    if not 33 <= len(raw) <= MAX_ENCODED:
        raise ValueError('encoded extent')
    magic, size, payload, mode = struct.unpack('<8s3Q', raw[:32])
    if magic not in (OLD, NEW) or not 1 <= size <= MAX_RAW or payload != len(raw) - 32:
        raise ValueError('header')
    if mode > (1 if magic == OLD else 2):
        raise ValueError('mode')
    if mode == 0:
        if payload != size:
            raise ValueError('raw extent')
        return raw[32:]
    pos = 32
    out = bytearray()
    while pos < len(raw):
        if mode == 1:
            if len(raw) - pos < 8:
                raise ValueError('RLE token')
            token, = struct.unpack_from('<Q', raw, pos)
            pos += 8
            amount = token >> 1
            if not amount:
                raise ValueError('zero token')
            if token & 1:
                if len(raw)-pos < 8 or amount > (size-len(out)) >> 3:
                    raise ValueError('RLE repeat')
                out.extend(raw[pos:pos+8] * amount)
                pos += 8
            else:
                if amount > len(raw)-pos or amount > size-len(out):
                    raise ValueError('RLE literal')
                out.extend(raw[pos:pos+amount])
                pos += amount
        else:
            if len(raw)-pos < 3:
                raise ValueError('LZ token')
            token, amount = struct.unpack_from('<BH', raw, pos)
            pos += 3
            if not amount:
                raise ValueError('zero token')
            if token == 0:
                if amount > len(raw)-pos or amount > size-len(out):
                    raise ValueError('LZ literal')
                out.extend(raw[pos:pos+amount])
                pos += amount
            else:
                if token != 1 or amount < 8 or len(raw)-pos < 2:
                    raise ValueError('LZ match')
                distance, = struct.unpack_from('<H', raw, pos)
                pos += 2
                if distance == 0 or distance > len(out) or amount > size-len(out):
                    raise ValueError('LZ distance/extent')
                for _ in range(amount):
                    out.append(out[-distance])
    if pos != len(raw) or len(out) != size:
        raise ValueError('decoded extent')
    return bytes(out)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path,required=True)
    parser.add_argument("--index",type=Path,required=True)
    parser.add_argument("--original-zip",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    out=args.output.resolve();out.mkdir(mode=0o700,exist_ok=False)
    started=time.monotonic_ns()
    report={"schema":"hepta.hia.cold-decoder-independent-readback.v1","passed":False,
            "scope":"data-only original evidence, exact public source tree, construction chain and fixed original measurements; no new native execution",
            "native_calls":0,"original_benchmark_reexecuted":False,
            "source_commit":SOURCE_COMMIT,"source_tree":SOURCE_TREE,
            "original_observer_gap":"v1 accepted caller-supplied inventory digest; this independent reader fixes exact pre-timing plan/inventory hashes and the complete public Git tree",
            "timing_scope":"complete_slot_wall_ns in original report covers loop, validations and START save; it excludes final per-slot result serialization/fsync. complete_observer_wall_ns includes them.",
            "negative_controls":[]}
    try:
        observed={}
        for path in (args.archive,args.index,args.original_zip):
            before=path.lstat()
            need(stat.S_ISREG(before.st_mode) and before.st_nlink==1,"independent original type")
            observed[str(path)]=(before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)
        raw=args.archive.read_bytes();index_raw=args.index.read_bytes()
        need(len(raw)==9864404 and sha(raw)==ARCHIVE_SHA,"full archive SHA")
        need(len(index_raw)==2374833 and sha(index_raw)==INDEX_SHA,"full index SHA")
        index=json.loads(index_raw)
        need(index["file_count"]==3399 and index["node_count"]==3458 and index["logical_bytes"]==121170950,"whole original extent")
        plain=gzip.decompress(raw)
        need(len(plain)==126341120 and sha(plain)=="35db0467d8e51a6f1effeefe92ce2d9ff1106c062e37569a23a591e2d59224e6","complete gzip CRC/decoded SHA")
        tf=tarfile.open(fileobj=io.BytesIO(plain),mode="r:")
        members={m.name:m for m in tf.getmembers()}
        need(len(members)==len(tf.getmembers())==3459,"unique complete tar members")
        need(set(members)==set(index["nodes"])|{"INDEX.json"},"exact original member set")
        need(tf.extractfile(members["INDEX.json"]).read()==index_raw,"internal original index")
        def get(name):
            m=members[name]
            need(m.isfile(),"regular original")
            return tf.extractfile(m).read()
        def original_path(path):
            need(path.startswith(TASK),"owned original path")
            rel=path[len(TASK):]
            need(".." not in PurePosixPath(rel).parts and not rel.startswith("/"),"relative original path")
            return "task/"+rel
        for name,row in index["nodes"].items():
            m=members[name]
            need(m.mode==stat.S_IMODE(row["stat"]["st_mode"]) and m.uid==row["stat"]["st_uid"]
                 and m.gid==row["stat"]["st_gid"],"original mode/ownership")
            if row["kind"]=="directory":
                need(m.isdir(),"original directory")
            else:
                value=get(name)
                need(len(value)==row["bytes"] and sha(value)==row["sha256"],"original bytes")
        baseline=json.loads(get("task/BASELINE-FILES.json"))
        plan_raw=get("task/ABBA-PLAN-v1.json")
        inventory_raw=get("task/native-controls-v1/SOURCE-AFTER.json")
        need(inventory_raw==get("task/native-controls-v1/SOURCE-BEFORE.json"),"original before/after source equal")
        report["source_closure"]=source_gate(plan_raw,inventory_raw,baseline)
        plan=json.loads(plan_raw);inventory=json.loads(inventory_raw)
        for path,(git_blob,digest) in PATCH.items():
            value=get("source-changes/"+path)
            need(blob(value)==git_blob and sha(value)==digest,"actual published patch bytes")
        code=get("task/benchmark-observer-v1.py")
        need(sha(code)=="c846a4921b4b7b3458b7a9b4a0eacc1211b62050b7aad32c88d7eb68d7a4aa6e"
             and plan["observer_sha256"]==sha(code),"frozen exact observer")
        native_raw=get("task/native-controls-v1/REPORT.json")
        need(sha(native_raw)==NATIVE_SHA,"actual native report")
        native=json.loads(native_raw)
        need(native["passed"] is True and native["source_inputs_unchanged"] is True
             and native["construction_calls"]==32,"original native terminal")
        need(native["roots"]==ROOT_PINS and native["construction_limit_seconds"]==30
             and native["cold_limits_unchanged"]==[180,3],"original root/budget")
        call_root="task/native-controls-v1/construction/"
        calls=[json.loads(x) for x in get(call_root+"calls.jsonl").splitlines()]
        need(len(calls)==32,"all original construction calls")
        previous_outputs=set();construction_bytes=[];chains=[]
        for ordinal,row in enumerate(calls):
            folder=call_root+f"calls/{ordinal:03d}/"
            need(row["ordinal"]==ordinal and row["passed"] is True and row["returncode"]==0
                 and row["tool_unchanged"] is True and row["request"]["timeout_seconds"]==30,"construction terminal")
            need(json.loads(get(folder+"receipt.json"))==row
                 and json.loads(get(folder+"request.json"))==row["request"],"construction raw receipt")
            stdin=get(folder+"stdin.bin");stdout=get(folder+"stdout.bin");stderr=get(folder+"stderr.bin")
            need(not stderr and len(stdin)==row["request"]["input_bytes"] and sha(stdin)==row["request"]["input_sha256"],"construction input")
            for stream,value in (("stdout",stdout),("stderr",stderr)):
                need(len(value)==row[stream]["bytes"] and sha(value)==row[stream]["sha256"],"construction stream")
            tool_info=row["request"]["tool"];tool=get(original_path(tool_info["path"]))
            need(sha(tool)==tool_info["sha256"] and len(tool)==tool_info["bytes"],"actual construction image")
            basename=Path(tool_info["path"]).name
            if basename in ROOT_PINS:
                need(sha(tool)==ROOT_PINS[basename],"original native root")
            else:
                need(basename in ("seed-packer","seed-cold-bulk-word") and sha(tool) in previous_outputs,"normal native profile chain")
            need(row["request"]["environment"]=={"PATH":"","LANG":"C","LC_ALL":"C","TZ":"UTC"},"construction environment")
            previous_outputs.add(sha(stdout))
            construction_bytes.append((basename,stdin,stdout,row["request"]["argv"]))
        for name,products in native["products"].items():
            for value in products.values():
                actual=get(original_path(value["path"]))
                need(len(actual)==value["bytes"] and sha(actual)==value["sha256"],"actual product bytes")
            actor_path="examples/hia_bootstrap/"+("cold_master_archive.hepta" if name.startswith("archive") else "cold_qualification_driver.hepta")
            authority={r["path"]:r for r in (inventory["files"] if name.endswith("new") else baseline)}
            need(products["actor_source"]["sha256"]==authority[actor_path]["sha256"],"whole actor source authority")
            for source_key,flat_key in (("actor_source","actor_flat"),("probe_source","probe_flat")):
                source=get(original_path(products[source_key]["path"]));flat=get(original_path(products[flat_key]["path"]))
                first=[i for i,(tool,a,b,argv) in enumerate(construction_bytes) if tool=="hia-seed-assembly" and a==source and argv[-1:]==["--agent-compact"]]
                need(len(first)==1,"unique original assembly construction")
                i=first[0];core=construction_bytes[i][2]
                second=[j for j,(tool,a,b,argv) in enumerate(construction_bytes) if j>i and tool=="hia-seed-projector" and a==b"["+core+b",\"f0\",1]"]
                need(len(second)==1,"original projection construction");j=second[0]
                third=[k for k,(tool,a,b,argv) in enumerate(construction_bytes) if k>j and tool=="seed-cold-bulk-word" and a==construction_bytes[j][2] and b==flat]
                need(len(third)==1,"original cold-bulk-word construction")
                chains.append({"product":name+":"+flat_key,"calls":[i,j,third[0]]})
        # Reconstruct every captured native post-state from original bytes.
        initial=get("task/native-controls-v1/workspace-before.bin")
        need(len(initial)==WORK+1,"complete native initial state")
        case_rows=[json.loads(x) for x in get("task/native-controls-v1/cases.jsonl").splitlines()]
        need(len(case_rows)==2225,"all native cases")
        counts={"accepted":0,"refused":0,"outer_view_refused":0}
        for ordinal,row in enumerate(case_rows):
            need(row["ordinal"]==ordinal,"case ordering")
            enc=get("task/native-controls-v1/blobs/"+row["encoded"]["sha256"])
            window=get("task/native-controls-v1/blobs/"+row["output_window"]["sha256"])
            need(len(enc)==row["encoded"]["bytes"] and sha(enc)==row["encoded"]["sha256"],"case original input")
            need(len(window)==65504 and sha(window)==row["output_window"]["sha256"],"case actual output window")
            need(set(row["results"])=={"archive-old","archive-new","driver-old","driver-new"}
                 and len(set(row["results"].values()))==1,"all native images")
            rc=row["results"]["archive-old"]
            model=bytearray(initial);model[800000:800000+len(enc)]=enc;model[940000:940000+65504]=window
            need(sha(model)==row["workspace_after_sha256"] and row["workspace_after_bytes"]==WORK+1,"full reconstructed native state")
            need(row["whole_workspace_equal"] is True and row["outside_window_unchanged"] is True
                 and row["source_output_canaries_unchanged"] is True,"original physical state checks")
            if row["workspace"]!=WORK or row["source_size"]!=8:
                need(rc==0xffffffff,"outer-view refusal");counts["outer_view_refused"]+=1
            else:
                try:wanted=decode(enc)
                except ValueError:
                    need(rc==0,"malformed refusal");counts["refused"]+=1
                else:
                    need(rc==len(wanted) and window[:rc]==wanted,"independent actual native output");counts["accepted"]+=1
        need(counts=={"accepted":715,"refused":1506,"outer_view_refused":4},"original native case groups")
        # Bind the selected corpus back to full original CI ZIP bytes and CRC.
        zip_hash=hashlib.sha256()
        with args.original_zip.open("rb") as f:
            for chunk in iter(lambda:f.read(1<<20),b""):zip_hash.update(chunk)
        need(args.original_zip.stat().st_size==316582213 and zip_hash.hexdigest()=="5ad012f9f8db2be3d89e1e21edb4c74ec60acb7d6d4becadb688af06a451fbb4","complete original CI ZIP")
        corpus_raw=get("task/benchmark-inputs-v1/INPUTS.json");need(sha(corpus_raw)==CORPUS_SHA,"original corpus authority")
        corpus=json.loads(corpus_raw);need(len(corpus["inputs"])==64,"all fixed inputs")
        sources={}
        for row in corpus["inputs"]:sources.setdefault(row["member"],[]).append(row)
        journal_rows={r["member"]:r for r in corpus["source_journals"]}
        with zipfile.ZipFile(args.original_zip) as z:
            for name,selected_rows in sources.items():
                data=z.read(name);known=journal_rows[name]
                need(len(data)==known["bytes"] and sha(data)==known["sha256"] and z.getinfo(name).CRC==known["zip_crc32"],"original selected journal CRC/SHA")
                for row in selected_rows:
                    encoded=get("task/benchmark-inputs-v1/"+row["encoded_path"])
                    need(data[row["offset"]:row["offset"]+len(encoded)]==encoded,"actual original physical chunk")
        inputs=[]
        for ordinal,row in enumerate(corpus["inputs"]):
            encoded=get("task/benchmark-inputs-v1/"+row["encoded_path"]);wanted=get("task/benchmark-inputs-v1/"+row["expected_path"])
            need(row["ordinal"]==ordinal and sha(encoded)==row["encoded_sha256"] and sha(wanted)==row["expected_sha256"]
                 and decode(encoded)==wanted,"complete benchmark input")
            inputs.append((row,encoded,wanted))
        abba_raw=get("task/abba-v1/REPORT.json");need(sha(abba_raw)==ABBA_SHA,"original ABBA report")
        abba=json.loads(abba_raw);need(abba["passed"] is True and abba["inputs_unchanged"] is True
              and abba["interrupted"] is False and len(abba["slots"])==4,"all original slots terminal")
        need(abba["plan"]["sha256"]==PLAN_SHA and abba["source_files"]==8594,"actual original plan/source scope")
        precheck=json.loads(get("task/abba-v1/PRECHECK.json"))
        need(precheck["passed"] is True and precheck["source_files"]==8594,"actual precheck")
        initial_benchmark=get("task/abba-v1/workspace-initial.bin");need(initial_benchmark==initial,"same fixed baseline")
        slot_summary=[];records_for_controls=None;last_end=0
        def validate_record(row,ordinal):
            expected=inputs[ordinal%64][0]
            need(row["ordinal"]==ordinal and row["round"]==ordinal//64 and row["input"]==ordinal%64,"exact fixed call order")
            need(row["input_sha256"]==expected["encoded_sha256"] and row["output_sha256"]==expected["expected_sha256"]
                 and row["result"]==expected["raw_bytes"],"actual call identity/result")
            need(type(row["native_observed_wall_ns"]) is int and row["native_observed_wall_ns"]>=0
                 and row["native_observed_wall_ns"]==row["monotonic_end_ns"]-row["monotonic_start_ns"]
                 and type(row["native_observed_process_cpu_ns"]) is int and row["native_observed_process_cpu_ns"]>=0,"actual call clocks")
            need(row["full_workspace_equal"] is True and row["canaries_unchanged"] is True,"actual call state")
        for slot,label in enumerate(plan["slot_order"]):
            folder=f"task/abba-v1/slot-{slot}-{label}/"
            summary=json.loads(get(folder+"REPORT.json"));need(summary==abba["slots"][slot],"original slot report")
            start=json.loads(get(folder+"START.json"))
            need(start["slot"]==slot and start["image"]==label and start["sha256"]==native["products"][label]["probe_flat"]["sha256"]
                 and start["rounds"]==64 and start["inputs"]==64 and start["calls"]==4096,"original slot image/order")
            rows_raw=get(folder+"calls.jsonl");need(sha(rows_raw)==summary["call_records"]["sha256"],"all original call bytes")
            records=[json.loads(x) for x in rows_raw.splitlines()];need(len(records)==4096,"all fixed calls")
            model=bytearray(initial_benchmark);prior_time=start["start_monotonic_ns"]
            need(prior_time>=last_end,"nonoverlapping original slots")
            for ordinal,row in enumerate(records):
                validate_record(row,ordinal)
                need(row["monotonic_start_ns"]>=prior_time,"ordered actual native calls");prior_time=row["monotonic_end_ns"]
                _,encoded,wanted=inputs[row["input"]]
                model[800000:800000+len(encoded)]=encoded;model[940000:940000+len(wanted)]=wanted
            actual=get(folder+"workspace-final.bin")
            need(actual==model and sha(actual)==summary["final_workspace"]["sha256"],"complete final actual state")
            need(sum(r["native_observed_wall_ns"] for r in records)==summary["native_observed_wall_ns"]
                 and sum(r["native_observed_process_cpu_ns"] for r in records)==summary["native_observed_process_cpu_ns"],"original clock aggregates")
            need(summary["calls"]==4096 and summary["passed"] is True and summary["measurement_overhead_subtracted"] is False,"original sample declaration")
            need(summary["complete_slot_wall_ns"]>=prior_time-start["start_monotonic_ns"],"loop duration extent")
            last_end=prior_time;slot_summary.append(summary);records_for_controls=records
        for metric in ("native_observed_wall_ns","native_observed_process_cpu_ns","complete_slot_wall_ns"):
            a=(slot_summary[0][metric]+slot_summary[3][metric])/2;b=(slot_summary[1][metric]+slot_summary[2][metric])/2
            expected={"old_mean":a,"new_mean":b,"new_over_old":b/a,"reduction_percent":100*(1-b/a),"samples_per_arm":2}
            need(expected==abba["comparison"][metric],"recomputed fixed comparison")
        # Targeted refusals for the review finding, then actual record corruption.
        def refusal(name,fn):
            try:fn()
            except (ValueError,KeyError,TypeError,IndexError):
                report["negative_controls"].append({"name":name,"refused":True})
            else:raise ValueError("control unexpectedly accepted: "+name)
        emptied=copy.deepcopy(inventory);emptied["files"]=[]
        changed_plan=copy.deepcopy(plan);changed_plan["source_inventory_sha256"]=sha(js(emptied))
        refusal("plan-and-inventory-replaced-together",lambda:source_gate(js(changed_plan),js(emptied),baseline))
        for name,mutate in [
            ("empty-inventory",lambda v:v.update(files=[])),
            ("missing-one-source",lambda v:v["files"].pop()),
            ("duplicate-source",lambda v:v["files"].__setitem__(0,copy.deepcopy(v["files"][1]))),
            ("changed-source-blob",lambda v:v["files"][0].update(git_blob="0"*40)),
            ("changed-source-sha256",lambda v:v["files"][0].update(sha256="0"*64)),
            ("changed-source-mode",lambda v:v["files"][0]["stat"].update(st_mode=stat.S_IFREG|0o666)),
            ("foreign-source-owner",lambda v:v["files"][0]["stat"].update(st_uid=0)),
            ("source-hardlink",lambda v:v["files"][0]["stat"].update(st_nlink=2)),
            ("changed-local-parent",lambda v:v.update(head="0"*40)),
        ]:
            value=copy.deepcopy(inventory);mutate(value)
            refusal(name,lambda v=value:inventory_gate(v,baseline))
        for name,mutate in [
            ("wrong-call-ordinal",lambda v:v.update(ordinal=1)),
            ("wrong-source-chunk",lambda v:v.update(input_sha256="0"*64)),
            ("wrong-observed-output",lambda v:v.update(output_sha256="0"*64)),
            ("wrong-return-extent",lambda v:v.update(result=v["result"]+1)),
            ("reversed-clock",lambda v:v.update(monotonic_end_ns=v["monotonic_start_ns"]-1)),
            ("no-full-state-comparison",lambda v:v.update(full_workspace_equal=False)),
        ]:
            value=copy.deepcopy(records_for_controls[0]);mutate(value)
            refusal(name,lambda v=value:validate_record(v,0))
        old_hold=json.loads(get("task/author-vm-v1/REPORT.json"))
        need(old_hold["passed"] is False,"original aggregate HOLD retained")
        vm=json.loads(get("task/author-vm-v2/REPORT.json"))
        need(vm["passed"] is True and vm["tests"]["run"]==8
             and vm["baseline_original_fixture_error"]["type"]=="KeyError","actual fixture successor scope")
        for path,before in observed.items():
            after=Path(path).lstat()
            need(before==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns),"independent original unchanged")
        report.update(passed=True,archive_sha256=ARCHIVE_SHA,index_sha256=INDEX_SHA,
            file_count=3399,node_count=3458,logical_bytes=121170950,
            original_roots=ROOT_PINS,construction_calls=32,construction_chains=chains,
            native_cases=2225,original_native_calls=8900,native_groups=counts,
            original_benchmark_calls=16384,original_benchmark_slots=slot_summary,
            original_comparison=abba["comparison"],original_complete_observer_wall_ns=abba["complete_observer_wall_ns"],
            original_sources_preserved=True,original_aggregate_hold_preserved=True,
            source_inventory_fixed_sha256=INVENTORY_SHA,pre_measurement_plan_fixed_sha256=PLAN_SHA,
            selected_original_journals_independently_checked=len(sources),
            original_observer_source_gate_supplemented=True)
    except BaseException:
        report["error"]=traceback.format_exc()
        raise
    finally:
        report["readback_elapsed_ns"]=time.monotonic_ns()-started
        value=js(report);path=out/"REPORT.json"
        with path.open("xb") as f:f.write(value);f.flush();os.fsync(f.fileno())
        path.chmod(0o400)
        print(json.dumps({"passed":report["passed"],"report":str(path),"bytes":len(value),"sha256":sha(value),
            "negative_controls":len(report["negative_controls"]),"seconds":report["readback_elapsed_ns"]/1e9},sort_keys=True),flush=True)

if __name__=="__main__":
    main()
