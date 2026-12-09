"""Independent warm 21-by-2 Rust component on actual public904 plus 28 fixed paths.

Complete retained cache bytes are newly observed declared inputs, not a fresh
source-to-binary build qualification or a replacement for any prior failure.

This new finite component is not the original600/release/native qualification.
No Worker, MCP transport, native compiler, source successor commit or production
activation is executed. Complete source and finite tool identities are reread.
Both retained public version declarations remain unchanged and HOLD. No
matching Hepta source/cold/distribution or whole Runtime result is implied.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, re, shutil, stat, sys, time, traceback

BASE = Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')
PREP = BASE/'runtime-current-v6-source-materialization-v1'
REPO = PREP/'source'
OUT = BASE/'runtime-current-v6-warm-rust42-v3'
SHORT = Path('/tmp/hia-current42-96e358-warm3')
PRIOR_CURRENT_V2_OUT = BASE/'runtime-current-v6-warm-rust42-v2'
PRIOR_CURRENT_V2_SHORT = Path('/tmp/hia-current42-96e358-warm2')
PRIOR_CURRENT_V2_RETIREMENTS = (
    ('runtime-current-v6-warm-rust42-v2-RETIRE.original.json',
     (1160,'46834e3f7f60fb33d177401d8645acf3b270c38d98f0863b5bd65446956b702b'),False),
    ('runtime-current-v6-warm-rust42-v2-RETIRE-RECONCILE.original.json',
     (1159,'4c1c437b9e77f2cddc2cac44c96a2dcc3c6268020f4072db6c5e6251f7f24363'),True),
)
OWNER = BASE/'runtime_workflow_owner_v2.py'
PYTHON = BASE/'python31214-v3/install/bin/python3.12'
CARGO = Path('/home/qian-qi/.cargo/bin/cargo')
RUSTC = Path('/home/qian-qi/.cargo/bin/rustc')
CARGO_HOME = BASE/'rust-tooling-v1/cargo-home'
BASE_HEAD = '90431713506d19b98409f6874b7ae09941a08b3d'
BASE_TREE = '42e27626efd63a2395a7c410c3427e4b9d649ee3'
BASE_PARENTS = ['73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1']
OVERLAY_TREE = 'ecab2a5a4237d5a309cf34b83d80635bdaf8b44a'
PREP_PIN = (70205,'281374bb35869b0efc08a965a86d3101b355e6fa2d0414edeb37c336ab7c6be0')
MAP_PIN = (12841521,'272812c5625a0e385765e8e6fbced3946ce239f8d7d144bd9d85409deb3ca834')
OWNER_PIN = (7896,'62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f')
PREFLIGHT_RESULT = BASE/'runtime-mcp-typed-v3-contract-input-preflight-v4/RESULT.json'
PREFLIGHT_PIN = (49952,'a71e2f6454f92663cdca01eeefc87cac513fae0cb2a76ed8537b0ce56546a11a')
PYTHON_SHA256 = 'd7f690b52aa0dd8d5da387185160cf34dfef6a9b168dee389a55beb7610dfca3'

# These are historical identities, never current source qualification.
HISTORICAL_REPO = BASE/'runtime-mcp-typed-v3-contract-source-reconstruction-v1/source'
HISTORICAL_BASE_HEAD = '767f97a6d224611545b3e0f41c379ad326c5916a'
HISTORICAL_BASE_TREE = '4e4ba027318c86545daaaacf4bb9aad1c8da5b0c'
HISTORICAL_OVERLAY_TREE = 'c85b2c03aa7399d742e5a60f82d8ab376f0ff32c'
HISTORICAL_MAP_PIN = (12857622,'2301093c5a5518f8ec387f0187b00952e9e86a8b12ab3a9ac092ec28f09ad892')
HISTORICAL_FENCE_PYTHON = BASE/'python31214-v3/venv/bin/python3'
CURRENT_SOURCE_RECEIPTS = BASE/'runtime-current-v6-warm-cache-SOURCE-RECEIPTS-v1.json'
CURRENT_SOURCE_RECEIPTS_PIN = (845,'1526216c0970d190c25946ccb857b8b52390a0ba548a4bd12b4ee618a56757d2')
CURRENT_CACHE_REQUEST = BASE/'runtime-current-v6-warm-cache-REQUEST-v1.json'
CURRENT_CACHE_REQUEST_PIN = (869,'fe1f549ec7a5aa9e9cbcb4e9312aa8ce118b952c81bc97bc2a6900ae381046e4')
CURRENT_CACHE_AUTHOR = BASE/'prepare-current-v6-warm-cache-v1.py'
CURRENT_CACHE_AUTHOR_PIN = (35349,'a888951b4ee2e08821c3c900596e4e17cafe8772587beb9633f028de38d8776e')
CURRENT_PREP = BASE / 'runtime-current-v6-source-materialization-v1'
CURRENT_SOURCE = CURRENT_PREP / 'source'
CURRENT_AUTHOR = BASE / 'materialize-current-runtime-v2.py'
CURRENT_AUTHOR_PIN = (33531, '57656491f196e2a86c22a8c5e34e25c6018ed99eabd307d3b3f04e7efeeaf51f')
CURRENT_CONFIGURATION = BASE / 'runtime-current-v6-source-configuration-v1.json'
CURRENT_CONFIGURATION_PIN = (602, 'fd965d45212ee6b87e5d9b257da3744c7afd98e37eac4ee57504edc5efa5bd1d')
CURRENT_REQUEST = BASE / 'runtime-current-v6-source-materialization-REQUEST-v1.json'
CURRENT_REQUEST_PIN = (841, '2d392c5fda79a9ac9f65750ebf8fcb5cb282f8bef27d86c4a241d7685a8eaaef')
CURRENT_JOB = '1a25c188898-e37d-242a6'
CURRENT_KEY = 'hia-96e358-runtime-current-v6-source-materialization-v1'
CURRENT_DIGEST = 'fd5223fd4041ce04ef60564227e410fd14d2704417936aeb63623a53fdb49983'
PUBLIC904 = '90431713506d19b98409f6874b7ae09941a08b3d'
TREE904 = '42e27626efd63a2395a7c410c3427e4b9d649ee3'
PUBLIC73 = '73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1'
CURRENT_TREE = 'ecab2a5a4237d5a309cf34b83d80635bdaf8b44a'
CURRENT_EXPECTED = {'files': 31012, 'bytes': 1226423159, 'tree': CURRENT_TREE}
SOURCE_OVERLAY_PATHS = ['.github/scripts/hia_native_prepare.py', '.github/scripts/hia_runtime_public_source_relation.json', '.github/scripts/hia_runtime_typed_catalog_history_v6.py', '.github/scripts/test_hia_native_prepare.py', '.github/scripts/test_hia_runtime_typed_catalog_history.py', 'authoring/typed_workspace_catalog_v6/public_base/.github/scripts/hia_native_prepare.py', 'authoring/typed_workspace_catalog_v6/public_base/.github/scripts/test_hia_native_prepare.py', 'authoring/typed_workspace_catalog_v6/public_base/.github/scripts/test_hia_runtime_typed_catalog_history.py', 'authoring/typed_workspace_catalog_v6/public_base/deploy/contracts/hepta-hia-agent-native-v1.json', 'authoring/typed_workspace_catalog_v6/public_base/scripts/public_nine_build.py', 'authoring/typed_workspace_catalog_v6/public_base/scripts/test_hia_native_route_registry.py', 'authoring/typed_workspace_catalog_v6/public_base/src/mcp/hia_contract_tests.rs', 'authoring/typed_workspace_catalog_v6/public_base/src/mcp/hia_tool_catalog.json', 'authoring/typed_workspace_catalog_v6/public_base/src/mcp/server.rs', 'deploy/contracts/hepta-hia-agent-native-v1.json', 'native/README.md', 'native/config_validation_span_native_jobs_current_catalog_v6.hepta', 'native/config_validation_span_native_jobs_current_catalog_v6_composition.json', 'native/hia_typed_workspace_v6_catalog_relation.json', 'native/runtime_mcp_sources.json', 'scripts/hia_native_public_source.py', 'scripts/hia_native_route_registry.py', 'scripts/hia_native_typed_catalog_v6.py', 'scripts/public_nine_build.py', 'scripts/test_hia_native_route_registry.py', 'src/mcp/hia_contract_tests.rs', 'src/mcp/hia_tool_catalog.json', 'src/mcp/server.rs']

QUALIFICATION_SECONDS = 1800
FAILED_EVIDENCE_SECONDS = 300
WARM_PREP = BASE/'runtime-current-v6-warm-cache-preparation-v1'
WARM_BASELINE = BASE/'runtime-current-v6-warm-rust42-BASELINE-v1.json'
WARM_AUTHORITY = BASE/'runtime-current-v6-warm-cache-AUTHORITY.original.json'
WARM_LAUNCH = BASE/'runtime-current-v6-warm-cache-LAUNCH.original.json'
WARM_HELPER = BASE/'runtime-mcp-typed-v3-warm-cache-reader-v2-batched.py'
WARM_HELPER_PIN = (11379,'5dfb0ff4ba812b7c12cafd873d680f42315e95bbc8a308423a6dcb09b4f7b919')
RETAINED_CACHE = BASE/'runtime-mcp-typed-v3-contract-rust-v4/target/all-features'
FENCE_OLD_OWNER = BASE/'runtime-mcp-typed-v3-warm-owner-v2.py'
FENCE_OLD_OWNER_PIN = (57022,'41f7b1c3c6e057841bee7bfc4e68b0cd47ab9634ccd5e3bc409c4ed5e39c5b04')
FENCE_SCRIPT = BASE/'fence-warm-v2-unknown-v1.py'
FENCE_SCRIPT_PIN = (7872,'43da3112e538f7f7d5418b6e647a32800b4c0b298e551873cb6364b359c5770d')
FENCE_RESULT = BASE/'runtime-mcp-typed-v3-warm-v2-FENCE-RESULT-v1.json'
FENCE_RESULT_PIN = {'bytes':2675,'sha256':'a4563372078082449a6e34f3c932e46b18d8cf31212853c8c1494a5fe3779ef3'}
FENCE_AUTHORITY = BASE/'runtime-mcp-typed-v3-warm-v2-FENCE-AUTHORITY-v1.json'
FENCE_AUTHORITY_PIN = {'bytes':730,'sha256':'44f50caa1bc95b0a209869cdbabfffc1e7213f8a760895d88abf9a4c99249017'}
FENCE_LAUNCH = BASE/'runtime-mcp-typed-v3-warm-v2-FENCE-LAUNCH-v1.json'
FENCE_LAUNCH_PIN = {'bytes':1332,'sha256':'9ab415cd518d0881d4fdb5edbf2adb1d157b6c9f9ac9e6db448670148c952843'}
FENCE_DIRECTORY = BASE/'runtime-mcp-typed-v3-contract-warm-rust-v2'
FENCE_MARKER = FENCE_DIRECTORY/'FENCED_UNKNOWN.json'
PRIOR_WARM_V3_AUTHORITY = BASE/'runtime-mcp-typed-v3-warm-v3-AUTHORITY.original.json'
PRIOR_WARM_V3_AUTHORITY_PIN = (726,'338608246a7c6c1dc0cf5a768ec821c8f7076afaf4dc976a2c9dceb473cef37e')
PRIOR_WARM_V3_KERNEL = BASE/'runtime-mcp-typed-v3-warm-v3-KERNEL-WINDOW.original.jsonl'
PRIOR_WARM_V3_KERNEL_PIN = (109121,'b944286f33d5ca8f2900b5cb9ca4b31a84140721defd40c9238de38c524126e7')
EXPECTED_FILES = 31012
EXPECTED_BYTES = 1226423159
SELECTOR = 'test(::hia_contract::tests::)'
FEATURE_MODES = [('all-features','--all-features'),('no-default-features','--no-default-features')]
FOUR = {'src/mcp/hia_tool_catalog.json': (234463, 'b15a2a2a6019c1efc0acf631e73f35d07414237d20d1d75422eeca9c87903846'), 'src/mcp/server.rs': (199529, '272f3015e9e85830dae8367acb36842fc4901c57f3ce2b17683369d9450a406a'), 'deploy/contracts/hepta-hia-agent-native-v1.json': (233527, 'd149bbeddb24372fa4ef50b4838f167854411d5e4b40c0124fe2d6b4e4f83d8a'), 'src/mcp/hia_contract_tests.rs': (19043, '2813f769cdd8156d5f0c6729d333c82b218063fd73c371d9d5ddefc61f740471')}
RETAINED_TUPLES = {'.github/hia-common-source-tuple.json': (764, '71936e94e76748d295aeff01570cd1d64fae9e26ed16e99430f6422e37991067'), '.github/hia-current-native-candidate.json': (375, 'ddb225aa5e63f2f4fd33f849669c1664003ba8373ecb9dbdb8fc8c2c17bc6aff')}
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
    "typed_workspace_import_formats_are_explicitly_versioned",
    "typed_workspace_import_keeps_artifact_and_context_authority_closed",
    "typed_workspace_discovery_keeps_original_bounded_versioned_reads",
    "typed_workspace_v6_keeps_artifact_and_worker_authority_closed",
    "typed_workspace_v6_keeps_original_versioned_resource_page_limits"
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

def owner_evidence_complete(value):
    """Only failure evidence: retain historical signals, require current ECHILD.

    This does not grant qualification or erase interruption history. An external
    SIGKILL may still preempt the bounded best-effort evidence interval.
    """
    assert value['complete'] is True and value['observed_echild'] is True
    assert value['cleanup_budget_seconds']==3 and 0<=value['elapsed_seconds']<=3
    for field in ('errors','live_children_killed','remaining_direct_children'):
        assert value[field]==[]
    assert type(value['interrupted_signals']) is list
    assert all(type(number) is int and number in (2,15) for number in value['interrupted_signals'])
    assert value['external_operator_unit_cleanup_required'] is False

def run_evidence_stages(stages, fail):
    """Attempt independent bounded seals; preserve every preceding exception."""
    for label, observe in stages:
        try:
            observe()
        except BaseException as error:
            fail(error,label)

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
    require(type(value.get('test-count')) is int and value['test-count']>=21,'nextest test-count invalid')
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
    require(set(selected)==set(EXPECTED_IDS) and len(selected)==21,'selected 21-method domain differs')
    require(value['test-count']==listed,'nextest complete testcase count differs')
    return {'selected':selected,'binaries':binaries,'test_count':value['test-count'],
            'listed_methods':listed,'filtered_out_methods':filtered,'ignored_methods_in_listing':ignored,
            'selected_count':21,'selected_ignored':0,'global_zero_skip_claimed':False}

def check_run_log(raw, selected):
    rows,occurrences=parse_test_rows(raw)
    require(len(rows)==21 and occurrences==21,'contract run must contain exactly 21 complete result rows')
    require({row['test'] for row in rows.values()}==set(EXPECTED_IDS),'actual method IDs differ')
    for row in rows.values():
        require(row['status']=='PASS' and row['denominator']==21,'selected method failed or wrong denominator')
        require(row['binary']==selected[row['test']]['binary_id'],'collection/run binary identity differs')
    require(sorted(row['position'] for row in rows.values())==list(range(1,22)),'actual positions differ')
    return {'executed':21,'passed':21,'selected_failed':0,'selected_skipped':0,
            'ordered_actual_results':sorted(rows.values(),key=lambda row:row['position']),
            'selection_not_full_repository_suite':True,'row_occurrences':occurrences}

def observe_explicit_resource_profile(deadline, *, require_headroom):
    """Observe this job's real limit and host headroom without changing either."""
    def kernel_bytes(path):
        check_time(deadline)
        fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
        try:
            first=os.fstat(fd)
            require(stat.S_ISREG(first.st_mode),'resource observation is not a regular pseudo-file')
            parts=[];size=0
            while True:
                check_time(deadline)
                part=os.read(fd,min(16384,65537-size))
                if not part:break
                parts.append(part);size+=len(part)
                require(size<=65536,'resource observation exceeds finite bound')
            last=os.fstat(fd)
            require((first.st_dev,first.st_ino,first.st_mode)==
                    (last.st_dev,last.st_ino,last.st_mode),'resource observation identity changed')
            check_time(deadline)
            return b''.join(parts)
        finally:os.close(fd)
    memory_raw=kernel_bytes(Path('/proc/meminfo'))
    memory={}
    for line in memory_raw.decode('ascii').splitlines():
        key,sep,value=line.partition(':')
        require(sep and key not in memory,'ambiguous meminfo entry')
        memory[key]=value.strip()
    def kib(key):
        words=memory[key].split()
        require(len(words)==2 and words[0].isdigit() and words[1]=='kB','invalid meminfo quantity')
        return int(words[0])*1024
    available,total=kib('MemAvailable'),kib('MemTotal')
    if require_headroom:
        require(available>=16*1024**3,'less than 16GiB actual available memory before the independent 8GiB component')
    group_raw=kernel_bytes(Path('/proc/self/cgroup'))
    groups=[line.split(':',2) for line in group_raw.decode('ascii').splitlines()]
    unified=[row[2] for row in groups if len(row)==3 and row[:2]==['0','']]
    require(len(unified)==1,'exact unified cgroup path is unavailable')
    relative=PurePosixPath(unified[0])
    require(relative.is_absolute() and '..' not in relative.parts and
            re.fullmatch(r'hepta-runtime-job-[A-Za-z0-9-]+\.service',relative.name),
            'current job is not in an admitted operator service cgroup')
    root=Path('/sys/fs/cgroup')
    current=root/str(relative).lstrip('/')
    rows=[];effective=None
    for _ in range(16):
        if current==root:break
        values={}
        for name in ('memory.max','memory.high','memory.current','memory.peak','cpu.max'):
            raw=kernel_bytes(current/name)
            values[name]={'value':raw.decode('ascii').strip(),'sha256':hashlib.sha256(raw).hexdigest()}
        maximum=values['memory.max']['value']
        require(maximum=='max' or maximum.isdigit(),'invalid observed memory.max')
        if maximum!='max':
            effective=int(maximum) if effective is None else min(effective,int(maximum))
        rows.append({'path':str(current),'files':values})
        current=current.parent
    require(current==root and rows,'cgroup ancestry exceeded finite observation domain')
    require(rows[0]['files']['memory.max']['value']==str(8589934592),
            'actual job memory.max is not the declared independent 8GiB profile')
    require(effective==8589934592,'an ancestor imposes a lower effective memory limit')
    quota,period=rows[0]['files']['cpu.max']['value'].split()
    require(quota.isdigit() and period.isdigit() and int(period)>0 and int(quota)==2*int(period),
            'actual CPU limit differs from the unchanged 200 percent request')
    return {'profile':'declared-warm-functional-8GiB-v1','observed_unix_ns':time.time_ns(),
            'memory_max_bytes':8589934592,'effective_memory_max_bytes':effective,
            'required_available_bytes_before_products':16*1024**3,
            'mem_available_bytes':available,'mem_total_bytes':total,
            'headroom_required_at_this_observation':require_headroom,
            'meminfo_sha256':hashlib.sha256(memory_raw).hexdigest(),
            'current_cgroup_sha256':hashlib.sha256(group_raw).hexdigest(),'ancestry':rows,
            'host_or_ancestor_limits_modified':False,'original_4GiB_failure_replaced':False}


def admit_current_source(runtime, capture_input, configuration, report):
    require(set(configuration) == {'schema', 'source_result', 'source_launch', 'source_authority'}
            and configuration['schema'] == 'hia.audit.runtime-current21-source-receipt-inputs.v1',
            'current source receipt configuration differs')
    paths = {
        'source_result': CURRENT_PREP / 'RESULT.json',
        'source_launch': BASE / 'runtime-current-v6-source-materialization-LAUNCH.original.json',
        'source_authority': BASE / 'runtime-current-v6-source-materialization-AUTHORITY.original.json',
    }
    values = {}
    for field, path in paths.items():
        row = configuration[field]
        require(set(row) == {'path', 'bytes', 'sha256'} and row['path'] == str(path)
                and type(row['bytes']) is int and 0 < row['bytes'] <= 1 << 20
                and runtime['hex_id'](row['sha256'], 64), 'source receipt input differs: ' + field)
        values[field] = runtime['strict_json'](capture_input(path, (row['bytes'], row['sha256'])))
    result, launch, authority = (values[key] for key in ('source_result', 'source_launch', 'source_authority'))
    require(launch['reused'] is False and launch['audit_recorded'] is True
            and launch['local_record_pending'] is False and launch['launch']['ok'] is True,
            'initial source preparation launch is not authoritative')
    job = launch['job']
    require(job['host'] == 'desktop' and job['id'] == CURRENT_JOB
            and job['idempotency_key'] == CURRENT_KEY
            and job['request_digest'] == CURRENT_DIGEST
            and type(job['request_fingerprint']) is int
            and job['request_fingerprint'] == 18253691810297794052
            and job['launch_state'] == 'launched' and job['launch_error'] is None
            and job['execution_mode'] == 'operator' and job['env_keys'] == [],
            'source preparation actual launch identity differs')
    request = runtime['strict_json'](capture_input(CURRENT_REQUEST, CURRENT_REQUEST_PIN))
    require(request == {
        'host': 'desktop', 'executable': str(PYTHON),
        'args': ['-I', '-B', str(CURRENT_AUTHOR), '--self-sha256', CURRENT_AUTHOR_PIN[1],
                 '--configuration', str(CURRENT_CONFIGURATION),
                 '--configuration-sha256', CURRENT_CONFIGURATION_PIN[1]],
        'cwd': str(BASE), 'timeout_seconds': 1260, 'memory_max_bytes': 4294967296,
        'cpu_quota_percent': 200, 'nice': 0, 'idempotency_key': CURRENT_KEY,
    }, 'complete source preparation request differs')
    require(job['executable'] == request['executable'] and job['args'] == request['args']
            and job['cwd'] == request['cwd'], 'actual source request command differs')
    require(authority['job_id'] == CURRENT_JOB and authority['state'] == 'succeeded'
            and authority['exit_code'] == 0 and authority['cancelled'] is False
            and authority['timed_out'] is False and authority['output_complete'] is True
            and authority['output_durable'] is True and authority['terminal_publication_confirmed'] is True,
            'source preparation has no complete successful terminal')
    require(result['status'] == 'READY_COMPLETE_CURRENT_RUNTIME_SOURCE_ONLY'
            and result['data_budget_seconds'] == 1200 and result['failed_evidence_seconds'] == 60
            and 0 < result['elapsed_seconds'] < 1200 and result['failures'] == []
            and result['source'] == str(CURRENT_SOURCE)
            and result['base_head'] == PUBLIC904 and result['base_tree'] == TREE904
            and result['base_parents'] == [PUBLIC73] and result['overlay_tree'] == CURRENT_TREE
            and result['expected_source'] == CURRENT_EXPECTED,
            'complete current source result identity or budget differs')
    for field in ('body_complete', 'complete_git_unchanged', 'complete_source_unchanged',
                  'complete_inputs_unchanged', 'new_source_full_independent_inodes'):
        require(result[field] is True, 'source preparation terminal closure absent: ' + field)
    for field in ('new_commit_created', 'refs_published', 'network_fetch_allowed',
                  'old_source_worktree_accessed', 'old_index_read', 'old_config_read',
                  'native_executed', 'Worker_started', 'external_mcp_qualified',
                  'fresh_build_qualified', 'warm_Rust_qualified', 'whole_source_qualified'):
        require(result[field] is False, 'source preparation scope changed: ' + field)
    require(result['Rust_tests_executed'] == 0 and result['cache_bodies_read'] == 0
            and result['cache_copies_created'] == 0
            and result['source_files'] == CURRENT_EXPECTED['files']
            and result['source_bytes'] == CURRENT_EXPECTED['bytes'], 'source denominator differs')
    expected_commands = [
        '00-complete-object-check', '01-complete-object-bodies',
        '02-complete-public904-tree', '03-initialize-own-index',
        '04-stage-exact-reviewed-overlay', '05-raw-commit', '05-full-index',
        '05-current-tree', '05-exact-delta', '09-head-and-base-tree',
        '10-no-synthetic-shallow', 'after-raw-commit', 'after-full-index',
        'after-current-tree', 'after-exact-delta',
    ]
    require([row['label'] for row in result['commands']] == expected_commands,
            'source preparation command domain differs')
    for command in result['commands']:
        require(command['exit_code'] == 0 and command['product_command'] is False
                and command['failure_evidence_only'] is False
                and not command.get('timed_out', False), 'source preparation command failed')
        runtime['owner_complete'](command['process_ownership'])
    for field in ('cleanup_before_terminal_readback', 'terminal_owner'):
        runtime['owner_complete'](result[field])
    require(result['inputs_before'] == result['inputs_after'], 'source preparation fixed inputs drifted')
    capture_input(CURRENT_AUTHOR, CURRENT_AUTHOR_PIN)
    capture_input(CURRENT_CONFIGURATION, CURRENT_CONFIGURATION_PIN)
    require(result['inputs_after'][str(CURRENT_AUTHOR)]['pin'] == {
        'bytes': CURRENT_AUTHOR_PIN[0], 'sha256': CURRENT_AUTHOR_PIN[1]},
        'actual source author differs from the reviewed source author')
    require(result['inputs_after'][str(CURRENT_CONFIGURATION)]['pin'] == {
        'bytes': CURRENT_CONFIGURATION_PIN[0], 'sha256': CURRENT_CONFIGURATION_PIN[1]},
        'actual source configuration differs')
    for path, row in result['inputs_after'].items():
        require(Path(path).is_absolute() and set(row) == {'pin', 'physical'}
                and set(row['pin']) == {'bytes', 'sha256'}, 'source producer input shape differs')
        raw = capture_input(Path(path), (row['pin']['bytes'], row['pin']['sha256']))
        observed = Path(path).lstat()
        seven = [observed.st_dev, observed.st_ino, observed.st_size, observed.st_mode,
                 observed.st_nlink, observed.st_mtime_ns, observed.st_ctime_ns]
        require(seven == row['physical'], 'source producer physical input changed: ' + path)
    require(result['source_before'] == result['source_after']
            and result['source_directories_before'] == result['source_directories_after'],
            'full source materialization before/after pins differ')
    expected = runtime['strict_json'](capture_input(CURRENT_PREP / 'SOURCE-INPUTS-AFTER.json',
        (result['source_after']['bytes'], result['source_after']['sha256'])))
    before = runtime['strict_json'](capture_input(CURRENT_PREP / 'SOURCE-INPUTS.json',
        (result['source_before']['bytes'], result['source_before']['sha256'])))
    require(expected == before and len(expected) == CURRENT_EXPECTED['files']
            and sum(row['bytes'] for row in expected.values()) == CURRENT_EXPECTED['bytes'],
            'full current source map differs')
    for name, row in expected.items():
        runtime['safe_relative'](name)
        require(set(row) == {'bytes', 'sha256', 'git_blob', 'mode', 'physical'}
                and row['mode'] in ('100644', '100755') and len(row['physical']) == 7
                and runtime['hex_id'](row['sha256'], 64) and runtime['hex_id'](row['git_blob'], 40),
                'current source map row differs: ' + name)
    require(runtime['tree_identity']({n: {**r, 'git_mode': r['mode']}
                                     for n, r in expected.items()}) == CURRENT_TREE,
            'current whole source Git tree differs')
    directories = runtime['strict_json'](capture_input(CURRENT_PREP / 'SOURCE-DIRECTORIES-after.json',
        (result['source_directories_after']['bytes'], result['source_directories_after']['sha256'])))
    before_dirs = runtime['strict_json'](capture_input(CURRENT_PREP / 'SOURCE-DIRECTORIES-before.json',
        (result['source_directories_before']['bytes'], result['source_directories_before']['sha256'])))
    require(directories == before_dirs, 'source materialization directory records differ')
    runtime['REPO'] = CURRENT_SOURCE
    runtime['EXPECTED_FILES'] = CURRENT_EXPECTED['files']
    runtime['EXPECTED_BYTES'] = CURRENT_EXPECTED['bytes']
    report['current_source_preparation'] = {
        'job_id': CURRENT_JOB, 'request_digest': CURRENT_DIGEST,
        'request_fingerprint': job['request_fingerprint'],
        'status': result['status'], 'source': str(CURRENT_SOURCE),
        'base_head': PUBLIC904, 'base_tree': TREE904, 'current_tree': CURRENT_TREE,
        'source_map': result['source_after'], 'source_directories': result['source_directories_after'],
        'source_producer_inputs_rechecked': len(result['inputs_after']),
        'source_scope': 'actual current source-only full-byte preparation; no inherited Rust or native qualification',
        'tuple_state': 'HOLD: both actual public904 declaration bodies are retained',
    }
    report['reused_reader_override_domain'] = {
        'REPO': str(CURRENT_SOURCE), 'EXPECTED_FILES': CURRENT_EXPECTED['files'],
        'EXPECTED_BYTES': CURRENT_EXPECTED['bytes'], 'helper_bodies_unchanged': True,
        'original_v4_MAP_PIN_retained_for_history_only': True,
    }
    return expected, directories


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-sha256',required=True)
    parser.add_argument('--warm-baseline-sha256',required=True)
    args=parser.parse_args()
    require(hex_id(args.self_sha256,64),'expected owner SHA256 required')
    require(hex_id(args.warm_baseline_sha256,64),'actual warm baseline SHA256 required')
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
    report={'schema':'hepta.audit.runtime-current-v6-warm-rust42-component.v1','status':'RUNNING',
            'scope':'CURRENT904_PLUS28_DECLARED_CACHE_WARM_RUST42_COMPONENT; NOT_FRESH_NATIVE_OR_EXTERNAL_MCP',
            'source_tuple_state':'HOLD_PUBLIC904_DECLARATIONS_UNCHANGED',
            'source_overlay_paths':SOURCE_OVERLAY_PATHS,
            'prior_19_component_pass_claimed':False,
            'historical_tool_preflight_is_not_current_source_qualification':True,
            'fresh_build_qualified':False,'warm_inputs_admitted':False,
            'warm_rust_contract_qualified':False,'prior_failures_replaced':False,
             'finite_input_and_tool_seals_unchanged':False,
             'terminal_input_key_domain_equal':False,'terminal_input_values_equal':False,
             'prior_current_v2':{'job_id':'1a25c70ddd1-e37d-2464a',
                 'request_digest':'e3b9d79fe199104100fad151adcf7cd6fa1f1961b7a6efff6d429d116b51d944',
                 'state':'UNKNOWN_FENCED','historical_execution_outcome':'unknown',
                 'current_process_quiescence_verified':False,'business_effects_reverted':False,
                 'original_request_must_not_be_replayed':True,
                 'cache_cleanliness_inherited':False,'current_method_executions':None},
             'prior_current_v2_management_receipts_admitted':False,
             'prior_current_v1':{'job_id':'1a25c6316c6-e37d-245bd',
                 'status':'FAILED_PATH_PYTHON3_ADMISSION','methods_executed':0,
                 'result_sha256':'c9789261f7d374296515b9903107a253abf27cf18d9c947baacf90193d8263ff',
                 'authority_sha256':'81598d694d2be991b90fb84e0da06ea05af8ad9d776d7e755a83fb466617b903',
                 'original_terminal_input_counts':{'before':39,'after':33},
                 'original_terminal_input_gap_rewritten':False},
            'cache_snapshot_is_new_observation_not_timeout_producer_attestation':True,
            'prior_attempt_v4':{'job_id':'1a25ae78951-e37d-230a1',
                'status':'FAILED_TIMEOUT','methods_executed':0,
                'result_sha256':'625a5523425691acf68988ca8507a668da93d54e4369a345cb8be4f6b550374e'},
            'base_head':BASE_HEAD,'base_tree':BASE_TREE,'overlay_tree':OVERLAY_TREE,
            'source':str(REPO),'output':str(OUT),'short_tmp':str(SHORT),
            'qualification_budget_seconds':QUALIFICATION_SECONDS,'failed_evidence_seconds':FAILED_EVIDENCE_SECONDS,
            'planned_distinct_method_ids':list(EXPECTED_IDS),'planned_executions':42,
            'feature_modes':[name for name,_ in FEATURE_MODES],'commands':[],'modes':[],
            'original600_qualified':False,'original_release_qualified':False,
            'whole_repository_suite_qualified':False,'native_source_profile_complete':False,
            'external_mcp_qualified':False,'Worker_started':False,'production_activated':False,
            'new_commit_created':False,'refs_published':False,'future_Hepta_tuple_written':False,
            'selection_not_full_repository_suite':True,'global_zero_skip_claimed':False,
            'prior_attempt':{'job_id':'1a25a760083-e37d-22873','status':'FAILED_OOM_CANCELLED',
                'result_sha256':'7dad6fac7b69a923079821fd336c43cdbd8479092e6fa8cd5e432ce3e0cd2cf2'},
            'prior_attempt_v2':{'job_id':'1a25a95bbb6-e37d-22aa6','authority':'cancelled',
                'exit_code':-9,'timed_out':False,'methods_executed':0,
                'last_result_status':'RUNNING','terminal_source_not_completed':True,
                'last_result_sha256':'d828856a13c8b800e97a53ff78f87589bab3100e2cce64ad5ea94d3df64acc70'},
            'prior_attempt_v3':{'job_id':'1a25ac5de37-e37d-22e64',
                'status':'UNKNOWN_EVIDENCE_LOST','product_outcome':None,
                'observed_test_executions':None,'planned_cargo_jobs':1,
                'launch_sha256':'d1bbf9121aeb360566a9c77f42e3eb355dc9a394ece25149f755fad7d6574c69',
                'unit_reconcile_result_sha256':'39f3feb7102da6a316922dd858a79391d70372b463a564c01122a21054c40c62'},
            'historical_finite_tool_preflight_job':'1a25adf9706-e37d-22fff',
            'source_reconstructed_with_new_physical_identity':True,
            'cargo_build_jobs':1,'prior_cargo_build_jobs':2,
            'memory_resource_profile':'declared-warm-functional-8GiB-v1',
            'declared_memory_max_bytes':8589934592,'original_4GiB_qualified':False,
            'prior_warm_attempt_v3':{'job_id':'1a25b6d386d-e37d-238f1',
                'status':'FAILED_OOM_CANCELLED','methods_executed':0,'timed_out':False,
                'complete_source_after':False,'cache_outputs_reused':False,
                'authority_sha256':PRIOR_WARM_V3_AUTHORITY_PIN[1],
                'kernel_window_sha256':PRIOR_WARM_V3_KERNEL_PIN[1]},
            'failure_evidence_is_best_effort_under_external_kill':True,
            'ordinary_Linux_subprocess_scope_not_security_isolation':True,
            'failures':[]}
    owner=None;owner_ns=None;inputs={};tools_before={};absent_inputs=[];expected=None
    before_files=None;before_directories=None;source_directories_expected=None;failure_at=None;save_number=0;sequence=0
    warm_namespace=None;retained_cache_before=None;warm_prepared=None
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
    def admit_prior_current_v2():
        # These are immutable management observations, not a claim that the
        # retired request never executed or that its earlier effects are known.
        observations=[]
        for name,pinned,reused in PRIOR_CURRENT_V2_RETIREMENTS:
            value=strict_json(read_input(BASE/name,pinned))
            require(value['schema']=='hepta.process-retire-unobserved-result.v1'
                    and value['job_id']=='1a25c70ddd1-e37d-2464a'
                    and value['request_digest']=='e3b9d79fe199104100fad151adcf7cd6fa1f1961b7a6efff6d429d116b51d944'
                    and value['state']=='retired_unobserved'
                    and value['fence_bytes']==823
                    and value['fence_sha256']=='45a52ba893a45116cc963b909c025e3742d403186cbd98b05d295c6ec3735981'
                    and value['future_original_launch_fenced'] is True
                    and value['retirement_publication_confirmed'] is True
                    and value['original_request_must_not_be_replayed'] is True
                    and value['historical_execution_outcome']=='unknown'
                    and value['current_process_quiescence_verified'] is False
                    and value['business_effects_reverted'] is False
                    and value['reused_retirement'] is reused,
                    'prior current-v2 immutable retirement observation differs')
            observations.append(value)
        require(observations[0]['directory_identity']==observations[1]['directory_identity']
                and observations[0]['launch_lock_identity']==observations[1]['launch_lock_identity']
                and observations[0]['created_unix_ms']==observations[1]['created_unix_ms'],
                'prior current-v2 management reconciliation changed its original fence identity')
        for path in (PRIOR_CURRENT_V2_OUT,PRIOR_CURRENT_V2_SHORT):
            require(not path.exists() and not path.is_symlink(),
                    'prior current-v2 workload artifact appeared; observe original history: '+str(path))
        report['prior_current_v2_management_receipts_admitted']=True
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
    env.update(CARGO_HOME=str(CARGO_HOME),CARGO_INCREMENTAL='0',CARGO_BUILD_JOBS='1',
               CARGO_NET_OFFLINE='true',CARGO_TERM_COLOR='never',RUSTUP_AUTO_INSTALL='0',
               PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(SHORT),GIT_OPTIONAL_LOCKS='0',
               GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL='/dev/null',GIT_ATTR_NOSYSTEM='1',LANG='C',LC_ALL='C',NO_COLOR='1')
    env['PATH']=os.pathsep.join([str(HISTORICAL_FENCE_PYTHON.parent),str(CARGO_HOME/'bin'),str(CARGO.parent),
                               '/usr/local/sbin','/usr/local/bin','/usr/sbin','/usr/bin','/sbin','/bin'])
    report['environment']={'cleared_keys':sorted(cleared),'selected_environment':{
        key:env[key] for key in ('PATH','CARGO_HOME','CARGO_INCREMENTAL','CARGO_BUILD_JOBS',
        'CARGO_NET_OFFLINE','RUSTUP_AUTO_INSTALL','TMPDIR','GIT_NO_LAZY_FETCH','GIT_OPTIONAL_LOCKS')},
        'environment_scope':'finite actual ELF/tool/config captures; not a full OS/toolchain/registry inventory',
        'fresh_empty_target_subdirectory_for_each_feature_mode':False,
        'independently_prepared_cache_copy_for_each_feature_mode':True,
        'dependency_installation':False}
    def run(label,argv,*,target=None,cap=None,product=False,deadline=None,evidence=False):
        nonlocal sequence
        require(owner is not None and owner_ns is not None and not owner.hold,'process owner unavailable')
        require(not evidence or (not product and label.startswith('after-')
                and str(argv[0])=='/usr/bin/git'),'failure evidence command scope differs')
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
            if evidence and failure_at is not None:
                owner_evidence_complete(row['process_ownership'])
                row['status']='EVIDENCE_READ_AFTER_FAILURE'
            else:
                owner_complete(row['process_ownership']);row['status']='PASSED'
            check_time(end)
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
    def git(label,*arguments,deadline=None,evidence=False):
        raw,_,_=run(label,['/usr/bin/git','--no-replace-objects','-C',REPO,*arguments],
                    deadline=deadline,cap=60,evidence=evidence)
        return raw
    def git_identity(label,deadline,*,evidence=False):
        raw=git(label+'-raw-commit','cat-file','commit','HEAD',deadline=deadline,evidence=evidence)
        require(commit_identity(raw)=={'commit':BASE_HEAD,'tree':BASE_TREE,'parents':BASE_PARENTS},
                'retained raw commit identity changed')
        head=git(label+'-head','rev-parse','HEAD','HEAD^{tree}',deadline=deadline,evidence=evidence)
        require(head.decode().splitlines()==[BASE_HEAD,BASE_TREE],'HEAD/tree changed')
        staged=git(label+'-staged','ls-files','--stage','-z',deadline=deadline,evidence=evidence)
        require(stage_rows(staged)=={name:{key:row[key] for key in ('mode','git_blob')}
                                   for name,row in expected.items()},'complete staged domain changed')
        changed=git(label+'-delta','diff','--cached','--name-only','-z',BASE_HEAD,deadline=deadline,evidence=evidence)
        require(sorted(x.decode() for x in changed.split(b'\0') if x)==SOURCE_OVERLAY_PATHS,
                'staged delta is not exactly the 28 fixed current paths')
        # Physical index refresh is normal Git behavior. Complete staged content is binding.
        index,_=read_regular(REPO/'.git/index',deadline=deadline)
        return {'raw_commit':digest_bytes(raw),'head':digest_bytes(head),
                'staged':digest_bytes(staged),'staged_delta':digest_bytes(changed),
                'raw_index_observation_only':index}
    def pinned_warm_json(path,pin,maximum):
        require(type(pin) is dict and set(pin)=={'bytes','sha256'}
                and type(pin['bytes']) is int and 0<pin['bytes']<=maximum
                and hex_id(pin['sha256'],64),'warm data pin is invalid')
        return strict_json(read_input(path,(pin['bytes'],pin['sha256'])))
    def admit_unknown_fence():
        record=pinned_warm_json(FENCE_RESULT,FENCE_RESULT_PIN,16384)
        authority=pinned_warm_json(FENCE_AUTHORITY,FENCE_AUTHORITY_PIN,16384)
        launch=pinned_warm_json(FENCE_LAUNCH,FENCE_LAUNCH_PIN,16384)
        require(launch['audit_recorded'] is True and launch['reused'] is False
                and launch['local_record_pending'] is False
                and launch['launch']['ok'] is True and launch['launch']['backend']=='systemd',
                'actual data fence launch was not confirmed')
        actual=launch['job']
        require(actual['id']=='1a25b6949d5-e37d-23887'
                and actual['request_digest']=='ae6ec73755612a0602a23bcb9175ef665dc4d35c959ed21360d1024ef95d98e3'
                and actual['host']=='desktop' and actual['execution_mode']=='operator'
                and actual['launch_state']=='launched' and actual['launch_error'] is None
                and actual['idempotency_key']=='hia-audit-96e358-warm-v2-unknown-atomic-output-fence-v1'
                and actual['executable']==str(HISTORICAL_FENCE_PYTHON) and actual['cwd']==str(BASE)
                and actual['env_keys']==['PYTHONDONTWRITEBYTECODE']
                and actual['args']==['-I','-B',str(FENCE_SCRIPT),'--self-sha256',FENCE_SCRIPT_PIN[1]]
                and type(actual['request_fingerprint']) is int
                and actual['request_fingerprint']==12569202650507192838
                and actual['unit']==launch['launch']['unit']=='hepta-runtime-job-'+actual['id'],
                'fixed fence request identity differs')
        require(authority['job_id']==actual['id'] and authority['state']=='succeeded'
                and authority['exit_code']==0 and authority['cancelled'] is False
                and authority['timed_out'] is False and authority['output_complete'] is True
                and authority['output_durable'] is True and authority['terminal_publication_confirmed'] is True,
                'actual data fence is not a complete successful terminal')
        require(record['schema']=='hepta.audit.runtime19-unknown-launch-fence.v1'
                and record['status']=='FENCED_UNKNOWN' and not record['failures']
                and 0<=record['elapsed_seconds']<30
                and record['historical_outcome']=='UNKNOWN'
                and record['historical_job_id']=='1a25b600053-e37d-237aa'
                and record['historical_request_digest']=='2ae3f1b59399e1a363d6efb0d2d0545d66a66d763ee1bb086baadcaf343deb1e'
                and record['original_launch_sha256']=='f22c798a4073bc633c598bc3ab912b4b84a6a46be2c383c64199de31479a71aa'
                and record['owner']==str(FENCE_OLD_OWNER)
                and record['owner_pin']==dict(zip(('bytes','sha256'),FENCE_OLD_OWNER_PIN))
                and record['fenced_output']==str(FENCE_DIRECTORY) and record['marker']==str(FENCE_MARKER)
                and record['startup_block_sha256']=='ebae4a8855cc8e8f01942bab30d7fff2c0974e1d1bf66af740b242057bdc0efe'
                and record['owner_before']==record['owner_after']
                and record['self_before']==record['self_after'],
                'data fence does not bind the exact unknown owner/output')
        for field in ('old_source_or_cache_written','old_owner_changed','prior_launch_replayed',
                      'prior_outcome_resolved','product_execution_requested','qualified'):
            require(record[field] is False,'data fence cannot grant product authority: '+field)
        fields=('dev','ino','mode','uid','gid','nlink','size','mtime_ns','ctime_ns')
        for path,pin,expected_physical in (
                (FENCE_OLD_OWNER,FENCE_OLD_OWNER_PIN,record['owner_after']),
                (FENCE_SCRIPT,FENCE_SCRIPT_PIN,record['self_after'])):
            read_input(path,pin)
            require(inputs[str(path)]['physical']==[expected_physical[k] for k in fields],
                    'complete fenced owner or data script physical identity changed')
        marker=pinned_warm_json(FENCE_MARKER,record['marker_pin'],16384)
        require(inputs[str(FENCE_MARKER)]['physical']==[record['marker_identity'][k] for k in fields]
                and marker['schema']=='hepta.audit.runtime19-fenced-unknown-marker.v1'
                and marker['state']=='FENCED_UNKNOWN' and marker['historical_outcome']=='UNKNOWN'
                and marker['job_id']==record['historical_job_id']
                and marker['request_digest']==record['historical_request_digest']
                and marker['owner_sha256']==FENCE_OLD_OWNER_PIN[1]
                and marker['original_launch_sha256']==record['original_launch_sha256']
                and marker['not_a_product_terminal'] is True and marker['qualified'] is False,
                'unknown marker changed or promoted a historical result')
        fd=os.open(FENCE_DIRECTORY,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            before=os.fstat(fd)
            require(stat.S_IMODE(before.st_mode)==0o700 and before.st_uid==os.geteuid()
                    and {k:getattr(before,'st_'+k) for k in fields}==record['directory_identity']
                    and set(os.listdir(fd))=={'FENCED_UNKNOWN.json'},'atomic output reservation changed')
            require(stamp(before)==stamp(os.fstat(fd))==stamp(FENCE_DIRECTORY.lstat()),
                    'reserved output path rebound')
        finally:os.close(fd)
        check_time(active_deadline())
        report['prior_warm_attempt_v2']={'job_id':record['historical_job_id'],
            'status':'UNKNOWN_FENCED','product_outcome':None,'observed_test_executions':None,
            'original_launch_sha256':record['original_launch_sha256'],
            'fence_job_id':actual['id'],'fence_result_pin':FENCE_RESULT_PIN,
            'late_frozen_owner_blocked_before_Cargo':True,'historical_unknown_not_resolved':True}
    def admit_warm_inputs():
        nonlocal warm_namespace,retained_cache_before,warm_prepared
        raw=read_input(WARM_BASELINE)
        require(len(raw)<=65536 and hashlib.sha256(raw).hexdigest()==args.warm_baseline_sha256,
                'actual externally pinned warm baseline differs')
        baseline=strict_json(raw)
        require(type(baseline) is dict and set(baseline)=={
            'schema','state','preparation_result','preparation_authority','preparation_launch',
            'preparation_job_id','preparation_request_digest','preparation_request_fingerprint',
            'source_map_sha256','source_preparation_job_id','source_overlay_tree',
            'prior_v4_result_sha256','warm_only','fresh_qualification_transferred'},
            'current warm baseline field domain differs')
        require(baseline['schema']=='hepta.audit.runtime-current21-complete-warm-input-baseline.v1'
                and baseline['state']=='FROZEN'
                and baseline['warm_only'] is True and baseline['fresh_qualification_transferred'] is False
                and baseline['source_map_sha256']==MAP_PIN[1]
                and baseline['source_preparation_job_id']==CURRENT_JOB
                and baseline['source_overlay_tree']==OVERLAY_TREE
                and baseline['prior_v4_result_sha256']==report['prior_attempt_v4']['result_sha256']
                and type(baseline['preparation_job_id']) is str and baseline['preparation_job_id']
                and hex_id(baseline['preparation_request_digest'],64)
                and type(baseline['preparation_request_fingerprint']) is int
                and 0<=baseline['preparation_request_fingerprint']<2**64,
                'current warm baseline scope differs')
        request=strict_json(read_input(CURRENT_CACHE_REQUEST,CURRENT_CACHE_REQUEST_PIN))
        read_input(CURRENT_CACHE_AUTHOR,CURRENT_CACHE_AUTHOR_PIN)
        require(request['idempotency_key']=='hia-96e358-runtime-current-v6-warm-cache-preparation-v1'
                and request['timeout_seconds']==3900 and request['memory_max_bytes']==4294967296
                and request['cpu_quota_percent']==200 and request['nice']==0
                and request['executable']==str(PYTHON) and request['cwd']==str(BASE),
                'fixed current cache data profile differs')
        launch=pinned_warm_json(WARM_LAUNCH,baseline['preparation_launch'],1048576)
        launched=launch['job']
        require(launch['audit_recorded'] is True and launch['reused'] is False
                and launch['local_record_pending'] is False
                and launch['launch']['ok'] is True and launch['launch']['backend']=='systemd'
                and launched['id']==baseline['preparation_job_id']
                and launched['request_digest']==baseline['preparation_request_digest']
                and launched['host']==request['host']=='desktop'
                and launched['execution_mode']=='operator' and launched['launch_state']=='launched'
                and launched['launch_error'] is None
                and launched['idempotency_key']==request['idempotency_key']
                and launched['executable']==request['executable'] and launched['cwd']==request['cwd']
                and launched['env_keys']==[] and launched['args']==request['args']
                and type(launched['request_fingerprint']) is int
                and launched['request_fingerprint']==baseline['preparation_request_fingerprint'],
                'actual fixed current warm preparation launch receipt differs')
        require(launched['unit']==launch['launch']['unit']=='hepta-runtime-job-'+launched['id'],
                'warm preparation unit identity differs')
        authority=pinned_warm_json(WARM_AUTHORITY,baseline['preparation_authority'],1048576)
        require(authority['job_id']==baseline['preparation_job_id']
                and authority['state']=='succeeded' and authority['exit_code']==0
                and authority['cancelled'] is False and authority['timed_out'] is False
                and authority['output_complete'] is True and authority['output_durable'] is True
                and authority['terminal_publication_confirmed'] is True,
                'warm preparation is not an authoritative successful terminal')
        warm_prepared=pinned_warm_json(WARM_PREP/'RESULT.json',baseline['preparation_result'],1048576)
        require(warm_prepared['schema']=='hepta.audit.runtime-current21-warm-cache-preparation.v1'
                and warm_prepared['status']=='READY_COMPLETE_DECLARED_WARM_CACHE_INPUTS_ONLY'
                and warm_prepared['scope']=='COMPLETE_CURRENT_SOURCE_AND_HISTORICAL_RETAINED_CACHE_DATA_ONLY'
                and warm_prepared['output']==str(WARM_PREP)
                and warm_prepared['retained_cache']==str(RETAINED_CACHE)
                and warm_prepared['source']==str(REPO)
                and warm_prepared['data_budget_seconds']==3600
                and warm_prepared['failed_evidence_seconds']==300
                and 0<=warm_prepared['elapsed_seconds']<3600 and not warm_prepared['failures']
                and warm_prepared['first_failure_after_seconds'] is None,
                'current warm preparation was not successful in its fixed data budget')
        for name in ('retained_cache_unchanged','cache_copies_unchanged','complete_source_unchanged',
                     'copies_use_new_independent_inodes','mtime_preserved_on_new_copies',
                     'copies_created_without_product_execution','prior_cache_not_retrospectively_authenticated_at_timeout',
                     'input_cache_snapshot_is_new_observation'):
            require(warm_prepared[name] is True,'warm preparation closure absent: '+name)
        for name in ('old_cache_written','source_qualification_inherited','fresh_build_qualified',
                     'warm_rust_contract_qualified','native_or_external_mcp_qualified','Worker_started',
                     'new_commit_or_Hepta_tuple_created','prior_19_methods_passed_by_current_21',
                     'source_copied_by_this_cache_preparer','prior_data_incomplete_outputs_reused',
                     'prior_warm_v3_cache_copies_reused'):
            require(warm_prepared[name] is False,'warm data preparation claimed product effects: '+name)
        require(warm_prepared['rust_contract_executions']==0
                and warm_prepared['prior_v4_product_status']=='FAILED_TIMEOUT'
                and warm_prepared['prior_v4_methods_executed']==0
                and warm_prepared['prior_v4_job_id']==report['prior_attempt_v4']['job_id']
                and warm_prepared['complete_source_files']==EXPECTED_FILES
                and warm_prepared['complete_source_bytes']==EXPECTED_BYTES
                and warm_prepared['future_component_unique_methods']==21
                and warm_prepared['future_component_executions']==42
                and warm_prepared['future_component_cargo_jobs']==1
                and warm_prepared['future_component_memory_max_bytes']==8589934592
                and warm_prepared['future_component_qualification_seconds']==1800
                and warm_prepared['future_component_failure_evidence_seconds']==300,
                'current warm preparation source or future component domain differs')
        require(warm_prepared['source_before']==warm_prepared['source_after']==
                {'bytes':MAP_PIN[0],'sha256':MAP_PIN[1]}
                and warm_prepared['source_directories_before']==warm_prepared['source_directories_after']
                and warm_prepared['inputs_before']==warm_prepared['inputs_after'],
                'warm preparation complete input seals differ')
        current=warm_prepared['current_source_preparation']
        require(current['job_id']==CURRENT_JOB and current['request_digest']==CURRENT_DIGEST
                and current['base_head']==BASE_HEAD and current['base_tree']==BASE_TREE
                and current['current_tree']==OVERLAY_TREE and current['source']==str(REPO)
                and current['source_map']=={'bytes':MAP_PIN[0],'sha256':MAP_PIN[1]}
                and current['tuple_state']=='HOLD: both actual public904 declaration bodies are retained',
                'warm preparation used a different actual current source')
        owner_complete(warm_prepared['cleanup_before_source_readback'])
        owner_complete(warm_prepared['terminal_process_ownership'])
        for path,record in warm_prepared['inputs_after'].items():
            read_input(Path(path),(record['bytes'],record['sha256']))
            require(inputs[path]==record,'closed cache preparation input drifted: '+path)
        helper_raw=read_input(WARM_HELPER,WARM_HELPER_PIN)
        warm_namespace={'__name__':'fixed_complete_warm_cache_reader','__file__':str(WARM_HELPER)}
        exec(compile(helper_raw,str(WARM_HELPER),'exec',dont_inherit=True),warm_namespace)
        retained=pinned_warm_json(WARM_PREP/'RETAINED-CACHE-before.json',
                                  warm_prepared['retained_cache_before'],128*1024*1024)
        require(warm_prepared['retained_cache_before']==warm_prepared['retained_cache_after'],
                'retained cache preparation snapshots differ')
        retained_cache_before=warm_namespace['capture'](RETAINED_CACHE,qualification_deadline)
        require(retained_cache_before==retained,'complete retained cache changed since preparation')
        require(set(warm_prepared['copies'])=={mode for mode,_ in FEATURE_MODES},
                'warm copy feature domain differs')
        copies=[];observations={}
        for mode,_ in FEATURE_MODES:
            row=warm_prepared['copies'][mode]
            target=WARM_PREP/'targets'/mode
            require(set(row)=={'path','snapshot','terminal_snapshot'} and row['path']==str(target)
                    and row['snapshot']==row['terminal_snapshot'],'warm target binding differs')
            expected_cache=pinned_warm_json(WARM_PREP/('CACHE-COPY-'+mode+'.json'),
                                           row['snapshot'],128*1024*1024)
            actual=warm_namespace['capture'](target,qualification_deadline)
            require(actual==expected_cache,'complete prepared target changed before warm component')
            observations[mode]={'target':str(target),'initial_snapshot':json_file(
                OUT/('WARM-CACHE-'+mode+'-before.json'),actual)}
            copies.append(actual)
        warm_namespace['require_independent_copies'](retained_cache_before,copies)
        report['warm_cache_input_baseline_sha256']=args.warm_baseline_sha256
        report['warm_cache_preparation_job_id']=baseline['preparation_job_id']
        report['warm_cache_preparation_request_digest']=baseline['preparation_request_digest']
        report['retained_cache_before']=json_file(OUT/'RETAINED-CACHE-before.json',retained_cache_before)
        report['prepared_cache_targets']=observations
        report['warm_inputs_admitted']=True
    try:
        require(Path(sys.executable)==PYTHON,'wrong private Python executable')
        own=read_input(Path(__file__).resolve(strict=True))
        require(digest_bytes(own)['sha256']==args.self_sha256,'reviewed owner body changed')
        owner_raw=read_input(OWNER,OWNER_PIN)
        owner_ns={'__name__':'runtime_mcp_contract_component_process_owner','__file__':str(OWNER)}
        exec(compile(owner_raw,str(OWNER),'exec',dont_inherit=True),owner_ns)
        owner=owner_ns['WorkflowProcessOwner']()
        admit_prior_current_v2()
        preflight=strict_json(read_input(PREFLIGHT_RESULT,PREFLIGHT_PIN))
        require(preflight['schema']=='hepta.audit.runtime-typed-v3-rust-input-preflight.v4'
                and preflight['status']=='READY_COMPLETE_INPUT_PREFLIGHT_ONLY'
                and preflight['source']==str(HISTORICAL_REPO) and preflight['base_head']==HISTORICAL_BASE_HEAD
                and preflight['base_tree']==HISTORICAL_BASE_TREE and preflight['overlay_tree']==HISTORICAL_OVERLAY_TREE
                and preflight['original_v3_historical_outcome']=='UNKNOWN_EVIDENCE_LOST'
                and preflight['qualification_budget_seconds']==600
                and preflight['failed_evidence_seconds']==60 and preflight['elapsed_seconds']<600
                and preflight['complete_input_preflight_achieved']
                and preflight['complete_source_unchanged']
                and preflight['finite_input_and_tool_seals_unchanged'] and not preflight['failures'],
                'complete independent input preflight is absent or inconsistent')
        require(preflight['rust_contract_executions']==preflight['compiled_test_binaries']==
                preflight['planned_executions']==0 and preflight['modes']==[],
                'input preflight cannot replace product qualification')
        require(preflight['source_before']==preflight['source_after']==
                {'bytes':HISTORICAL_MAP_PIN[0],'sha256':HISTORICAL_MAP_PIN[1]}
                and preflight['source_directories_before']==preflight['source_directories_after']
                and preflight['inputs_before']==preflight['inputs_after']
                and preflight['tools_before']==preflight['tools_after'],
                'complete preflight source or finite inputs changed')
        require(len(preflight['commands'])==13,'complete preflight command domain differs')
        for command in preflight['commands']:
            require(command['status']=='PASSED' and command['exit_code']==0
                    and command['product_command'] is False,'preflight command did not complete')
            owner_complete(command['process_ownership'])
        for field in ('cleanup_before_source_readback','cleanup_after_git_before_source',
                      'terminal_process_ownership'):owner_complete(preflight[field])
        require(not (BASE/'runtime-mcp-typed-v3-contract-rust-v3').exists(),
                'original unknown output appeared; reconcile existing attempt first')
        unit_raw,_,_=run('original-v3-unit-state',['/usr/bin/systemctl','--user','show',
            'hepta-runtime-job-1a25ac5de37-e37d-22e64','--no-pager',
            '--property=LoadState,ActiveState,SubState,MainPID,ControlGroup,InvocationID'],cap=15)
        unit_state=dict(line.split('=',1) for line in unit_raw.decode().splitlines() if '=' in line)
        require(unit_state==preflight['original_v3_current_unit_state']=={
                'LoadState':'not-found','ActiveState':'inactive','SubState':'dead',
                'MainPID':'0','ControlGroup':'','InvocationID':''},
                'original unknown attempt has a current unit; do not run concurrently')
        report['original_v3_current_unit_state']=unit_state
        report['historical_tool_preflight_reference']=dict(zip(('bytes','sha256'),PREFLIGHT_PIN))
        current_configuration=strict_json(read_input(CURRENT_SOURCE_RECEIPTS,CURRENT_SOURCE_RECEIPTS_PIN))
        expected,source_directories_expected=admit_current_source(
            globals(),read_input,current_configuration,report)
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
        require(before_directories==source_directories_expected,
                'actual materialized source directory identities changed')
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
        require(tools_before==preflight['tools_before'],
                'finite actual tool bytes or physical identity changed since independent preflight')
        require(inputs[str(OWNER)]==preflight['inputs_before'][str(OWNER)],
                'retained process owner changed since independent preflight')
        admit_unknown_fence()
        admit_warm_inputs()
        prior_warm=strict_json(read_input(PRIOR_WARM_V3_AUTHORITY,PRIOR_WARM_V3_AUTHORITY_PIN))
        read_input(PRIOR_WARM_V3_KERNEL,PRIOR_WARM_V3_KERNEL_PIN)
        require(prior_warm['job_id']=='1a25b6d386d-e37d-238f1' and prior_warm['state']=='cancelled'
                and prior_warm['exit_code']==-9 and prior_warm['timed_out'] is False
                and prior_warm['output_complete'] is True and prior_warm['output_durable'] is True
                and prior_warm['terminal_publication_confirmed'] is True,'prior warm-v3 authority differs')
        report['resource_profile_before_products']=observe_explicit_resource_profile(
            qualification_deadline,require_headroom=True)
        for mode,flag in FEATURE_MODES:
            target=WARM_PREP/'targets'/mode
            row={'mode':mode,'feature_flag':flag,'status':'RUNNING','selected_expected':21}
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
        report['rust_contract_executions']=42;report['distinct_method_ids']=21
        report['selected_skips']=0
    except BaseException as error:
        fail(error,'qualification')
    finally:
        def evidence_owner(value):
            if failure_at is None:owner_complete(value)
            else:owner_evidence_complete(value)
        def cleanup_before():
            require(owner is not None,'process owner was not admitted')
            report['cleanup_before_source_readback']=owner.finish()
            evidence_owner(report['cleanup_before_source_readback'])
        def git_after():
            check_time(active_deadline())
            require(expected is not None and before_files is not None,
                    'initial complete source capture was not achieved')
            report['git_after']=git_identity('after',active_deadline(),evidence=True)
            for key in ('raw_commit','head','staged','staged_delta'):
                require(report['git_after'][key]==report['git_before'][key],'terminal Git semantic identity changed')
        def cleanup_after_git():
            require(owner is not None,'process owner was not admitted')
            report['cleanup_after_git_before_source']=owner.finish()
            evidence_owner(report['cleanup_after_git_before_source'])
        def source_after():
            check_time(active_deadline())
            require(expected is not None and before_files is not None,
                    'initial complete source capture was not achieved')
            after_files,after_directories=source_files(expected,active_deadline())
            report['source_after']=json_file(OUT/'SOURCE-after.json',after_files)
            report['source_directories_after']=json_file(OUT/'SOURCE-DIRECTORIES-after.json',after_directories)
            require(before_files==after_files and before_directories==after_directories,
                    'complete source bytes/modes/physical/directory state changed')
            report['complete_source_unchanged']=True
        def inputs_after():
            # All late metadata/fence admissions must precede this final snapshot.
            before_inputs=dict(inputs);after_inputs={}
            report['inputs_before']=before_inputs;report['inputs_after']=after_inputs
            for path,before in before_inputs.items():
                after,_=read_regular(Path(path),deadline=active_deadline(),expected_size=before['bytes'])
                after_inputs[path]=after;require(after==before,'input bytes/physical changed: '+path)
            require(set(inputs)==set(before_inputs)==set(after_inputs),
                    'terminal complete input key domain differs')
            require(inputs==before_inputs==after_inputs,'terminal complete input values differ')
            report['terminal_input_key_domain_equal']=True
            report['terminal_input_values_equal']=True
        def tools_after():
            after_tools={}
            for path,before in tools_before.items():
                after=tool_file(Path(path),active_deadline())
                after_tools[path]=after;require(after==before,'tool ELF/physical changed: '+path)
            for path in absent_inputs:require(not Path(path).exists() and not Path(path).is_symlink(),
                                             'absent configuration appeared: '+path)
            report['tools_before']=tools_before;report['tools_after']=after_tools
            report['absent_tool_configuration_paths']=absent_inputs
        def retained_cache_after():
            require(warm_namespace is not None and retained_cache_before is not None,
                    'complete declared cache input was not admitted')
            actual=warm_namespace['capture'](RETAINED_CACHE,active_deadline())
            report['retained_cache_after']=json_file(OUT/'RETAINED-CACHE-after.json',actual)
            require(actual==retained_cache_before,
                    'declared retained cache changed; absolute cached paths are not writable inputs')
            report['retained_cache_unchanged']=True
            # Copied targets are mutable build outputs. Capture them completely,
            # but do not compare their new bytes with their initial cache inputs.
            after={}
            for mode,_ in FEATURE_MODES:
                target=WARM_PREP/'targets'/mode
                observed=warm_namespace['capture'](target,active_deadline())
                after[mode]={'target':str(target),'snapshot':json_file(
                    OUT/('WARM-CACHE-'+mode+'-after.json'),observed)}
            report['mutable_cache_outputs_after']=after
        def terminal_owner():
            require(owner is not None,'process owner was not admitted')
            report['terminal_process_ownership']=owner.finish()
            evidence_owner(report['terminal_process_ownership'])
        def resource_profile_after():
            report['resource_profile_after']=observe_explicit_resource_profile(
                active_deadline(),require_headroom=False)
        def finite_seals_after():
            require(report.get('terminal_input_key_domain_equal') is True
                    and report.get('terminal_input_values_equal') is True,
                    'terminal complete input seals were not achieved')
            before=report['inputs_before'];after=report['inputs_after']
            require(set(inputs)==set(before)==set(after) and inputs==before==after,
                    'input domain or values changed after the final input snapshot')
            require('tools_before' in report and 'tools_after' in report
                    and tools_before==report['tools_before']==report['tools_after'],
                    'terminal complete finite tool seals were not achieved')
            report['finite_input_and_tool_seals_unchanged']=True
        run_evidence_stages((
            ('cleanup before source reread',cleanup_before),
            ('terminal Git readback',git_after),
            ('cleanup after Git before source',cleanup_after_git),
            ('terminal complete source readback',source_after),
            ('terminal tool readback',tools_after),
            ('complete declared cache readback',retained_cache_after),
            ('terminal unknown-launch fence readback',admit_unknown_fence),
            ('terminal prior current-v2 retirement and artifact readback',admit_prior_current_v2),
            ('terminal declared resource profile readback',resource_profile_after),
            ('terminal process ownership',terminal_owner),
            ('terminal complete input readback',inputs_after),
            ('terminal complete finite input/tool seals',finite_seals_after),
        ),fail)
        if failure_at is None:
            try:check_time(qualification_deadline)
            except BaseException as error:fail(error,'qualification deadline')
        report['status']='PASSED_WARM_RUST_CONTRACT_COMPONENT_ONLY' if not report['failures'] else 'FAILED'
        report['warm_rust_contract_qualified']=not report['failures']
        report['elapsed_seconds']=time.monotonic()-started
        report['first_failure_after_seconds']=None if failure_at is None else failure_at-started
        report['failure_evidence_cannot_grant_qualification']=True
        save()
    print(json.dumps({'status':report['status'],'elapsed_seconds':report['elapsed_seconds'],
                      'result':str(OUT/'RESULT.json')},sort_keys=True),flush=True)
    return 0 if report['status']=='PASSED_WARM_RUST_CONTRACT_COMPONENT_ONLY' else 1

if __name__=='__main__':
    raise SystemExit(main())
