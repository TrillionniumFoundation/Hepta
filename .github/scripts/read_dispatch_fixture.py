"""Independently read all retained original dispatch test bytes, without rerunning tests."""
import hashlib,io,json,os,pathlib,re,signal,stat,subprocess,time,urllib.error,urllib.parse,urllib.request,zipfile
REPO="TrillionniumFoundation/Hepta"
HEAD="2b5f6a2f77bfc5b34b4d5804b2153eb53313fcdb";RUN=47137592617
SOURCE="1459543db05885e62075aa5b57fc7fa7b5a982d8"
SOURCE_TREE="37a9c7d563972663d68dde7872c9362461f72a30"
ART={"id":15738569244,"name":"dispatch-current-fixture-original-controls","bytes":2902630,"sha256":"e2bbb1aaded4e0c0c1ef59ea24793c4bc63dec8c9edf05227c423eba6b4ca1bb"}
FIXTURE={"bytes":23890,"sha256":"be4fed7c5f6f7d956e5509184f7dce9a1143f1d3c04923f8ee39eae371f76367"}
NEGATIVE_BODY="        path = Path(runtime.__file__)\n        before = path.read_bytes()\n        try:\n            path.write_bytes(before + b\"\\n\")\n            self.assertIsNone(dispatch.prepare_runtime_dispatch(self.program))\n        finally:\n            path.write_bytes(before)\n        self.assertEqual(path.read_bytes(), before)\n        self.assertIsNotNone(dispatch.prepare_runtime_dispatch(self.program))"
EXPECTED_TEST="tests.test_hia_program_runtime_dispatch.RuntimeDispatchAdmissionTests.test_whole_source_late_change_refuses_new_dispatch_and_is_restored"
MUTATED_PATH="hepta/hia_program_runtime.py"
def need(ok,message):
    if not ok:raise ValueError(message)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def encoded(value):return (json.dumps(value,sort_keys=True,ensure_ascii=True)+"\n").encode()
def check():need(time.monotonic()<=deadline,"complete independent readback exceeded original 300 seconds")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None
def api(path,redirect=False):
    token=os.environ["GITHUB_TOKEN"]
    if not token or "\r" in token or "\n" in token:raise ValueError("invalid credential")
    request=urllib.request.Request("https://api.github.com/repos/"+REPO+"/"+path,headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"hepta-fixed-source-failure-readback"})
    try:
        with urllib.request.build_opener(NoRedirect).open(request,timeout=20) as response:
            if redirect or response.status!=200:raise ValueError("unexpected API response")
            raw=response.read(1048577)
            if len(raw)>1048576:raise ValueError("metadata cap exceeded")
            return json.loads(raw)
    except urllib.error.HTTPError as error:
        if redirect and error.code in (301,302,303,307,308):
            url=error.headers["Location"];p=urllib.parse.urlsplit(url);host=p.hostname or ""
            if not(p.scheme=="https" and p.username is None and p.password is None and p.port in (None,443) and not p.fragment):raise ValueError("invalid signed URL")
            if not(host.endswith((".blob.core.windows.net",".githubusercontent.com",".s3.amazonaws.com")) or host=="objects.githubusercontent.com"):raise ValueError("unexpected official storage")
            return url
        raise RuntimeError("GitHub API status "+str(error.code)) from None

def alarm(signum,frame):raise TimeoutError("complete independent readback deadline")
started=time.monotonic();deadline=started+300;signal.signal(signal.SIGALRM,alarm);signal.alarm(300)
out=pathlib.Path(os.environ["RUNNER_TEMP"])/"dispatch-original-fixture-readback";out.mkdir(mode=0o700)
report={"schema":"hepta.dispatch-original-fixture-independent-readback.v1","status":"HOLD","original_run":RUN,"original_head":HEAD,
        "source":SOURCE,"source_tree":SOURCE_TREE,"original_run_conclusion":"success","prior_failed_run":47121181127,"prior_failed_run_preserved":True,
        "product_or_tests_rerun":False,"product_qualification":False,"budget_seconds":300}
try:
    meta=api("actions/artifacts/"+str(ART["id"]))
    need((meta["id"],meta["name"],meta["size_in_bytes"],meta["digest"],meta["expired"])==
         (ART["id"],ART["name"],ART["bytes"],"sha256:"+ART["sha256"],False),"exact original artifact metadata")
    need((meta["workflow_run"]["id"],meta["workflow_run"]["head_sha"])==(RUN,HEAD),"exact original workflow identity")
    url=api("actions/artifacts/"+str(ART["id"])+"/zip",True)
    with urllib.request.urlopen(url,timeout=20) as response:raw=response.read(ART["bytes"]+1)
    need(pin(raw)=={k:ART[k] for k in ("bytes","sha256")},"complete original ZIP bytes")
    report["official_artifact"]=meta;report["whole_zip"]=pin(raw)
    wanted={"bootstrap-proof-source-custody/source-before.json","bootstrap-proof-source-custody/source-after.json",
            "dispatch-execution-custody/source-before.json","dispatch-execution-custody/source-after.json",
            "dispatch-current-fixture.log"}
    contents={};member_rows=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        need(len(archive.namelist())==5 and set(archive.namelist())==wanted,"exact five complete evidence files")
        for item in archive.infolist():
            check();value=archive.read(item);need(len(value)==item.file_size,"complete archive member")
            need(not item.is_dir() and stat.S_IFMT(item.external_attr>>16) in (0,stat.S_IFREG),"ordinary member mode")
            contents[item.filename]=value
            member_rows.append({"path":item.filename,**pin(value),"crc32":format(item.CRC,"08x"),"zip_mode":item.external_attr>>16})
    report["complete_members"]=member_rows
    product=pathlib.Path(os.environ["GITHUB_WORKSPACE"])/"product"
    def git(*args):return subprocess.check_output(["git","-C",str(product),*args],timeout=min(30,max(.001,deadline-time.monotonic())))
    need(git("rev-parse","HEAD").decode().strip()==SOURCE and git("rev-parse","HEAD^{tree}").decode().strip()==SOURCE_TREE,"independent selected Git source")
    tree_raw=git("ls-tree","-rz","--full-tree",SOURCE);authority={}
    for entry in tree_raw.split(b"\0"):
        if not entry:continue
        meta_entry,name=entry.split(b"\t",1);mode,kind,sha=meta_entry.decode().split();name=name.decode("utf-8")
        need(kind=="blob" and mode in ("100644","100755") and name not in authority,"ordinary unique source tree")
        authority[name]={"git_blob":sha,"git_mode":mode}
    need(len(authority)==8595,"complete original source path count")
    snapshots={}
    for name,value in contents.items():
        if not name.endswith(".json"):continue
        check();capture=json.loads(value);files=capture["files"]
        need(capture["base"]==SOURCE and capture["candidate_overrides"]=={} and capture["file_count"]==8595
             and capture["total_bytes"]==563121248 and capture["original_product_qualified"] is False,"whole original snapshot domain")
        need(set(files)==set(authority) and sum(row["bytes"] for row in files.values())==563121248,"complete source map bytes")
        for path,row in files.items():
            need(set(row)=={"bytes","sha256","git_blob","git_mode","identity"} and len(row["identity"])==8,"complete source row")
            need(all(row[k]==v for k,v in authority[path].items()),"source row differs from independent Git object")
            identity=row["identity"]
            need(stat.S_ISREG(identity[2]) and identity[4]==1 and identity[5]==row["bytes"],"regular single-owned original source")
            need(("100755" if stat.S_IMODE(identity[2])&0o111 else "100644")==row["git_mode"],"exact physical file mode")
        snapshots[name]=capture
    product_before=contents["bootstrap-proof-source-custody/source-before.json"]
    need(contents["bootstrap-proof-source-custody/source-after.json"]==product_before,"all physical product source bytes and eight identity fields")
    before=snapshots["dispatch-execution-custody/source-before.json"];after=snapshots["dispatch-execution-custody/source-after.json"]
    changed=[name for name in sorted(before["files"]) if before["files"][name]!=after["files"][name]]
    need(changed==[MUTATED_PATH],"only the original runtime source mutation occurred")
    old=before["files"][MUTATED_PATH]["identity"];new=after["files"][MUTATED_PATH]["identity"]
    differences=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
    need(differences==[6,7],"only actual original mtime and ctime differ")
    normalized=json.loads(contents["dispatch-execution-custody/source-before.json"])
    normalized["files"][MUTATED_PATH]["identity"][6:8]=new[6:8]
    need(normalized==after,"all execution source bytes, Git object, mode and remaining physical identity fields")
    fixture=(product/"tests/test_hia_program_runtime_dispatch.py").read_bytes()
    need(pin(fixture)==FIXTURE,"exact reviewed fixture source")
    text=fixture.decode("utf-8")
    need("from hepta import hia_program_runtime as runtime\n" in text,"actual runtime source import")
    actual=text.split("    def test_whole_source_late_change_refuses_new_dispatch_and_is_restored(self):\n")[1].split("\n\n\nclass ")[0]
    need(actual==NEGATIVE_BODY,"entire original negative-control body unchanged")
    log=contents["dispatch-current-fixture.log"].decode("utf-8")
    cases=re.findall(r"^([^\r\n]+ \([^)]+\)) \.\.\. ok$",log,re.MULTILINE)
    need(len(cases)==38 and len(set(cases))==38,"all original 38 actual test results")
    need("Ran 38 tests in 18.704s" in log and log.endswith("\nOK\n"),"actual original terminal")
    need("("+EXPECTED_TEST+") ... ok" in log,"actual original source-mutation test passed")
    report.update(status="ORIGINAL_38_TESTS_AND_COMPLETE_SOURCE_CUSTODY_CONFIRMED",original_tests_passed=38,actual_seconds=18.704,
                  all_five_original_members_fully_read=True,independent_git_source_files=8595,independent_git_tree_listing=pin(tree_raw),
                  physical_product_all_eight_fields_unchanged=True,private_all_bytes_modes_git_unchanged=True,
                  private_exact_expected_change={"path":MUTATED_PATH,"test":EXPECTED_TEST,"before":old,"after":new,
                     "changed_fields":["st_mtime_ns","st_ctime_ns"],"every_other_field_and_file_unchanged":True},
                  observer_defect={"original_wrong_path":"hepta/hia_program.py","actual_path":MUTATED_PATH,
                     "original_wrong_class":"RuntimeDispatchTests","actual_class":"RuntimeDispatchAdmissionTests",
                     "prior_run":47121181127,"prior_run_status_unchanged":"failure","current_actual_capture_has_correct_path_and_class":True,"independent_readback_does_not_rerun_tests":True},
                  original_test_log=log,original_test_cases=cases)
    check();report["elapsed_seconds"]=time.monotonic()-started
    result=encoded(report)
    with (out/"readback.json").open("xb") as f:f.write(result);f.flush();os.fsync(f.fileno())
    check();need((out/"readback.json").read_bytes()==result,"whole published readback")
    print("DISPATCH_COMPLETE_READBACK "+result.decode().strip(),flush=True);check()
except BaseException as error:
    report.update(status="HOLD",error_type=type(error).__name__,error=str(error),elapsed_seconds=time.monotonic()-started)
    with (out/"failure.json").open("xb") as f:f.write(encoded(report));f.flush();os.fsync(f.fileno())
    print("DISPATCH_READBACK_HOLD "+json.dumps({"error_type":type(error).__name__,"error":str(error)}),flush=True)
    raise
finally:signal.alarm(0)
