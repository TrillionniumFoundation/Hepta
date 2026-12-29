"""Run a real MCP client against two independent local servers and compare the transcripts."""
import asyncio
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns

from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from review_paths import AUTHORITY,check,confirmation,cost,digest,encoded,horizon,EVIDENCE


async def session(compiler):
    evidence=cost.FOLDER/'confirmation.json'
    check(horizon.digest(evidence)==EVIDENCE,'input')
    observed=json.loads(evidence.read_bytes())['rows']
    calls=[]
    timings=[]
    with TemporaryDirectory() as tmp:
        params=StdioServerParameters(command=sys.executable,cwd=tmp,env={'PATH':''},args=[
            '-IB',str(HERE/'review_paths.py'),'--assembler',str(compiler)])
        start=monotonic_ns()
        async with stdio_client(params) as (rx,tx), ClientSession(rx,tx) as client:
            hello=await client.initialize()
            tools=(await client.list_tools()).tools
            check([v.name for v in tools]==['hia_review_guide','hia_review_path'],'tools')
            async def call(args=None,fail=False):
                name='hia_review_guide' if args is None else 'hia_review_path'
                t=monotonic_ns()
                r=await client.call_tool(name,args or {})
                elapsed=monotonic_ns()-t
                check(bool(r.isError)==fail,'status')
                if fail:
                    check(not r.structuredContent or 'review_path' not in r.structuredContent,'partial result')
                    calls.append([name,digest(encoded(args)),'rejected'])
                    return
                a=r.structuredContent
                check(a and a==json.loads(r.content[0].text) and all(a[k]==v for k,v in AUTHORITY.items())
                      and b'object_base64' not in encoded(a),'authority')
                if args:
                    check(a['status']=='checked' and a['evidence']==EVIDENCE and a['profile_sha256']==pin and
                          a['workload']==args['workload'] and a['request_sha256']==args['request_sha256'] and
                          a['verified_candidates']==profile['programs'] and a['review_path'][-1]==0,'binding')
                    timings.append(elapsed)
                calls.append([name,digest(encoded(args)),digest(encoded(a))])
                return a
            guide=await call()
            ready=monotonic_ns()-start
            profile=guide['profile']
            pin=guide['profile_sha256']
            samples={v['example']['workload']:v['example'] for v in guide['traces']}
            check(pin==digest(encoded(profile)) and profile['prices']['cpu']=='AMD EPYC 9V74 80-Core Processor'
                  and len(profile['programs'])==5 and samples.keys()==observed.keys(),'profile')
            for k,args in samples.items():
                result=await call(args)
                check(result['decision']=='retain' and result['reason']=='unknown_cost' and
                      result['review_path']==result['previous'] and result['wins'] is None,'missing fee')
                for data in [observed[k]['zero_cost_decision'],*observed[k]['other_decisions']]:
                    verdict=await call(dict(args,extra_ns=data['extra_ns']))
                    check(all(verdict[t]==v for t,v in data.items()),'cost decision')
            good=dict(samples['retirement'],extra_ns=0)
            initial=await call(good)
            check(initial['decision']=='review','eligible')
            invalid=[dict(good,extra_ns=x) for x in (-1,True,confirmation.LIMIT+1,'0',1.5)]
            invalid.extend([dict(good,profile_sha256=horizon.batch.PROFILE),
                            dict(good,request_sha256=samples['single']['request_sha256']),
                            dict(good,target='other'),dict(good,workload='new'),dict(good,activate=True),
                            {k:v for k,v in good.items() if k!='extra_ns'}])
            for args in invalid:
                await call(args,True)
            check(await call(good)==initial,'changed after refusal')
        check(not list(Path(tmp).iterdir()),'side effects')
    return (dict(calls=len(calls),protocol=hello.protocolVersion,rejected=len(invalid),profile=pin,
                 checked=len(timings),transcript=digest(encoded(calls)),unchanged_after_refusal=True),
            dict(ready_ns=ready,review_ns=timings))


async def main(compiler):
    first,t=await session(compiler)
    second,u=await session(compiler)
    check(first==second,'restart')
    return dict(schema='hia.experimental.path-client.v1',requests=first['calls']*2,evidence=EVIDENCE,
                assembler=horizon.digest(compiler),server=horizon.digest(HERE/'review_paths.py'),
                client=horizon.digest(Path(__file__)),receipt=first,timings=[t,u],restarts=1,**AUTHORITY)


if __name__=='__main__':
    print(json.dumps(asyncio.run(main(Path(sys.argv[1]).resolve(strict=True))),sort_keys=True,indent=2))
