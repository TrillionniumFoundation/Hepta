import collections, hashlib, json, pathlib, struct

ROOT = pathlib.Path(__file__).parent
A = ROOT / 'arm-original-18416465556'
S = ROOT / 'arm-original-18416297147'
CORE = '616daa53ec42f0e155ece0bd0d0af9f102ffdbbc'
RUNTIME = 'a787e29f70a38a722ed809cbedf1e46af55a7b19'
sha = lambda b: hashlib.sha256(b).hexdigest()
read = lambda p: json.loads(p.read_bytes())
wire = lambda d: json.dumps(d, sort_keys=True, separators=(',', ':')).encode()

def pin(base, ref):
    path = pathlib.PurePosixPath(ref['path'])
    assert not path.is_absolute() and '..' not in path.parts
    b = (base / path).read_bytes()
    assert len(b) == ref['bytes'] and sha(b) == ref['sha256']
    return b

def owner(d):
    assert d['qualification_seconds'] == 180 and d['cleanup_seconds'] == 3
    assert d['returncode'] == 0 and d.get('supervisor_returncode', 0) == 0
    assert d['status'] == 'OWNED_PROCESS_COMPLETED' and not d['timed_out']
    assert d['exit_observed_before_deadline'] and not d['event_overflow']
    c = d['cleanup']
    assert c['complete'] and c['observed_echild'] and c['leader_reaped']
    assert not c['deadline_exceeded'] and c['errors'] == [] and c['remaining_direct_children'] == []
    ev = {x['kind']: x for x in d['events']}
    ns = ev['qualification_exit_observed']['monotonic_ns'] - ev['qualification_started']['monotonic_ns']
    assert 0 <= ns < 180_000_000_000 and c['elapsed_ns'] < 3_000_000_000
    return {'qualification_seconds': 180, 'cleanup_seconds': 3, 'elapsed_ns': ns,
            'cleanup_elapsed_ns': c['elapsed_ns'], 'observed_echild': True, 'remaining_children': []}

def object_text(b, target):
    if target == 'arm64-apple-macos13':
        magic, cpu, sub, kind, n, size, flags, reserved = struct.unpack_from('<8I', b)
        assert magic == 0xfeedfacf and cpu == 0x100000c and kind == 1
        pos = 32; texts = []
        for _ in range(n):
            cmd, length = struct.unpack_from('<II', b, pos)
            assert length >= 8 and pos + length <= len(b)
            if cmd == 0x19:
                count = struct.unpack_from('<I', b, pos + 64)[0]
                for j in range(count):
                    q = pos + 72 + 80*j
                    name = b[q:q+16].split(b'\0')[0]
                    addr, length2, offset = struct.unpack_from('<QQI', b, q+32)
                    if name == b'__text':
                        assert offset + length2 <= len(b); texts.append(b[offset:offset+length2])
            pos += length
        assert pos == 32 + size and len(texts) == 1
        return texts[0]
    assert target == 'aarch64-linux-android' and b[:6] == b'\x7fELF\x02\x01'
    assert struct.unpack_from('<H', b, 18)[0] == 183
    off = struct.unpack_from('<Q', b, 40)[0]
    width, count, strings = struct.unpack_from('<HHH', b, 58)
    assert width == 64
    rows = [struct.unpack_from('<IIQQQQIIQQ', b, off+i*width) for i in range(count)]
    names = b[rows[strings][4]:rows[strings][4]+rows[strings][5]]
    texts = [b[x[4]:x[4]+x[5]] for x in rows if names[x[0]:].split(b'\0')[0] == b'.text']
    assert len(texts) == 1
    return texts[0]

transfer = read(S / 'transfer.json')
assert transfer['run']['hepta_commit'] == CORE and transfer['run']['runtime_commit'] == RUNTIME
assert transfer['run']['run_id'] == '53173316601' and transfer['run']['run_attempt'] == '1'
actual = {str(p.relative_to(S)) for p in S.rglob('*') if p.is_file()} - {'transfer.json'}
assert actual == set(transfer['files'])
for path, ref in transfer['files'].items(): pin(S, {'path': path, **ref})
assert (S/'source-before.json').read_bytes() == (S/'source-after.json').read_bytes()
report = read(S / 'producer-report.json')
assert report['status'] == 'PASS' and report['subjects_published']
assert (S/'producer-report.json').read_bytes() == (A/'hia-arm-export/report.json').read_bytes()
assert report['limits']['per_target_qualification_seconds'] == 180
assert report['limits']['per_target_cleanup_seconds'] == 3
assert report['sources']['hepta']['commit'] == CORE and report['sources']['runtime']['commit'] == RUNTIME
assert not report['scope']['target_execution_qualified'] and report['scope']['target_native_calls'] == 0
subjects = read(S/'subjects/subjects.json')
assert sha((S/'subjects/subjects.json').read_bytes()) == transfer['subject_manifest_sha256'] == report['subjects']['sha256']
source = read(S/'subjects/source-manifest.json')
expected = read(pathlib.Path('/tmp/hia-core-cost-r34/declarations-r3/COMBINED_PRODUCT_ROWS.json'))
assert len(source) == len(expected) == 7452 and set(source) == set(expected)
for path, ref in source.items():
    e = expected[path]
    assert ref == {'size':e['bytes'], 'git_blob':e['git_blob'], 'mode':e['mode'], 'sha256':e['sha256']}
assert sum(x['size'] for x in source.values()) == 301427941
cold = read(S/'cold-report.json')
assert cold['status'] == 'COLD_SELFHOST_REPLAY_PASS' and cold['returncode'] == 0
assert len(cold['checks']) == 11 and all(cold['checks'].values())
assert cold['qualification_wall_limit_seconds'] == 180 and cold['cleanup_wall_limit_seconds'] == 3
cold_owner = owner(cold['process_owner'])
assert len(cold['generation_sha256']) == len(cold['modified_generation_sha256']) == 3
for path, digest in cold['source_manifest'].items():
    assert source[path]['sha256'] == digest

timings = {}; originals_not_retained = []
for label, target in [('macos','arm64-apple-macos13'), ('android','aarch64-linux-android')]:
    p = A/'hia-arm-owner-diagnostics/targets'/label
    receipt_raw = (p/'owner-receipt.json').read_bytes(); ret = read(p/'owned-return.json')
    assert ret['receipt_sha256'] == sha(receipt_raw)
    assert (p/'owned-return.json').read_bytes() == (S/'subjects/producers'/label/'owned-return.json').read_bytes()
    rec = read(p/'owner-receipt.json')
    assert {k:v for k,v in ret.items() if k not in ('receipt_sha256','supervisor_returncode')} == rec
    timing = owner(ret)
    events = [json.loads(x) for x in (p/'timing.jsonl').read_text().splitlines()]
    starts = {}; returns = []
    for index, e in enumerate(events, 1):
        assert e['sequence'] == index and e['target'] == target
        if e['event'] == 'start': assert e['call'] not in starts; starts[e['call']] = e
        else:
            assert e['event'] == 'return' and e['call'] in starts
            st = starts.pop(e['call'])
            assert e['scope'] == st['scope'] and e['tool'] == st['tool']
            assert int(e['duration_ns']) == int(e['elapsed_ns']) - int(st['elapsed_ns'])
            assert e['deadline_state'] == 'before' and e['error'] == 'none'
            returns.append(e)
    assert not starts
    progress = [json.loads(x) for x in (p/'progress.jsonl').read_text().splitlines()]
    assert progress[-1]['stage'] == 'target_complete' and int(progress[-1]['elapsed_ns']) < 180_000_000_000
    assert [x['sequence'] for x in progress] == list(range(1,len(progress)+1))
    assert sum(x['stage'] == 'fixture_complete' for x in progress) == 11
    timing.update({'timing_rows':len(events),'complete_calls':len(returns),'progress_rows':len(progress),
                   'target_complete_ns':int(progress[-1]['elapsed_ns']),
                   'completed_by_scope':dict(collections.Counter(x['scope'] for x in returns))})
    timings[label] = timing
    summary = read(S/'subjects/producers'/label/'summary.json')
    assert summary['objects'] == 11 and summary['status'] == 'PASS'
    assert summary['owned_result_sha256'] == sha((p/'owned-return.json').read_bytes())
    assert summary['original_owner_receipt_sha256'] == sha(receipt_raw)
    originals_not_retained.append({'target':target,'capture_sha256':summary['original_capture_sha256'],
        'terminal_inventory':summary['original_worker_inventory'],
        'raw_capture_and_172_terminal_records_retained_in_these_artifacts':False})

rows = subjects['subjects']; assert len(rows) == 22
seen = set(); reviewed = []; by_name = {}
for row in rows:
    key = (row['target'], row['name']); assert key not in seen; seen.add(key)
    data = {k:pin(S/'subjects',v) for k,v in row.items() if isinstance(v,dict) and 'path' in v}
    core = json.loads(data['canonical_core']); raw = json.loads(data['raw_core'])
    assert core == raw and wire(core) == data['canonical_core']
    assert core['schema'] == 'hepta.hia.program.v8' and len(core['functions']) == 1
    f = core['functions'][0]; assert f['name'] == row['name'] and f['effects'] == []
    assert len(f['blocks']) == 1 and len(f['returns']) == 1
    block = f['blocks'][0]; assert block['id'] == f['entry'] and block['params'] == f['params']
    cases = json.loads(data['cases']); assert cases
    for case in cases:
        assert len(case['arguments']) == len(f['params'])
        env = {p['name']:v for p,v in zip(f['params'],case['arguments'])}
        for op in block['ops']:
            assert len(op['out']) == 1
            out = op['out'][0]; bits = int(out['type'][1:]); assert bits in (8,32,64)
            if op['op'] == 'const': value = op['attrs']['value']
            else:
                args = [env[x] for x in op['args']]; assert len(args) == 2
                assert op['op'] in ('int.add.wrap','int.sub.wrap','int.mul.wrap')
                a,b = args
                value = a+b if op['op']=='int.add.wrap' else a-b if op['op']=='int.sub.wrap' else a*b
            env[out['name']] = value % (1<<bits)
        assert block['term']['op'] == 'ret' and len(block['term']['values']) == 1
        assert env[block['term']['values'][0]] == case['expected']
    build = json.loads(data['build_receipt']); rec = build['native_build']['producer_receipt']
    text = object_text(data['object'],row['target'])
    assert sha(data['object']) == build['object_sha256'] == rec['artifact_sha256']
    assert len(data['object']) == rec['artifact_bytes']
    assert sha(text) == rec['text_sha256'] and len(text) == rec['text_bytes']
    assert sha(data['canonical_core']) == build['core_sha256'] == rec['core_sha256']
    assert build['target_triple'] == row['target'] and rec['source_files_stable']
    assert rec['compiler_sha256'] == report['cold_source_binding']['compiler_sha256']
    for role, ref in subjects['owner_manifests'].items():
        manifest = json.loads(pin(S/'subjects',ref))
        assert rec[role]['manifest_sha256'] == ref['sha256']
        assert rec[role]['compiler_sha256'] == rec['compiler_sha256']
    if row['name'] in by_name: assert by_name[row['name']] == (core,cases,text)
    else: by_name[row['name']] = (core,cases,text)
    reviewed.append({'name':row['name'],'target':row['target'],'cases':len(cases),
        'core_sha256':sha(data['canonical_core']),'object_sha256':sha(data['object']),
        'text_bytes':len(text),'text_sha256':sha(text)})
assert len(by_name) == 11
for target in ('arm64-apple-macos13','aarch64-linux-android'):
    assert sum(x['cases'] for x in reviewed if x['target']==target) == 868

result = {'schema':'hepta.audit.arm-producer-originals.root.v1','run_id':53173316601,'attempt':1,
 'core':CORE,'runtime':RUNTIME,'producer_job_conclusion':'success','artifact_files_verified':len(actual)+1,
 'core_source_files_bound':len(source),'core_source_bytes':301427941,'cold_source_files_bound':len(cold['source_manifest']),
 'cold_original_owner':cold_owner,'target_original_owners':timings,'objects':reviewed,
 'cross_target_original_core_cases_and_text_equal':True,'independent_math_cases_per_target':868,
 'all_originals_available_for_independent_terminal_review':False,'missing_originals':originals_not_retained,
 'target_native_execution_performed_by_this_review':False,'artifact_packet_bytes_not_present':True,
 'product_originals_modified':False,'scope':'Producer and retained-byte review; native target consumers remain separate.'}
out = ROOT/'arm-producer-originals-root-review.json'; out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'review':str(out),'bytes':out.stat().st_size,'sha256':sha(out.read_bytes()),
 'objects':len(reviewed),'cold_elapsed_ns':cold_owner['elapsed_ns'],'targets':timings,
 'terminal_raw_custody_gap':True},indent=2))
