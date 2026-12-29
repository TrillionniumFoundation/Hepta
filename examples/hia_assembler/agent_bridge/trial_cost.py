"""Issue forecast and retention requests over real stdio, without running an output."""
import asyncio
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from trial import check, encoded, digest, ROOT
from backend import AUTHORITY
import cost


def jobs(sample):
    unit=1000000
    normal=dict(sample,chain_batches=[2,1,3,4,2],free_batches=[1,1,1,1,1],
                budget_ns=4*unit,fixed_ns=unit,incremental_ns=[unit]*5,proposal_mask=7)
    none=[0]*5
    return {
        'unknown':sample,
        'one_missing':dict(normal,incremental_ns=[0,0,0,None,0]),
        'empty':dict(normal,chain_batches=none,free_batches=none,proposal_mask=31),
        'no_credit':dict(normal,budget_ns=unit-1),
        'retire':dict(normal,incremental_ns=[30*unit]*5,budget_ns=200*unit),
        'tight':dict(normal,max_changes=1,chain_batches=[1]*5,free_batches=none),
        'mixed':normal,
        'focused':dict(normal,chain_batches=[100,1,5,2,18],free_batches=none,
                       fixed_ns=200000,budget_ns=2500000,proposal_mask=17),
        'independent':dict(normal,chain_batches=none,free_batches=[8,4,12,3,9],max_changes=2),
        'switch':dict(normal,chain_batches=[1,0,0,0,0],free_batches=none,
                      fixed_ns=0,incremental_ns=[1500000]*5,proposal_mask=1),
        'all':dict(normal,chain_batches=[10]*5,budget_ns=6*unit,proposal_mask=31),
        'limit':dict(normal,chain_batches=[65536]*5,free_batches=[65536]*5,
                     fixed_ns=1<<40,incremental_ns=[1<<40]*5,budget_ns=1<<43),
    }


async def observe(path, compiler):
    with TemporaryDirectory() as work:
        params=StdioServerParameters(command=sys.executable,cwd=work,env={'PATH':''},args=[
            '-IB',str(HERE/'server.py'),'--assembler',str(path),'--compiler',compiler,
            '--linker','hia','--folds','--costs'])
        async with stdio_client(params) as (read,write), ClientSession(read,write) as client:
            hello=await client.initialize()
            names=[t.name for t in (await client.list_tools()).tools]
            check(names==['hia_asm_guide','hia_asm_build','hia_asm_compare','hia_asm_fold','hia_asm_costs'],'catalog')
            guide=(await client.call_tool(names[0],{})).structuredContent
            pin=digest(path.read_bytes())
            check(guide['assembler_sha256']==pin and guide['costs']==cost.guide(),'guide')
            sample=guide['costs']['example']
            profile=guide['costs']['profile']
            results={}
            for key,job in jobs(sample).items():
                response=await client.call_tool(names[-1],job)
                r=response.structuredContent
                check(not response.isError and r==json.loads(response.content[0].text),'response '+key)
                check(all(r[k]==v for k,v in AUTHORITY.items()) and
                      r['request_sha256']==digest(encoded(job)) and
                      r['profile_sha256']==sample['profile_sha256'],'authority or binding')
                if key in ('unknown','one_missing'):
                    check(r['status']=='unknown' and r['decision']=='retain' and 'best' not in r,'missing price')
                else:
                    rows=cost.oracle(job,profile)
                    check(len(r['table'])==len(rows)==32 and r['proposal']==r['table'][job['proposal_mask']],'table')
                    for i,(entry,(count,paid,gross,feasible)) in enumerate(zip(r['table'],rows,strict=True)):
                        check(entry==dict(mask=i,changes=count,paid_ns=paid,projected_saving_ns=gross,
                                          net_ns=gross-paid,feasible=bool(feasible)),'row')
                    choice=min((e for e in r['table'] if e['feasible']),
                               key=lambda e:(-e['net_ns'],e['changes'],e['paid_ns'],e['mask']))
                    check(choice==r['best'] and r['scorer_sha256']==cost.COST_TOOL,'choice')
                    check(r['decision']==('retain' if not choice['mask'] else
                                           'matches' if choice==r['proposal'] else 'revise'),'decision')
                results[key]=dict(request=job,response=digest(encoded(r)),decision=r['decision'],
                                  best=r.get('best'),score=r.get('score_sha256'))
            check(results['focused']['best']['mask']==17 and results['all']['best']['mask']==31 and
                  all(results[k]['decision']=='retain' for k in ['empty','retire','no_credit']),'mix')
            for edits in [dict(chain_batches=[0]*4),dict(fixed_ns=True),dict(max_changes=6),
                          dict(budget_ns=-1),dict(free_batches=[65537]*5),dict(proposal_mask=32),
                          dict(target='unmeasured'),dict(path='/tmp')]:
                response=await client.call_tool(names[-1],dict(sample,**edits))
                check(response.isError and not response.structuredContent,'protocol rejection')
            stale=await client.call_tool(names[-1],dict(sample,profile_sha256='0'*64))
            check(stale.isError and stale.structuredContent['reason']=='stale_profile','stale profile')
            check(not list(Path(work).iterdir()),'residue')
            return dict(assembler=pin,compiler=compiler,protocol=hello.protocolVersion,names=names,results=results,
                        requests=len(results)+10,rejections=9)


async def main(classic,fused):
    records=[]
    for name,path in [('classic',classic),('fused',fused)]:
        first=await observe(path,name)
        check(first==await observe(path,name),'restart')
        if records:
            check(first['results']==forecasts,'compiler difference')
        forecasts=first.pop('results')
        records.append(first)
    scripts=['server.py','backend.py','cost.py','trial.py','trial_cost.py']
    return dict(schema='hia.experimental.cost-trial.v1',profiles=records,forecasts=forecasts,
                scripts={p:digest((HERE/p).read_bytes()) for p in scripts},processes=4,requests=88,
                calibration=cost.guide()['profile'],path='',adoption_authorized=False,
                generated_user_code_executed=False,held_out_timing_used=False)


if __name__=='__main__':
    print(json.dumps(asyncio.run(main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))),
                     indent=2,sort_keys=True))
