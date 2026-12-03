"""Read the fixed complete original artifact and retain every selected RUN byte."""
from __future__ import annotations
import argparse,base64,gzip,hashlib,io,json,os,signal,stat,struct,sys,time,traceback,zipfile
from pathlib import Path
START=time.monotonic();DEADLINE=START+300
sys.path.insert(0,str(Path(__file__).absolute().parent))
import run_opcode_source as c
c.DEADLINE=DEADLINE
import opcode_original_cases as x
import hia_cold_journal_diagnostic as d
ART={"bytes":229571327,"sha256":"acfbbb0d70741ade3221d36defb17c47be1c4b44e0f89ab6fafea2cef7323598"}
PLAN={"bytes":980673,"sha256":"990108a82a248317688b7bcc8a570b17d92f0497a22f2326a82ce7e3ff56b47c"}
JOURNAL={"bytes":19672241,"sha256":"b1e801438d98badc7027bdcdf8a565eb3167a70d3a566e8564dfec7522fb826b"}
TARGET={"bytes":1172649,"sha256":"0f1533c963f8a71840ab0afc8e3182c6ac682d221d5c5509404d147b861c8ae0"}
ROOTS={
 "assembly":{"bytes":2253647,"sha256":"671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c"},
 "projector":{"bytes":418284,"sha256":"bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369"},
 "seed":{"bytes":150975,"sha256":"d7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb"},
 "generic":{"bytes":14373,"sha256":"bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0"}}
OWNER={"bytes":888,"sha256":"90c0a6d6270024e2d5cc83636003c0d524e5b47ad2e3b6f5b203a230e1d3a989"}
BASELINE={"bytes":464026,"sha256":"68ea794f201e19ca118536085fe4261323fce1fd79783bd3a71a4eed39b1018c"}
CANDIDATE={"bytes":470924,"sha256":"6d92d6243dd25ef5813c152b0a60e0224260ef8c03672b873a5667417611b0f9"}
def timeout(signum,frame):raise TimeoutError("fixed extraction observation deadline")
def whole_zip(raw):
    z=zipfile.ZipFile(io.BytesIO(raw));names=z.namelist()
    c.need(len(names)==len(set(names)) and all(not name.startswith("/") and ".." not in Path(name).parts for name in names),"unique ordinary ZIP members")
    return z
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,required=True);ap.add_argument("--transport",type=Path,required=True);ap.add_argument("--output",type=Path,required=True);ap.add_argument("--proof",type=Path,required=True);ap.add_argument("--self-sha256",required=True);ap.add_argument("--deadline-ns",required=True)
    a=ap.parse_args();global DEADLINE;DEADLINE=int(a.deadline_ns)/1e9;c.DEADLINE=DEADLINE
    c.need(0<DEADLINE-START<=300,"shared original 300-second restoration deadline")
    signal.signal(signal.SIGTERM,timeout);signal.signal(signal.SIGALRM,timeout);signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
    source=a.source.absolute();transport=a.transport.absolute();out=a.output.absolute();out.mkdir(mode=0o700)
    result={"schema":"hepta.opcode-original-signed-full-inputs.v1","passed":False,"native_executed":False,"whole_cold_qualified":False,"original_failure_preserved":True}
    observed={}
    def take(path,expected=None,maximum=64<<20):
        raw,version=c.held(path.absolute(),maximum)
        if expected is not None:c.need(c.pin(raw)==expected,"complete input pin "+str(path))
        observed[str(path.absolute())]=(raw,version)
        return raw
    try:
        own=take(Path(__file__).absolute());c.need(c.pin(own)["sha256"]==a.self_sha256,"extractor self pin")
        authority,identity=c.authority(source);before=c.snapshot(source,authority)
        c.save(out,"source-before.json.gz",gzip.compress(c.encoded(before),mtime=0))
        source_proof=take(a.proof.absolute(),{"bytes":464875,"sha256":"03bfc6505b153c65166cde754b37e2129ef71b88c89ea07129706acfcb9f17a6"})
        proof=json.loads(source_proof);c.need(proof["report"]["passed"] and proof["outer"]["passed"] and proof["outer"]["returncode"]==0,"actual source-only terminal")
        raw_source_zip=base64.b64decode(proof["archive_base64"],validate=True)
        c.need(c.pin(raw_source_zip)==proof["independent_readback"]["zip"],"complete reviewed source ZIP")
        with whole_zip(raw_source_zip) as z:
            expected=proof["independent_readback"]["members"]
            c.need(set(z.namelist())==set(expected),"complete source archive inventory")
            source_members={}
            for name,wanted in expected.items():
                raw=z.read(name);c.need(c.pin(raw)=={k:wanted[k] for k in ("bytes","sha256")},"complete source member "+name)
                c.need(z.getinfo(name).external_attr>>16==wanted["mode"],"source member mode")
                source_members[name]=raw
        baseline=take(source/"examples/hia_bootstrap/seed_front_bulk/core_admission.hepta",BASELINE)
        c.need(source_members["baseline.hepta"]==baseline and c.pin(source_members["candidate.hepta"])==CANDIDATE,"actual source baseline/candidate")
        c.save(out,"baseline.hepta",baseline);c.save(out,"candidate.hepta",source_members["candidate.hepta"])
        transport_report=json.loads(take(transport/"report.json"))
        c.need(transport_report["status"]=="COMPLETE_TRANSPORT_READBACK" and len(transport_report["artifacts"])==1,"full original transport result")
        c.need(transport_report["artifacts"][0]["zip"]==ART and transport_report["artifacts"][0]["members"]==2072,"original exact whole artifact")
        member_rows=json.loads(take(transport/"15704704054.members.json"))
        c.need(len(member_rows)==2072 and len({r["path"] for r in member_rows})==2072,"full original member inventory")
        archive_raw=take(transport/"15704704054.zip",ART,256<<20)
        selected={}
        with whole_zip(archive_raw) as z:
            c.need(z.namelist()==[r["path"] for r in member_rows],"whole original ZIP order")
            def select(name,wanted):
                matches=[r for r in member_rows if r["bytes"]==wanted["bytes"] and r["sha256"]==wanted["sha256"]]
                c.need(bool(matches),"missing original full-pinned member "+name)
                values=[]
                for row in matches:
                    c.check();raw=z.read(row["path"]);c.need(c.pin(raw)==wanted,"original member full readback")
                    c.need(z.getinfo(row["path"]).CRC==row["crc32"],"original member CRC")
                    values.append(raw)
                c.need(all(raw==values[0] for raw in values),"same original full pin must have same bytes")
                selected[name]={"pin":wanted,"actual_paths":[r["path"] for r in matches]}
                return values[0]
            image=select("target",TARGET);plan=select("plan",PLAN);journal=select("journal",JOURNAL);owner=select("original-owner",OWNER)
            roots={name:select(name,wanted) for name,wanted in ROOTS.items()}
        q=struct.unpack_from("<32Q",owner)
        c.need(owner[:8]==b"HIACOR01" and q[5]==433054586992 and q[6:8]==(180,3_000_000_000),"actual original global deadline and unchanged owner budget")
        c.save(out,"original-owner.receipt",owner);c.save(out,"original-plan.hiastd",plan);c.save(out,"original-journal.hiaqj",journal)
        for name,raw in {**roots,"target":image}.items():
            path=out/(name+".elf")
            with path.open("xb") as f:os.fchmod(f.fileno(),0o500);f.write(raw);f.flush();os.fsync(f.fileno())
            c.need(c.held(path)[0]==raw,"complete original image publication")
        parser_report,cases=x.extract(io.BytesIO(journal),plan,image,expected_plan_sha256=PLAN["sha256"],expected_nodes=15953,
            expected_physical_sha256=JOURNAL["sha256"],driver_pid=None,deadline_ns=str(q[5]),observation_deadline=DEADLINE)
        c.need(len(cases)==170 and len(parser_report["run_custody"])==796,"entire exact selected RUN inventory")
        c.need(parser_report["logical_sha256"]=="ccf16b9933b738f5811de273a0173b686bedf3a73e3c4bc3861882f8f6684601"
               and parser_report["logical_bytes"]=="78603982","complete original logical journal")
        c.need(sum(v["exit_code"]==0 for v in cases)==152 and sum(v["exit_code"]!=0 for v in cases)==18,"original positive and refusal inventory")
        c.save(out,"complete-parser-report.json.gz",gzip.compress(c.encoded(parser_report),mtime=0))
        members={};case_rows=[]
        for ordinal,case in enumerate(cases):
            prefix=f"case-{ordinal:03d}-record-{case['record']}"
            raw_members={prefix+".stdin":case["stdin"],prefix+".result":case["result"],
                         **{prefix+"."+name:value for name,value in case["parts"].items()}}
            members.update(raw_members)
            case_rows.append({"ordinal":ordinal,"record":case["record"],"argv_hex":[v.hex() for v in case["argv"]],
               "environment_hex":case["custody"]["request"]["environment_hex"],"exit_code":case["exit_code"],
               "members":{name:c.pin(raw) for name,raw in raw_members.items()},"prefix":prefix,"original_RUN_custody":case["custody"]})
        members["case-index.json"]=c.encoded(case_rows)
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for name,raw in sorted(members.items()):
                c.check();zi=zipfile.ZipInfo(name);zi.external_attr=0o100600<<16;zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,raw)
        rawzip=buffer.getvalue();c.save(out,"original-cases.zip",rawzip)
        with whole_zip(rawzip) as z:
            c.need(z.namelist()==sorted(members),"all selected original raw members")
            for name,raw in members.items():c.check();c.need(z.read(name)==raw,"complete selected archive CRC/full bytes")
        after_rows,after_identity=c.authority(source);after=c.snapshot(source,after_rows)
        c.need(after_rows==authority and after_identity==identity and after==before,"full frozen D93 source before/after")
        c.save(out,"source-after.json.gz",gzip.compress(c.encoded(after),mtime=0))
        for path,old in observed.items():c.need(c.held(Path(path),max(len(old[0]),64<<20))==old,"all held restoration inputs before/after")
        result.update(passed=True,source_identity=identity,source_files=8591,source_bytes=562972600,source_before_after_equal=True,
            source_profile_custody=c.pin(source_proof),baseline_source=BASELINE,candidate_source=CANDIDATE,
            original_artifact=ART,selected_original_members=selected,plan=PLAN,journal=JOURNAL,target_image=TARGET,roots=ROOTS,
            case_count=170,positive_cases=152,negative_cases=18,all_plan_nodes=15953,all_original_RUNs=796,
            case_archive=c.pin(rawzip),case_members=len(members),case_index=c.pin(members["case-index.json"]),
            parser={"schema":parser_report["schema"],"physical_complete":True,"logical_sha256":parser_report["logical_sha256"],
                    "driver_pid_provenance":parser_report["driver_pid_provenance"],"whole_cold_qualified":False},
            elapsed_seconds=time.monotonic()-START)
        c.check();rp=c.save(out,"report.json",result);c.check()
        print("OPCODE_ORIGINAL_INPUTS_PASS "+json.dumps({"report":rp,"cases":170,"case_archive":c.pin(rawzip),"elapsed_seconds":time.monotonic()-START}),flush=True);c.check()
    except BaseException as e:
        result.update(passed=False,error_type=type(e).__name__,error=str(e),traceback=traceback.format_exc(),elapsed_seconds=time.monotonic()-START)
        raw=c.encoded(result)
        with (out/"failure.json").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
        print("OPCODE_ORIGINAL_INPUTS_HOLD "+json.dumps({"error_type":type(e).__name__,"error":str(e)}),flush=True)
        raise
    finally:signal.setitimer(signal.ITIMER_REAL,0)
if __name__=="__main__":main()
