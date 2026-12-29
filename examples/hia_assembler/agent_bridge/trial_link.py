"""Run the ordinary and optimized MCP tools with only the HIA linker and an empty PATH."""
import asyncio
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from trial import ROOT, check, digest, session
from trial_fold import observe
from backend import LINK_IMAGE, LINK_SOURCE


async def main(classic, fused):
    native=ROOT/'experiments/hia_multi_leaf/native'
    proof=json.loads((native.parent/'proof.json').read_bytes())
    proof['native']=json.loads((native/'observation.json').read_bytes())
    links=json.loads((native/'links.json').read_bytes())
    check(links['source']==LINK_SOURCE and links['linker']==LINK_IMAGE,'native evidence')
    with TemporaryDirectory() as work:
        a=await session(classic,work,'hia')
        b=await session(classic,work,'hia')
    check(a==b and len(a['calls'])==18, 'ordinary HIA trial')
    folds=[]
    for label, compiler in [('classic',classic),('fused',fused)]:
        first=await observe(compiler,label,proof,'hia')
        second=await observe(compiler,label,proof,'hia')
        check(first==second and first['requests']==20,'fold restart')
        folds.append(first)
    scripts=['server.py','backend.py','fold.py','trial.py','trial_fold.py','trial_link.py']
    return dict(schema='hia.experimental.hia-linker-mcp.v1',scripts={k:digest((HERE/k).read_bytes()) for k in scripts},
                linker=LINK_IMAGE,source=LINK_SOURCE,proof=digest((native/'links.json').read_bytes()),
                path='',ordinary=a,folds=folds,processes=6,requests=116,
                generated_user_code_called=False,default_linker_changed=False)


if __name__=='__main__':
    print(json.dumps(asyncio.run(main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))),
                     indent=2,sort_keys=True))
