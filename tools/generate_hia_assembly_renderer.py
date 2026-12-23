"""Author a separate native primitive-Core assembly presentation image.

The compiler-facing Core JSON frontend keeps its original flat/ELF/exec gates.
This image emits only text and grants no output ABI or semantic authority.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_core_json_frontend import FRONTEND, LITERALS, document as core_document

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT / 'examples/hia_bootstrap/assembly_renderer.hepta'

ENTRY = '''
def render_core(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 128 or length(o) < 128:
        return 4294967293
    if get(w, 40) != 0:
        return 4294967291
    put(o, 48, get(w, 48))
    put(o, 56, get(w, 56))
    result = widen(decode_json(s, w, o))
    if result >= 4294967292:
        return result
    put(w, 48, 0)
    put(w, 56, 0)
    fields = K_schema | K_module | K_functions
    exports = field(w, 0, K_exports)
    if exports != 18446744073709551615:
        fields = fields | K_exports
        if kind(w, exports) != 5 or count(w, exports) > 256:
            return 4294967291
    if shape(w, 0, fields) == 0:
        return 4294967291
    schema = field(w, 0, K_schema)
    if text_is(w, schema, L_hepta_hia_program_v6) == 0:
        if text_is(w, schema, L_hepta_hia_program_v7) == 0:
            if text_is(w, schema, L_hepta_hia_program_v8) == 0:
                if text_is(w, schema, L_hepta_hia_program_v9) == 0:
                    return 4294967291
    module = field(w, 0, K_module)
    emit(o, w, L_header)
    token(o, w, schema, 1)
    emit(o, w, L_space)
    token(o, w, module, 0)
    emit(o, w, L_lf)
    if exports != 18446744073709551615:
        emit(o, w, L_exports_open)
        tokens(o, w, exports, 0)
        emit(o, w, L_close_lf)
    functions = field(w, 0, K_functions)
    if kind(w, functions) != 5 or count(w, functions) == 0:
        return 4294967291
    fn = child(w, functions)
    while fn != 18446744073709551615:
        render_function(s, o, w, fn)
        fn = next_node(w, fn)
    if get(w, 48) != 0:
        return get(w, 48)
    return get(w, 56)
'''

def document():
    helpers = ast.parse(FRONTEND).body[1:]
    source = ENTRY + '\n' + ast.unparse(ast.Module(body=helpers, type_ignores=[]))
    literals = {**LITERALS, 'hepta_hia_program_v6':'hepta.hia.program.v6',
                'hepta_hia_program_v7':'hepta.hia.program.v7'}
    return core_document(frontend_text=source, literal_values=literals, module='assembly_renderer')

def main():
    SOURCE_PATH.write_text(render_assembly(document()))
    print(SOURCE_PATH.name, SOURCE_PATH.stat().st_size)

if __name__ == '__main__':
    main()
