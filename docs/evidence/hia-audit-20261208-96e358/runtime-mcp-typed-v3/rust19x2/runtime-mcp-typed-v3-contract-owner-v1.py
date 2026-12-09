"""Two explicit 19-method Rust contract runs on a retained HEAD767 four-file overlay.

This new finite component is not the original600/release/native qualification.
No Worker, MCP transport, native compiler, source successor commit or production
activation is executed. Complete source and finite tool identities are reread.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, re, shutil, stat, sys, time, traceback

BASE = Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')
PREP = BASE/'runtime-mcp-typed-v3-contract-preparation-v2'
REPO = PREP/'source'
OUT = BASE/'runtime-mcp-typed-v3-contract-rust-v1'
SHORT = Path('/tmp/hia-mcp19-96e358-v1')
OWNER = BASE/'runtime_workflow_owner_v2.py'
PYTHON = BASE/'python31214-v3/venv/bin/python3'
CARGO = Path('/home/qian-qi/.cargo/bin/cargo')
RUSTC = Path('/home/qian-qi/.cargo/bin/rustc')
CARGO_HOME = BASE/'rust-tooling-v1/cargo-home'
BASE_HEAD = '767f97a6d224611545b3e0f41c379ad326c5916a'
BASE_TREE = '4e4ba027318c86545daaaacf4bb9aad1c8da5b0c'
BASE_PARENTS = ['73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1']
OVERLAY_TREE = 'c85b2c03aa7399d742e5a60f82d8ab376f0ff32c'
PREP_PIN = (49504,'e3be6caa1393ad5fb1ee371f0ca2a31737c4a150406b7d1da0f19a64a3536bf5')
MAP_PIN = (12832023,'d7116a66b51401b64ce2fdf39306a5a97fca73a70bc18759d63666c7abfc247d')
OWNER_PIN = (7896,'62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f')
PYTHON_SHA256 = 'd7f690b52aa0dd8d5da387185160cf34dfef6a9b168dee389a55beb7610dfca3'
QUALIFICATION_SECONDS = 1800
FAILED_EVIDENCE_SECONDS = 300
EXPECTED_FILES = 30976
EXPECTED_BYTES = 1222403170
SELECTOR = 'test(::hia_contract::tests::)'
FEATURE_MODES = [('all-features','--all-features'),('no-default-features','--no-default-features')]
FOUR = {
 'src/mcp/hia_tool_catalog.json': (234631,'ef5f340c5cfb09855528cc3183b96171669aa0f3ca7c10336657573eb86fce58'),
 'src/mcp/server.rs': (199746,'2b235581513774df35c8c25c02fadaf156018f8a80f897fb9fb3412937f29935'),
 'deploy/contracts/hepta-hia-agent-native-v1.json': (233695,'b8b6a050519e1f65d07642aac1c5c1a01d15b4da10fa1951288088e87e9152ce'),
 'src/mcp/hia_contract_tests.rs': (17262,'b137a852feb53fee4f02e24d514ba14f8632df77448bda1a7d639fdc23fbf72f')}
RETAINED_TUPLES = {
 '.github/hia-common-source-tuple.json':(764,'36c408539e5c9dd90662d100e22d7d8a978e962fc2fe767282cfdd4edc190926'),
 '.github/hia-current-native-candidate.json':(375,'32c43547313320e723b690f04f88f85962f7079e4181842abdfc49ba1fc2f68c')}
RESULT_RE = re.compile(
    r"^\s*(PASS|FAIL)\s+\[\s*([0-9.]+)s\]\s+"
    r"\(\s*(\d+)\s*/\s*(\d+)\s*\)\s+(\S+)\s+(\S+)\s*$", re.M)

EXPECTED_NAMES = [
    "all_tools_expose_the_exact_reviewed_schemas",
    "embedded_catalog_matches_the_current_hepta_native_profile",
    "deployed_catalog_binds_the_actual_embedded_bytes_and_all_eleven_tools",
    "deployed_catalog_digest_domains_and_rehashed_tool_drift_are_rejected",
    "arbitrary_executables_and_unknown_nested_authority_are_not_tool_arguments",
    "equivalence_and_refinement_cannot_omit_their_actual_subjects",
    "version_numbers_remain_lossless_and_bounded",
    "accepted_operations_cannot_claim_a_completed_result",
    "emission_cannot_claim_execution_adoption_or_a_hidden_compiler",
    "resource_uris_are_exact_opaque_names_and_pages_are_bounded",
    "a_new_schema_constraint_cannot_be_silently_ignored",
    "maximum_escaped_read_page_fits_the_actual_dual_content_wire_limit",
    "every_proof_outcome_carries_its_scope_without_global_authority",
    "legacy_proofs_and_missing_scope_or_checker_identity_are_rejected",
    "proof_results_cannot_erase_obligations_or_claim_global_safety",
    "lowering_plan_and_native_proofs_retain_the_exact_selected_subject",
    "typed_workspace_v3_is_the_only_additional_import_format",
    "typed_workspace_import_keeps_artifact_and_context_authority_closed",
    "typed_workspace_discovery_keeps_original_bounded_versioned_reads"
]
EXPECTED_IDS = tuple('mcp::hia_contract::tests::'+name for name in EXPECTED_NAMES)

def require(condition, message):
    if not condition:
        raise ValueError(message)

def strict_pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "duplicate JSON key: " + key)
        value[key] = item
    return value

def strict_json(raw):
    return json.loads(raw, object_pairs_hook=strict_pairs,
                      parse_constant=lambda item: (_ for _ in ()).throw(
                          ValueError("non-finite JSON: " + item)))

def digest_bytes(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def stamp(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_uid,
            value.st_gid, value.st_nlink, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns]

def check_time(deadline):
    if time.monotonic() >= deadline:
        raise TimeoutError("active observation deadline expired")

def read_regular(path, *, deadline, collect=False, expected_size=None):
    """Hash complete ordinary file bytes and retain before/after path identity."""
    check_time(deadline)
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    chunks = []
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
                "input must be a single-link regular file: " + str(path))
        if expected_size is not None:
            require(before.st_size == expected_size, "file size differs: " + str(path))
        sha256 = hashlib.sha256()
        blob = hashlib.sha1(b"blob " + str(before.st_size).encode() + b"\0")
        count = 0
        while True:
            check_time(deadline)
            raw = stream.read(1024 * 1024)
            if not raw:
                break
            count += len(raw)
            require(count <= before.st_size, "file grew during read: " + str(path))
            sha256.update(raw)
            blob.update(raw)
            if collect:
                chunks.append(raw)
        after = os.fstat(stream.fileno())
    require(count == before.st_size, "file shortened during read: " + str(path))
    require(stamp(before) == stamp(after) == stamp(path.lstat()),
            "file changed during complete read: " + str(path))
    check_time(deadline)
    record = {"bytes": count, "sha256": sha256.hexdigest(),
              "git_blob": blob.hexdigest(), "physical_mode": stat.S_IMODE(before.st_mode),
              "physical": stamp(before)}
    return record, b"".join(chunks) if collect else None

def safe_relative(name):
    require(isinstance(name, str) and name and "\0" not in name and "\\" not in name,
            "invalid relative path")
    path = PurePosixPath(name)
    require(not path.is_absolute() and path.as_posix() == name
            and all(part not in ("", ".", "..") for part in path.parts),
            "unsafe relative path: " + name)
    return name

def parse_test_rows(raw):
    # Preserve the original log bytes; color rendering is not a test identity.
    raw = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", raw)
    rows = {}
    occurrences = 0
    for status, seconds, number, denominator, binary, test in RESULT_RE.findall(raw):
        occurrences += 1
        key = binary + " " + test
        item = {"status": status, "seconds": float(seconds), "position": int(number),
                "denominator": int(denominator), "binary": binary, "test": test}
        require(key not in rows or rows[key] == item, "conflicting repeated test result: " + key)
        rows[key] = item
    if rows:
        require(len({item["denominator"] for item in rows.values()}) == 1,
                "inconsistent nextest result denominators")
    return rows, occurrences

def hex_id(value,count):
 return type(value) is str and re.fullmatch('[0-9a-f]{%d}'%count,value) is not None and value!='0'*count

def object_id(kind,raw):
 return hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

def commit_identity(raw):
 assert b'\n\n' in raw
 lines=raw.split(b'\n\n',1)[0].decode('utf-8').splitlines()
 trees=[line[5:] for line in lines if line.startswith('tree ')]
 parents=[line[7:] for line in lines if line.startswith('parent ')]
 assert len(trees)==1 and hex_id(trees[0],40) and all(hex_id(x,40) for x in parents)
 return {'commit':object_id('commit',raw),'tree':trees[0],'parents':parents}

def tree_identity(rows):
 root={}
 for path,row in rows.items():
  pieces=path.split('/');node=root
  for name in pieces[:-1]:
   if name not in node:node[name]={}
   assert type(node[name]) is dict,'file/directory prefix collision'
   node=node[name]
  assert pieces[-1] not in node
  node[pieces[-1]]=(row['git_mode'],row['git_blob'])
 def walk(node):
  chunks=[]
  for name,value in sorted(node.items(),key=lambda item:item[0].encode('utf-8')+(b'/' if type(item[1]) is dict else b'')):
   assert '\0' not in name and '/' not in name
   mode,oid=('40000',walk(value)) if type(value) is dict else value
   chunks.append(mode.encode()+b' '+name.encode('utf-8')+b'\0'+bytes.fromhex(oid))
  return object_id('tree',b''.join(chunks))
 return walk(root)

def owner_complete(value):
 assert value['complete'] is True and value['observed_echild'] is True
 assert value['cleanup_budget_seconds']==3 and 0<=value['elapsed_seconds']<=3
 for field in ('errors','interrupted_signals','live_children_killed','remaining_direct_children'):
  assert value[field]==[]
 assert value['external_operator_unit_cleanup_required'] is False

def rows_from_git(raw):
 rows={}
 for piece in raw.split(b'\0'):
  if not piece:continue
  header,name=piece.split(b'\t',1);mode,kind,oid=header.split()
  name=name.decode('utf-8')
  assert kind==b'blob' and mode in (b'100644',b'100755') and name not in rows
  rows[name]={'mode':mode.decode(),'git_blob':oid.decode()}
 return rows

def stage_rows(raw):
 rows={}
 for piece in raw.split(b'\0'):
  if not piece:continue
  header,name=piece.split(b'\t',1);mode,oid,stage=header.split()
  name=name.decode('utf-8')
  assert stage==b'0' and mode in (b'100644',b'100755') and name not in rows
  rows[name]={'mode':mode.decode(),'git_blob':oid.decode()}
 return rows


def publish(path, raw):
    require(path.parent.resolve(strict=True)==path.parent, 'output parent changed')
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return digest_bytes(raw)

def json_file(path, value):
    return publish(path,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode())

def tool_file(path, deadline):
    """Finite runtime ELF seal; normal installed/tool-output hard links are recorded.

    This separate reader never reads source, configuration or authority inputs.
    Those retain read_regular's original single-link requirement.
    """
    check_time(deadline)
    require(path.is_absolute() and path.resolve(strict=True)==path,'tool path is not canonical')
    initial=path.lstat()
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    count=0;sha=hashlib.sha256();header=b''
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink>=1
                and before.st_size<=512*1024*1024 and not (stat.S_IMODE(before.st_mode)&0o022),
                'tool must be a non-group/world-writable regular ELF')
        require(stamp(initial)==stamp(before),'tool changed before FD read')
        while True:
            check_time(deadline);body=stream.read(1024*1024)
            if not body:break
            if not header:header=body[:4]
            count+=len(body);require(count<=before.st_size,'tool grew');sha.update(body)
        after=os.fstat(stream.fileno())
    require(header==b'\x7fELF' and count==before.st_size,'tool ELF/length differs')
    require(stamp(initial)==stamp(after)==stamp(path.lstat()),'tool changed during complete read')
    check_time(deadline)
    return {'bytes':count,'sha256':sha.hexdigest(),'physical':stamp(after),
            'observed_hardlink_count':after.st_nlink}

def source_files(expected, deadline):
    found=set();directories={}
    for directory,names,files in os.walk(REPO,followlinks=False):
        check_time(deadline)
        current=Path(directory)
        if current==REPO:
            require('.git' in names,'private Git directory absent');names.remove('.git')
        info=current.lstat()
        require(stat.S_ISDIR(info.st_mode) and not current.is_symlink(),'source directory changed')
        directories[current.relative_to(REPO).as_posix()]=stamp(info)
        for name in names:
            child=current/name
            require(stat.S_ISDIR(child.lstat().st_mode) and not child.is_symlink(),'source directory symlink')
        found.update((current/name).relative_to(REPO).as_posix() for name in files)
    require(found==set(expected),'complete source file domain changed')
    actual={}
    for name,prior in sorted(expected.items()):
        check_time(deadline);safe_relative(name)
        record,_=read_regular(REPO/name,deadline=deadline,expected_size=prior['bytes'])
        physical=record['physical']
        seven=[physical[0],physical[1],physical[6],physical[2],physical[5],physical[7],physical[8]]
        require(record['sha256']==prior['sha256'] and record['git_blob']==prior['git_blob']
                and record['physical_mode']==int(prior['mode'][-3:],8)
                and seven==prior['physical'],'source bytes/mode/physical changed: '+name)
        actual[name]={key:prior[key] for key in ('bytes','sha256','git_blob','mode')}
        actual[name]['physical']=seven
    require(len(actual)==EXPECTED_FILES and sum(row['bytes'] for row in actual.values())==EXPECTED_BYTES,
            'full source denominator differs')
    check_time(deadline)
    return actual,directories

def collect_selected(raw, target):
    value=strict_json(raw)
    require(type(value) is dict and type(value.get('rust-suites')) is dict,'nextest full JSON list absent')
    require(type(value.get('test-count')) is int and value['test-count']>=19,'nextest test-count invalid')
    require(Path(value['rust-build-meta']['target-directory'])==target,'nextest target directory changed')
    selected={};binaries={};listed=0;filtered=0;ignored=0
    for suite_key,suite in value['rust-suites'].items():
        require(type(suite) is dict and suite.get('binary-id')==suite_key,'nextest suite identity differs')
        cases=suite.get('testcases',{})
        require(type(cases) is dict,'nextest testcase map invalid')
        for name,row in cases.items():
            listed+=1
            require(type(row) is dict and type(row.get('ignored')) is bool,'nextest ignored flag absent')
            ignored+=int(row['ignored'])
            status=row.get('filter-match',{}).get('status')
            require(status in ('matches','mismatch'),'unknown nextest filter result')
            if status!='matches':filtered+=1;continue
            require(not row['ignored'],'selected contract test is ignored')
            require(name in EXPECTED_IDS and name not in selected,'extra/duplicate selected contract method: '+name)
            require(suite.get('status')=='listed' and Path(suite['cwd'])==REPO,'selected suite source differs')
            binary=Path(suite['binary-path'])
            require(binary.is_absolute() and target in binary.parents and binary.resolve(strict=True)==binary,
                    'selected test binary escaped its fresh target')
            selected[name]={'test':name,'binary_id':suite_key,'binary':str(binary)}
            binaries[str(binary)]=suite_key
    require(set(selected)==set(EXPECTED_IDS) and len(selected)==19,'selected 19-method domain differs')
    require(value['test-count']==listed,'nextest complete testcase count differs')
    return {'selected':selected,'binaries':binaries,'test_count':value['test-count'],
            'listed_methods':listed,'filtered_out_methods':filtered,'ignored_methods_in_listing':ignored,
            'selected_count':19,'selected_ignored':0,'global_zero_skip_claimed':False}

def check_run_log(raw, selected):
    rows,occurrences=parse_test_rows(raw)
    require(len(rows)==19 and occurrences==19,'contract run must contain exactly 19 complete result rows')
    require({row['test'] for row in rows.values()}==set(EXPECTED_IDS),'actual method IDs differ')
    for row in rows.values():
        require(row['status']=='PASS' and row['denominator']==19,'selected method failed or wrong denominator')
        require(row['binary']==selected[row['test']]['binary_id'],'collection/run binary identity differs')
    require(sorted(row['position'] for row in rows.values())==list(range(1,20)),'actual positions differ')
    return {'executed':19,'passed':19,'selected_failed':0,'selected_skipped':0,
            'ordered_actual_results':sorted(rows.values(),key=lambda row:row['position']),
            'selection_not_full_repository_suite':True,'row_occurrences':occurrences}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-sha256',required=True)
    args=parser.parse_args()
    require(hex_id(args.self_sha256,64),'expected owner SHA256 required')
    require(sys.version_info[:3]==(3,12,14) and sys.flags.isolated and
            sys.dont_write_bytecode and sys.flags.optimize==0,'requires Python3.12.14 -I -B')
    started=time.monotonic();qualification_deadline=started+QUALIFICATION_SECONDS
    os.umask(0o077)
    require(OUT.parent.resolve(strict=True)==OUT.parent and not OUT.exists() and not OUT.is_symlink(),
            'fresh output directory required')
    OUT.mkdir(mode=0o700);(OUT/'logs').mkdir(mode=0o700);(OUT/'target').mkdir(mode=0o700)
    require(SHORT.parent.resolve(strict=True)==SHORT.parent and not SHORT.exists() and not SHORT.is_symlink(),
            'fresh short TMPDIR required')
    SHORT.mkdir(mode=0o700)
    report={'schema':'hepta.audit.runtime-typed-v3-rust-contract-component.v1','status':'RUNNING',
            'scope':'FOUR_FILE_OVERLAY_RUST_CONTRACT_COMPONENT; NOT_NATIVE_OR_EXTERNAL_MCP',
            'base_head':BASE_HEAD,'base_tree':BASE_TREE,'overlay_tree':OVERLAY_TREE,
            'source':str(REPO),'output':str(OUT),'short_tmp':str(SHORT),
            'qualification_budget_seconds':QUALIFICATION_SECONDS,'failed_evidence_seconds':FAILED_EVIDENCE_SECONDS,
            'planned_distinct_method_ids':list(EXPECTED_IDS),'planned_executions':38,
            'feature_modes':[name for name,_ in FEATURE_MODES],'commands':[],'modes':[],
            'original600_qualified':False,'original_release_qualified':False,
            'whole_repository_suite_qualified':False,'native_source_profile_complete':False,
            'external_mcp_qualified':False,'Worker_started':False,'production_activated':False,
            'new_commit_created':False,'refs_published':False,'future_Hepta_tuple_written':False,
            'selection_not_full_repository_suite':True,'global_zero_skip_claimed':False,
            'ordinary_Linux_subprocess_scope_not_security_isolation':True,
            'failures':[]}
    owner=None;owner_ns=None;inputs={};tools_before={};absent_inputs=[];expected=None
    before_files=None;before_directories=None;failure_at=None;save_number=0;sequence=0
    def active_deadline():
        return qualification_deadline if failure_at is None else min(
            failure_at+FAILED_EVIDENCE_SECONDS,qualification_deadline+FAILED_EVIDENCE_SECONDS)
    def fail(error,where):
        nonlocal failure_at
        if failure_at is None:failure_at=time.monotonic()
        report['failures'].append({'where':where,'type':type(error).__name__,'message':str(error),
                                  'traceback':traceback.format_exc()})
    def save():
        nonlocal save_number
        temporary=OUT/('RESULT.pending-'+str(save_number)+'.json');save_number+=1
        json_file(temporary,report);os.replace(temporary,OUT/'RESULT.json')
    def read_input(path,expected_pin=None):
        item,raw=read_regular(path,deadline=active_deadline(),collect=True,
                              expected_size=expected_pin[0] if expected_pin else None)
        require(not (item['physical_mode']&0o022),'input is group/world writable: '+str(path))
        if expected_pin:require(item['sha256']==expected_pin[1],'input SHA differs: '+str(path))
        if str(path) in inputs:require(inputs[str(path)]==item,'input rebound: '+str(path))
        inputs[str(path)]=item
        return raw
    def observe_tool(path):
        resolved=path.resolve(strict=True)
        item=tool_file(resolved,active_deadline())
        if str(resolved) in tools_before:require(tools_before[str(resolved)]==item,'tool rebound')
        tools_before[str(resolved)]=item
        return resolved,item
    env=dict(os.environ);cleared=[]
    for key in tuple(env):
        if key.startswith(('GIT_','PYTHON','HEPTA_','HIA_','NEXTEST_','CARGO_TARGET_',
                           'CARGO_PROFILE_','CARGO_BUILD_')) or key in (
            'RUSTFLAGS','CARGO_ENCODED_RUSTFLAGS','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER',
            'RUSTC','RUSTDOC','RUSTC_BOOTSTRAP','RUSTUP_TOOLCHAIN','VIRTUAL_ENV','LD_PRELOAD',
            'BASH_ENV','ENV','CDPATH'):
            cleared.append(key);env.pop(key,None)
    env.update(CARGO_HOME=str(CARGO_HOME),CARGO_INCREMENTAL='0',CARGO_BUILD_JOBS='8',
               CARGO_NET_OFFLINE='true',CARGO_TERM_COLOR='never',RUSTUP_AUTO_INSTALL='0',
               PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(SHORT),GIT_OPTIONAL_LOCKS='0',
               GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL='/dev/null',GIT_ATTR_NOSYSTEM='1',LANG='C',LC_ALL='C',NO_COLOR='1')
    env['PATH']=os.pathsep.join([str(PYTHON.parent),str(CARGO_HOME/'bin'),str(CARGO.parent),
                               '/usr/local/sbin','/usr/local/bin','/usr/sbin','/usr/bin','/sbin','/bin'])
    report['environment']={'cleared_keys':sorted(cleared),'selected_environment':{
        key:env[key] for key in ('PATH','CARGO_HOME','CARGO_INCREMENTAL','CARGO_BUILD_JOBS',
        'CARGO_NET_OFFLINE','RUSTUP_AUTO_INSTALL','TMPDIR','GIT_NO_LAZY_FETCH','GIT_OPTIONAL_LOCKS')},
        'environment_scope':'finite actual ELF/tool/config captures; not a full OS/toolchain/registry inventory',
        'fresh_target_subdirectory_for_each_feature_mode':True,'dependency_installation':False}
    def run(label,argv,*,target=None,cap=None,product=False,deadline=None):
        nonlocal sequence
        require(owner is not None and owner_ns is not None and not owner.hold,'process owner unavailable')
        end=active_deadline() if deadline is None else deadline
        check_time(end);began=time.monotonic()
        if cap is not None:end=min(end,began+cap)
        row={'label':label,'argv':[str(x) for x in argv],'cwd':str(REPO),
             'started_after_seconds':began-started,'budget_seconds':end-began,
             'product_command':product,'status':'RUNNING'}
        if target is not None:row['cargo_target_dir']=str(target)
        number=sequence;sequence+=1
        stdout=OUT/'logs'/(f'{number:03d}-'+label+'.stdout')
        stderr=OUT/'logs'/(f'{number:03d}-'+label+'.stderr')
        report['commands'].append(row);save();pending=None;captured={}
        actual_env={**env,**({'CARGO_TARGET_DIR':str(target)} if target is not None else {})}
        try:
            with stdout.open('xb') as a,stderr.open('xb') as b:
                os.chmod(stdout,0o600);os.chmod(stderr,0o600)
                owner_ns['run_owned_workflow_step'](owner,row['argv'],cwd=REPO,env=actual_env,
                                                    stdout=a,stderr=b,deadline=end,row=row)
            owner_complete(row['process_ownership']);check_time(end);row['status']='PASSED'
        except BaseException as error:
            pending=error;row['status']='FAILED';fail(error,label)
        finally:
            row['elapsed_seconds']=time.monotonic()-began
            for stream,path in (('stdout',stdout),('stderr',stderr)):
                try:
                    item,raw=read_regular(path,deadline=active_deadline(),collect=True)
                    row[stream]={'path':str(path),**item};captured[stream]=raw
                except BaseException as error:
                    row[stream+'_capture_failure']={'type':type(error).__name__,'message':str(error)}
                    fail(error,label+' '+stream+' evidence');pending=pending or error
            save()
        if pending is not None:raise pending
        check_time(active_deadline())
        return captured['stdout'],captured['stderr'],row
    def git(label,*arguments,deadline=None):
        raw,_,_=run(label,['/usr/bin/git','--no-replace-objects','-C',REPO,*arguments],
                    deadline=deadline,cap=60)
        return raw
    def git_identity(label,deadline):
        raw=git(label+'-raw-commit','cat-file','commit','HEAD',deadline=deadline)
        require(commit_identity(raw)=={'commit':BASE_HEAD,'tree':BASE_TREE,'parents':BASE_PARENTS},
                'retained raw commit identity changed')
        head=git(label+'-head','rev-parse','HEAD','HEAD^{tree}',deadline=deadline)
        require(head.decode().splitlines()==[BASE_HEAD,BASE_TREE],'HEAD/tree changed')
        staged=git(label+'-staged','ls-files','--stage','-z',deadline=deadline)
        require(stage_rows(staged)=={name:{key:row[key] for key in ('mode','git_blob')}
                                   for name,row in expected.items()},'complete staged domain changed')
        changed=git(label+'-delta','diff','--cached','--name-only','-z',BASE_HEAD,deadline=deadline)
        require(sorted(x.decode() for x in changed.split(b'\0') if x)==sorted(FOUR),
                'staged delta is not exactly four fixed paths')
        # Physical index refresh is normal Git behavior. Complete staged content is binding.
        index,_=read_regular(REPO/'.git/index',deadline=deadline)
        return {'raw_commit':digest_bytes(raw),'head':digest_bytes(head),
                'staged':digest_bytes(staged),'four_file_delta':digest_bytes(changed),
                'raw_index_observation_only':index}
    try:
        require(Path(sys.executable)==PYTHON,'wrong private Python executable')
        own=read_input(Path(__file__).resolve(strict=True))
        require(digest_bytes(own)['sha256']==args.self_sha256,'reviewed owner body changed')
        owner_raw=read_input(OWNER,OWNER_PIN)
        owner_ns={'__name__':'runtime_mcp_contract_component_process_owner','__file__':str(OWNER)}
        exec(compile(owner_raw,str(OWNER),'exec',dont_inherit=True),owner_ns)
        owner=owner_ns['WorkflowProcessOwner']()
        prepared=strict_json(read_input(PREP/'RESULT.json',PREP_PIN))
        require(prepared['status']=='READY_RUST_CONTRACT_OVERLAY_ONLY' and
                prepared['base_head']==BASE_HEAD and prepared['base_tree']==BASE_TREE and
                prepared['overlay_tree']==OVERLAY_TREE and prepared['source']==str(REPO),
                'actual source preparation identity differs')
        require(prepared['source_inputs']==prepared['source_inputs_after']==
                {'bytes':MAP_PIN[0],'sha256':MAP_PIN[1]},'source preparation maps differ')
        require(prepared['old_source_full_physical_unchanged'] and prepared['new_source_full_physical_unchanged']
                and prepared['old_new_file_inode_sets_disjoint'],'source preparation closure incomplete')
        require(len(prepared['commands'])==13 and all(row['exit_code']==0 for row in prepared['commands']),
                'source preparation original command domain differs')
        for row in prepared['commands']:owner_complete(row['process_ownership'])
        owner_complete(prepared['cleanup_before_source_readback']);owner_complete(prepared['terminal_process_ownership'])
        expected=strict_json(read_input(PREP/'SOURCE-INPUTS-AFTER.json',MAP_PIN))
        require(type(expected) is dict and len(expected)==EXPECTED_FILES and
                sum(row['bytes'] for row in expected.values())==EXPECTED_BYTES,'full input denominator differs')
        for name,row in expected.items():
            safe_relative(name)
            require('.git' not in PurePosixPath(name).parts and set(row)==
                    {'bytes','sha256','git_blob','mode','physical'} and row['mode'] in ('100644','100755'),
                    'unexpected source-map row')
        require(tree_identity({name:{**row,'git_mode':row['mode']} for name,row in expected.items()})==OVERLAY_TREE,
                'complete logical map does not reconstruct the prepared overlay tree')
        for name,expected_pin in {**FOUR,**RETAINED_TUPLES}.items():
            require((expected[name]['bytes'],expected[name]['sha256'])==expected_pin,'fixed source boundary differs')
        for name in ('HEAD','config','objects/info/alternates'):read_input(REPO/'.git'/name)
        python_path,python_pin=observe_tool(PYTHON)
        require(python_pin['sha256']==PYTHON_SHA256,'actual Python ELF differs from source preparation')
        observe_tool(Path('/usr/bin/git'));observe_tool(CARGO);observe_tool(RUSTC)
        actual_nextest=shutil.which('cargo-nextest',path=env['PATH'])
        require(actual_nextest is not None and Path(actual_nextest)==CARGO_HOME/'bin/cargo-nextest',
                'actual nextest PATH is not the retained tool installation')
        observe_tool(Path(actual_nextest))
        for name in ('config','config.toml'):
            path=CARGO_HOME/name
            if path.exists() or path.is_symlink():read_input(path)
            else:absent_inputs.append(str(path))
        report['git_before']=git_identity('before',qualification_deadline)
        before_files,before_directories=source_files(expected,qualification_deadline)
        report['source_before']=json_file(OUT/'SOURCE-before.json',before_files)
        report['source_directories_before']=json_file(OUT/'SOURCE-DIRECTORIES-before.json',before_directories)
        versions={}
        for name,argv in [('cargo',[CARGO,'+1.95.0','--version']),
                          ('rustc',[RUSTC,'+1.95.0','-vV']),
                          ('nextest',[CARGO,'+1.95.0','nextest','--version'])]:
            raw,_,_=run('version-'+name,argv,cap=30)
            versions[name]=raw.decode().strip()
        require(versions['cargo'].startswith('cargo 1.95.0 ') and
                versions['rustc'].startswith('rustc 1.95.0 ') and
                versions['nextest'].startswith('cargo-nextest 0.9.137 '),'retained tool versions differ')
        sysroot_raw,_,_=run('rustc-sysroot',[RUSTC,'+1.95.0','--print','sysroot'],cap=30)
        sysroot=Path(sysroot_raw.decode().strip())
        require(sysroot.is_absolute() and sysroot.resolve(strict=True)==sysroot,'actual sysroot invalid')
        observe_tool(sysroot/'bin/cargo');observe_tool(sysroot/'bin/rustc')
        report['actual_tool_versions']=versions;report['actual_toolchain_sysroot']=str(sysroot)
        for name,declared in [('cargo',CARGO),('rustc',RUSTC),('python3',PYTHON)]:
            found=shutil.which(name,path=env['PATH'])
            require(found is not None and os.path.samefile(found,declared),'PATH executable differs: '+name)
        test_source=read_regular(REPO/'src/mcp/hia_contract_tests.rs',deadline=qualification_deadline,collect=True)[1]
        actual_names=re.findall(rb'^#\[test\]\s*\nfn ([A-Za-z0-9_]+)\(\)',test_source,re.M)
        require([name.decode() for name in actual_names]==list(EXPECTED_NAMES),'source method inventory differs')
        for mode,flag in FEATURE_MODES:
            target=OUT/'target'/mode;target.mkdir(mode=0o700)
            row={'mode':mode,'feature_flag':flag,'status':'RUNNING','selected_expected':19}
            report['modes'].append(row);save()
            common=['--locked','--offline','--all-targets',flag,'-E',SELECTOR]
            listing,_,_=run(mode+'-list',[CARGO,'+1.95.0','nextest','list',*common,
                                         '--message-format','json'],target=target,product=True)
            collected=collect_selected(listing,target);row['collection']=collected
            row['collection_pin']=digest_bytes(listing)
            binary_before={path:tool_file(Path(path),qualification_deadline) for path in collected['binaries']}
            row['selected_binary_before']=binary_before
            stdout,stderr,_=run(mode+'-run',[CARGO,'+1.95.0','nextest','run',*common,
                '--test-threads','1','--retries','0','--no-fail-fast','--no-tests','fail',
                '--status-level','pass','--final-status-level','fail'],target=target,product=True)
            row['actual_results']=check_run_log((stdout+b'\n'+stderr).decode('utf-8'),collected['selected'])
            binary_after={path:tool_file(Path(path),qualification_deadline) for path in collected['binaries']}
            require(binary_before==binary_after,'collected test binary changed across actual run')
            row['selected_binary_after']=binary_after;row['status']='PASSED';save()
        require(len(report['modes'])==2 and all(row['status']=='PASSED' for row in report['modes']),
                'both original feature-mode selections did not pass')
        report['rust_contract_executions']=38;report['distinct_method_ids']=19
        report['selected_skips']=0
    except BaseException as error:
        fail(error,'qualification')
    finally:
        if owner is not None:
            try:
                report['cleanup_before_source_readback']=owner.finish()
                owner_complete(report['cleanup_before_source_readback'])
            except BaseException as error:fail(error,'cleanup before source reread')
        else:
            fail(RuntimeError('process owner was not admitted'),'missing process owner')
        try:
            check_time(active_deadline())
            if expected is not None and before_files is not None:
                report['git_after']=git_identity('after',active_deadline())
                for key in ('raw_commit','head','staged','four_file_delta'):
                    require(report['git_after'][key]==report['git_before'][key],'terminal Git semantic identity changed')
                report['cleanup_after_git_before_source']=owner.finish()
                owner_complete(report['cleanup_after_git_before_source'])
                after_files,after_directories=source_files(expected,active_deadline())
                report['source_after']=json_file(OUT/'SOURCE-after.json',after_files)
                report['source_directories_after']=json_file(OUT/'SOURCE-DIRECTORIES-after.json',after_directories)
                require(before_files==after_files and before_directories==after_directories,
                        'complete source bytes/modes/physical/directory state changed')
                report['complete_source_unchanged']=True
            else:raise RuntimeError('initial complete source capture was not achieved')
            after_inputs={}
            for path,before in inputs.items():
                after,_=read_regular(Path(path),deadline=active_deadline(),expected_size=before['bytes'])
                after_inputs[path]=after;require(after==before,'input bytes/physical changed: '+path)
            after_tools={}
            for path,before in tools_before.items():
                after=tool_file(Path(path),active_deadline())
                after_tools[path]=after;require(after==before,'tool ELF/physical changed: '+path)
            for path in absent_inputs:require(not Path(path).exists() and not Path(path).is_symlink(),
                                             'absent configuration appeared: '+path)
            report['inputs_before']=inputs;report['inputs_after']=after_inputs
            report['tools_before']=tools_before;report['tools_after']=after_tools
            report['absent_tool_configuration_paths']=absent_inputs
            report['finite_input_and_tool_seals_unchanged']=True
            check_time(active_deadline())
        except BaseException as error:fail(error,'terminal source/input readback')
        finally:
            if owner is not None:
                try:
                    report['terminal_process_ownership']=owner.finish()
                    owner_complete(report['terminal_process_ownership'])
                except BaseException as error:fail(error,'terminal process ownership')
        if failure_at is None:
            try:check_time(qualification_deadline)
            except BaseException as error:fail(error,'qualification deadline')
        report['status']='PASSED_RUST_CONTRACT_COMPONENT_ONLY' if not report['failures'] else 'FAILED'
        report['elapsed_seconds']=time.monotonic()-started
        report['first_failure_after_seconds']=None if failure_at is None else failure_at-started
        report['failure_evidence_cannot_grant_qualification']=True
        save()
    print(json.dumps({'status':report['status'],'elapsed_seconds':report['elapsed_seconds'],
                      'result':str(OUT/'RESULT.json')},sort_keys=True),flush=True)
    return 0 if report['status']=='PASSED_RUST_CONTRACT_COMPONENT_ONLY' else 1

if __name__=='__main__':
    raise SystemExit(main())
