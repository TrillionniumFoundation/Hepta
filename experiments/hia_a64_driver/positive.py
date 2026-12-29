"""Exercise 37 additional pinned executable pairs with application-specific requests."""
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from execute import fixed,LOCK
from replay import HEAD,ROOT,QEMU,X86,need,pin,emit,files_at


def run(qemu,images,x86):
    fixed(qemu,QEMU)
    fixed(x86,X86)
    _,files=files_at(HEAD)
    docs=json.loads(fixed(HERE/'explicit.json',LOCK))
    prior=json.loads((HERE/'execution.json').read_bytes())['remaining']
    entries={r['path'][:-6]:r for r in docs['rows']}
    rows={}
    def raw(name):
        return files['examples/hia_bootstrap/'+name+'.hepta']
    def piece(folder,file):
        return (ROOT/'examples'/('hia_'+folder+'_author')/file).read_bytes()
    def flat(name):
        with TemporaryDirectory() as tmp:
            code,b=emit([x86],raw(name),tmp)
            need(not code,name)
            return b
    def item(body):
        return pack('<Q',len(body))+body
    def trial(key,data,expected=None):
        if '/' not in key:
            path='examples/hia_bootstrap/'+key
        elif key.startswith('examples/'):
            path=key
        else:
            path='experiments/'+key
        entry=entries[path]
        need(entry['path'] in prior,key+' already positive')
        with TemporaryDirectory() as tmp:
            for kind in ('x86','arm'):
                rec=entry[kind]
                f=Path(tmp)/kind
                f.write_bytes(fixed(images/rec['file'],rec['sha256']))
                f.chmod(0o500)
            x=emit([Path(tmp)/'x86'],data,tmp)
            a=emit([qemu,Path(tmp)/'arm'],data,tmp)
            need(a==x and (not a[0] or not a[1]),key+' differs')
            code,out=a
            need(not code and out,path+' missing success')
            if expected is not None:
                need(out==expected,path+' reference')
            rows.setdefault(entry['path'],[]).append(dict(request=pin(data),response=pin(out),
                     input_bytes=len(data),output_bytes=len(out),reference=expected is not None))
            return out
    # Use deterministic nonsecret digest fields for manifest serialization only.
    digests=bytes(range(96))
    for name,tag in [('machine_build',1),('backend_build',65),('worker_build',129),('core_loan_module_build',145),
                     ('runtime_manifest',67)]:
        result=trial(name,bytes([tag])+digests)
        if result:
            doc=json.loads(result)
            need(all(digests[i:i+32].hex() in doc.values() for i in (0,32,64)),name)
    trial('candidate_build',b'M\1'+digests)
    trial('composite_build',b'F'+digests[:64])
    trial('continuation_build',b'\1'+pack('<9Q',*range(1,10)))
    trial('installed_release_build',b'W'+raw('installed_release_ledger'))
    trial('leaf_build',b'P\1'+raw('scalar_leaf_native'))
    trial('store_cost_build',b'A\0')
    for name,role,source in [
            ('agent_stdio_build',b'','agent_stdio_packer'),
            ('controller_tools_build',b'','native_observer_packer'),
            ('core_json_build',b'','core_json_cli_packer'),
            ('core_pair_bridge',b'F','native_filter_packer'),
            ('filter_build',b'S','native_filter_packer'),
            ('workspace_bridge',b'M','native_filter_packer'),
            ('publication_build',b'','artifact_publication_packer')]:
        original=raw(source)
        trial(name,b'P'+role+original,b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n'+original.split(b'\n',1)[1])
    writer=flat('agent_transaction_writer')
    trial('agent_transaction_build',b'FS'+item(writer),b'HIAWPK01'+item(writer))
    sample=raw('source_build_bootstrap')
    for key in ['source_build_bootstrap','source_envelope']:
        trial(key,b'L'+sample,item(sample))
    initializer=flat('selfhost_keyword_table')
    semantic=flat('selfhost_keyword_core')
    record=b'\0'+item(initializer)+semantic
    frame=trial('keyword_frame',record)
    if frame:
        out=trial('keyword_packer_cli',frame)
        need(pin(out)=='a834f44da472b4c5d27d3ee733395f7254350b7030a94c19def916b250716d2d','keyword compiler')
    trial('examples/hia_assembler/cli_frame',b'\0'+item(flat('assembly_v2_frontend'))+flat('selfhost'))
    trial('examples/hia_author_kit/framer',b'Hselfhost.hepta\n')
    trial('examples/hia_function_author/assemble',piece('function','exec8.hia.inc')+raw('core_json_cli_packer'))
    trial('examples/hia_keyword_author/author',piece('keyword','format.hia.inc')+piece('keyword','keywords.txt'),
          raw('selfhost_keyword_table'))
    trial('examples/hia_machine_author/compose',b'R'+raw('machine_encoding'))
    trial('examples/hia_renderer_author/compose',piece('renderer','renderer_entry.hia.inc')+raw('core_json_frontend'),
          raw('assembly_renderer'))
    target='borrowed_write_module_frontend'
    stage=trial('examples/hia_function_author/assemble',piece('profile',target+'.hia.inc')+raw('borrowed_module_frontend'))
    if stage:
        trial('examples/hia_profile_author/specialize',b'F2'+stage,raw(target))
    trial('hia_multi_leaf/emit',b'a+b')
    obj=trial('hia_multi_leaf/native/object',b'a+b:combine')
    if obj:
        image=trial('hia_multi_leaf/native/link',obj)
        ref=json.loads((HERE.parent/'hia_multi_leaf/native/links.json').read_bytes())['rows'][0]
        need(pin(image)==ref['fold']['image'],'linked image')
    front=raw('assembly_core_frontend')
    trial('hia_workspace_stream/frame',b'R'+front,
          b'hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n'+front.split(b'\n',1)[1])
    plan=pack('<3Q',2,2,2)+pack('<10Q',1,0,19,1,1,2,20,39,0,0)+bytes((0,1,0,0))
    part=item(b'{"name":"f1"}')
    trial('hia_workspace_writer/writer',plan+pack('<4QB',0,0,1,5,9)+b'probe'+part)
    back=trial('hia_wide_direct/shim',raw('selfhost'))
    need(pin(back)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','original B3')
    sys.path.insert(0,str(HERE.parent/'hia_owner_transition'))
    from vectors import cases
    for label,code,payload in cases():
        if code:
            trial('hia_owner_transition/gate',payload,pack('<Q',code))
    need(len(rows)==37,'positive paths')
    return dict(pairs=sum(map(len,rows.values())),programs=len(rows),cases=rows,
                schema='hia.experimental.application-requests.v1',images=LOCK,checker=pin(Path(__file__).read_bytes()),
                remaining=[r for r in prior if r not in rows],host_execution='Linux x86-64 and QEMU AArch64',
                products_executed=False,all_outputs_independently_validated=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
