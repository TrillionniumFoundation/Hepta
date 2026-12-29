"""Exercise the separate horizon server with real SDK clients, including a fresh restart."""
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
from scheduling import AUTHORITY,check,cost,digest,encoded,horizon
from ordered import INPUT


async def session(compiler):
    sources=cost.FOLDER/'paths.json'
    check(horizon.digest(sources)==INPUT,'cases')
    frozen=json.loads(sources.read_bytes())
    cases=horizon.examples()
    timings=[]
    calls=[]
    with TemporaryDirectory() as tmp:
        params=StdioServerParameters(command=sys.executable,cwd=tmp,env={'PATH':''},args=[
            '-IB',str(HERE/'scheduling.py'),'--assembler',str(compiler)])
        start=monotonic_ns()
        async with stdio_client(params) as (rx,tx), ClientSession(rx,tx) as client:
            hello=await client.initialize()
            check([v.name for v in (await client.list_tools()).tools]==['hia_schedule_guide','hia_schedule'],'tools')
            async def call(args=None,fail=False):
                name='hia_schedule_guide' if args is None else 'hia_schedule'
                t=monotonic_ns()
                r=await client.call_tool(name,args or {})
                elapsed=monotonic_ns()-t
                check(bool(r.isError)==fail,'error status')
                if fail:
                    check(not r.structuredContent or 'schedule' not in r.structuredContent,'partial result')
                    calls.append([name,digest(encoded(args)),'rejected'])
                    return None
                a=r.structuredContent
                check(a and a==json.loads(r.content[0].text) and all(a[k]==v for k,v in AUTHORITY.items())
                    and b'object_base64' not in encoded(a),'authority')
                if args:
                    check(a['status']=='modeled' and not a['live_selection'] and not a['observed_net_gain']
                          and len(a['verified_candidates'])==5 and a['manifest']==digest(encoded(a['verified_candidates'])),
                          'binding')
                    timings.append(elapsed)
                calls.append([name,digest(encoded(args)),digest(encoded(a))])
                return a
            guide=await call()
            startup=monotonic_ns()-start
            check(guide['tool']==horizon.X86 and guide['source']==horizon.SOURCE and
                  guide['profile']==cost.calibration() and guide['context']==frozen['contexts'],'guide')
            example=await call(guide['example'])
            for job in frozen['cases']:
                reply=await call(dict(periods=[cases[k] for k in job['periods']]))
                s=reply['schedule']
                check(s['path']==job['path'] and s['greedy_path']==job['greedy'] and
                      s['request_sha256']==job['request'] and s['modeled_net_ns']==job['projected_ns']
                      and s['greedy_net_ns']==job['greedy_projected_ns'] and
                      [r['fee_ns'] for r in s['steps']]==job['path_fees_ns'],'plan')
            a,b=cases['mixed'],cases['empty']
            for key in ('unknown','one_missing'):
                answer=await call(dict(periods=[a,cases[key],b]))
                check(answer['schedule']['decision']=='retain' and answer['schedule']['path']==[0]*3,'price')
            edge=await call(dict(periods=[cases['all']]*511+[b]))
            check(len(edge['schedule']['path'])==512 and edge['schedule']['path'][-1]==0,'limit')
            for bad in ([a],[],[a,a],[a]*512+[b],[a,dict(a,budget_ns=True),b],
                        [a,dict(b,proposal_mask=0)],[dict(a,target='other'),b],[dict(a,profile_sha256='0'*64),b]):
                await call(dict(periods=bad),True)
            check(await call(guide['example'])==example,'after refusal')
        check(not list(Path(tmp).iterdir()),'working directory')
    return (dict(calls=len(calls),protocol=hello.protocolVersion,rejected=8,unchanged_after_refusal=True,
                 manifest=example['manifest'],transcript=digest(encoded(calls))),
            dict(ready_ns=startup,successful_schedules_ns=timings))


async def main(compiler):
    first,t=await session(compiler)
    second,u=await session(compiler)
    check(first==second,'restart')
    return dict(schema='hia.experimental.schedule-client.v1',requests=first['calls']*2,
                assembler=horizon.digest(compiler),source=horizon.SOURCE,campaign=INPUT,
                server=horizon.digest(HERE/'scheduling.py'),client=horizon.digest(Path(__file__)),
                receipt=first,timings=[t,u],restarts=1,**AUTHORITY)


if __name__=='__main__':
    print(json.dumps(asyncio.run(main(Path(sys.argv[1]).resolve(strict=True))),sort_keys=True,indent=2))
