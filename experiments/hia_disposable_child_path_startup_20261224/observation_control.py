"""Actual original valid fixed-layout compiler workspace observation unchanged."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
def sha(x):return hashlib.sha256(x).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def child(a):
    sys.path.insert(0,str(a.source_root))
    from tools import hia_selfhost_compiler_observation as obs
    from tools.build_hia_json_preflight import admit_cold_build
    image=a.image.read_bytes();source=(a.source_root/'examples/hia_bootstrap/bytesum.hepta').read_bytes();cold=a.cold.read_bytes()
    admit_cold_build(image,cold)
    descriptor=obs.capture(image,source);out=a.output/'candidate';out.mkdir()
    rows=[];actual=[]
    for name,tool in [('original',a.original),('candidate',a.candidate)]:
        d=out/name;d.mkdir();(d/'image.bin').write_bytes(image);(d/'obs.input.bin').write_bytes(source)
        q={'format':'flat-x86-64','image':str(d/'image.bin'),'image_sha256':sha(image),'source':str(d/'obs.input.bin'),'source_sha256':sha(source),'output':str(d/'obs.output.bin'),'capacity':1<<20,'workspace_size':1<<20,'workspace_fill':0,'compiler_function_observation':descriptor.request}
        jw(d/'obs.request.json',q);cmd=[sys.executable,'-I','-S','-B',str(tool),str(d/'obs.request.json')]
        r=subprocess.run(cmd,cwd=d,capture_output=True,timeout=20);(d/'obs.stdout.log').write_bytes(r.stdout);(d/'obs.stderr.log').write_bytes(r.stderr)
        need(r.returncode==0 and not r.stderr,'actual original/candidate successful compiler observation')
        result=json.loads(r.stdout);output=(d/'obs.output.bin').read_bytes();workspace=(d/'obs.compiler-workspace.bin').read_bytes()
        metadata=obs.verify(d,'obs',descriptor,result,source,output)
        need(metadata['fixed_layout_independently_checked'] and not metadata['compiler_admission_authority'],'original independent exact compiler observation')
        jw(d/'independent-readback.json',metadata)
        v=dict(result);v.pop('native_elapsed_ns');v['compiler_workspace_capture']={k:x for k,x in v['compiler_workspace_capture'].items() if k not in ('path','request_sha256')}
        mm={k:x for k,x in metadata.items() if k!='request_sha256'};actual.append((output,workspace,v,mm));rows.append({'case':name,'output_sha256':sha(output),'workspace_sha256':sha(workspace),'independent_readback_sha256':sha((d/'independent-readback.json').read_bytes()),'stdout_sha256':sha(r.stdout)})
    need(actual[0]==actual[1],'actual original/candidate output/workspace/semantic receipt and independent layout differ')
    jw(out/'result.json',{'status':'EXACT_VALID_COMPILER_OBSERVATION_ORIGINAL_CANDIDATE_PASS','original_cold_sha256':sha(cold),'original_child_sha256':sha(a.original.read_bytes()),'candidate_child_sha256':sha(a.candidate.read_bytes()),'rows':rows,'all_original_observation_checks_unchanged':True,'authority':'DENY_ALL','default_changed':False})
def main():
    p=argparse.ArgumentParser()
    for k in ('source-root','owner-root','original','candidate','image','cold','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--child',action='store_true');a=p.parse_args()
    for k in ('source_root','owner_root','original','candidate','image','cold','output'):setattr(a,k,getattr(a,k).resolve())
    if a.child:child(a);return
    sys.path.insert(0,str(a.owner_root))
    from tools.hia_selfhost_process_owner import run_owned
    a.output.mkdir();tmp=a.output/'tmp';tmp.mkdir()
    cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--child']
    for k in ('source_root','owner_root','original','candidate','image','cold','output'):cmd.extend(['--'+k.replace('_','-'),str(getattr(a,k))])
    owner=run_owned(cmd,cwd=a.output,env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=a.output/'stdout.log',stderr_path=a.output/'stderr.log',receipt_path=a.output/'owner.json',qualification_seconds=180,cleanup_seconds=3)
    q=a.output/'candidate/result.json';ok=owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and q.is_file()
    jw(a.output/'qualification.json',{'status':'EXACT_VALID_COMPILER_OBSERVATION_ORIGINAL_CANDIDATE_PASS' if ok else 'REFUSED_OR_INCOMPLETE','owner':owner,'report_sha256':sha(q.read_bytes()) if q.is_file() else None,'authority':'DENY_ALL'})
    need(ok,'actual valid compiler observation diagnostic refused')
if __name__=='__main__':main()
