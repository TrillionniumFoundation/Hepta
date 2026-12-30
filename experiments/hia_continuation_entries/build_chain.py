"""Replay source packaging and compiler-control requests with fixed repository inputs."""
from functools import lru_cache
from pathlib import Path
import argparse
import json
import struct
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import replay_states as rs
from replay_states import need,pin,digest
import machine_chain as machine

HEAD='examples/hia_bootstrap/'
PROFILE={
    'core_pair_bridge':((b'PF','native_filter_packer'),),
    'workspace_bridge':((b'PM','native_filter_packer'),),
    'agent_stdio_build':((b'P','agent_stdio_packer'),),
    'publication_build':((b'P','artifact_publication_packer'),),
    'core_json_build':((b'P','core_json_cli_packer'),),
    'filter_build':((b'PS','native_filter_packer'),(b'PJ','agent_snapshot_json_packer')),
    'controller_tools_build':((b'P','native_observer_packer'),),
    'source_build_bootstrap':((b'P','source_build_packer'),),
}
MANIFEST={
    'backend_build':(65,'core_lowering_pool','core_lowering_pool','core-lowering-unit',1),
    'machine_build':(1,'machine_state','machine-state','machine-state',1),
    'worker_build':(129,'worker_report','worker-report','worker-report',1),
    'runtime_manifest':(69,'machine_encoding','machine-encoding','machine-encoding',2),
    'core_pair_build':(112,'core_patch','core-patch-patch','core-patch',1),
}
SPECIAL=('source_envelope','installed_release_build','candidate_build','continuation_build','composite_build',
         'store_cost_build','leaf_build','source_build_policy')


def q(*values):
    return struct.pack('<'+'Q'*len(values),*values)


def row(name):
    return ledger[HEAD+name+'.hepta']


def raw(name):
    return pin(rs.root/row(name)['path'],row(name)['v1_sha256'])


@lru_cache(maxsize=16)
def component(name):
    pair=row(name)
    need(pair['command']==['flat'],'expected flat component')
    content=rs.e.build(rs.e.COMPILER_PATH,raw(name))
    need(len(content)==pair['bytes'] and digest(content)==pair['sha256'],'component identity')
    return content


def bundle(*members):
    data=b'HIAREL01'+q(len(members),0)
    for title,content in members:
        data+=q(len(title),256,len(content))+title+content
    return data


def pretty(doc):
    return (json.dumps(doc,sort_keys=True,indent=2)+'\n').encode()


def trials(name):
    if name in PROFILE:
        for prefix,module in PROFILE[name]:
            source=raw(module)
            need(source.splitlines()[0]==b'hia-asm.v1 hepta.hia.program.v8 '+module.encode(),'source header')
            expected=source.replace(b' '+module.encode()+b'\n',b' selfhost_exec\n',1)
            yield 'entry-name-'+module,prefix+source,expected
    elif name in MANIFEST:
        op,module,path,protocol,version=MANIFEST[name]
        compiler=rs.e.COMPILER
        image=digest(component(module))
        source=digest(raw(module))
        request=bytes([op])+bytes.fromhex(compiler+image+source)
        expected=dict(schema=f'hepta.hia.{protocol}-native.v{version}',image_path=path+'.image.bin',
                      compiler_sha256=compiler,image_sha256=image,source_sha256=source)
        yield 'identity-'+module,request,pretty(expected)
    elif name=='source_envelope':
        src=raw('machine_encoding')
        yield 'encoder-source',b'E'+q(len(src))+src,bundle((b'machine_encoding.hepta',src))
    elif name in ('installed_release_build','candidate_build','leaf_build'):
        # Valid short sources with the profiles' required module identifiers.
        # Replacing the body avoids mistaking a static module header for a content check.
        from samples import TINY
        from hepta.hia_agent_assembly import assemble_program
        op,module={'installed_release_build':(b'W','installed_release_ledger'),
                   'candidate_build':(b'W\x01','agent_journal'),
                   'leaf_build':(b'P\x01','scalar_leaf_native')}[name]
        src=TINY.replace(b' fixture\n',b' '+module.encode()+b'\n',1)
        assemble_program(src)
        expected=(TINY.replace(b' fixture\n',b' selfhost_exec\n',1) if name=='leaf_build'
                  else bundle(((module+'.hepta').encode(),src)))
        yield 'short-'+module,op+src,expected
    elif name=='continuation_build':
        from units import ABI
        for opcode,family in enumerate(('execution_observation','core_lowering','core_emitter','byte_wrapper','machine_object'),1):
            abi=json.loads(pin(rs.root/('docs/HIA_'+family.upper()+'_ABI.json'),ABI[family]))
            modes=sorted(abi['modes'].values(),key=lambda item:item['number'])
            table=b''.join(q(m['number'],m['arity']) for m in modes)
            sizes=[len(component('continuation_policy')),len(component(family+'_pool'))]
            sizes.extend(row(n)['bytes'] for n in abi['units'])
            header=q(sizes[0],len(abi['units']),abi['workspace_bytes'],abi['output_bytes'],
                     abi['pool_bytes'],abi['literal_count'],len(modes),*sizes[1:])
            yield family,bytes([opcode])+q(*sizes),b'HIACTPK1'+header+table
    elif name=='composite_build':
        families=('admit','advanced','records','render','terms')
        keys={n:digest(raw('composite_function_'+n)) for n in families}
        types=digest(raw('composite_types'))
        helpers=digest(raw('task_helpers'))
        for letter,profile in [('F','functions'),('C','constructor'),('O','outer')]:
            parts=[]
            sub=families if letter=='F' else ('owner','render')
            record=dict(kernels={n:n+'/manifest.json' for n in sub},types_source_sha256=types,
                        schema='hepta.hia.composite-'+profile+'-native.v1')
            if letter=='O':
                parts.extend(keys.values())
                record['function_sources_sha256']=keys
            if letter!='C':
                parts.append(helpers)
                record['helpers_source_sha256']=helpers
            request=letter.encode()+bytes.fromhex(''.join(parts)+types)
            yield profile,request,pretty(record)
    elif name=='store_cost_build':
        for role in range(2):
            yield 'role-'+str(role),b'A'+bytes([role]),q(role)


def direct(name):
    from samples import Case
    path=HEAD+name+'.hepta'
    pair=row(name)
    wide=pair['command']==['exec-wide']
    ref=rs.e.admit(raw(name),wide)
    ordinary,body=rs.e.package(pair,raw(name),wide)
    need(digest(ordinary)==previous[path],'ELF')
    checks=[]
    for label,request,expected in trials(name):
        capacity=max(1024,len(expected))
        trial=Case(label,'build',request,capacity,4096,a=capacity)
        vm=rs.replay.vm(ref,trial)
        code,out,state,ticks=vm
        need(code==len(expected) and out[:code]==expected,
             (name,label,code,len(expected),out[:80],expected[:80]))
        evidence=rs.replay.observe(body,trial,vm,ordinary,wide)
        checks.append(dict(case=label,bytes=len(request),input=digest(request),returned=code,
                           output=digest(expected),ticks=ticks,**evidence))
    need(bool(checks),'untested input')
    return dict(path=path,object=pair['sha256'],elf=previous[path],checks=checks)


def policy(inventory):
    # Drive the build state machine through actual compilation. Do not execute the produced component.
    module='source_build_policy'
    work=1114112
    out=131072
    image=machine.Paired(module,out,work,inventory)
    target=image.prepare(out,work)
    source=raw('machine_encoding')
    content=component('machine_encoding')
    label=b'machine_encoding.hepta'
    envelope=bundle((label,source))
    expected=bundle((label,source),(label+b'.bin',content))
    result=bytes(out)
    state=bytearray(work)
    checks=[]
    for phase,reply,action in [(0,0,1),(1,0,2),(2,1,3),(3,0,2),(2,3,7)]:
        state[:8]=q(phase)
        packet=q(1,5)+b'build' if phase==0 else envelope
        if phase==3:
            off,length=struct.unpack_from('<QQ',state,56)
            need(packet[off:off+length]==source,'selection')
            returned=rs.e.build(rs.e.COMPILER_PATH,packet[off:off+length])
            need(returned==content,'compiler result')
            state[72:80]=q(len(returned))
            state[65536:65536+len(returned)]=returned
        oracle,ticks=machine.vm(image,packet,result,bytes(state))
        request=result+bytes(state)+packet
        run=rs.e.limited_entry(target,request,False)
        need(run.returncode==0 and not run.stderr and run.stdout==oracle,'build transition')
        result=run.stdout[:out]
        state=bytearray(run.stdout[out:-4])
        code,=struct.unpack_from('<I',run.stdout,out+work)
        need((code,state[16:24])==(reply,q(action)),('policy',phase,code,state[:24]))
        checks.append(dict(case='build-'+str(len(checks)),phase=phase,action=action,bytes=len(packet),
                           request=digest(request),output=digest(result),workspace=digest(state),ticks=ticks,
                           returned=code,adapter=next(iter(image.frames.values()))))
    need(state[88:96]==q(len(expected)) and result[:len(expected)]==expected,'bundle contents')
    return dict(path=image.path,object=image.pair['sha256'],elf=image.original,checks=checks,
                component=digest(content),component_bytes=len(content),input_bundle=digest(envelope),
                pair=digest(expected),pair_bytes=len(expected))


def main():
    global ledger,previous
    p=argparse.ArgumentParser(description=__doc__)
    for option in ('root','compiler','allocator','ledger','entries','tests','scratch'):
        p.add_argument('--'+option,type=lambda n:Path(n).resolve(strict=True),required=True)
    args=p.parse_args()
    gaps={row['path'] for row in map(json.loads,pin(args.tests/'remaining.jsonl',rs.SUPPORT['remaining.jsonl']).splitlines())}
    with rs.setup(args) as inventory:
        machine.adapter()
        ledger,previous,_=inventory
        errors=[]
        for name in (*PROFILE,*MANIFEST,*SPECIAL):
            need(HEAD+name+'.hepta' in gaps,'unbound role')
            try:
                proof=policy(inventory) if name=='source_build_policy' else direct(name)
            except Exception as err:
                proof=dict(name=name,error=repr(err)[:500])
                errors.append(name)
            print(json.dumps(proof,sort_keys=True,separators=(',',':')),flush=True)
        need(not errors,errors)


if __name__=='__main__':
    main()
