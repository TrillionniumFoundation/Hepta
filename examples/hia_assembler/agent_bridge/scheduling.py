"""Local stdio MCP for finite schedules of the five fixed verified proposals."""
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
from planning import AUTHORITY,Planner,Rejected,check,cost,digest,encoded,read,tool,invoke
import horizon

FIELDS={k:v for k,v in cost.FIELDS.items() if k!='proposal_mask'}
PERIOD=dict(type='object',properties=FIELDS,required=list(FIELDS),additionalProperties=False)
TOOLS=[
    tool('hia_schedule_guide','Learn the fixed x86 profile, cost model and a reversible example.',{}),
    tool('hia_schedule','Price all periods jointly. The last period reserves rollback to the original. '
         'Review only. Returns no objects and never switches code.',
         {'periods':dict(type='array',items=PERIOD,minItems=2,maxItems=horizon.LIMIT)}),
]


class Schedule:
    def __init__(self,assembler,directory):
        self.base=Planner(assembler,directory)
        code=read(assembler)
        source=read(cost.FOLDER/'horizon.hepta')
        check(digest(code)==self.base.assembler and digest(source)==horizon.SOURCE,'wrong_source')
        exe=invoke(code,source,directory)
        check(digest(exe)==horizon.X86,'wrong_tool')
        self.tool=directory/'horizon'
        self.tool.write_bytes(exe)
        self.tool.chmod(0o500)
        self.refs=[]
        for raw in self.base.proposals:
            obj=json.loads(raw)
            self.refs.append(dict(plan=obj['plan'],proof_queries=obj['proof_queries'],
                                  subject=obj['subject']['final_image_sha256']))
        self.pins=digest(encoded(self.refs))

    def request(self,name,args):
        check(self.pins==digest(encoded(self.refs)),'cache_changed')
        if name=='hia_schedule_guide':
            check(not args,'shape')
            samples=horizon.examples()
            return dict(status='ready',profile=self.base.config['profile'],source=horizon.SOURCE,
                        tool=horizon.X86,context=horizon.batch.CONTEXT,limit=horizon.LIMIT,
                        example=dict(periods=[samples[k] for k in ['mixed','no_credit','all','retire','empty']]),
                        policy='Start and end with all original images. Reserve the final period with zero batches. '
                        'A change in either direction costs the incremental price per bit and one shared price. '
                        'Budget and count constrain changed bits each period. Use nanoseconds, one batch per '
                        '1048576 calls. Include switch, rollback, preparation and proof in estimates. '
                        'Missing prices keep the original. Only this exact CPU and five images are covered. '
                        'The sample minimum at each step can overpredict actual savings. Timings interact. '
                        'Request further measurements before adoption. No live state change or object delivery.')
        check(name=='hia_schedule' and set(args)=={'periods'},'shape')
        result=horizon.checked(self.tool,args['periods'])
        return dict(status='modeled',schedule=result,verified_candidates=self.refs,
                    manifest=self.pins,live_selection=False,observed_net_gain=False)


async def serve(service):
    app=Server('hia-horizon',version='1.0.0',instructions='Call hia_schedule_guide for a complete input.')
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
        result=dict(schema='hia.experimental.horizon-mcp.v1',**reply,**AUTHORITY)
        return types.CallToolResult(isError=reply['status']=='rejected',structuredContent=result,
            content=[types.TextContent(type='text',text=json.dumps(result,sort_keys=True,allow_nan=False))])

    async with stdio_server() as (reader,writer):
        await app.run(reader,writer,app.create_initialization_options())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assembler',required=True,type=Path)
    args=parser.parse_args()
    with TemporaryDirectory() as tmp:
        asyncio.run(serve(Schedule(args.assembler,Path(tmp))))
