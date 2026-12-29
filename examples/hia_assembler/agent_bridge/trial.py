"""Run two real stdio sessions with the MCP SDK. Never execute the returned object."""
import asyncio
from base64 import b64decode
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def check(p, label):
    if not p:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


async def session(assembler, directory, linker='gnu'):
    params = StdioServerParameters(command=sys.executable, args=['-IB', str(HERE/'server.py'),
                                    '--assembler', str(assembler), '--linker', linker], cwd=directory,
                                   env={'PATH':''} if linker=='hia' else None)
    async with stdio_client(params) as (read, write), ClientSession(read, write) as client:
        hello = await client.initialize()
        tools = (await client.list_tools()).tools
        names = [t.name for t in tools]
        check(names == ['hia_asm_guide', 'hia_asm_build', 'hia_asm_compare'], 'tool list')
        catalog = digest(encoded([t.model_dump(mode='json', exclude_none=True) for t in tools]))
        calls = []

        async def run(tool, args, expected=None):
            r = await client.call_tool(tool, args)
            check(bool(r.isError) == (expected is not None), (tool, expected, str(r.content)[:240]))
            obj = r.structuredContent
            if expected == 'protocol':
                check(not obj and len(r.content) == 1, 'invalid schema accepted')
            else:
                check(obj and json.loads(r.content[0].text) == obj, 'MCP representations differ')
                check(all(obj[k] is False for k in ('generated_code_executed','service_changed',
                      'adoption_authorized','performance_improvement_proved')), 'exceeded scope')
                if expected:
                    check(obj['status'] == 'rejected' and obj['reason'] == expected, str(obj)[:300])
                    check('artifact' not in obj, 'unexpected object')
                else:
                    check(obj['status'] in ('available','verified'), 'unconfirmed')
            calls.append(dict(tool=tool, request=digest(encoded(args)),
                              result=expected or obj['status'], response=digest(encoded(obj))))
            return obj

        guide = await run(names[0], {})
        if linker=='hia':
            from backend import LINK_IMAGE
            check(guide['linker']['sha256']==LINK_IMAGE,'linker identity')
        build, compare = guide['example_build'], guide['example_compare']
        result = (await run(names[1], build))['artifact']
        if linker=='hia':
            check(result['linker_sha256']==LINK_IMAGE and result['linker_flags']==[], 'GNU configuration')
        obj = b64decode(result.pop('object_base64'), validate=True)
        check(len(obj) == result['object_bytes'] and digest(obj) == result['subject']['object_sha256'] ==
              'e8257ed268cdb067a4ba2b2ef21d8773efc581164320361478fc7303c60aecce', 'device object')
        unary = (HERE.parent/'adjust.hepta').read_bytes()
        one = (await run(names[1], {**build,'source':unary.decode(),'source_sha256':digest(unary)}))['artifact']
        check(digest(b64decode(one['object_base64'], validate=True)) ==
              json.loads((HERE.parent/'proof.json').read_bytes())['object_sha256'], 'unary fixture')
        valid = await run(names[2], compare)
        check(valid['candidate'] == result and valid['decision'] == 'candidate' and
              valid['text_byte_delta'] < 0 and valid['core_queries'], 'edit evidence')
        tiny = await run(names[2], {**compare, 'max_text_bytes':1})
        same = await run(names[2], {**compare, 'candidate':compare['original'], 'max_text_bytes':512})
        check(tiny['decision'] == 'neither_fits' and same['decision'] == 'retain', 'objective')
        wrong = compare['candidate'].replace('int.add.wrap', 'int.sub.wrap')
        refusal = await run(names[2], {**compare,'candidate':wrong}, 'unproved_change')
        check(refusal['verdict'] == 'rejected' or refusal['verdict'] == 'refuted', 'wrong semantic status')
        for kind, old, new, line, column in (
                ('E_HIA_OPCODE', 'int.add.wrap', 'not.a.real.operation', 5, 3),
                ('E_HIA_ASSEMBLY', 'block begin(*)', 'block begin(', 4, 1)):
            failure = await run(names[2], {**compare,'candidate':compare['candidate'].replace(old, new)}, kind)
            check((failure['side'], failure['line'], failure['column']) == ('candidate', line, column),
                  'incorrect source location')
        rename = await run(names[2], {**compare,'candidate':compare['candidate'].replace('answer','other')},
                           'unproved_change')
        check(rename['verdict'] == 'unknown', 'structural change must stay unresolved')
        await run(names[2], {**compare,'original_sha256':'0'*64}, 'stale_source')
        await run(names[1], {**build,'source_sha256':'0'*64}, 'stale_source')
        await run(names[1], {**build,'assembler':'other'}, 'protocol')
        await run(names[1], {**build,'source':'x'*16385}, 'protocol')
        await run(names[1], {**build,'target':'arm64'}, 'protocol')
        await run(names[2], {**compare,'max_text_bytes':True}, 'protocol')
        await run(names[2], {**compare,'candidate':unary.decode()}, 'changed_profile')
        missing = build['source'].replace('exports(combine)\n', '')
        await run(names[1], {**build,'source':missing, 'source_sha256':digest(missing.encode())}, 'explicit_v8_export')
        check(not list(Path(directory).iterdir()), 'unexpected files in isolated workdir')
        return dict(protocol=hello.protocolVersion, tools=names, catalog=catalog, calls=calls, comparison=valid)


async def main(assembler):
    with TemporaryDirectory() as work:
        a = await session(assembler, work)
        b = await session(assembler, work)
    check(a == b, 'changed results after fresh process start')
    return dict(schema='hepta.hia.local-assembler.mcp-observation.v1', mcp=version('mcp'),
                scripts={k:digest((HERE/k).read_bytes()) for k in ['backend.py','server.py','trial.py']},
                independent_processes=2, same_results=True, generated_code_invoked=False,
                runtime_catalog_modified=False, session=a)


if __name__ == '__main__':
    print(json.dumps(asyncio.run(main(Path(sys.argv[1]).resolve(strict=True))), indent=2, sort_keys=True))
