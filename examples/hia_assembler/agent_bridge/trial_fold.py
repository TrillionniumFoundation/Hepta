"""Drive the opt-in register plan through real local MCP processes."""
import asyncio
from base64 import b64decode
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from trial import ROOT, check, digest, encoded
sys.path.insert(0, str(ROOT))
from experiments.hia_assembler_android.multi_u8 import source


async def observe(assembler, compiler, proof, linker='gnu'):
    with TemporaryDirectory() as tmp:
        parameters = StdioServerParameters(command=sys.executable, cwd=tmp, args=[
            '-IB', str(HERE/'server.py'), '--assembler', str(assembler), '--compiler', compiler, '--folds', '--linker', linker],
            env={'PATH':''} if linker=='hia' else None)
        async with stdio_client(parameters) as (reader, writer), ClientSession(reader, writer) as client:
            hello = await client.initialize()
            names = [tool.name for tool in (await client.list_tools()).tools]
            check(names == ['hia_asm_guide','hia_asm_build','hia_asm_compare','hia_asm_fold'], 'catalog')
            guide = (await client.call_tool(names[0], {})).structuredContent
            pin = digest(assembler.read_bytes())
            check(guide['assembler_sha256'] == pin, 'wrong compiler identity')
            if linker=='hia':
                from backend import LINK_IMAGE
                check(guide['linker']['sha256']==LINK_IMAGE,'HIA linker')
            native = proof["native"]
            demo = guide['example_fold']
            records = []

            async def call(args, reason=None):
                response = await client.call_tool('hia_asm_fold', args)
                check(response.isError == bool(reason), (reason,str(response.content)[:240]))
                result = response.structuredContent
                check(result == json.loads(response.content[0].text), 'wire mismatch')
                check(not any(result[k] for k in ('generated_code_executed','adoption_authorized',
                                                   'service_changed','performance_improvement_proved')), 'authority')
                if reason:
                    check(result['reason'] == reason and 'candidate' not in result, 'unexpected error')
                else:
                    check(result['status']=='verified' and result['assembler_sha256']==pin, 'unproved result')
                    if linker=='hia':
                        check(result['original']['linker_sha256']==LINK_IMAGE,'different linker')
                    export=result['candidate']['subject']['entry_symbol']
                    check(result['container']=='HIA ET_REL' and
                          result['emitter_sha256']==native['encoder'] and result['emitter_source_sha256']==native['source']
                          and result['packet_sha256']==digest((args['plan']+':'+export).encode('ascii'))
                          and 0 < result['object_bytes'] <= 872, 'HIA object writer identity')
                records.append(dict(request_sha256=digest(encoded(args)), response_sha256=digest(encoded(result)),
                                    outcome=reason or result['decision']))
                return result

            for row in proof['rows']:
                n = row['arity']
                raw = source(n)
                args = dict(demo, plan=row['plan'], source=raw.decode(), source_sha256=digest(raw),
                            max_text_bytes=row['fold']['text_bytes'])
                result = await call(args)
                leaf = result['candidate']
                obj = b64decode(leaf['object_base64'], validate=True)
                check(result['decision']=='candidate' and result['plan']==args['plan'] and
                      result['plan_sha256']==digest(args['plan'].encode()) and
                      result['original']['subject']==row['ordinary']['subject'] and
                      leaf['subject']==row['fold']['subject'] and leaf['queries']==row['fold']['queries']
                      and digest(obj)==leaf['subject']['object_sha256'], 'different measured bytes')
                too_small = await call(dict(args, max_text_bytes=args['max_text_bytes']-1))
                check(too_small['decision']=='neither_fits' and 'object_base64' not in too_small['candidate'],
                      'over-budget object returned')
                error = await call(dict(args, plan=args['plan'].replace('+','-',1)), 'unproved_fold')
                check(error.get('verdict') == 'refuted', 'no concrete arithmetic disagreement')
            alt = demo['source'].replace('combine', 'sumPair')
            renamed = await call(dict(demo, source=alt, source_sha256=digest(alt.encode())))
            check(renamed['candidate']['subject']['entry_symbol']=='sumPair', 'export changed')
            await call(dict(demo, source_sha256='0'*64), 'stale_source')
            await call(dict(demo, plan='a+c'), 'fold_arguments')
            original = await client.call_tool('hia_asm_build', guide['example_build'])
            check(original.structuredContent['artifact']['subject']==proof['rows'][0]['ordinary']['subject'],
                  'ordinary build mismatch')
            check(not list(Path(tmp).iterdir()), 'unexpected working files')
            return dict(compiler=compiler, assembler=pin, protocol=hello.protocolVersion, tools=names,
                        fold_calls=records, requests=len(records)+2)


async def trial(original, fused):
    evidence = ROOT/'experiments/hia_multi_leaf/proof.json'
    raw = evidence.read_bytes()
    proof = json.loads(raw)
    record = (evidence.parent/"native/observation.json").read_bytes()
    proof["native"] = json.loads(record)
    runs = []
    for compiler, tool in [('classic',original),('fused',fused)]:
        a = await observe(tool, compiler, proof)
        b = await observe(tool, compiler, proof)
        check(a == b, 'changed after restarting the tool')
        runs.append(a)
    check([r['assembler'] for r in runs]==[proof['assembler'],proof['fused']], 'assembler pair')
    return dict(schema='hia.experimental.multi-leaf-mcp.v2', native_sha256=digest(record), evidence_sha256=digest(raw),
                independent_processes=4, pairs_observed_twice=runs, outputs_executed=False,
                scripts={f:digest((HERE/f).read_bytes()) for f in
                         ['trial_fold.py','trial.py','server.py','backend.py','fold.py']})


if __name__ == '__main__':
    print(json.dumps(asyncio.run(trial(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))),
                     sort_keys=True, indent=2))
