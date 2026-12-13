import os,sys,stat,json,time,hashlib,subprocess,signal,traceback,re
from pathlib import Path
CFG=json.loads(r'''{"schema":"hepta.audit.ai395-isolated-authoring-source8db.v1","key":"hia-a6095-ai395-source8db-authoring-validation-20261213-r1","task_leaf":"hia-a6095-source8db-authoring-20261213-r1","repository":"https://github.com/TrillionniumFoundation/Hepta.git","branch":"audit/hia-core-fixture-repair-metadata-a6095","controller":"c604a6519e6db22f0e497b5d334bf205a147af44","controller_tree":"e8bdfa7949f39ccb58ce53b68a75875bbb7be1c8","source":"8db8023332d1ad4fc3b1af75aceadcd3afc71905","tree":"e2a41f39647779a26fe9a32fb14b69111a8c5e43","map_sha256":"10f998377a315ad74f0ba3fa6f351a48afd1deba31a8a1b58e016a44926adb3a","map_git_blob":"46b890532a3a547ad5aff178b71d1fc2cf1629f5","map_bytes":824519,"source_count":3303,"source_bytes":87540591,"official_pins":[{"path":"audit-controller/github_unified_metadata_workload_v1.py","bytes":53874,"sha256":"c2e069a4437595e7657c9ab150a864c3ebc62350e0a3ec117bf8bec4bcb914d2","git_blob":"7e5a3a3e21f3c8e67664569c31cd99d06363b4cd"},{"path":"audit-controller/sealed-inputs/unified-authoring-input.json","bytes":104820,"sha256":"c25b43b62d1f67ad400a80da96b01a1a7e6a2107860e1025007b1a5fc05ea20e","git_blob":"1f2bea7f1d88afa91088ecce0ff49f1e2de88e0b"},{"path":"audit-controller/method-manifest.json","bytes":56988,"sha256":"b072ed2bcacda079dfcd6ffe62f77912f839137a576a571c77cf3d17040e0ef8","git_blob":"f6111afa24e3f38f3e86bf6a564ab014b1b851ba"}],"generation":[["-B","tools/generate_hia_agent_native_contract.py"],["-B","-m","tools.generate_hia_scalar_helper_module_object"],["-B","-m","tools.generate_hia_scalar_helper_module_frontend"],["-B","-m","tools.generate_hia_borrowed_module_object"],["-B","-m","tools.generate_hia_borrowed_module_frontend"],["-B","-m","tools.generate_hia_borrowed_module_linker"],["-B","-m","tools.generate_hia_agent_journal"],["-B","-m","tools.generate_hia_selfhost_keyword_modules"],["-B","-m","tools.generate_hia_agent_data_json"],["-B","-m","tools.generate_hia_agent_snapshot_json"],["-B","-m","tools.generate_hia_arm64_scalar_packet"],["-B","-m","tools.generate_hia_composite_types"],["-B","-m","tools.generate_hia_core_admission"],["-B","-m","tools.generate_hia_core_json_frontend"],["-B","-m","tools.generate_hia_core_patch"],["-B","-m","tools.generate_hia_core_workspace_facts"],["-B","-m","tools.generate_hia_core_workspace_json"],["-B","-m","tools.generate_hia_core_workspace_materialize"],["-B","-m","tools.generate_hia_function_shape"],["-B","-m","tools.generate_hia_json_canonical"],["-B","-m","tools.generate_hia_json_decode"],["-B","-m","tools.generate_hia_json_preflight"],["-B","-m","tools.generate_hia_nominal_json"],["-B","-m","tools.generate_hia_program_shape"],["-B","-m","tools.generate_hia_worker_request"],["-B","tests/test_hia_selfhost_language_coverage.py","--generate-inventory"],["-B","tools/generate_hia_selfhost_contract.py"]],"derived":["docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json","docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json","docs/HIA_SELFHOST_CORE_SUPPORT.json","docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json","examples/hia_bootstrap/agent_data_json.hepta","examples/hia_bootstrap/agent_journal.hepta","examples/hia_bootstrap/agent_snapshot_json.hepta","examples/hia_bootstrap/arm64_scalar_packet.hepta","examples/hia_bootstrap/borrowed_module_frontend.hepta","examples/hia_bootstrap/borrowed_module_linker.hepta","examples/hia_bootstrap/borrowed_module_object.hepta","examples/hia_bootstrap/composite_types.hepta","examples/hia_bootstrap/core_admission.hepta","examples/hia_bootstrap/core_json_frontend.hepta","examples/hia_bootstrap/core_patch.hepta","examples/hia_bootstrap/core_workspace_facts.hepta","examples/hia_bootstrap/core_workspace_json.hepta","examples/hia_bootstrap/core_workspace_materialize.hepta","examples/hia_bootstrap/function_shape.hepta","examples/hia_bootstrap/json_canonical.hepta","examples/hia_bootstrap/json_decode.hepta","examples/hia_bootstrap/json_preflight.hepta","examples/hia_bootstrap/nominal_json.hepta","examples/hia_bootstrap/program_shape.hepta","examples/hia_bootstrap/scalar_helper_module_frontend.hepta","examples/hia_bootstrap/scalar_helper_module_object.hepta","examples/hia_bootstrap/selfhost_keyword_bundle_packer.hepta","examples/hia_bootstrap/selfhost_keyword_core.hepta","examples/hia_bootstrap/selfhost_keyword_table.hepta","examples/hia_bootstrap/worker_request.hepta"],"selectors":["tests.test_hia_scalar_helper_modules_native.ScalarHelperModuleSourceTests","tests.test_hia_scalar_helper_native_frontend.ScalarHelperFrontendSourceTests","tests.test_hia_scalar_helper_native_packet.ScalarHelperPacketSourceTests"],"expected_ids":["tests.test_hia_scalar_helper_modules_native.ScalarHelperModuleSourceTests.test_Core_VM_declared_effect_symbol_and_atomic_refusals","tests.test_hia_scalar_helper_modules_native.ScalarHelperModuleSourceTests.test_ambient_manifest_key_presence_refuses_before_selection","tests.test_hia_scalar_helper_modules_native.ScalarHelperModuleSourceTests.test_complete_22_word_frame_and_effect_declaration","tests.test_hia_scalar_helper_modules_native.ScalarHelperModuleSourceTests.test_official_generated_helper_and_original_capacities","tests.test_hia_scalar_helper_modules_native.ScalarHelperModuleSourceTests.test_real_original_compiler_functions_are_not_rewritten","tests.test_hia_scalar_helper_native_frontend.ScalarHelperFrontendSourceTests.test_incomplete_fourth_selection_refuses_before_any_image_mapping","tests.test_hia_scalar_helper_native_frontend.ScalarHelperFrontendSourceTests.test_partial_module_representation_does_not_fabricate_or_admit_an_import","tests.test_hia_scalar_helper_native_packet.ScalarHelperPacketSourceTests.test_explicit_selection_and_empty_ambient_refuse_before_mapping","tests.test_hia_scalar_helper_native_packet.ScalarHelperPacketSourceTests.test_independent_VM_full_frame_and_real_partial_import_not_admitted","tests.test_hia_scalar_helper_native_packet.ScalarHelperPacketSourceTests.test_official_source_and_original_compiler_limits","tests.test_hia_scalar_helper_native_packet.ScalarHelperPacketSourceTests.test_packet_extents_and_installed_resource_registration","tests.test_hia_scalar_helper_native_packet.ScalarHelperPacketSourceTests.test_real_f47_resources_CFG_and_recursive_dependency_stay_outside_profile"],"bounds":{"outer_seconds":420,"work_seconds":390,"cleanup_seconds":3,"clone_seconds":90,"generation_total_seconds":180,"generator_seconds":30,"source_tests_seconds":60,"git_seconds":15,"venv_seconds":15,"memory_max_bytes":2147483648,"cpu_quota_percent":100,"nice":19,"max_file_bytes":16777216},"classification":"AUTHORING_DIAGNOSTIC_ONLY_PYTHON_3_14_4","qualification_granted":false}''')
TEST_RUNNER="import json,sys,unittest,time\nfrom pathlib import Path\nselectors=json.loads(sys.argv[1])\nexpected=json.loads(sys.argv[2])\nout=Path(sys.argv[3])\nsuite=unittest.defaultTestLoader.loadTestsFromNames(selectors)\ndef flatten(item):\n    if isinstance(item,unittest.TestSuite):\n        for child in item: yield from flatten(child)\n    else: yield item\nids=sorted(t.id() for t in flatten(suite))\nif ids!=expected or len(ids)!=12 or len(ids)!=len(set(ids)):\n    raise RuntimeError(\"actual Source selector identities differ\")\nstarted=time.monotonic_ns()\nresult=unittest.TextTestRunner(verbosity=2).run(suite)\nrecord={\"schema\":\"hepta.audit.authoring-source12-result.v1\",\"qualification\":False,\n        \"classification\":\"AUTHORING_DIAGNOSTIC_ONLY_PYTHON_3_14_4\",\n        \"python\":sys.version,\"executable\":sys.executable,\"ids\":ids,\n        \"tests_run\":result.testsRun,\"failures\":[{\"id\":t.id(),\"traceback\":s} for t,s in result.failures],\n        \"errors\":[{\"id\":t.id(),\"traceback\":s} for t,s in result.errors],\n        \"skipped\":[{\"id\":t.id(),\"reason\":s} for t,s in result.skipped],\n        \"expected_failures\":[{\"id\":t.id(),\"traceback\":s} for t,s in result.expectedFailures],\n        \"unexpected_successes\":[t.id() for t in result.unexpectedSuccesses],\n        \"elapsed_ns\":time.monotonic_ns()-started,\"successful\":result.wasSuccessful(),\n        \"reference_VM_budget_unmodified\":True}\nraw=(json.dumps(record,sort_keys=True,separators=(\",\",\":\"),ensure_ascii=False,allow_nan=False)+\"\\n\").encode()\nwith out.open(\"xb\") as f:f.write(raw)\nsys.exit(0 if result.wasSuccessful() and result.testsRun==12 and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses else 1)\n"
START=time.monotonic()
DEADLINE=START+CFG["bounds"]["work_seconds"]
TASK=None
TASK_OWNED=False
REPO=None
ACTIVE=None
COMMANDS=[]
CURRENT="initialize"
RESULT={"schema":CFG["schema"],"classification":CFG["classification"],"qualification_granted":False,
        "official_GitHub_3_14_10_qualification":False,"source":CFG["source"],"source_tree":CFG["tree"],
        "controller_method_source":CFG["controller"],"status":"RUNNING","commands":COMMANDS}
def check(value,message):
    if not value:raise RuntimeError(message)
def remaining(end=None):
    value=min(DEADLINE,end or DEADLINE)-time.monotonic()
    if value<=0:raise TimeoutError("authoring task remaining budget exhausted")
    return value
def wire(value):
    return (json.dumps(value,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode("utf-8")
def identity(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def save(name,raw):
    path=TASK/"evidence"/name
    check(path.parent==TASK/"evidence","flat owned evidence path required")
    with path.open("xb") as f:f.write(raw)
    return {**identity(raw),"private_path":str(path)}
def stable_read(path,limit=16777216):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        before=os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=limit,"regular bounded single-link file required")
        chunks=[];n=0
        while True:
            chunk=os.read(fd,1<<20)
            if not chunk:break
            n+=len(chunk);check(n<=limit,"file read bound exceeded");chunks.append(chunk)
        after=os.fstat(fd);named=os.stat(path,follow_symlinks=False)
        fingerprint=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_uid,x.st_gid,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        check(fingerprint(before)==fingerprint(after)==fingerprint(named),"file changed during read")
        return b"".join(chunks),after
    finally:os.close(fd)
def redact(value):
    if isinstance(value,str):
        for private,replacement in ((str(TASK),"<TASK>"),(str(Path.home()),"<HOME>")):
            if private not in ("None",""):value=value.replace(private,replacement)
        return value
    if isinstance(value,list):return [redact(x) for x in value]
    if isinstance(value,dict):return {k:redact(v) for k,v in value.items()}
    return value
def event(value):
    print(json.dumps(redact(value),sort_keys=True,separators=(",",":"),ensure_ascii=False),flush=True)
def stop_child(process):
    record={"leader_pid":process.pid,"claim":"process-group observation only; not ECHILD"}
    if process.poll() is None:
        try:os.killpg(process.pid,signal.SIGTERM)
        except ProcessLookupError:pass
    end=time.monotonic()+CFG["bounds"]["cleanup_seconds"]
    try:process.wait(timeout=min(0.4,max(0.01,end-time.monotonic())))
    except subprocess.TimeoutExpired:pass
    try:
        os.killpg(process.pid,0)
        record["group_present_before_kill"]=True
        os.killpg(process.pid,signal.SIGKILL)
    except ProcessLookupError:record["group_present_before_kill"]=False
    try:process.wait(timeout=max(0.01,end-time.monotonic()))
    except subprocess.TimeoutExpired:record["leader_reaped"]=False
    else:record["leader_reaped"]=True
    try:os.killpg(process.pid,0)
    except ProcessLookupError:record["group_absent"]=True
    else:record["group_absent"]=False
    record["cleanup_seconds"]=CFG["bounds"]["cleanup_seconds"]-max(0,end-time.monotonic())
    return record
def interrupted(signum,frame):
    raise RuntimeError("authoring task received termination signal "+str(signum))
def run(label,argv,limit=15,cwd=None,phase_end=None,accept=(0,)):
    global ACTIVE,CURRENT
    CURRENT=label
    timeout=min(float(limit),remaining(phase_end))
    check(timeout>0 and argv and all(isinstance(x,str) and x and "\0" not in x for x in argv),"explicit command required")
    number=len(COMMANDS)
    out=TASK/"evidence"/("%03d-%s.stdout"%(number,label))
    err=TASK/"evidence"/("%03d-%s.stderr"%(number,label))
    rec={"label":label,"argv":argv,"cwd":str(cwd or TASK),"timeout_seconds":timeout,
         "started_monotonic_ns":time.monotonic_ns(),"timed_out":False}
    COMMANDS.append(rec)
    with out.open("xb") as o,err.open("xb") as e:
        try:
            ACTIVE=subprocess.Popen(argv,cwd=cwd or TASK,env=ENV,stdin=subprocess.DEVNULL,stdout=o,stderr=e,start_new_session=True)
            rec["pid"]=ACTIVE.pid
            try:rc=ACTIVE.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                rec["timed_out"]=True
                rec["cleanup"]=stop_child(ACTIVE)
                raise TimeoutError("bounded child timed out: "+label)
            rec["returncode"]=rc
            rec["exited_monotonic_ns"]=time.monotonic_ns()
            check(rec["exited_monotonic_ns"]-rec["started_monotonic_ns"]<int(timeout*1e9),"child completion exceeded admitted window")
            try:os.killpg(ACTIVE.pid,0)
            except ProcessLookupError:rec["group_absent_after_exit"]=True
            else:
                rec["cleanup"]=stop_child(ACTIVE)
                raise RuntimeError("child process group remained after leader exit: "+label)
        except BaseException as exc:
            rec["exception"]={"type":type(exc).__name__,"message":str(exc)}
            if ACTIVE is not None and "cleanup" not in rec:rec["cleanup"]=stop_child(ACTIVE)
            raise
        finally:
            rec["elapsed_seconds"]=time.monotonic()-rec["started_monotonic_ns"]/1e9
            if ACTIVE is not None:rec["returncode"]=ACTIVE.returncode
            ACTIVE=None
    rawout,_=stable_read(out)
    rawerr,_=stable_read(err)
    rec["stdout"]={**identity(rawout),"private_path":str(out)}
    rec["stderr"]={**identity(rawerr),"private_path":str(err)}
    event({"event":"command_completed","label":label,"returncode":rec["returncode"],
           "stdout_bytes":len(rawout),"stderr_bytes":len(rawerr)})
    check(rec["returncode"] in accept,"authoring command returned "+str(rec["returncode"])+": "+label)
    return rawout
def git(label,args,limit=15):
    return run(label,["/usr/bin/git","-c","credential.helper=",*args],limit,REPO)
def true_tree(rows):
    root={}
    for name,row in rows.items():
        node=root
        parts=name.split("/")
        for p in parts[:-1]:node=node.setdefault(p,{})
        check(parts[-1] not in node,"duplicate tree path")
        node[parts[-1]]=(row["mode"],row["git_blob"])
    def walk(node):
        entries=[]
        for name,value in node.items():
            isdir=isinstance(value,dict)
            mode="40000" if isdir else value[0]
            oid=walk(value) if isdir else value[1]
            entries.append(((name+("/" if isdir else "")).encode("utf-8"),mode.encode()+b" "+name.encode("utf-8")+b"\0"+bytes.fromhex(oid)))
        body=b"".join(v for _,v in sorted(entries))
        return hashlib.sha1(b"tree "+str(len(body)).encode()+b"\0"+body).hexdigest()
    return walk(root)
def snapshot(label,expected_names=None):
    remaining()
    names=[]
    for directory,dirs,files in os.walk(REPO,followlinks=False):
        base=Path(directory)
        if base==REPO:dirs[:]=[d for d in dirs if d!=".git"]
        for d in dirs:check(not (base/d).is_symlink(),"symlink source directory")
        for f in files:names.append((base/f).relative_to(REPO).as_posix())
    names.sort()
    if expected_names is not None:check(names==expected_names,"complete source path set changed")
    rows={}
    for name in names:
        remaining()
        raw,info=stable_read(REPO/name)
        rows[name]={"mode":"100755" if info.st_mode&0o111 else "100644","size":len(raw),
                    "sha256":hashlib.sha256(raw).hexdigest(),"git_blob":identity(raw)["git_blob"]}
    raw=wire(rows)
    record={**identity(raw),"file_count":len(rows),"source_bytes":sum(r["size"] for r in rows.values()),
            "tree":true_tree(rows),"saved":save(label+".json",raw)}
    RESULT[label]=record
    return rows,record
def capture_streams_after_error():
    for rec in COMMANDS:
        if "stdout" in rec:continue
        number=COMMANDS.index(rec)
        for stream in ("stdout","stderr"):
            path=TASK/"evidence"/("%03d-%s.%s"%(number,rec["label"],stream))
            if path.exists():
                raw,_=stable_read(path)
                rec[stream]={**identity(raw),"private_path":str(path)}
try:
    os.umask(0o077)
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted)
    check(sys.version_info[:3]==(3,14,4),"actual3.14.4 authoring interpreter required")
    check(sys.executable=="/usr/bin/python3","explicit original interpreter required")
    home=Path.home()
    check(home.is_absolute() and home.resolve()==home,"canonical existing home required")
    TASK=home/CFG["task_leaf"]
    TASK.mkdir(mode=0o700)
    TASK_OWNED=True
    (TASK/"evidence").mkdir(mode=0o700)
    (TASK/"tmp").mkdir(mode=0o700)
    (TASK/"cache").mkdir(mode=0o700)
    REPO=TASK/"checkout"
    save("frozen-plan.json",wire(CFG))
    RESULT["python"]={"version":sys.version,"executable":sys.executable}
    RESULT["private_task_path"]=str(TASK)
    RESULT["budgets"]=CFG["bounds"]
    ENV={"PATH":"/usr/bin:/bin","HOME":str(home),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8",
         "TMPDIR":str(TASK/"tmp"),"XDG_CACHE_HOME":str(TASK/"cache"),
         "PYTHONNOUSERSITE":"1","PYTHONDONTWRITEBYTECODE":"1",
         "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null",
         "GIT_TERMINAL_PROMPT":"0","GIT_ASKPASS":"/bin/false","SSH_ASKPASS":"/bin/false"}
    check(not any(x.startswith("HEPTA_") or x.startswith("GITHUB_") for x in ENV),"no native or hosted impersonation environment")
    run("clone",["/usr/bin/git","-c","credential.helper=","clone","--no-checkout","--depth","2",
                  "--single-branch","--no-tags","--filter=blob:none","--branch",CFG["branch"],
                  CFG["repository"],str(REPO)],CFG["bounds"]["clone_seconds"])
    check(git("controller-commit",["rev-parse","HEAD"]).decode().strip()==CFG["controller"],"controller branch changed")
    check(git("controller-tree",["rev-parse","HEAD^{tree}"]).decode().strip()==CFG["controller_tree"],"controller tree changed")
    check(git("controller-parent",["show","-s","--format=%P","HEAD"]).decode().strip()==CFG["source"],"sole source parent changed")
    for i,pin in enumerate(CFG["official_pins"]):
        raw=git("official-method-"+str(i),["show",CFG["controller"]+":"+pin["path"]])
        check(identity(raw)=={k:pin[k] for k in ("bytes","sha256","git_blob")},"official method input identity changed")
        if pin["path"].endswith("unified-authoring-input.json"):
            official=json.loads(raw)
            check(official["base_commit"]==CFG["source"] and official["base_tree"]==CFG["tree"],"official source binding differs")
            check(official["generation_arguments"]==CFG["generation"] and official["derived_paths"]==CFG["derived"],"official generation selection differs")
            check(official["environment_constraints"]["expected_python"]==[3,14,10],"official Python requirement changed")
    git("source-checkout",["checkout","--detach",CFG["source"]],30)
    check(git("source-commit",["rev-parse","HEAD"]).decode().strip()==CFG["source"],"actual source commit differs")
    check(git("source-tree",["rev-parse","HEAD^{tree}"]).decode().strip()==CFG["tree"],"actual source tree differs")
    check(git("source-clean",["status","--porcelain=v1","--untracked-files=all"])==b"","fresh source is not clean")
    baseline,basepin=snapshot("source-before")
    check(basepin["bytes"]==CFG["map_bytes"] and basepin["sha256"]==CFG["map_sha256"] and basepin["git_blob"]==CFG["map_git_blob"],"complete baseline map differs")
    check(basepin["file_count"]==CFG["source_count"] and basepin["source_bytes"]==CFG["source_bytes"] and basepin["tree"]==CFG["tree"],"complete baseline tree/size differs")
    index_before,_=stable_read(REPO/".git"/"index")
    RESULT["git_index_before"]=identity(index_before)
    run("venv",["/usr/bin/python3","-I","-B","-m","venv","--without-pip","--system-site-packages",str(TASK/"venv")],15)
    py=str(TASK/"venv"/"bin"/"python")
    dep=run("python-dependencies",[py,"-I","-B","-c",
        "import sys,json,jsonschema,importlib.metadata; print(json.dumps({'python':sys.version,'executable':sys.executable,'jsonschema':importlib.metadata.version('jsonschema')})); assert sys.version_info[:3]==(3,14,4)"],15)
    RESULT["dependencies"]=json.loads(dep)
    generation_end=min(DEADLINE-80,time.monotonic()+CFG["bounds"]["generation_total_seconds"])
    check(remaining(generation_end)>0,"generation admission remaining budget")
    round_rows=[]
    for iteration in (1,2):
        for i,args in enumerate(CFG["generation"]):
            run("generation-%d-%02d"%(iteration,i),[py,*args],CFG["bounds"]["generator_seconds"],REPO,generation_end)
        rows,pin=snapshot("source-generation-"+str(iteration),sorted(baseline))
        changed=sorted(n for n in rows if rows[n]!=baseline[n])
        check(set(changed)<=set(CFG["derived"]),"generation changed source outside exact30 paths")
        check(all(rows[n]==baseline[n] for n in baseline if n not in CFG["derived"]),"author source changed")
        round_rows.append(rows)
        RESULT["generation_round_"+str(iteration)]={"map":pin,"changed_paths":changed,
            "derived":[{"path":n,**rows[n]} for n in CFG["derived"]]}
    check(round_rows[0]==round_rows[1],"official two rounds did not converge")
    RESULT["official_generation_commands_executed"]=len(CFG["generation"])*2
    RESULT["two_rounds_byte_equal"]=True
    RESULT["unchanged_original_2m_reference_test_budget"]=True
    source_result_path=TASK/"evidence"/"source12-original-result.json"
    test_rc=None
    try:
        run("source12",[py,"-B","-c",TEST_RUNNER,json.dumps(CFG["selectors"]),json.dumps(CFG["expected_ids"]),str(source_result_path)],
            CFG["bounds"]["source_tests_seconds"],REPO,accept=(0,1))
        test_rc=COMMANDS[-1]["returncode"]
    finally:
        if source_result_path.exists():
            raw,_=stable_read(source_result_path)
            RESULT["source_tests"]={"original_result":{**identity(raw),"private_path":str(source_result_path)},"data":json.loads(raw)}
        after,afterpin=snapshot("source-after",sorted(baseline))
        RESULT["generated_source_unchanged_by_tests"]=after==round_rows[-1]
        check(after==round_rows[-1],"source changed during diagnostics")
        index_after,_=stable_read(REPO/".git"/"index")
        RESULT["git_index_after"]=identity(index_after)
        check(index_after==index_before,"git index changed during generation/tests")
        check(git("source-head-after",["rev-parse","HEAD"]).decode().strip()==CFG["source"],"source HEAD changed")
    check(test_rc==0 and RESULT.get("source_tests",{}).get("data",{}).get("successful") is True,"original Source assertions failed")
    check(remaining()>0,"final task deadline")
    RESULT["status"]="AUTHORING_DIAGNOSTIC_PASS"
except BaseException as exc:
    RESULT["status"]="AUTHORING_DIAGNOSTIC_FAILED"
    RESULT["failure"]={"stage":CURRENT,"type":type(exc).__name__,"message":str(exc),"traceback":traceback.format_exc()}
    if ACTIVE is not None:
        RESULT["last_cleanup"]=stop_child(ACTIVE)
        ACTIVE=None
finally:
    RESULT["elapsed_seconds"]=time.monotonic()-START
    if TASK_OWNED and (TASK/"evidence").is_dir():
        try:
            capture_streams_after_error()
            raw=wire(RESULT)
            resultpin=save("result.json",raw)
            redacted=redact(RESULT)
            redacted["private_original_result"]={k:resultpin[k] for k in ("bytes","sha256","git_blob")}
            save("redacted-result.json",wire(redacted))
            public={k:redacted.get(k) for k in ("schema","classification","qualification_granted","official_GitHub_3_14_10_qualification","status","source","source_tree","python","dependencies","elapsed_seconds","source-before","source-after","two_rounds_byte_equal","official_generation_commands_executed","generated_source_unchanged_by_tests","source_tests","failure","private_original_result")}
            public["command_count"]=len(COMMANDS)
            public["generated"]=(redacted.get("generation_round_2") or {}).get("derived")
            event({"event":"authoring_result","result":public})
        except BaseException as exc:
            event({"event":"evidence_finalization_failed","type":type(exc).__name__,"message":str(exc)})
            RESULT["status"]="AUTHORING_DIAGNOSTIC_FAILED"
    else:event({"event":"task_initialization_failed","failure":RESULT.get("failure")})
sys.exit(0 if RESULT["status"]=="AUTHORING_DIAGNOSTIC_PASS" else 1)
