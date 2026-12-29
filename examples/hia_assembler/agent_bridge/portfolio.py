"""Local agent client that binds one context to exact, independently checked objects."""
import argparse
import asyncio
from base64 import b64decode
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from trial import check,encoded,digest,ROOT
from backend import AUTHORITY,COMPILERS,LINK_IMAGE
from experiments.hia_assembler_android.multi_u8 import source
import cost

sys.path.insert(0,str(cost.FOLDER))
from context import choose
from compare_mix import summary
from reprice import run, CALIBRATION, PREDICTION

FROZEN=cost.FOLDER/'forecast.json'
REPORT='5239800094d2a71e3e03876285a4f8304c73acaf5497a9892e53681be7479662'


class Evidence:
    def __init__(self):
        check(digest(FROZEN.read_bytes())==PREDICTION,'forecast')
        self.cases=json.loads(FROZEN.read_bytes())['forecasts']
        self.rates=[run(p)['signed_paired_minimum_ns'] for p in (
                    CALIBRATION,CALIBRATION.with_name('run2.json'),cost.FOLDER/'held-1.json')]
        raw=(cost.FOLDER/'mix-summary.json').read_bytes()
        check(digest(raw)==REPORT and json.loads(raw)==summary(),'mixed evidence')
        self.observed=json.loads(raw)['workloads']

    def screen(self,request,answer):
        check(answer['request_sha256']==digest(encoded(request)) and
              answer['profile_sha256']==request['profile_sha256'],'input changed')
        if answer['status']=='unknown':
            check(answer['decision']=='retain','unknown outcome')
            return dict(mask=0,reason='incomplete_costs')
        first=choose(request,self.rates[:1])
        check(answer['status']=='modeled' and first['mask']==answer['best']['mask'] and
              first['net_ns']==answer['best']['net_ns'],'single-run disagreement')
        guard=choose(request,self.rates)
        decision=dict(forecast=first,guard=guard,mask=0)
        if not guard['mask']:
            return dict(**decision,reason='no_positive_worst_case')
        # Exact match including fees, budget and proposal. Do not interpolate.
        label=next((k for k,c in self.cases.items() if c['request']==request),None)
        if not label or label not in self.observed:
            return dict(**decision,reason='unmeasured_mix')
        measured=self.observed[label]['guard']
        check(measured['mask']==guard['mask'] and measured['forecast_fee_ns']==guard['fee_ns'],
              'different policy')
        stats=measured['paired_observations']
        decision.update(workload=label,measured=stats)
        if stats['min_ns']<=0 or stats['faster']!=stats['pairs'] or stats['pairs']!=24:
            return dict(**decision,reason='mixed_observations')
        decision['mask']=guard['mask']
        return dict(**decision,reason='observed_candidate')


async def session(assembler,compiler,requests,include_objects):
    retained=Evidence()
    with TemporaryDirectory() as tmp:
        params=StdioServerParameters(command=sys.executable,cwd=tmp,env={'PATH':''},args=[
            '-IB',str(HERE/'server.py'),'--assembler',str(assembler),'--compiler',compiler,
            '--linker','hia','--folds','--costs'])
        async with stdio_client(params) as (read,write), ClientSession(read,write) as client:
            hello=await client.initialize()
            names=[t.name for t in (await client.list_tools()).tools]
            check(names[-2:]==['hia_asm_fold','hia_asm_costs'],'missing tools')
            wire=[]
            async def call(name,args):
                response=await client.call_tool(name,args)
                r=response.structuredContent
                check(not response.isError and r and r==json.loads(response.content[0].text),'tool '+name)
                check(all(r[k]==v for k,v in AUTHORITY.items()),'unexpected authority')
                wire.append([name,digest(encoded(args)),digest(encoded(r))])
                return r
            guide=await call('hia_asm_guide',{})
            config=cost.guide()
            check(guide['costs']==config and guide['assembler_sha256']==COMPILERS[compiler] and
                  guide['linker']['sha256']==LINK_IMAGE,'tools changed')
            output=[]
            for key,request in requests:
                check(isinstance(request,dict),'object required')
                cost.frames(request,config['profile'])
                result=await call('hia_asm_costs',request)
                decision=retained.screen(request,result)
                candidates=[]
                for i,profile in enumerate(config['profile']['programs']):
                    if not decision['mask'] & (1<<i):
                        continue
                    raw=source(i+2)
                    args=dict(guide['example_fold'],source=raw.decode('ascii'),source_sha256=digest(raw),
                              plan=profile['plan'],max_text_bytes=8+(i+2)*3)
                    built=await call('hia_asm_fold',args)
                    check(built['status']=='verified' and built['decision']=='candidate' and
                          built['assembler_sha256']==COMPILERS[compiler] and built['plan']==profile['plan'] and
                          built['original']['linker_sha256']==LINK_IMAGE,'proof')
                    candidate=built['candidate']
                    for label,part in (('ordinary','original'),('fold','candidate')):
                        actual=built[part]['subject']
                        check(actual['core_sha256']==profile['core_sha256'] and actual['entry_symbol']=='combine' and
                              actual['final_image_sha256']==profile[label+'_sha256'],'unmeasured final bytes')
                    obj=b64decode(candidate['object_base64'],validate=True)
                    check(digest(obj)==candidate['subject']['object_sha256'],'object mismatch')
                    row=dict(plan=profile['plan'],source=digest(raw),subject=candidate['subject'],
                             proof_queries=digest(encoded(candidate['queries'])))
                    if include_objects:
                        row['object_base64']=candidate['object_base64']
                    candidates.append(row)
                check(len(candidates)==decision['mask'].bit_count(),'partial set')
                output.append(dict(key=key,request=digest(encoded(request)),assessment=decision,objects=candidates,
                                   decision='review' if candidates else 'retain'))
            check(not list(Path(tmp).iterdir()),'working files')
            return dict(schema='hia.experimental.portfolio-review.v1',protocol=hello.protocolVersion,
                        compiler=compiler,assembler=COMPILERS[compiler],requests=len(wire),wire=digest(encoded(wire)),
                        observations=REPORT,results=output,**AUTHORITY)


async def test(classic,fused):
    cases=Evidence().cases
    jobs=[(key,v['request']) for key,v in cases.items()]
    jobs.append(('unmeasured',dict(cases['all']['request'],chain_batches=[11]*5)))
    records=[]
    for name,path in [('classic',classic),('fused',fused)]:
        first=await session(path,name,jobs,False)
        check(first==await session(path,name,jobs,False),'inconsistent restart')
        picked={r['key']:r['assessment']['mask'] for r in first['results'] if r['objects']}
        check(picked=={'focused':17,'mixed':28,'all':31} and first['requests']==24,'portfolio')
        if records:
            check(records[0]['results']==first['results'],'compiler divergence')
        records.append(first)
    return dict(schema='hia.experimental.portfolio-trial.v1',processes=4,requests=96,records=records,
                client=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--assembler',type=Path)
    group.add_argument('--test',nargs=2,type=Path,metavar=('CLASSIC','FUSED'))
    parser.add_argument('--compiler',choices=list(COMPILERS),default='fused')
    args=parser.parse_args()
    if args.test:
        task=test(*(p.resolve(strict=True) for p in args.test))
    else:
        raw=sys.stdin.buffer.read(16385)
        check(len(raw)<=16384,'input limit')
        task=session(args.assembler.resolve(strict=True),args.compiler,[('proposal',json.loads(raw))],True)
    print(json.dumps(asyncio.run(task),sort_keys=True,indent=2))
