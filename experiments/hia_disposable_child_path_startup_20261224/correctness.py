"""Explicit canonical path candidate; original fresh owner/child differential."""
import argparse,ast,hashlib,importlib.util,json,os,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def norm(b):
    if not b:return None
    x=json.loads(b);x.pop('native_elapsed_ns',None);return x
def observe(fn,*args):
    try:return ('ok',fn(*args))
    except Exception as e:return ('error',type(e).__name__,e.args,getattr(e,'errno',None),getattr(e,'filename',None))
def ast_equivalence(original,candidate):
    old=ast.parse(original);new=ast.parse(candidate)
    helpers={'_plain_absolute_posix','_read_text','_read_bytes','_write_bytes'}
    new.body=[n for n in new.body if not (isinstance(n,ast.FunctionDef) and n.name in helpers)]
    # Replace only the two changed imports, preserving original import order.
    new.body=[n for n in new.body if not (isinstance(n,ast.Import) and any(a.name=='io' for a in n.names))]
    pos=next(i for i,n in enumerate(new.body) if isinstance(n,ast.Import) and any(a.name=='os' for a in n.names))+1
    new.body.insert(pos,ast.ImportFrom(module='pathlib',names=[ast.alias(name='Path')],level=0))
    class Undo(ast.NodeTransformer):
        def visit_Call(self,node):
            node=self.generic_visit(node)
            if isinstance(node.func,ast.Name) and node.func.id in ('_read_text','_read_bytes','_write_bytes'):
                return ast.Call(func=ast.Attribute(value=ast.Call(func=ast.Name(id='Path',ctx=ast.Load()),args=[node.args[0]],keywords=[]),attr=node.func.id[1:],ctx=ast.Load()),args=node.args[1:],keywords=[])
            return node
        def visit_If(self,node):
            node=self.generic_visit(node)
            if ast.dump(node.test)==ast.dump(ast.parse('observation is not None',mode='eval').body) and node.body and isinstance(node.body[0],ast.ImportFrom) and node.body[0].module=='pathlib':
                node.body.pop(0)
            return node
    need(ast.dump(old)==ast.dump(Undo().visit(new)),'all original non-path program AST exact')
def path_differential(a):
    original=a.original.read_bytes();candidate=a.candidate.read_bytes();ast_equivalence(original,candidate)
    spec=importlib.util.spec_from_file_location('candidate_path_helper',a.candidate);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    rows=[];h=hashlib.sha256()
    with tempfile.TemporaryDirectory() as work:
        root=Path(work);(root/'dir').mkdir();(root/'dir'/'file').write_bytes(b'a\r\nb\n');(root/'badutf').write_bytes(b'\xff');(root/'é').write_bytes('é'.encode());(root/'a\nname').write_bytes(b'line');(root/'link').symlink_to(root/'dir',target_is_directory=True);(root/'denied').write_bytes(b'private');(root/'denied').chmod(0)
        vals=[str(root/'dir'/'file'),str(root/'badutf'),str(root/'é'),str(root/'a\nname'),str(root/'denied'),str(root/'missing'),str(root/'dir'),str(root)+'//dir/file',str(root)+'/dir/./file',str(root)+'/dir/file/',str(root)+'/dir/.',str(root)+'/link/../dir/file',str(root)+'/\x00',str(root)+'/dir/file/..',str(root)+'/missing/../dir/file',str(root)+'/directory-not-a-file',str(root)+'/./dir/file','//'+str(root).lstrip('/')+'/dir/file','/',str(root)+'/',root/'dir'/'file',None,7,False,[],{},b'bytes']
        previous=os.getcwd();os.chdir(root)
        try:
            vals.extend(['dir/file','./dir/file','dir/../dir/file','','.','..','dir//file'])
            for i,v in enumerate(vals):
                for label,x,y in [('bytes',lambda t:Path(t).read_bytes(),m._read_bytes),('text',lambda t:Path(t).read_text(),m._read_text)]:
                    expected=observe(x,v);actual=observe(y,v);need(expected==actual,('exact path read differential',i,label,expected,actual));rows.append({'case':i,'operation':label,'fast_guard':m._plain_absolute_posix(v),'status':expected[0]});h.update(repr((i,label,expected)).encode())
            writable=[str(root/'dir'/'file'),str(root/'é'),str(root/'a\nname'),str(root/'denied'),str(root/'dir'),str(root)+'/dir/file/',str(root)+'/dir/./file',str(root)+'/link/../dir/file',str(root)+'/missing/child',str(root)+'/\x00',None,7,[],{},b'invalid','dir/file','dir//file']
            for i,v in enumerate(writable):
                for data in (b'\x01\x00\xff',bytearray(b'abc'),42):
                    expected=observe(lambda t,b:Path(t).write_bytes(b),v,data)
                    actual=observe(m._write_bytes,v,data);need(expected==actual,('exact path write differential',i,expected,actual));rows.append({'case':i,'operation':'write','fast_guard':m._plain_absolute_posix(v),'status':expected[0]});h.update(repr((i,expected)).encode())
                    if expected[0]=='ok':need(Path(v).read_bytes()==bytes(data),'actual exact write bytes')
        finally:
            os.chdir(previous);(root/'denied').chmod(0o600)
    return {'checks':len(rows),'errors':sum(x['status']=='error' for x in rows),'fast_guard_cases':sum(x['fast_guard'] for x in rows),'exact_non_path_AST':True,'rows':rows,'comparison_sha256':h.hexdigest()}

def fixtures(a,out):
    result=[];fresh=json.loads((a.fresh/'result.json').read_bytes());expect={x['family']+'-'+x['label']:x['archive_sha256'] for x in fresh['rows']}
    for label,case in [('multi-original','original-multi-loan-backward-0-elf'),('multi-modified','modified-multi-loan-backward-0-elf'),('explicit-traps-original','original-explicit-allocation-0-elf')]:
        p=a.fresh/'phase-runs'/(label+'.zip');need(sha(p.read_bytes())==expect[label],'exact original fresh archive')
        with zipfile.ZipFile(p) as z:
            raw=z.read(case+'.request.json');q=json.loads(raw);image=z.read(Path(q['image']).name);source=z.read(Path(q['source']).name);output=z.read(Path(q['output']).name);stdout=z.read(case+'.stdout.log');receipt=json.loads(z.read(case+'.receipt.json'))
        result.append((label,q,image,source,output,stdout,receipt.get('returncode',0)))
    for name in ('B1','B2'):
        d=a.classic/name;q=json.loads((d/(name+'.request.json')).read_bytes())
        result.append((name,q,(d/Path(q['image']).name).read_bytes(),(d/(name+'.input.bin')).read_bytes(),(d/(name+'.output.bin')).read_bytes(),(d/(name+'.stdout.log')).read_bytes(),0))
    for name,q,image,source,output,stdout,rc in result:
        need(sha(image)==q['image_sha256'] and sha(source)==q['source_sha256'],'exact fixture input pins')
        d=out/'fixtures'/name;d.mkdir(parents=True);(d/'image.bin').write_bytes(image);(d/'source.bin').write_bytes(source);(d/'expected-output.bin').write_bytes(output);(d/'expected-stdout.log').write_bytes(stdout);jw(d/'original-request.json',q)
    return result

def invoke(a,tool,d,fixture,qedit=None,noncanonical=False,optimized=False,profile=False,existing_output=False):
    name,q,image,source,expected_output,expected_stdout,expected_ret=fixture
    d.mkdir(parents=True);f=a.output/'candidate/fixtures'/name
    paths={k:str(f/v) for k,v in [('image','image.bin'),('source','source.bin')]}
    q={**q,**paths,'output':str(d/'output.bin')}
    if noncanonical:
        for k in ('image','source'):q[k]=str(f)+'//./'+Path(q[k]).name
    if qedit:qedit(q)
    if existing_output:(d/'output.bin').write_bytes(b'existing-control-original')
    request=d/'request.json';jw(request,q)
    cmd=[sys.executable,'-I','-S','-B',*(['-O'] if optimized else []),*(['-X','importtime'] if profile else []),str(tool),str(request)]
    t=time.monotonic_ns();p=subprocess.run(cmd,cwd=d,capture_output=True,timeout=20);elapsed=time.monotonic_ns()-t
    (d/'stdout.log').write_bytes(p.stdout);(d/'stderr.log').write_bytes(p.stderr)
    out=(d/'output.bin').read_bytes() if (d/'output.bin').is_file() else None
    last=p.stderr.decode('utf-8','replace').splitlines()[-1] if p.stderr and not profile else None
    if last:
        # Error paths differ only by fresh private run directory.
        last=last.replace(str(d),'<run>')
    return p.returncode,norm(p.stdout),out,last,elapsed,p.stderr

def child(a):
    out=a.output/'candidate';out.mkdir();path=path_differential(a);jw(out/'path-differential.json',path)
    fx=fixtures(a,out);rows=[]
    for f in fx:
        name,_,_,_,expected_output,expected_stdout,expected_ret=f
        old=invoke(a,a.original,out/'old'/name,f,profile=True)
        new=invoke(a,a.candidate,out/'new'/name,f,profile=True)
        need(old[:3]==new[:3]==(expected_ret,norm(expected_stdout),expected_output),'exact actual native fixture status/stdout/output')
        need(b'| pathlib' in old[5] and b'| pathlib' not in new[5],'actual canonical candidate omits only pathlib startup')
        rows.append({'case':name,'returncode':expected_ret,'actual_output_sha256':sha(expected_output),'normalized_semantic_stdout_equal':True,'original_pathlib_imported':True,'candidate_pathlib_imported':False})
    f=fx[0]
    # Same real image with noncanonical spellings, original Path fallback.
    old=invoke(a,a.original,out/'old/noncanonical',f,noncanonical=True,profile=True)
    new=invoke(a,a.candidate,out/'new/noncanonical',f,noncanonical=True,profile=True)
    need(old[:3]==new[:3]==(f[-1],norm(f[-2]),f[-3]) and b'| pathlib' in new[5],'actual noncanonical original Path fallback')
    rows.append({'case':'noncanonical','returncode':old[0],'actual_output_sha256':sha(old[2]),'candidate_pathlib_imported':True})
    # Same ordinary linked image; exercise non-shared output write separately.
    edit=lambda q:q.update(observe_trap_writes=False)
    old=invoke(a,a.original,out/'old/linked-ordinary-output',f,qedit=edit)
    new=invoke(a,a.candidate,out/'new/linked-ordinary-output',f,qedit=edit)
    need(old[:3]==new[:3] and old[0]==0 and old[2]==f[-3],'actual ordinary linked output bytes')
    rows.append({'case':'linked-ordinary-output','returncode':0,'actual_output_sha256':sha(old[2])})
    negatives=[]
    def refuse(name,fixture,edit,optimized=False,existing_output=False):
        old=invoke(a,a.original,out/'old'/name,fixture,qedit=edit,optimized=optimized,existing_output=existing_output)
        new=invoke(a,a.candidate,out/'new'/name,fixture,qedit=edit,optimized=optimized,existing_output=existing_output)
        need(old[:4]==new[:4] and old[0]!=0,'exact original negative child semantics '+name)
        if existing_output:need(old[2]==b'existing-control-original','exclusive output prior bytes unchanged')
        else:need(old[2] is None,'negative publishes no output '+name)
        negatives.append({'case':name,'returncode':old[0],'error':old[3],'output_unchanged_or_absent':True})
    for name,edit in [('wrong-image-hash',lambda q:q.update(image_sha256='0'*64)),('wrong-source-hash',lambda q:q.update(source_sha256='0'*64)),
                      ('capacity-above-cap',lambda q:q.update(capacity=(1<<20)+1)),('workspace-above-cap',lambda q:q.update(workspace_size=(1<<20)+1)),
                      ('invalid-format',lambda q:q.update(format='invalid')),('nonpath-image',lambda q:q.update(image=7)),('offsets-refused',lambda q:q.update(compiler_function_offsets=[0])),
                      ('output-preimage-size',lambda q:q.update(output_initial_hex=''))]:
        refuse(name,f,edit)
    refuse('exclusive-output-exists',f,lambda q:None,existing_output=True)
    def observation(q):
        q.update(compiler_function_observation={'schema':'hepta.hia.compiler-function-observation.v1','layout':{'function_base':1<<30},'source_manifest_sha256':'0'*64,'compiler_source_sha256':'0'*64,'generator_source_sha256':'0'*64,'compiler_symbols':{'entry':'f0','mutation_wrapper':'f13','call_graph_checker':'f12'}})
    refuse('observation-bad-layout',fx[-1],observation)
    refuse('observation-bad-layout-O',fx[-1],observation,optimized=True)
    jw(out/'qualification.json',{'status':'SCOPED_EXACT_CHILD_PATH_CORRECTNESS_PASS','authority':'DENY_ALL','original_sha256':sha(a.original.read_bytes()),'candidate_sha256':sha(a.candidate.read_bytes()),'path_differential_checks':path['checks'],'path_differential_errors':path['errors'],'exact_non_path_AST':True,'actual_native_rows':rows,'negative_rows':negatives,'candidate_matching_cold_qualified':False,'default_changed':False})
def main():
    p=argparse.ArgumentParser()
    for k in ('root','original','candidate','fresh','classic','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--child',action='store_true');a=p.parse_args()
    for k in ('root','original','candidate','fresh','classic','output'):setattr(a,k,getattr(a,k).resolve())
    if a.child:child(a);return
    sys.path.insert(0,str(a.root))
    from tools.hia_selfhost_process_owner import run_owned
    a.output.mkdir();tmp=a.output/'tmp';tmp.mkdir()
    cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--child']
    for k in ('root','original','candidate','fresh','classic','output'):cmd.extend(['--'+k,str(getattr(a,k))])
    owner=run_owned(cmd,cwd=a.output,env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=a.output/'stdout.log',stderr_path=a.output/'stderr.log',receipt_path=a.output/'owner.json',qualification_seconds=180,cleanup_seconds=3)
    q=a.output/'candidate/qualification.json';ok=owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and q.is_file()
    jw(a.output/'qualification.json',{'status':'SCOPED_EXACT_CHILD_PATH_CORRECTNESS_PASS' if ok else 'REFUSED_OR_INCOMPLETE','owner':owner,'report_sha256':sha(q.read_bytes()) if q.is_file() else None,'authority':'DENY_ALL'})
    need(ok,'explicit candidate correctness refused; retain original owner result')
if __name__=='__main__':main()
