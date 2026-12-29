"""Real stdio planning, cache readback, unknown cost, rejection and fresh restart."""
import asyncio
from base64 import b64decode
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from planning import batch,AUTHORITY,check,digest,encoded,RECEIPTS,cost


async def session(assembler):
    previous=cost.FOLDER/'portfolio.json'
    check(batch.digest(previous)==RECEIPTS,'prior')
    prior=json.loads(previous.read_bytes())['records'][1]['results']
    data=json.loads((cost.FOLDER/'forecast.json').read_bytes())['forecasts']
    jobs=[v['request'] for v in data.values()]
    check([r['key'] for r in prior[:-1]]==list(data),'order')
    receipts=[]
    timing=[]
    with TemporaryDirectory() as tmp:
        params=StdioServerParameters(command=sys.executable,cwd=tmp,env={'PATH':''},args=[
            '-IB',str(HERE/'planning.py'),'--assembler',str(assembler)])
        t=time.monotonic_ns()
        async with stdio_client(params) as (read,write), ClientSession(read,write) as client:
            hello=await client.initialize()
            check([v.name for v in (await client.list_tools()).tools]==['hia_plan_guide','hia_plan_batch'],'tools')

            async def call(args,fail=False):
                name='hia_plan_guide' if args is None else 'hia_plan_batch'
                t0=time.monotonic_ns()
                result=await client.call_tool(name,args or {})
                elapsed=time.monotonic_ns()-t0
                check(bool(result.isError)==fail,'outcome')
                if fail:
                    check(not result.structuredContent or 'results' not in result.structuredContent,'partial set')
                    receipts.append([name,digest(encoded(args)),'rejected'])
                    return
                r=result.structuredContent
                check(r and r==json.loads(result.content[0].text) and
                      all(r[k]==v for k,v in AUTHORITY.items()),'response or authority')
                receipts.append([name,digest(encoded(args)),digest(encoded(r))])
                return r,elapsed
            guide,_=await call(None)
            started=time.monotonic_ns()-t
            check(guide['scorer']==batch.X86 and guide['context']==batch.CONTEXT and
                  guide['source']==batch.SOURCE and guide['model']==cost.guide(),'guide')
            example,_=await call(guide['example'])
            check([r['decision'] for r in example['results']]==['review','retain'],'guide examples')
            args=dict(jobs=jobs,include_objects=True)
            first=None
            for step in range(5):
                response,wall=await call(args)
                timing.append(wall)
                check(response['priced']==10 and response['verified_objects']==guide['verified_objects'] and
                      len(response['results'])==12,'expected coverage')
                if first is not None:
                    check(response==first,'unstable')
                first=response
            count=0
            for row,expected in zip(first['results'],prior):
                check(row['request']==expected['request'] and row['decision']==expected['decision'] and
                      row['reason']==expected['assessment']['reason'],'disagreement')
                check(len(row['objects'])==len(expected['objects']),'count')
                for obj,original in zip(row['objects'],expected['objects']):
                    copy=dict(obj)
                    data=b64decode(copy.pop('object_base64'),validate=True)
                    check(copy==original and digest(data)==original['subject']['object_sha256'],'proof identity')
                    count+=1
            check(count==10,'plans')
            changed=dict(jobs[0],chain_batches=[11]*5)
            result,_=await call(dict(jobs=[changed],include_objects=True))
            check(result['results'][0]['decision']=='retain' and not result['results'][0]['objects'],'unknown')
            maxed,_=await call(dict(jobs=[jobs[0]]*64,include_objects=False))
            check(len(maxed['results'])==64 and all(len(r['objects'])==5 and
                  all('object_base64' not in o for o in r['objects']) for r in maxed['results']),'max')
            for bad in (dict(jobs[0],profile_sha256='0'*64),dict(jobs[0],max_changes=6),
                        dict(jobs[0],fixed_ns=True),dict(jobs[0],target='other'),
                        dict(jobs[0],budget_ns=-1),dict(jobs[0],unexpected=1)):
                await call(dict(jobs=[jobs[0],bad],include_objects=True),True)
            await call(dict(jobs=[],include_objects=False),True)
            await call(dict(jobs=[jobs[0]]*65,include_objects=True),True)
            last,_=await call(args)
            check(last==first,'stale batch after refusal')
        check(not list(Path(tmp).iterdir()),'residue')
    return (dict(protocol=hello.protocolVersion,requests=len(receipts),manifest=guide['verified_objects'],
                 transcript=digest(encoded(receipts)),priced=first['priced'],decisions=len(first['results']),
                 objects=count,refused=8,after_error_matches=True),
            dict(ready_ns=started,batches_ns=timing))


async def main(path):
    first,t1=await session(path)
    second,t2=await session(path)
    check(first==second,'restart')
    return dict(schema='hia.experimental.planning-session.v1',receipt=first,timings=[t1,t2],
                restarts=1,requests=first['requests']*2,server=digest((HERE/'planning.py').read_bytes()),
                assembler=digest(path.read_bytes()),client=digest(Path(__file__).read_bytes()),
                earlier=RECEIPTS,seed_workload='12 jobs and 10 objects in each timed batch',**AUTHORITY)


if __name__=='__main__':
    print(json.dumps(asyncio.run(main(Path(sys.argv[1]).resolve(strict=True))),sort_keys=True,indent=2))
