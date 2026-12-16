"""Normal author and pure-data controls; no native component invocation."""
from pathlib import Path
import ast,gzip,hashlib,importlib.util,json,struct,sys,time
R=Path(__file__).resolve().parent
B=R.parent
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def snapshot(paths):
    result={}
    for p in paths:
        s=p.lstat();raw=p.read_bytes();t=p.lstat()
        f=lambda x:[x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_uid,x.st_gid,x.st_size,x.st_mtime_ns,x.st_ctime_ns]
        assert f(s)==f(t);result[str(p)]=dict(physical=f(s),**pin(raw))
    return result
def main():
    start=time.monotonic();paths=sorted((B/'reference').rglob('*.py'))+[B/'original-policy.py.txt',B/'original.hepta',B/'original.core.json',R/'hia_cold_uniform_stdout_chunks.py',R/'candidate-policy.py.txt']
    before=snapshot(paths);hp=R/'hia_cold_uniform_stdout_chunks.py'
    spec=importlib.util.spec_from_file_location('private_uniform_stdout',hp);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    old=(B/'original-policy.py.txt').read_text();new=m.uniform_stdout_chunks(old)
    assert new==(R/'candidate-policy.py.txt').read_text() and m.original_source(new)==old
    of={n.name:ast.get_source_segment(old,n) for n in ast.parse(old).body};nf={n.name:ast.get_source_segment(new,n) for n in ast.parse(new).body}
    assert set(nf)-set(of)=={'complete_stdout_word_run'} and not set(of)-set(nf)
    changed=[n for n in of if of[n]!=nf[n]];assert changed==['archive_count','archive_step','raw_index_enabled']
    rejected=[]
    for label,value in [('truncated',old[:-1]),('count_changed',old.replace('count = minimum(16384, remaining)','count = minimum(16383, remaining)',1)),('validator_changed',old.replace('encoded > 65536','encoded > 65535',1)),('entry_changed',old.replace('length(w) != 4194304','length(w) != 4194303',1)),('repeat',new)]:
        try:m.uniform_stdout_chunks(value)
        except ValueError:rejected.append(label)
        else:raise AssertionError(label)
    for label,value in [('word_predicate_changed',new.replace('while at < 765504:','while at < 765496:',1)),('stdout_region_changed',new.replace('if index == 2 and word_load(w, 1500256)','if index == 3 and word_load(w, 1500256)',1))]:
        try:m.original_source(value)
        except ValueError:rejected.append(label)
        else:raise AssertionError(label)
    reads=[]
    def load(w,at):
        assert 0<=at<=len(w)-8
        if 700000<=at<765504:reads.append(at)
        return struct.unpack_from('<Q',w,at)[0]
    def put(w,at,value):
        assert 0<=at<=len(w)-8 and 0<=value<(1<<64);struct.pack_into('<Q',w,at,value);return 0
    def env(source,names):
        scope=dict(mutbuf=bytearray,u64=int,length=len,minimum=min,word_load=load,put=put)
        nodes=[n for n in ast.parse(source).body if n.name in names]
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'exact-private-source-functions','exec'),scope);return scope
    oe=env(old,{'archive_count'});ne=env(new,{'archive_count','complete_stdout_word_run'})
    w=bytearray(4194304);limits=(64,192,2146266,2146266,2146266,2146266,2146481);count_cases=0;generic_equal=0
    for flag in (0,1):
      for file in (0,9):
       for index in range(8):
        for position in (0,63,64,191,192,193,2146265,2146266,2146480,2146481):
         for remaining in (0,1,31,16383,16384,16385,65503,65504,65505,(1<<64)-1):
          for i,end in enumerate(limits):put(w,1501216+i*8,end)
          put(w,1501200,flag);put(w,1500256,file);put(w,1501208,index);put(w,1500264,position)
          original=oe['archive_count'](w,remaining);oi=load(w,1501208)
          put(w,1501208,index);actual=ne['archive_count'](w,remaining);ni=load(w,1501208);assert oi==ni
          eligible=flag==1 and file!=0 and ni==2 and limits[2]>position
          expected=min(65504,remaining,limits[2]-position) if eligible else original
          assert actual==expected
          if not eligible:assert actual==original;generic_equal+=1
          count_cases+=1
    controls=[]
    for pattern in (0,(1<<64)-1,0xa5a5a5a5a5a5a5a5,0x0123456789abcdef,0x8000000000000000):
        w[700000:765504]=struct.pack('<Q',pattern)*8188
        put(w,1501200,1);put(w,1500256,9);put(w,1501208,2);reads.clear()
        assert ne['complete_stdout_word_run'](w,65504)==1 and reads==list(range(700000,765504,8))
        controls.append(dict(word=pattern,all_8188_words_read=True))
        for offset in (0,1,7,8,111,24567,32768,65495,65503):
            w[700000+offset]^=1;reads.clear();assert ne['complete_stdout_word_run'](w,65504)==0
            assert all(700000<=a<=765496 for a in reads);w[700000+offset]^=1
    for size in (0,1,16384,16385,65503,65505,65536,(1<<64)-1):
        reads.clear();assert ne['complete_stdout_word_run'](w,size)==0 and reads==[]
    for flag,file,index in ((0,9,2),(1,0,2),(1,9,0),(1,9,1),(1,9,3),(1,9,6),(1,9,7)):
        put(w,1501200,flag);put(w,1500256,file);put(w,1501208,index);reads.clear()
        assert ne['complete_stdout_word_run'](w,65504)==0 and reads==[]
    assert ne['complete_stdout_word_run'](bytearray(4194303),65504)==0
    sys.path.insert(0,str(B/'reference'))
    from tools import generate_hia_cold_qualification_driver as author
    doc=author.document(new,'cold_qualification_driver');hia=author.render_assembly(doc).encode();core=(json.dumps(doc,sort_keys=True,separators=(',',':'))+'\n').encode()
    for name,raw in [('candidate.hepta',hia),('candidate.core.json',core)]:
        with (R/name).open('xb') as f:f.write(raw)
    nfn=len(doc['functions']);blocks=sum(len(f['blocks']) for f in doc['functions']);ops=sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']);assert nfn<=128 and blocks<=1536 and ops<=8192
    after=snapshot(paths);assert before==after
    maps=(json.dumps(dict(before=before,after=after),sort_keys=True,indent=2)+'\n').encode();compressed=gzip.compress(maps,mtime=0)
    with (R/'AUTHOR_INPUT_MAPS.json.gz').open('xb') as f:f.write(compressed)
    assert gzip.decompress(compressed)==maps
    result=dict(schema='hepta.private-uniform-stdout-source-controls.v1',source_head='1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0',status='SOURCE_CONTROLS_AND_NORMAL_CORE_PASS',complete_source_inverse=True,
        changed_original_functions=changed,unchanged_original_functions=len(of)-len(changed),added_functions=['complete_stdout_word_run'],rejected_unrecognized_complete_sources=rejected,
        archive_count_cases=count_cases,generic_count_cases_equal=generic_equal,uniform_word_controls=controls,full_byte_mutation_rejections=45,invalid_scope_rejections=7,invalid_size_rejections=8,
        complete_uniform_bytes=65504,complete_uniform_words=8188,normal_product_source_modified=False,whole_cold_qualified=False,native_calls=0,external_assembler_calls=0,performance_claimed=False,
        candidate_policy=pin(new.encode()),candidate_hia=pin(hia),candidate_core=pin(core),helper=pin(hp.read_bytes()),functions=nfn,blocks=blocks,ops=ops,
        author_input_files=len(paths),all_author_input_bytes_and_physical_identity_unchanged=True,author_input_maps_raw=pin(maps),author_input_maps_gzip=pin(compressed),seconds=time.monotonic()-start,
        limitation='Nonuniform actual op5 stdout may incur a larger pre-read before encoded/consumed length falls back to 16384. Full ordinary op5 execution and runtime benefit remain unqualified.')
    raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    with (R/'SOURCE_CONTROLS.json').open('xb') as f:f.write(raw)
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
