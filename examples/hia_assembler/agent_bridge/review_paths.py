"""Offer evidence-scoped HIA schedule reviews through an opt-in local MCP."""
import argparse
import asyncio
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from planning import AUTHORITY,Planner,Rejected,check,cost,digest,encoded,read,tool,invoke
import adaptive
import confirmation
import horizon

EVIDENCE='e8e24fe5c23a1b832fc53dd45d40485787e12fd242f3c3e6eaded2e32eade343'
SIGNED='d81faaa5128da56a7efdf0192aef945ef3f8cf9051de3827574f7e7c79d2c40f'
HEX=dict(type='string',pattern='^[0-9a-f]{64}$')
FIELDS={'target':{'type':'string','const':cost.TARGET},'profile_sha256':HEX,'request_sha256':HEX,
        'workload':dict(type='string',minLength=1,maxLength=32),'extra_ns':cost.bounded(confirmation.LIMIT,True)}
TOOLS=[
    tool('hia_review_guide','List the six exact workload traces and their EPYC profile. Start here.',{}),
    tool('hia_review_path','Recompute a reversible HIA schedule. Review requires measured wins over '
         'the prior schedule after your extra cost. Null keeps the old path. Never changes live state.',FIELDS),
]


def load_tools(assembler,base,directory):
    toolchain=read(assembler)
    script=cost.FOLDER/'signed.sh'
    raw=read(cost.FOLDER/'check-signed.json')
    check(digest(raw)==SIGNED and digest(toolchain)==base.assembler,'compiler')
    records=json.loads(raw)
    check(all(digest(read(cost.FOLDER/k))==v for k,v in records['files'].items()) and
          digest(read(cost.FOLDER/'horizon.hepta'))==horizon.SOURCE,'pricing_source')
    signed=subprocess.check_output(['/bin/sh',script],env={'PATH':'/usr/bin:/bin'},timeout=10)
    paired=read(cost.FOLDER/'paired.hepta')
    result=[]
    for name,body,source,image in [('signed',signed,adaptive.SOURCE,adaptive.X86),
                                   ('paired',paired,confirmation.SOURCE,confirmation.X86)]:
        check(digest(body)==source,'source')
        output=invoke(toolchain,body,directory)
        check(digest(output)==image,'executable')
        path=directory/name
        path.write_bytes(output)
        path.chmod(0o500)
        result.append(path)
    return result


def reconstruct(row,price):
    settings=horizon.examples()
    frames=[]
    for name,n,cap in zip(row['periods'],row['batches'],row['caps'],strict=True):
        item=settings[name]
        ceiling=min(item['max_changes'],(item['budget_ns']-item['fixed_ns'])//item['incremental_ns'][0])
        check(cap==max(0,ceiling) and price['per_bit_ns']*cap<=item['budget_ns'],'budget')
        frames.append(adaptive.period(n,cap,item['budget_ns'],price['per_bit_ns'],price['minimum_rates_ns']))
    data=b''.join(frames)
    check(digest(data)==row['request'],'workload')
    return data


class Review:
    def __init__(self,assembler,directory):
        base=Planner(assembler,directory)
        self.signed,self.paired=load_tools(assembler,base,directory)
        evidence=read(cost.FOLDER/'confirmation.json')
        check(digest(evidence)==EVIDENCE,'evidence')
        certified=json.loads(evidence)
        self.samples,measurements=confirmation.observations()
        check(certified['files']==measurements and certified['checker']==digest(read(Path(confirmation.__file__))),
              'measurement_changed')
        manifest=read(cost.FOLDER/'priced.json')
        check(digest(manifest)==json.loads(read(cost.FOLDER/'confirmation-plan.json'))['trial_manifest'],'trial')
        frozen=json.loads(manifest)
        self.refs=[]
        for proposal,prior in zip(base.proposals,base.config['profile']['programs'],strict=True):
            obj=json.loads(proposal)
            self.refs.append(dict(plan=obj['plan'],mask_bit=prior['mask_bit'],proof_queries=obj['proof_queries'],
                                  original=prior['ordinary_sha256'],fold=obj['subject']['final_image_sha256'],
                                  core=obj['subject']['core_sha256']))
        self.profile=dict(target=cost.TARGET,prices=frozen['profile'],calls_per_batch=1<<20,
                          assembler=base.assembler,solver=adaptive.X86,checker=confirmation.X86,
                          programs=self.refs,evidence=EVIDENCE,measurements=measurements,
                          trial=digest(manifest),rule=confirmation.PLAN)
        self.pin=digest(encoded(self.profile))
        self.cases={r['name']:r for r in frozen['cases']}
        self.traces={}
        check(len(self.cases)==6 and self.cases.keys()==self.samples.keys(),'traces')
        for k,r in self.cases.items():
            packet=reconstruct(r,self.profile['prices'])
            self.traces[k]=packet
            check(self.solve(k)==r['path'] and self.verdict(k,0)==certified['rows'][k]['zero_cost_decision'],
                  'prior_observation')

    def solve(self,key):
        row=self.cases[key]
        raw=self.traces[key]
        check(digest(raw)==row['request'] and digest(read(self.signed))==adaptive.X86,'changed_plan')
        score,*path=adaptive.replay([self.signed],raw)
        check((score,path)==(row['score_ns'],row['path']) and path[-1]==0,'path')
        return path

    def verdict(self,key,fee):
        check(digest(read(self.paired))==confirmation.X86,'changed_checker')
        return confirmation.evaluate([self.paired],self.samples[key],fee)

    def request(self,name,args):
        check(self.pin==digest(encoded(self.profile)),'profile')
        if name=='hia_review_guide':
            check(not args,'shape')
            traces=[]
            for k,r in self.cases.items():
                sample=dict(target=cost.TARGET,profile_sha256=self.pin,request_sha256=r['request'],
                            workload=k,extra_ns=None)
                traces.append(dict(example=sample,periods=r['periods'],batches=r['batches'],caps=r['caps']))
            return dict(status='ready',profile=self.profile,profile_sha256=self.pin,traces=traces,
                        policy='Only these exact traces on the recorded EPYC host. Counts are five free then '
                        'five chain batches ordered by arity 2 to 6. Match your context before requesting. '
                        'Extra nanoseconds cover model, network, verification, build and restart left out of '
                        'both paths. Use null when unknown. Zero requires explicit justification by the caller. '
                        'Four launches of eight pairs on reused workloads. At least seven strict wins in each '
                        'launch. Review only. No object delivery or activation.')
        check(name=='hia_review_path' and set(args)==set(FIELDS),'shape')
        key=args['workload']
        check(type(key) is str and key in self.cases and args['target']==cost.TARGET and
              args['profile_sha256']==self.pin and args['request_sha256']==self.cases[key]['request'],'context')
        fee=args['extra_ns']
        check(fee is None or type(fee) is int and 0<=fee<=confirmation.LIMIT,'cost')
        previous=self.cases[key]['greedy']
        candidate=self.solve(key)
        if fee is None:
            result=dict(decision='retain',reason='unknown_cost',extra_ns=None,proposed=candidate,
                        review_path=previous,wins=None)
        else:
            result=self.verdict(key,fee)
        return dict(status='checked',workload=key,request_sha256=args['request_sha256'],profile_sha256=self.pin,
                    evidence=EVIDENCE,previous=previous,verified_candidates=self.refs,**result)


async def serve(service):
    app=Server('hia-path-review',version='1.0.0',instructions='Use hia_review_guide to identify measured traces.')
    lock=asyncio.Lock()

    @app.list_tools()
    async def tools():
        return TOOLS

    @app.call_tool()
    async def call(name,arguments):
        async with lock:
            try:
                reply=service.request(name,arguments)
            except Rejected as exc:
                reply=exc.fields
            except Exception:
                reply=dict(status='rejected',reason='validation_failed')
        result=dict(schema='hia.experimental.path-review-mcp.v1',**reply,**AUTHORITY)
        return types.CallToolResult(isError=reply['status']=='rejected',structuredContent=result,
            content=[types.TextContent(type='text',text=json.dumps(result,sort_keys=True,allow_nan=False))])

    async with stdio_server() as (reader,writer):
        await app.run(reader,writer,app.create_initialization_options())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assembler',required=True,type=Path)
    args=parser.parse_args()
    with TemporaryDirectory() as tmp:
        asyncio.run(serve(Review(args.assembler,Path(tmp))))
