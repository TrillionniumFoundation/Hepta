"""Initialize an unfamiliar local MCP client twice and verify each advertised handoff."""
import asyncio
from base64 import b64decode
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from authoring_service import AUTHORITY,FORMATTER,ROOT,TARGET,VERSION,check,digest,asm


def key(value):
    return digest(json.dumps(value,sort_keys=True,separators=(',',':')).encode())


async def trial(assembler):
    logs=[]
    with TemporaryDirectory() as tmp:
        args=StdioServerParameters(command=sys.executable,cwd=tmp,env={'PATH':''},args=[
            '-IB',str(HERE/'authoring_service.py'),'--assembler',str(assembler)])
        async with stdio_client(args) as (reader,writer),ClientSession(reader,writer) as client:
            await client.initialize()
            tools=(await client.list_tools()).tools
            names=[t.name for t in tools]
            check(names==['hia_source_guide','hia_source_review','hia_asm_guide','hia_asm_build','hia_asm_compare'],
                  'catalog')
            check(tools[1].inputSchema['required']==['source'],'first use')
            async def call(name,args,fail=False):
                r=await client.call_tool(name,args)
                v=r.structuredContent
                check(bool(r.isError)==fail,'unexpected_status',tool=name,detail=str(v)[:125])
                if v:
                    check(v==json.loads(r.content[0].text) and v['schema']==VERSION and
                          all(v[k]==value for k,value in AUTHORITY.items()),'scope')
                if fail:
                    check(not v or v['status']=='rejected' and 'artifact' not in v and 'compact' not in v,'rejection')
                else:
                    check(v and v['status']!='rejected','empty result')
                logs.append(dict(tool=name,request=key(args),response=key(v),rejected=fail))
                return v
            info=await call(names[0],{})
            backend=await call(names[2],{})
            check(info['formatter']==FORMATTER and info['edit_example']==backend['example_compare'],'examples')
            raw=info['source_example']
            note=await call(names[1],raw)
            short=note['compact']
            check(not note['bound'] and note['source_sha256']==digest(raw['source'].encode()) and
                  note['compact_sha256']==digest(short.encode()) and note['core_sha256']==asm.assemble_program(short).sha256,
                  'first review')
            request=note['next_request']
            subject=(await call(request['tool'],request['arguments']))['artifact']
            obj=b64decode(subject['object_base64'],validate=True)
            check(obj.startswith(b'\x7fELF') and digest(obj)==subject['subject']['object_sha256'] and
                  subject['subject']['core_sha256']==note['core_sha256'] and len(subject['semantic_queries'])==5,
                  'verified ELF')
            candidate=await call(names[4],info['edit_example'])
            check(candidate['decision']=='candidate' and candidate['text_byte_delta']<0,'verified edit')
            check((await call(names[4],dict(info['edit_example'],max_text_bytes=1)))['decision']=='neither_fits',
                  'budget')
            await call(names[4],dict(info['edit_example'],candidate=info['edit_example']['candidate'].replace(
                'int.add.wrap','int.sub.wrap')),True)
            await call(names[3],dict(request['arguments'],source_sha256='0'*64),True)
            await call(names[3],dict(request['arguments'],target='unsupported'),True)
            await call(names[1],dict(raw,source_sha256='f'*64),True)
            await call(names[1],dict(raw,source='a'*16385),True)
            await call(names[1],dict(raw,apply=True),True)
            missing=short.replace('exports(combine)\n','')
            v=await call(names[1],dict(source=missing))
            hint=v['suggestion']
            check(not v['next_request'] and hint['changes_public_interface'] and hint['review_again'] and
                  hint['view_sha256']==digest(v['compact'].encode()),'explicit handoff')
            parts=v['compact'].splitlines(keepends=True)
            parts.insert(hint['insert_before_line']-1,hint['text']+'\n')
            repaired=''.join(parts)
            check(repaired==short,'approved change')
            fixed=await call(names[1],dict(source=repaired,source_sha256=digest(repaired.encode())))
            check(fixed['bound'] and fixed['next_request']==request,'rebind')
            err=await call(names[1],dict(source=short.replace('ret(answer)','ret(missing)')),True)
            check(err['line'] is not None and err['column'] is not None,'diagnostic')
            for path in ('benchmarks/hia_upstream_factorial/floor_reference.hepta','experiments/hia_compact/compact.hepta',
                         'examples/hia_selfhost_capacity/continuation/share.hepta'):
                text=(ROOT/path).read_text()
                other=await call(names[1],dict(source=text))
                check(not other['next_request'] and other['core_sha256']==asm.assemble_program(text).sha256 and
                      other['core_sha256']==asm.assemble_program(other['compact']).sha256,'review only')
            check((await call(names[1],raw))==note,'after rejection')
    return dict(logs=logs,tools=names,subject=subject['subject'],delta=candidate['text_byte_delta'],
                diagnostic={k:err[k] for k in ('line','column','reason')},correction=hint,
                counts=dict(total=len(logs),refused=sum(x['rejected'] for x in logs)))


async def main(assembler):
    a=await trial(assembler)
    b=await trial(assembler)
    check(a==b,'restarted output')
    return dict(schema='hia.experimental.agent-authoring-restart.v1',sessions=2,mcp=version('mcp'),
                requests=2*len(a['logs']),same=True,example=a,assembler=digest(assembler.read_bytes()),
                server=digest((HERE/'authoring_service.py').read_bytes()),client=digest(Path(__file__).read_bytes()),
                formatter=FORMATTER,**AUTHORITY)


if __name__=='__main__':
    print(json.dumps(asyncio.run(main(Path(sys.argv[1]).resolve(strict=True))),sort_keys=True,indent=2))
