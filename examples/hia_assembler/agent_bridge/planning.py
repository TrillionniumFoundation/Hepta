"""Separate local MCP service for batch evaluation and reuse of five verified proposals."""
import argparse
import asyncio
from base64 import b64decode
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from server import tool
from backend import AUTHORITY,Backend,LINK_IMAGE,Rejected,check,digest,read
import cost
from portfolio import Evidence,source,encoded
from experiments.hia_multi_leaf.build import invoke

sys.path.insert(0,str(cost.FOLDER))
import batch_plan as batch

MAX_JOBS=64
RECEIPTS='6305c73601dea7d3e2e1dd6fcfd9ce12c68c50eb12a563c314bf0032626fae92'
JOB=dict(type='object',properties=cost.FIELDS,required=list(cost.FIELDS),additionalProperties=False)
TOOLS=[
    tool('hia_plan_guide','Discover the fixed hardware, cost units, assembler, proof scope and examples.',{}),
    tool('hia_plan_batch','Find a robust mask for each job. Only measured and verified jobs can return '
         'objects for review. Never switches code.',
         {'jobs':dict(type='array',items=JOB,minItems=1,maxItems=MAX_JOBS),
          'include_objects':dict(type='boolean')}),
]


class Planner:
    def __init__(self,assembler,directory):
        compiler=Backend(assembler,'fused',folds=True,linker='hia')
        self.assembler=compiler.pin
        self.evidence=Evidence()
        self.config=cost.guide()
        profile=self.config['profile']
        check(digest(encoded(profile))==batch.PROFILE,'profile')
        proof=read(cost.FOLDER/'portfolio.json')
        check(digest(proof)==RECEIPTS,'observations')
        record,=[r for r in json.loads(proof)['records'] if r['assembler']==self.assembler]
        self.history={r['request']:r for r in record['results']}
        subjects={obj['plan']:obj for obj in self.history[digest(encoded(
            self.evidence.cases['all']['request']))]['objects']}
        code=read(cost.FOLDER/'plan.hepta')
        check(digest(code)==batch.SOURCE,'plan_source')
        executable=invoke(compiler.code,code,directory)
        check(digest(executable)==batch.X86,'planner')
        self.tool=directory/'planner'
        self.tool.write_bytes(executable)
        self.tool.chmod(0o500)
        example=compiler.dispatch('hia_asm_guide',{})['example_fold']
        # Nothing is available until all old/new pairs have been rebuilt and validated.
        self.proposals=[]
        for i,program in enumerate(profile['programs']):
            raw=source(i+2)
            args=dict(example,source=raw.decode('ascii'),source_sha256=digest(raw),
                      plan=program['plan'],max_text_bytes=8+(i+2)*3)
            r=compiler.dispatch('hia_asm_fold',args)
            check(r['status']=='verified' and r['decision']=='candidate' and
                  r['assembler_sha256']==compiler.pin and r['plan']==program['plan'] and
                  r['original']['linker_sha256']==LINK_IMAGE,'comparison')
            for kind,field in [('ordinary','original'),('fold','candidate')]:
                s=r[field]['subject']
                check(s['core_sha256']==program['core_sha256'] and s['entry_symbol']=='combine' and
                      s['final_image_sha256']==program[kind+'_sha256'],'image')
            candidate=r['candidate']
            row=dict(plan=program['plan'],source=digest(raw),subject=candidate['subject'],
                     proof_queries=digest(encoded(candidate['queries'])))
            check(row==subjects[row['plan']],'proof_changed')
            row['object_base64']=candidate['object_base64']
            self.proposals.append(encoded(row))
        check(len(self.proposals)==5,'incomplete')
        self.manifest=digest(encoded([digest(p) for p in self.proposals]))

    def request(self,name,args):
        if name=='hia_plan_guide':
            check(not args,'unexpected_argument')
            return dict(status='ready',model=self.config,source=batch.SOURCE,scorer=batch.X86,
                        context=batch.CONTEXT,assembler=self.assembler,linker=LINK_IMAGE,
                        verified_objects=self.manifest,limit=MAX_JOBS,
                        example=dict(jobs=[self.evidence.cases['mixed']['request'],self.config['example']],
                                     include_objects=False),
                        policy='Review only. Maximize the minimum net saving across three measurements. '
                        'An unknown cost, new unmeasured mixture or any observed loss returns no object. '
                        'Prices are forecasts. Include start, build, proof, switch and rollback costs. '
                        'Results do not authorize deployment. Supply only this exact target profile.')
        check(name=='hia_plan_batch' and set(args)=={'jobs','include_objects'},'shape')
        jobs=args['jobs']
        check(type(jobs) is list and 0<len(jobs)<=MAX_JOBS and type(args['include_objects']) is bool,'limits')
        for j in jobs:
            cost.frames(j,self.config['profile'])
        report=batch.checked(self.tool,jobs)
        check(self.manifest==digest(encoded([digest(p) for p in self.proposals])),'changed_cache')
        output=[]
        for j,decision in zip(jobs,report['results']):
            key=digest(encoded(j))
            prior=self.history.get(key)
            objects=[]
            reason=decision.get('reason','unmeasured_mix')
            if prior:
                mask=prior['assessment']['mask']
                reason=prior['assessment']['reason']
                if mask:
                    check(mask==decision['mask'] and decision['decision']=='review','candidate_selection')
                    for i,raw in enumerate(self.proposals):
                        if not mask&(1<<i):
                            continue
                        row=json.loads(raw)
                        body=row.pop('object_base64')
                        check(digest(b64decode(body,validate=True))==row['subject']['object_sha256'] and
                              row==prior['objects'][len(objects)],'object_identity')
                        if args['include_objects']:
                            row['object_base64']=body
                        objects.append(row)
                    check(len(objects)==mask.bit_count(),'missing_plan')
            output.append(dict(request=key,pricing=decision,decision='review' if objects else 'retain',
                               reason=reason,objects=objects))
        return dict(status='modeled',results=output,scorer=report['tool'],verified_objects=self.manifest,
                    priced=report['priced'],context=batch.CONTEXT)


async def serve(planner):
    app=Server('hia-context-planner',version='1.0.0',instructions='Start with hia_plan_guide.')
    lock=asyncio.Lock()

    @app.list_tools()
    async def tools():
        return TOOLS

    @app.call_tool()
    async def call(name,arguments):
        async with lock:
            try:
                answer=planner.request(name,arguments)
            except Rejected as exc:
                answer=exc.fields
            except Exception:
                answer=dict(status='rejected',reason='validation_failed')
        answer=dict(schema='hia.experimental.plan-mcp.v1',**answer,**AUTHORITY)
        return types.CallToolResult(isError=answer['status']=='rejected',structuredContent=answer,
            content=[types.TextContent(type='text',text=json.dumps(answer,sort_keys=True,allow_nan=False))])

    async with stdio_server() as (reader,writer):
        await app.run(reader,writer,app.create_initialization_options())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assembler',required=True,type=Path)
    args=parser.parse_args()
    with TemporaryDirectory() as tmp:
        asyncio.run(serve(Planner(args.assembler,Path(tmp))))
