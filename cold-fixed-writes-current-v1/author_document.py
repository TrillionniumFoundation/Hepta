"""Source-only exact original document author; no native/HIA program execution."""
from pathlib import Path
import ast, hashlib, json, os, sys, time, traceback
ROOT=Path('/workspace/scratch/a0c846c577cc')
BASE=ROOT/'cold-fixed-writes-current-v1'
FIXTURE=Path('/tmp/hia-cold-fixed-writes-author-fixture-a0c846c577cc-v1')
SOURCE=FIXTURE/'source'
OUT=FIXTURE/'document-author'
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
    assert path.read_bytes()==raw
def audit(event,args):
    if event in ('subprocess.Popen','os.system','os.posix_spawn','os.fork','os.forkpty','socket.connect'):
        raise RuntimeError('source-only author refuses process/network execution: '+event)
sys.dont_write_bytecode=True
os.environ.clear()
os.environ.update(PATH='/usr/local/bin:/usr/bin:/bin',LANG='C.UTF-8',LC_ALL='C.UTF-8',TZ='UTC',PYTHONDONTWRITEBYTECODE='1')
sys.addaudithook(audit)
manifest=json.loads((FIXTURE/'fixture-manifest.json').read_text())
byname={r['path']:r for r in manifest}
for name,row in byname.items():
    assert pin((SOURCE/name).read_bytes())=={k:row[k] for k in ('bytes','sha256','git_blob')}
assert not any(SOURCE.rglob('*.bin')) and not (SOURCE/'hepta/_data/native').exists()
sys.path.insert(0,str(SOURCE))
OUT.mkdir(mode=0o700,exist_ok=False)
report=dict(schema='hepta.cold-fixed-writes.original-document-author.v1',passed=False,
            native_or_hia_program_executed=False,whole_cold_qualified=False,performance_gain_claimed=False,
            python=sys.version,fixture_manifest=pin((FIXTURE/'fixture-manifest.json').read_bytes()),
            phases=[])
started=time.monotonic_ns()
try:
    from tools.generate_hia_cold_document import bulk_word_document
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    from hepta.hia_default_native import _capture_package
    assert _capture_package() is None
    report['portable_source_profile']=True
    inputs=[
      ('before',ROOT/'f25-original-ci-root/current-driver-policy.py.txt','c6db79b56e2b7b391e0934bf4ab30daeb355ca9b1e72122277c6e83ff57d3ee5'),
      ('after',ROOT/'f25-cold-fixed-writes-v1/candidate-policy.py.txt','8c15c7099315806b9faf9b1c04078f5ffe24e9cd68a9f68785b173be56d8956f')]
    for name,path,expected in inputs:
        raw=path.read_bytes();assert pin(raw)['sha256']==expected
        begin=time.monotonic_ns()
        document=bulk_word_document(raw.decode('utf-8'),'cold_qualification_driver')
        wire=render_assembly(document).encode('utf-8')
        checked=assemble_program(wire)
        if name=='before':
            assert pin(wire)==dict(bytes=374906,sha256='8410d2f9e2876e3cc4d841280f4b3340602a415a0c4f43f822abeaa7fc40e969',git_blob='aa83e8fbfd1b8e92141aeca5eb4206bfe50b1833')
        assert len(wire)<1048576
        target=OUT/(name+'.hepta')
        write(target,wire)
        write(OUT/(name+'.core.json'),checked.canonical_bytes)
        report['phases'].append(dict(name=name,policy=pin(raw),wire=pin(wire),canonical_core=pin(checked.canonical_bytes),
            elapsed_ns=time.monotonic_ns()-begin,functions=len(document['functions']),
            blocks=sum(len(f['blocks']) for f in document['functions']),
            operations=sum(len(b['instructions']) for f in document['functions'] for b in f['blocks']),
            output=str(target),original_packer_1mib_source_bound_kept=True))
    captured={}
    for name,module in sorted(sys.modules.items()):
        value=getattr(module,'__file__',None)
        if not value:continue
        path=Path(value)
        if path.is_relative_to(SOURCE):
            rel=str(path.relative_to(SOURCE))
            assert rel in byname and pin(path.read_bytes())=={k:byname[rel][k] for k in ('bytes','sha256','git_blob')}
            captured[name]=dict(path=rel,**pin(path.read_bytes()))
    for name,row in byname.items():
        assert pin((SOURCE/name).read_bytes())=={k:row[k] for k in ('bytes','sha256','git_blob')}
    report.update(passed=True,imported_source_modules=captured,all187_source_inputs_unchanged=True)
except BaseException:
    report['error']=traceback.format_exc()
    raise
finally:
    report['elapsed_ns']=time.monotonic_ns()-started
    write(BASE/'document-author-report.json',(json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(dict(passed=report['passed'],phases=len(report['phases']),elapsed_ns=report['elapsed_ns'],native_executed=False)),flush=True)

