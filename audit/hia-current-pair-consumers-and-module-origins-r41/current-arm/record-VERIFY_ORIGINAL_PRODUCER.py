import hashlib, importlib.util, json, os, pathlib, stat, sys, time, zipfile
sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parent
START = time.monotonic()
CORE = '69ba20ce81f3145cccdcd785db3cbc18cae9a64c'
RUNTIME = '775fe613f04bc41fe3371b70491508762ef4993c'
SOURCE = ROOT / 'metadata-reader-source'
BUNDLE = ROOT / 'subjects-artifact'

def sha(b):
    return hashlib.sha256(b).hexdigest()

def git_hash(kind, b):
    return hashlib.sha1(kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()

def wire(x):
    return (json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)+'\n').encode()

def pin(b):
    return {'bytes': len(b), 'sha256': sha(b), 'git_blob': git_hash('blob', b)}

def create(p, b):
    p.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(p, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(b)

def snapshot(paths):
    result = {}
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    for p in sorted(paths):
        first = p.lstat()
        assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1
        b = p.read_bytes()
        before = {k: getattr(first, k) for k in fields}
        assert before == {k: getattr(p.lstat(), k) for k in fields}
        result[str(p)] = {**pin(b), 'native9': before}
    return result

def tree(rows):
    top = {}
    for name, row in rows.items():
        node = top
        parts = name.split('/')
        assert all(p not in ('', '..', '.') for p in parts)
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['mode'], row['git_blob'])
    def visit(node):
        raw = b''
        for name, item in sorted(node.items(), key=lambda pair:(pair[0]+('/' if isinstance(pair[1],dict) else '')).encode()):
            mode, oid = ('40000', visit(item)) if isinstance(item, dict) else item
            raw += mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(oid)
        return git_hash('tree', raw)
    return visit(top)

artifact = ROOT / 'HIA_Core69_Runtime775_ARM_Subjects.zip'
diagnostic = ROOT / 'HIA_Core69_Runtime775_ARM_Producer_Originals.zip'
assert sha(artifact.read_bytes()) == '3939a9535e3804c84b403a4bf63f70dcb57a8f6f442dd760c19aececbcd2b2cb'
assert sha(diagnostic.read_bytes()) == '9264255327c8480f09211ec664783ee33843a745766031c9b145cdb6ce3b728b'
assert not BUNDLE.exists() and not SOURCE.exists()
BUNDLE.mkdir(mode=0o700)
with zipfile.ZipFile(artifact) as z:
    assert len(z.infolist()) == 558
    for info in z.infolist():
        rel = pathlib.PurePosixPath(info.filename)
        assert not rel.is_absolute() and '..' not in rel.parts and not info.is_dir()
        create(BUNDLE / rel, z.read(info))

qualifier = (ROOT/'source/hia_arm64_github_qualification.py').read_bytes()
assert git_hash('blob', qualifier) == '7f87944b645b33b797e088c88a52b4aa001abd15'
create(SOURCE/'tests/hia_arm64_github_qualification.py', qualifier)
generation = pathlib.Path('/tmp/hia-core69-582306-generation-success-a79e-r1')
with zipfile.ZipFile(generation/'originals/source-pair-generation/PUBLICATION_PAYLOAD.zip') as z:
    pair = z.read('payload/config/hia-source-pair.json')
assert git_hash('blob', pair) == '2f94a747053d810b64f374e477d4a7b531ecdab1'
create(SOURCE/'config/hia-source-pair.json', pair)
paths = [p for root in (BUNDLE,SOURCE) for p in root.rglob('*') if p.is_file()] + [artifact,diagnostic]
before = snapshot(paths)
spec = importlib.util.spec_from_file_location('actual_775_original_metadata_qualification', SOURCE/'tests/hia_arm64_github_qualification.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
assert module.HEPTA_SOURCE == CORE
identity = {'hepta_commit':CORE, 'repository':'TrillionniumFoundation/hepta-runtime', 'run_attempt':'1', 'run_id':'53205142370', 'runtime_commit':RUNTIME}
transfer_raw = (BUNDLE/'transfer.json').read_bytes()
transfer = module.admit_transfer(BUNDLE, sha(transfer_raw), identity)
assert transfer['scope']['target_native_calls'] == 0
assert transfer['scope']['target_execution_qualified'] is False

core_original = json.loads((generation/'originals/source-pair-generation/CORE_BEFORE.json').read_bytes())
core_rows = {p:{'mode':r['mode'], 'size':r['bytes'], 'sha256':r['sha256'], 'git_blob':r['actual_git_blob']} for p,r in core_original.items()}
runtime_original = json.loads((generation/'CHILD_SOURCE_ROWS.json').read_bytes())
runtime_rows = {r['path']:{'mode':r['mode'], 'size':r['bytes'], 'sha256':r['sha256'], 'git_blob':r['git_blob']} for r in runtime_original}
assert json.loads((BUNDLE/'subjects/source-manifest.json').read_bytes()) == core_rows
for key, rows, count, size, root in [
    ('hepta',core_rows,7453,301482624,'33398686d46206fbc5cc370a81c83d6d8c8acfc0'),
    ('runtime',runtime_rows,12530,496460291,'e679f68dceeaafaeb521198e8e3fa5a966297d2f')]:
    rec = transfer['source_pair']['sources'][key]
    assert len(rows) == rec['files'] == count
    assert sum(r['size'] for r in rows.values()) == rec['bytes'] == size
    assert sha(wire(rows)) == rec['manifest_sha256']
    assert tree(rows) == rec['tree'] == root
assert core_rows['docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json']['sha256'] == runtime_rows['src/mcp/hia_tool_catalog.json']['sha256'] == transfer['source_pair']['catalog_sha256']

counts, copied = [], []
with zipfile.ZipFile(diagnostic) as dz:
    for p in sorted((BUNDLE/'producer-originals').rglob('*')):
        if p.is_file():
            name = str(p.relative_to(BUNDLE/'producer-originals'))
            raw = p.read_bytes()
            assert raw == dz.read('hia-arm-owner-diagnostics/targets/'+name)
            copied.append({'path':name, **pin(raw)})
    assert (BUNDLE/'producer-report.json').read_bytes() == dz.read('hia-arm-export/report.json') == dz.read('hia-arm-owner-diagnostics/report.json')
    assert (BUNDLE/'cold-report.json').read_bytes() == dz.read('hia-arm-linux-evidence/cold.json')
    for label, target in [('macos','arm64-apple-macos13'),('android','aarch64-linux-android')]:
        d = BUNDLE/'producer-originals'/label
        terminals = json.loads((d/'original-owner-inventory/terminals.json').read_bytes())
        capture = json.loads((d/'capture.json').read_bytes())
        lanes = []
        for i in range(3):
            lane = json.loads((d/f'lane-{i}/capture.json').read_bytes())
            lanes.append({'lane':i,'calls':len(lane['calls']),'terminal_owners':sum(t['controller_lane']==i for t in terminals),'subjects':len(lane['subjects']),'business_workers':len(lane['original_business_workers'])})
        counts.append({'target':target,'original_terminals':len(terminals),'original_owner_files':len(list((d/'original-owner-inventory').glob('*.json')))-1,'subjects':len(capture['subjects']),'lanes':lanes,'terminal_sha256':sha((d/'original-owner-inventory/terminals.json').read_bytes()),'capture_sha256':sha((d/'capture.json').read_bytes())})
assert len(copied) == 354
after = snapshot(paths)
assert before == after and time.monotonic()-START < 180
(ROOT/'READER_INPUTS_BEFORE.json').write_bytes(wire(before))
(ROOT/'READER_INPUTS_AFTER.json').write_bytes(wire(after))
result = {
    'schema':'hepta.core69-runtime775-original-producer-custody-readback.v1',
    'status':'PASS','metadata_only':True,'product_commands':0,'worker_commands':0,'target_native_calls':0,
    'original_metadata_admission_calls':1,'original_qualification_file':pin(qualifier),'original_source_pair_file':pin(pair),
    'run_identity':identity,'complete_zip_members':{'subjects':558,'linux_evidence':391},
    'retained_producer_originals':354,'source_pair':transfer['source_pair'],
    'transfer_sha256':sha(transfer_raw),'source_manifest_complete_rows':7453,'runtime_manifest_complete_rows':12530,
    'targets':counts,'diagnostic_and_transferred_originals_byte_equal':copied,
    'complete_original_source_and_reader_inputs_before_after_equal':True,
    'input_files':len(paths),'input_snapshot':pin(wire(before)),
    'python':{'executable':sys.executable,'version':sys.version},
    'elapsed_seconds':time.monotonic()-START,'metadata_wall_limit_seconds':180,
    'unchanged_original_producer_budgets':{'each_target_seconds':180,'cleanup_seconds':3},
    'scope_limits':[
      'Original core-admission process request/stdin bytes are not present and are not synthesized. Actual lane calls, owner metadata, import/emit request/report bytes and receipt binding are verified.',
      'No target ARM native, installation, restoration or whole release qualification is inferred from this producer or metadata readback.',
      'Only two exact-source files are imported for the original metadata admission function. This is not an ordinary project checkout or product execution.']}
raw = (json.dumps(result, sort_keys=True, indent=2)+'\n').encode()
(ROOT/'PRODUCER_ORIGINALS_READBACK.json').write_bytes(raw)
print(json.dumps({'status':'PASS','report':pin(raw),'elapsed_seconds':result['elapsed_seconds'],'targets':counts,'producer_originals':354,'input_files':len(paths),'source_trees':{k:v['tree'] for k,v in transfer['source_pair']['sources'].items()}}))
