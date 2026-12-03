"""Restore only pinned original inputs from the complete existing lossless Git carrier."""
import argparse,base64,gzip,hashlib,io,json,lzma,os,signal,stat,struct,sys,tarfile,time,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
import run_opcode_source as c
import zero_table_support as w
START_NS=time.monotonic_ns()
SOURCE_PROOF={"bytes":459716,"sha256":"54edc08873818d24c8c34eebadbdad3e2237fd728d84453def3947016309b55e"}
BASELINES={"core":{"bytes":464026,"sha256":"68ea794f201e19ca118536085fe4261323fce1fd79783bd3a71a4eed39b1018c"},"canonical":{"bytes":113768,"sha256":"531e090f776f9b39a722fe64269e947672f334c0a20efeff217ae3b4fa83439d"}}
CANDIDATES={"core":{"bytes":463452,"sha256":"79cc9309040f3d48e840b313bfed75673f4b082fd23cd95c3bb9c399ba4eb4e2"},"canonical":{"bytes":113194,"sha256":"5911f2842c10822306f30c27b1b279d28510d736b3a382f0c2b27473dad7f82e"}}
DATA_COMMIT="44a78068e1ab9e81ec955a5853a8d0c4fb619983"
DATA_TREE="fd02db9f6198429e14bbba346695d218ec6ea6e5"
INDEX={"bytes":11866,"sha256":"64095a7ae773743e735e95870b0baad5f2355062cece4e222ac68ad5f7bb943c"}
INDEX_BLOB="fffe6c08efb676cf5b92aa8faf9574201eb1fb57"
ITEMS={"all-original-members.tar.xz":{"bytes":10432616,"sha256":"8c93229d808bece08d87979aca05f323ca14a7229881638db19ea7cfb84cc58b"},
       "complete-reports.json.gz":{"bytes":908671,"sha256":"f6d2c31cd1cc0a3963fe63b4268049ae596be97b6c8a404429d4f2efa2069dbd"}}

def timeout(signum,frame):raise TimeoutError("same fixed input-restoration300 deadline")

def main():
    ap=argparse.ArgumentParser()
    for name in ("source","data","output","proof"):ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--self-sha256",required=True);ap.add_argument("--deadline-ns",required=True)
    a=ap.parse_args()
    c.need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"original Python-I-B")
    c.DEADLINE=int(a.deadline_ns)/1e9
    c.need(0<int(a.deadline_ns)-START_NS<=300_000_000_000,"shared original restoration300")
    signal.signal(signal.SIGTERM,timeout);signal.signal(signal.SIGALRM,timeout)
    signal.setitimer(signal.ITIMER_REAL,max(.001,c.DEADLINE-time.monotonic()))
    source=a.source.absolute();data=a.data.absolute();out=a.output.absolute();out.mkdir(mode=0o700)
    physical={};report={"schema":"hepta.preflight-zero-table-input-restoration.v1","passed":False,
        "work_budget_seconds":300,"native_executed":False,"original_native_qualification_inherited":False,
        "default_changed":False,"old_failures_retained":True}
    take=lambda path,expected=None,maximum=64<<20:w.held_take(path,physical,expected,maximum)
    try:
        own=take(Path(__file__).absolute())
        c.need(c.pin(own)["sha256"]==a.self_sha256,"whole restoration source")
        take(Path(c.__file__).absolute(),{"bytes":12517,"sha256":"c2d66eac2308d68a80bf42d769047e39d581363231a67016bd69288f567d2fd4"})
        take(Path(w.__file__).absolute())
        rows,identity=c.authority(source);before=c.snapshot(source,rows)
        c.save(out,"source-before.json.gz",gzip.compress(c.encoded(before),mtime=0))
        c.need(c.git(data,"rev-parse","HEAD").strip().decode()==DATA_COMMIT,"fixed real original custody commit")
        raw_commit=c.git(data,"cat-file","commit",DATA_COMMIT)
        c.need(c.object_sha("commit",raw_commit)==DATA_COMMIT and raw_commit.split(b"\n",1)[0]==("tree "+DATA_TREE).encode(),
               "real original custody commit and tree")
        c.need(not c.git(data,"status","--porcelain=v1","--untracked-files=all"),"fixed data checkout clean")
        index_raw=take(data/"index.json",INDEX)
        c.need(c.object_sha("blob",index_raw)==INDEX_BLOB,"fixed whole carrier index Git object")
        index=w.strict(index_raw)
        c.need(index["all_chunk_bytes_read_back_from_Git"] is True and index["items"]==ITEMS
               and len(index["chunks"])==22 and index["original_native_run"]==47125282381
               and index["original_native_job"]==144319867095,"actual original complete data identity")
        expected={"index.json":INDEX_BLOB}
        values={name:bytearray() for name in ITEMS}
        for ordinal,row in enumerate(index["chunks"]):
            c.check();name=row["path"]
            c.need(row["ordinal"]==ordinal and row["item"] in values and row["offset"]==len(values[row["item"]])
                   and name not in expected and not name.startswith("/") and ".." not in Path(name).parts,
                   "complete ordered original carrier chunks")
            carrier=take(data/name,row["carrier"],1<<20)
            c.need(c.object_sha("blob",carrier)==row["git_blob"],"carrier full Git SHA")
            raw=base64.b64decode(carrier,validate=True)
            c.need(c.pin(raw)==row["pin"],"complete raw original carrier part")
            values[row["item"]].extend(raw);expected[name]=row["git_blob"]
        actual={}
        for record in c.git(data,"ls-tree","-rz","HEAD").split(b"\0"):
            if not record:continue
            meta,name=record.split(b"\t",1);mode,kind,oid=meta.decode().split()
            c.need(kind=="blob" and mode=="100644","original data tree ordinary mode")
            actual[name.decode()]=oid
        c.need(actual==expected,"exact23 data files and full hashes")
        values={name:bytes(raw) for name,raw in values.items()}
        for name,raw in values.items():c.need(c.pin(raw)==ITEMS[name],"entire fixed raw data item")
        transport=w.strict(gzip.decompress(values["complete-reports.json.gz"]))
        meta=transport["files"]["original-member-index.json"]
        original_index_raw=base64.b64decode(meta["base64"],validate=True)
        c.need(c.pin(original_index_raw)==meta["pin"],"complete original80 inventory")
        original_index=w.strict(original_index_raw)
        expected_members={row["path"]:row for row in original_index}
        c.need(len(original_index)==len(expected_members)==80,"all80 original member identity")
        compressed=values["all-original-members.tar.xz"]
        decoder=lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
        tar_raw=decoder.decompress(compressed,max_length=128<<20)
        c.need(decoder.eof and not decoder.unused_data and len(tar_raw)<128<<20,"complete bounded XZ CRC and no trailing stream")
        retained={};observed=[];wanted={
          w.PREFIX+"construct/baseline.elf":"target.elf",
          w.PREFIX+"inputs/original-cases.zip":"original-cases.zip",
          w.PREFIX+"inputs/report.json":"original-input-report.json",
          w.PREFIX+"construct/report.json":"original-construction-report.json"}
        wanted.update({w.PREFIX+"inputs/"+name+".elf":name+".elf"
                       for name in ("assembly","projector","seed","generic")})
        with tarfile.open(fileobj=io.BytesIO(tar_raw),mode="r:") as tar:
            infos=tar.getmembers()
            c.need(len(infos)==80 and len({i.name for i in infos})==80
                   and {i.name for i in infos}==set(expected_members),"exact80 original archive members")
            last_end=0
            for info in infos:
                c.check();row=expected_members[info.name]
                c.need(info.isreg() and not info.name.startswith("/") and ".." not in Path(info.name).parts
                       and info.size==row["bytes"] and info.mode==(row["mode"]&0o777)
                       and not row["directory"],"original regular member mode and complete length")
                with tar.extractfile(info) as f:body=f.read(row["bytes"]+1)
                c.need(c.pin(body)=={k:row[k] for k in ("bytes","sha256")},"entire original member")
                observed.append({"path":info.name,"mode":info.mode,**c.pin(body)})
                last_end=max(last_end,info.offset_data+((info.size+511)//512)*512)
                if info.name in wanted:retained[wanted[info.name]]=body
            c.need(len(tar_raw)-last_end>=1024 and not any(tar_raw[last_end:]),"complete zero tar terminator")
        c.need(set(retained)==set(wanted.values()),"every required original input present")
        old=w.strict(retained["original-input-report.json"]);built=w.strict(retained["original-construction-report.json"])
        c.need(old["passed"] and old["case_count"]==170 and old["positive_cases"]==152 and old["negative_cases"]==18
               and old["source_identity"]==identity and old["case_archive"]==w.CASES,"original input report identity")
        c.need(built["passed"] and built["whole_original_baseline_exact"] and built["source_identity"]==identity
               and built["products"]["baseline"]==w.TARGET,"actual prior original baseline reproduction")
        c.need(c.pin(retained["target.elf"])==w.TARGET,"original whole ELF")
        for name,wanted_pin in old["roots"].items():
            c.need(name in ("assembly","projector","seed","generic") and
                   c.pin(retained[name+".elf"])==wanted_pin,"original constructor full ELF "+name)
        c.need(set(old["roots"])=={"assembly","projector","seed","generic"},"exact four constructor roots")
        cases,case_inventory=w.zip_cases(retained["original-cases.zip"],old["case_index"])
        selected=[row[0] for row in cases if row[0]["ordinal"] in w.SELECTED]
        c.need([r["ordinal"] for r in selected]==list(w.SELECTED),"all170 actual original cases")
        for name,raw in retained.items():w.publish(out,name,raw,0o500 if name.endswith(".elf") else 0o600)
        c.save(out,"all-original-member-pins.json",observed)
        c.save(out,"all-case-member-pins.json",case_inventory)
        c.save(out,"selected-original-cases.json",selected)
        c.save(out,"original-custody-index.json",index_raw)
        c.save(out,"original-custody-commit.bin",raw_commit)
        # Pin the completed source/VM observation, including its exact raw ZIP.
        proof_raw=take(a.proof.absolute(),SOURCE_PROOF);proof=w.strict(proof_raw)
        source_report_raw=base64.b64decode(proof["report_base64"],validate=True)
        source_report=w.strict(source_report_raw);terminal=proof["actual_outer_terminal"]
        c.need(c.pin(source_report_raw)==proof["report_pin"] and source_report["passed"]
               and source_report["status"]=="ZERO_TABLE_SOURCE_AND_VM_PASS_NOT_NATIVE_QUALIFIED"
               and source_report["source_identity"]==identity and source_report["source_before_after_equal"]
               and source_report["source_files"]==8591 and source_report["source_bytes"]==562972600,
               "actual full same-D93 source observation")
        controls=source_report["controls"]
        c.need(controls["run"]==15 and len(set(controls["ids"]))==15 and
               not controls["failures"] and not controls["errors"] and not controls["skipped"],
               "actual all15 no-skip full-byte source controls")
        c.need(terminal["passed"] and terminal["report"]==c.pin(source_report_raw)
               and len(terminal["child_rows"])==1,"actual source outer complete terminal")
        owner=terminal["child_rows"][0]
        c.need(owner["returncode"]==0 and owner["leader_reaped"] and owner["group_absent"]
               and not owner["timed_out"] and owner["error"] is None and owner["cleanup_error"] is None
               and owner["cleanup_seconds"]<=3 and terminal["elapsed_seconds"]<=300,
               "actual original source owner scope")
        source_zip=base64.b64decode(proof["archive_base64"],validate=True)
        c.need(c.pin(source_zip)==proof["archive_pin"]==
               {k:source_report["archive"][k] for k in ("bytes","sha256")},
               "complete actual source archive")
        with zipfile.ZipFile(io.BytesIO(source_zip)) as zipped:
            names=zipped.namelist();source_members={}
            c.need(len(names)==len(set(names))==source_report["archive"]["members"]==11,
                   "all11 source archive members")
            member_index=w.strict(zipped.read("member-index.json"))
            c.need(set(names)==set(member_index)|{"member-index.json"},"exact entire source member inventory")
            for name in names:
                c.check();info=zipped.getinfo(name)
                c.need(name and not name.startswith("/") and ".." not in Path(name).parts
                       and not info.is_dir() and stat.S_IFMT(info.external_attr>>16)==stat.S_IFREG
                       and stat.S_IMODE(info.external_attr>>16)==0o600,"ordinary source member")
                raw=zipped.read(info);source_members[name]=raw
                c.need(len(raw)==info.file_size,"complete source member CRC")
                if name!="member-index.json":
                    c.need(member_index[name]=={"mode":0o600,**c.pin(raw)},"full source member pin")
        source_paths={"core":"examples/hia_bootstrap/seed_front_bulk/core_admission.hepta",
                      "canonical":"examples/hia_bootstrap/seed_front_bulk/json_canonical.hepta"}
        c.need(set(source_report["modules"])==set(source_paths)==set(BASELINES)==set(CANDIDATES),
               "exact two selected source modules")
        for name,path in source_paths.items():
            baseline=take(source/path,BASELINES[name]);candidate=source_members[name+"-candidate.hepta"]
            module=source_report["modules"][name]
            c.need(source_members[name+"-baseline.hepta"]==baseline and c.pin(candidate)==CANDIDATES[name]
                   and module["baseline"]==BASELINES[name] and module["candidate"]==CANDIDATES[name]
                   and module["whole_actual_document_inverse"] and module["whole_author_AST_inverse"]
                   and module["only_one_selected_function_changed"],"complete actual source delta "+name)
            c.save(out,name+"-baseline.hepta",baseline);c.save(out,name+"-candidate.hepta",candidate)
        c.save(out,"original-source-proof.json",proof_raw)
        report["source_controls"]={"actual_prior_controls":controls,"reexecuted_here":False,
                                   "source_proof":SOURCE_PROOF,"source_archive":c.pin(source_zip)}
        rows_after,identity_after=c.authority(source);after=c.snapshot(source,rows_after)
        c.need(rows_after==rows and identity_after==identity and after==before,"full8591 actual source unchanged")
        c.save(out,"source-after.json.gz",gzip.compress(c.encoded(after),mtime=0))
        w.reread(physical)
        c.need(not c.git(data,"status","--porcelain=v1","--untracked-files=all"),"data remains clean")
        report.update(passed=True,status="DIAGNOSTIC_INPUTS_RESTORED_NOT_NATIVE_QUALIFIED",source_identity=identity,
          source_before_after_equal=True,data_commit=DATA_COMMIT,data_items=ITEMS,full_original_members=80,
          case_count=170,positive_cases=152,negative_cases=18,case_members=1191,case_archive=w.CASES,
          case_index=old["case_index"],actual_baseline=w.TARGET,selected_cases=list(w.SELECTED),
          roots=old["roots"],baseline_sources=BASELINES,candidate_sources=CANDIDATES,
          preflight_functions={k:v["preflight_function"] for k,v in source_report["modules"].items()},
          physical_inputs={name:c.pin(value[0]) for name,value in physical.items()},elapsed_seconds=(time.monotonic_ns()-START_NS)/1e9)
        c.check();rp=c.save(out,"report.json",report);c.check()
        print("ZERO_TABLE_RESTORATION_PASS "+json.dumps({"passed":True,"report":rp,"prior_source_controls":15,
              "members":80,"cases":170,"selected":list(w.SELECTED),"seconds":(time.monotonic_ns()-START_NS)/1e9}),flush=True)
        c.check()
    except BaseException as error:
        signal.setitimer(signal.ITIMER_REAL,0);w.hold(out,report,error);raise
    finally:signal.setitimer(signal.ITIMER_REAL,0)

if __name__=="__main__":main()
