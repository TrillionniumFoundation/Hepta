"""Read-only authoring help and checked x86-64 object proposals over MCP stdio."""
import argparse
import asyncio
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from server import tool,TOOLS,TEXT,HASH
from backend import Backend,ROOT,AUTHORITY,MAX_SOURCE,TARGET,Rejected,admit,check,digest,read
from experiments.hia_multi_leaf.build import invoke
from hepta import hia_agent_assembly as asm

VERSION='hepta.hia.local-authoring.mcp.v1'
FORMATTER='7b53a7a73e2e77ec79071e06731db0418a56cc117d79586e11bc7a7c9284c02c'
SOURCE='0d0d644ae3e29d5c6c25af34893ae43f0ec8ccf3575bb56b8423d4252472f87e'
review=tool('hia_source_review','Check v1/v2 source, return a short equivalent v2 view, and suggest the next '
            'explicit request when eligible. Supply source_sha256 to bind to an existing snapshot.',{'source':TEXT})
review.inputSchema['properties']['source_sha256']=HASH
CATALOG=[tool('hia_source_guide','Learn HIA syntax, constraints and first steps without a source digest.',{}),
         review,*TOOLS]


class Authoring:
    def __init__(self,assembler):
        self.backend=Backend(assembler,'fused',linker='hia')
        text=read(ROOT/'experiments/hia_compact/compact.hepta')
        check(digest(text)==SOURCE,'formatter_source')
        asm.assemble_program(text)
        with TemporaryDirectory() as folder:
            self.formatter=invoke(self.backend.code,text,Path(folder))
        check(digest(self.formatter)==FORMATTER,'formatter_image')

    def guide(self):
        spec=asm.assembly_language_profile()
        sample=self.backend.dispatch('hia_asm_guide',{})
        # The caller has no prior digest. Only the first review uses an unbound example.
        return dict(status='ready',headers=spec['accepted_headers'],schemas=spec['core_schemas'],
                    max_source_bytes=MAX_SOURCE,syntax=spec['v2_conveniences'],formatter=FORMATTER,
                    sequence=['hia_source_review','hia_asm_build','hia_asm_compare'],
                    rules=['Start with the schema and module, then optional exports, then typed functions.',
                           'Name an entry block. Only its parameters may use (*), and must match the signature.',
                           'Use each SSA name once. Spell overflow, effects, borrowing and release explicitly.',
                           'End every block with a terminator. End each function with end.',
                           'Review canonicalizes checked Core and drops comments. Keep your original file.',
                           'A missing export requires a separate edit and review. Compare keeps the interface.',
                           'The host must independently check the original digest before acting on any proposal.'],
                    scope=sample['scope'],operations=sample['operations'],target=TARGET,
                    source_example={'source':sample['example_compare']['original']},
                    edit_example=sample['example_compare'],approval='No write, execution or automatic deployment.')

    def review(self,args):
        check(set(args) in ({'source'},{'source','source_sha256'}),'review_shape')
        text=args['source']
        check(type(text) is str,'source_type')
        raw=text.encode()
        check(0<len(raw)<=MAX_SOURCE,'source_size')
        key=digest(raw)
        check(args.get('source_sha256',key)==key,'stale_source')
        try:
            core,mapping=asm.assemble_program_with_map(raw,source_name='source')
            normal=asm.render_assembly(core).encode()
        except asm.HIAAssemblyRejected as err:
            raise Rejected(err.code,source_sha256=key,line=err.line,column=err.column,phase=err.phase,
                           detail=str(err)[:320]) from None
        check(mapping['core_sha256']==core.sha256 and mapping['source_sha256']==key,'source_map')
        check(digest(self.formatter)==FORMATTER,'changed_formatter')
        with TemporaryDirectory() as folder:
            short=invoke(self.formatter,normal,Path(folder))
        check(len(short)<=len(normal) and short.startswith(b'hia-asm.v2 '),'representation')
        view=short.decode('utf-8')
        rebuilt=asm.assemble_program(short)
        check(core.canonical_bytes==rebuilt.canonical_bytes,'core_change')
        doc=core.as_dict()
        result=dict(status='reviewed',source_sha256=key,bound='source_sha256' in args,core_sha256=core.sha256,
                    schema_version=doc['schema'],input_bytes=len(raw),v1_bytes=len(normal),v2_bytes=len(short),
                    compact=view,compact_sha256=digest(short),formatter=FORMATTER,
                    next_request=None,build_profile='outside',original_replaced=False)
        if len(short)>MAX_SOURCE:
            result['reason']='compact_view_exceeds_build_input'
            return result
        try:
            admit(view,'source')
        except Rejected as reason:
            result['reason']=reason.fields['reason']
            if doc['schema']=='hepta.hia.program.v8' and len(doc['functions'])==1 and 'exports' not in doc:
                fn=doc['functions'][0]['name']
                suggestion='exports('+fn+')'
                lines=view.splitlines(keepends=True)
                proposed=lines[0]+suggestion+'\n'+''.join(lines[1:])
                try:
                    admit(proposed,'suggested')
                except Rejected:
                    pass
                else:
                    result['suggestion']=dict(view_sha256=digest(short),insert_before_line=2,text=suggestion,
                       changes_public_interface=True,review_again=True)
            return result
        result.update(build_profile='single-u8-export',next_request=dict(tool='hia_asm_build',
                      arguments=dict(target=TARGET,source=view,source_sha256=digest(short))))
        return result

    def request(self,name,args):
        if name=='hia_source_review':
            return self.review(args)
        if name=='hia_source_guide':
            check(not args,'shape')
            return self.guide()
        return self.backend.dispatch(name,args)


async def serve(path):
    service=Authoring(path)
    app=Server('hia-local-authoring',version='1.0.0',
               instructions='Begin with hia_source_guide. Review trusted local code only.')
    lock=asyncio.Lock()

    @app.list_tools()
    async def catalog():
        return CATALOG

    @app.call_tool()
    async def call(name,arguments):
        async with lock:
            try:
                value=service.request(name,arguments)
            except Rejected as exc:
                value=exc.fields
            except Exception as exc:
                value=dict(status='rejected',reason='authoring_or_proof_failure',kind=type(exc).__name__)
        value=dict(schema=VERSION,**value,**AUTHORITY)
        return types.CallToolResult(isError=value['status']=='rejected',structuredContent=value,
            content=[types.TextContent(type='text',text=json.dumps(value,sort_keys=True,allow_nan=False))])

    async with stdio_server() as (reader,writer):
        await app.run(reader,writer,app.create_initialization_options())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assembler',type=Path,required=True)
    asyncio.run(serve(parser.parse_args().assembler))
