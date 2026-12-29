"""Local-only MCP stdio entry for checked HIA assembly on a trusted development host."""
import argparse
import asyncio
import json
from pathlib import Path
import sys

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

sys.path.insert(0, str(Path(__file__).resolve().parent))
from backend import COMPILERS, AUTHORITY, MAX_SOURCE, PROFILE, TARGET, Backend, Rejected

TEXT = {'type':'string', 'minLength':1, 'maxLength':MAX_SOURCE}
HASH = {'type':'string', 'pattern':'^[0-9a-f]{64}$'}
TRIPLE = {'type':'string', 'const':TARGET}


def tool(name, description, fields):
    return types.Tool(name=name, description=description, inputSchema={
        'type':'object', 'properties':fields, 'required':list(fields), 'additionalProperties':False},
        annotations=types.ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                          idempotentHint=True, openWorldHint=False))


TOOLS = [
    tool('hia_asm_guide', 'Discover HIA version, grammar, bounded proof scope and complete example requests.', {}),
    tool('hia_asm_build', 'Assemble explicit HIA source. Return the verified ELF object as base64 and '
         'the linked image identity. Never runs the output.',
         {'target':TRIPLE, 'source':TEXT, 'source_sha256':HASH}),
    tool('hia_asm_compare', 'Verify a proposed edit at Core and both final images. Report size against '
         'the linked text byte budget. Never applies changes.',
         {'target':TRIPLE, 'original':TEXT, 'original_sha256':HASH, 'candidate':TEXT,
          'max_text_bytes':{'type':'integer', 'minimum':1, 'maximum':65536}}),
]


async def serve(assembler, compiler, folds, linker):
    backend = Backend(assembler, compiler, folds=folds, linker=linker)
    catalog = list(TOOLS)
    if folds:
        catalog.append(tool('hia_asm_fold', 'Try a caller-selected 2 to 6 input add/sub register fold. '
                            'Check ordinary and proposed images against the same Core before returning an object.',
                            {'target':TRIPLE, 'source':TEXT, 'source_sha256':HASH,
                             'plan':{'type':'string','pattern':'^a([+-][b-f]){1,5}$','maxLength':11},
                             'max_text_bytes':{'type':'integer','minimum':1,'maximum':65536}}))
    app = Server('hia-local-assembler', version='1.0.0',
                 instructions='Start with hia_asm_guide. Only supply reviewed source in local development.')
    lock = asyncio.Lock()

    @app.list_tools()
    async def tools():
        return catalog

    @app.call_tool()
    async def call(name, arguments):
        async with lock:
            try:
                answer = backend.dispatch(name, arguments)
            except Rejected as exc:
                answer = exc.fields
            except Exception as exc:
                answer = dict(status='rejected', reason='tool_or_proof_failure', kind=type(exc).__name__)
        answer = dict(schema=PROFILE, **answer, **AUTHORITY)
        return types.CallToolResult(isError=answer['status'] == 'rejected', structuredContent=answer,
            content=[types.TextContent(type='text', text=json.dumps(answer, sort_keys=True, allow_nan=False))])

    async with stdio_server() as (reader, writer):
        await app.run(reader, writer, app.create_initialization_options())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assembler', type=Path, required=True)
    parser.add_argument('--compiler', choices=tuple(COMPILERS), default='classic')
    parser.add_argument('--folds', action='store_true')
    parser.add_argument('--linker', choices=('gnu','hia'), default='gnu')
    args = parser.parse_args()
    asyncio.run(serve(args.assembler, args.compiler, args.folds, args.linker))
