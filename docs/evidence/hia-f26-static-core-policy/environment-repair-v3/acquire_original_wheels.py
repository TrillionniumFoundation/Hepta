"""Resume exact original CI wheels into an owned wheelhouse; execute no wheel."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import time
import traceback
import urllib.parse
import urllib.request

BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1')
OUT = BASE / 'environment-repair-jsonschema-v3'
WHEELS = OUT / 'wheelhouse'
SEED = Path('/var/tmp/pip-unpack-ttld78gr')
EXPECTED = (
 ('setuptools','78.1.1','setuptools-78.1.1-py3-none-any.whl'),
 ('wheel','0.46.3','wheel-0.46.3-py3-none-any.whl'),
 ('z3-solver','4.15.4.0','z3_solver-4.15.4.0-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl'),
 ('jsonschema','4.26.0','jsonschema-4.26.0-py3-none-any.whl'),
)
FIELDS = ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')

def pin(path):
    h=hashlib.sha256();n=0
    with path.open('rb') as stream:
        while raw:=stream.read(1<<20): h.update(raw);n+=len(raw)
    return {'bytes':n,'sha256':h.hexdigest()}

def stamp(info): return {key:getattr(info,key) for key in FIELDS}

started=time.monotonic_ns();deadline=started+2400*10**9
WHEELS.mkdir(mode=0o700)
report={'schema':'hepta.f26-original-ci-verified-wheelhouse.v1','passed':False,'wheels':[],
        'native_product_execution':False,'original_fixed_versions_changed':False,
        'old_partial_files_modified':False,'qualification_budget_changed':False}
try:
    previous=json.loads((BASE/'environment-repair-jsonschema-v2/report.json').read_bytes())
    assert previous['passed'] is False and 'timed out after 600 seconds' in previous['error']
    report['prior_setup_report']=pin(BASE/'environment-repair-jsonschema-v2/report.json')
    assert SEED.resolve()==SEED and stat.S_ISDIR(SEED.lstat().st_mode)
    assert SEED.lstat().st_uid==os.geteuid() and stat.S_IMODE(SEED.lstat().st_mode)==0o700
    version=subprocess.run(['/usr/bin/curl','--version'],capture_output=True,timeout=10,check=True)
    (OUT/'curl-version.stdout').write_bytes(version.stdout)
    (OUT/'curl-version.stderr').write_bytes(version.stderr)
    report['curl_version']=version.stdout.decode()
    for name,version,filename in EXPECTED:
        metadata_url=f'https://pypi.org/pypi/{name}/{version}/json'
        with urllib.request.urlopen(metadata_url,timeout=30) as response:
            assert response.status==200
            metadata=response.read(2*1024*1024+1)
            assert len(metadata)<=2*1024*1024
        metadata_path=OUT/(name+'.pypi.json')
        with metadata_path.open('xb') as stream: stream.write(metadata)
        doc=json.loads(metadata)
        assert doc['info']['version']==version and doc['info']['name'].lower().replace('_','-')==name
        entries=[row for row in doc['urls'] if row['filename']==filename]
        assert len(entries)==1
        artifact=entries[0];url=artifact['url'];parsed=urllib.parse.urlsplit(url)
        assert parsed.scheme=='https' and parsed.hostname=='files.pythonhosted.org'
        assert not parsed.username and not parsed.password and parsed.path.endswith('/'+filename)
        assert artifact['packagetype']=='bdist_wheel' and 0<artifact['size']<=50*1024*1024
        expected_hash=artifact['digests']['sha256']
        assert len(expected_hash)==64 and all(c in '0123456789abcdef' for c in expected_hash)
        partial=WHEELS/(filename+'.part');target=WHEELS/filename;source=SEED/filename
        row={'name':name,'version':version,'filename':filename,'metadata_url':metadata_url,
             'metadata':pin(metadata_path),'download_url':url,'expected_bytes':artifact['size'],
             'expected_sha256':expected_hash,'seed_bytes':0}
        with partial.open('xb') as output:
            if source.exists():
                descriptor=os.open(source,os.O_RDONLY|os.O_NOFOLLOW)
                try:
                    before=os.fstat(descriptor)
                    assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.geteuid()
                    assert before.st_size<=artifact['size']
                    with os.fdopen(os.dup(descriptor),'rb') as stream: shutil.copyfileobj(stream,output,1<<20)
                    assert stamp(before)==stamp(os.fstat(descriptor))==stamp(source.lstat())
                    row.update(seed_bytes=before.st_size,seed_path=str(source),seed_stamp=stamp(before))
                finally: os.close(descriptor)
        row['copied_seed']=pin(partial)
        assert row['copied_seed']['bytes']==row['seed_bytes']
        if row['seed_bytes']<artifact['size']:
            remaining=max(1,(deadline-time.monotonic_ns())//10**9)
            assert remaining>0
            argv=['/usr/bin/curl','--fail','--location','--proto','=https','--proto-redir','=https',
                  '--retry','3','--retry-delay','2','--connect-timeout','30','--max-time',str(remaining),
                  '--silent','--show-error','--continue-at','-','--output',str(partial),
                  '--write-out','%{http_code} %{url_effective} %{size_download} %{time_total}\n',url]
            call_started=time.monotonic_ns()
            with (OUT/(name+'.curl.stdout')).open('xb') as stdout, (OUT/(name+'.curl.stderr')).open('xb') as stderr:
                child=subprocess.run(argv,stdout=stdout,stderr=stderr,timeout=remaining+3,check=False)
            row['download']={'argv':argv,'returncode':child.returncode,'elapsed_ns':time.monotonic_ns()-call_started,
                             'stdout':pin(OUT/(name+'.curl.stdout')),'stderr':pin(OUT/(name+'.curl.stderr'))}
            assert child.returncode==0,row['download']
        actual=pin(partial)
        assert actual=={'bytes':artifact['size'],'sha256':expected_hash},(filename,actual,expected_hash)
        assert not target.exists()
        partial.rename(target)
        row.update(path=str(target),actual=actual,whole_official_sha256_verified=True)
        report['wheels'].append(row)
        (OUT/'wheelhouse-progress.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
        print(json.dumps({'package':name,'version':version,'bytes':actual['bytes'],
                          'sha256':actual['sha256'],'seed_bytes':row['seed_bytes']},sort_keys=True),flush=True)
    report['passed']=True
except BaseException:
    report['error']=traceback.format_exc()
    raise
finally:
    report['elapsed_ns']=time.monotonic_ns()-started
    (OUT/'wheelhouse-report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
