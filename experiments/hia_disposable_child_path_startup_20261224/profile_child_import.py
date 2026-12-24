"""Actual original archived child startup profile; diagnostic, not speed gate."""
import argparse,hashlib,json,os,re,subprocess,sys,time,zipfile
from pathlib import Path
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def normalized(raw):
    if not raw:return None
    x=json.loads(raw);x.pop('native_elapsed_ns',None);return x
def child(a):
    tool=a.root/'tools/hia_selfhost_child.py'
    cold=json.loads(a.cold.read_bytes());need(cold['status']=='COLD_SELFHOST_REPLAY_PASS' and sha(tool.read_bytes())==cold['source_manifest']['tools/hia_selfhost_child.py'],'exact original current linked child')
    scope=json.loads((a.fresh/'result.json').read_bytes());expect={x['family']+'-'+x['label']:x['archive_sha256'] for x in scope['rows']}
    out=a.output/'candidate';out.mkdir();rows=[]
    for name,case in [('multi-original','original-multi-loan-backward-0-elf'),('multi-modified','modified-multi-loan-backward-0-elf'),('explicit-traps-original','original-explicit-allocation-0-elf')]:
        zpath=a.fresh/'phase-runs'/(name+'.zip');need(sha(zpath.read_bytes())==expect[name],'exact scoped original raw archive')
        d=out/name;d.mkdir()
        with zipfile.ZipFile(zpath) as z:
            qraw=z.read(case+'.request.json');q=json.loads(qraw);need(q['format']=='linked-selfhost','exact linked original case')
            image=z.read(Path(q['image']).name);source=z.read(Path(q['source']).name);expected_output=z.read(Path(q['output']).name)
            original_stdout=z.read(case+'.stdout.log');original_receipt=json.loads(z.read(case+'.receipt.json'))
        need(sha(image)==q['image_sha256'] and sha(source)==q['source_sha256'],'exact original image and source pins')
        (d/'image.so').write_bytes(image);(d/'source.bin').write_bytes(source);(d/'original-request.json').write_bytes(qraw)
        q.update(image=str(d/'image.so'),source=str(d/'source.bin'),output=str(d/'output.bin'))
        jw(d/'request.json',q)
        command=[sys.executable,'-I','-S','-B','-X','importtime',str(tool),str(d/'request.json')]
        started=time.monotonic_ns();c=subprocess.run(command,cwd=d,capture_output=True,timeout=20);elapsed=time.monotonic_ns()-started
        (d/'stdout.log').write_bytes(c.stdout);(d/'importtime.stderr.log').write_bytes(c.stderr)
        expected_returncode=original_receipt.get('returncode',0)
        need(c.returncode==expected_returncode and normalized(c.stdout)==normalized(original_stdout) and (d/'output.bin').read_bytes()==expected_output,'actual original linked child status/output changed')
        imports=[]
        for line in c.stderr.decode('utf-8').splitlines():
            m=re.match(r'import time:\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\S.*)',line)
            if m:imports.append({'module':m.group(3).strip(),'self_us':int(m.group(1)),'cumulative_us':int(m.group(2))})
        pathlib_rows=[x for x in imports if x['module']=='pathlib'];need(len(pathlib_rows)==1,'actual original pathlib importtime row')
        rows.append({'case':case,'archive_sha256':expect[name],'original_request_sha256':sha(qraw),'source_sha256':sha(source),'image_sha256':sha(image),'actual_output_sha256':sha(expected_output),'returncode':c.returncode,'original_semantic_stdout_equal':True,'profile_instrumented_wall_ns':elapsed,'pathlib':pathlib_rows[0],'imports':imports,'command':command,'importtime_sha256':sha(c.stderr)})
    jw(out/'report.json',{'status':'SCOPED_EXACT_ORIGINAL_LINKED_CHILD_IMPORT_PROFILE_PASS','original_child_sha256':sha(tool.read_bytes()),'original_cold_sha256':sha(a.cold.read_bytes()),'rows':rows,'instrumented_not_performance_claim':True,'no_loader_or_default_change':True,'authority':'DENY_ALL'})
def main():
    p=argparse.ArgumentParser()
    for k in ('root','cold','fresh','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--child',action='store_true');a=p.parse_args()
    for k in ('root','cold','fresh','output'):setattr(a,k,getattr(a,k).resolve())
    if a.child:child(a);return
    sys.path.insert(0,str(a.root))
    from tools.hia_selfhost_process_owner import run_owned
    a.output.mkdir(mode=0o700);tmp=a.output/'tmp';tmp.mkdir(mode=0o700)
    cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--child']
    for k in ('root','cold','fresh','output'):cmd.extend(['--'+k,str(getattr(a,k))])
    owner=run_owned(cmd,cwd=a.output,env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=a.output/'stdout.log',stderr_path=a.output/'stderr.log',receipt_path=a.output/'owner.json',qualification_seconds=180,cleanup_seconds=3)
    q=a.output/'candidate/report.json';ok=owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and q.is_file()
    jw(a.output/'qualification.json',{'status':'SCOPED_EXACT_ORIGINAL_LINKED_CHILD_IMPORT_PROFILE_PASS' if ok else 'REFUSED_OR_INCOMPLETE','owner':owner,'report_sha256':sha(q.read_bytes()) if q.is_file() else None,'authority':'DENY_ALL'})
    need(ok,'original diagnostic owner refused; preserve first result')
if __name__=='__main__':main()
