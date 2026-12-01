"""Author the separately framed ordinary SQLite connection owner.

The v5 source remains unchanged. Its initialization, handle generations,
uncertain-COMMIT cleanup and primitive ABI are retained. The new entry accepts
only explicit connection operations and owns the complete fixed Agent SQL table.
"""
from __future__ import annotations
import ast
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

INPUTS = (
    'tools/generate_hia_sqlite_store.py',
    'tools/hia_sqlite_connection_source.py.txt',
    'hepta/hia_agent_store_native.py',
    'hepta/hia_execution_budget.py',
    'hepta/hia_store_lifecycle_native.py',
    'hepta/hia_execution_budget_native.py',
)
MAGICS = {
    'REQUEST_MAGIC': b'HIASQCQ2', 'EVENT_MAGIC': b'HIASQCE2',
    'EFFECT_MAGIC': b'HIASQCF2', 'STATE_MAGIC': b'HIASQCS2',
    'GROW_MAGIC': b'HIASQCG2', 'ROWS_MAGIC': b'HIASQRS2',
    'JOURNAL_MAGIC': b'HIAJRN02', 'FILE_MAGIC': b'HIASAF01',
    'POLICY_MAGIC': b'HIASQPL1',
}


def assignment(raw, name, constants=None):
    nodes = ast.parse(raw).body
    node, = [n.value for n in nodes if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    if constants:
        class Replace(ast.NodeTransformer):
            def visit_Name(self, value):
                if value.id not in constants:
                    raise ValueError('unbound authoring name: '+value.id)
                return ast.Constant(constants[value.id])
        node = Replace().visit(node)
    return ast.literal_eval(node)


def catalog(captured):
    native = captured['hepta/hia_agent_store_native.py']
    insert = assignment(captured['hepta/hia_execution_budget.py'], 'INSERT_CONTEXT')
    columns = assignment(native, '_COLUMNS')
    selects = assignment(native, '_SELECTS')
    inserts = assignment(native, '_INSERTS', {'INSERT_CONTEXT': insert})
    updates = assignment(native, '_UPDATES')
    if (len(selects), len(inserts), len(updates)) != (17, 11, 9):
        raise ValueError('the original Agent SQL inventory changed')
    statements = assignment(captured[INPUTS[0]], 'STATEMENTS')
    if list(statements) != list(range(1, 20)):
        raise ValueError('the original initialization SQL inventory changed')
    metadata = {
        1: (0, (), 0), 2: (0, (), 0), 3: (0, (), 0),
        4: (1, tuple(columns['leases']), 1), 5: (1, (), 2),
        6: (0, ('journal_mode',), 1), 7: (0, (), 0),
        8: (0, ('journal_mode',), 1), 9: (0, ('name',), 1),
        **{i: (0, (), 0) for i in range(10, 20)},
    }
    for i, (sql, count, table, mask) in enumerate(selects, 100):
        names = (('COUNT(*)',) if mask == 0 else
                 tuple(name for bit, name in enumerate(columns[table]) if mask & (1 << bit)))
        statements[i] = sql
        metadata[i] = count, names, 1
    for i, (sql, count) in enumerate((*inserts, *updates), 117):
        statements[i] = sql
        metadata[i] = count, (), 2
    statements[200] = 'SELECT changes()'
    metadata[200] = 0, ('changes()',), 1
    statements[201] = assignment(captured['hepta/hia_store_lifecycle_native.py'], 'SCHEMA_SQL')
    metadata[201] = 0, (), 0
    budget = {
        202: ('PRAGMA database_list', 0, ('seq', 'name', 'file'), 1),
        203: ('SELECT context_id,used_native_ns,owner FROM main.execution_budgets WHERE context_id=?',
              1, ('context_id', 'used_native_ns', 'owner'), 1),
        204: ('INSERT INTO main.execution_budgets(context_id,used_native_ns,owner) VALUES (?,?,NULL)',
              2, (), 2),
        205: ('UPDATE main.execution_budgets SET owner=? WHERE context_id=? AND used_native_ns=? AND owner IS NULL',
              3, (), 2),
        206: ('UPDATE main.execution_budgets SET owner=NULL,used_native_ns=? WHERE context_id=? AND used_native_ns=? AND owner=?',
              4, (), 2),
    }
    literals = {n.value for n in ast.walk(ast.parse(captured['hepta/hia_execution_budget_native.py']))
                if isinstance(n, ast.Constant) and type(n.value) is str}
    for index, (sql, count, names, kind) in budget.items():
        if sql not in literals:
            raise ValueError('the original native-budget SQL literal changed')
        if index == 202:
            statements[index] = sql
            metadata[index] = count, names, kind
        else:
            matches = [number for number, original in statements.items() if original == sql]
            if len(matches) != 1 or metadata[matches[0]] != (count, names, kind):
                raise ValueError('native budget statement is not in the original 37-statement table')
    return statements, metadata


def source_program(captured):
    old = assignment(captured[INPUTS[0]], 'SOURCE')
    old_nodes = ast.parse(old).body
    if old_nodes[0].name != 'store_driver':
        raise ValueError('the original entry function changed')
    marker = '    if phase == 1:\n        if rc != 0 or private_file(s) == 0:\n'
    replacement = ('    if phase == 1:\n'
        '        if rc == 18446744073709551614:\n'
        '            put(w, 24, 350)\n'
        '            return path_effect(o, w, 33, 0, 0)\n'
        '        if rc != 0 or private_file(s) == 0:\n')
    if old.count(marker) != 1:
        raise ValueError('initial file observation is no longer exact')
    old = old.replace(marker, replacement)
    retained = ast.parse(old).body[1:]
    source = captured[INPUTS[1]].decode() + '\n' + '\n'.join(ast.unparse(n) for n in retained) + '\n'
    for name, value in MAGICS.items():
        source = source.replace(name, str(int.from_bytes(value, 'little')))
    source = source.replace('1953459315', str(int.from_bytes(b'slot', 'little')))
    source = source.replace('7598805583366743399', str(int.from_bytes(b'generati', 'little')))
    source = source.replace('8386093273910571617', str(int.from_bytes(b'artifact', 'little')))
    statements, metadata = catalog(captured)
    source += '\ndef sql_size(index:u64) -> u64:\n'
    for index, text in statements.items():
        source += f'    if index == {index}:\n        return {len(text.encode())}\n'
    source += '    return 0\n\ndef sql_bytes(o:mutbuf, index:u64) -> u64:\n'
    groups = [list(statements.items())[at:at + 16] for at in range(0, len(statements), 16)]
    for group, entries in enumerate(groups[:-1]):
        source += f'    if index <= {entries[-1][0]}:\n        return sql_bytes_{group}(o, index)\n'
    source += f'    return sql_bytes_{len(groups) - 1}(o, index)\n'
    for group, entries in enumerate(groups):
        source += f'\ndef sql_bytes_{group}(o:mutbuf, index:u64) -> u64:\n'
        for index, text in entries:
            source += f'    if index == {index}:\n'
            raw = text.encode()
            for at in range(0, len(raw), 8):
                chunk = raw[at:at + 8]
                if len(chunk) == 8:
                    source += f'        put(o, {136 + at}, {int.from_bytes(chunk, "little")})\n'
                else:
                    for j, byte in enumerate(chunk):
                        source += f'        store(o, {136 + at + j}, {byte})\n'
            source += '        return 0\n'
        source += '    return 1\n'
    for name, pick in (('connection_bindings', 0), ('connection_columns', 1), ('connection_kind', 2)):
        source += f'\ndef {name}(index:u64) -> u64:\n'
        for index, info in metadata.items():
            value = len(info[pick]) if pick == 1 else info[pick]
            if value:
                source += f'    if index == {index}:\n        return {value}\n'
        source += '    return 0\n'
    return source, statements, metadata


def document(source):
    nodes = ast.parse(source).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    if len(names) != len(nodes):
        raise ValueError('duplicate connection helper')
    signatures = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    result = compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'sqlite_connection', 'functions': functions})
    verify_program(result)
    if len(functions) > 64 or sum(len(b['ops']) for f in functions for b in f['blocks']) > 8192:
        raise ValueError('connection author exceeds the unchanged native function/operation bounds')
    def value_names(value):
        if type(value) is dict:
            for item in value.values():
                yield from value_names(item)
        elif type(value) is list:
            for item in value:
                yield from value_names(item)
        elif type(value) is str and value.startswith('v') and value[1:].isdigit():
            yield int(value[1:])
    if any(max(value_names(f), default=0) >= 2048 for f in functions):
        raise ValueError('connection author exceeds the unchanged per-function SSA bound')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    captured = {name: (ROOT / name).read_bytes() for name in INPUTS}
    captured['tools/generate_hia_sqlite_connection.py'] = Path(__file__).read_bytes()
    source, statements, metadata = source_program(captured)
    program = document(source)
    encoded = render_assembly(program).encode()
    value = {'schema': 'hepta.hia.sqlite-connection-catalog.v1',
        'ordinary_agent_statement_count': 37,
        'native_budget_statement_count': 4, 'database_identity_statement_count': 1,
        'source_manifest': {name: sha256(raw).hexdigest() for name, raw in captured.items()},
        'module_sha256': sha256(encoded).hexdigest(),
        'statements': {str(i): {'sql': sql, 'parameters': metadata[i][0],
                              'columns': list(metadata[i][1]), 'kind': metadata[i][2]}
                       for i, sql in statements.items()}}
    if any((ROOT / name).read_bytes() != raw for name, raw in captured.items()):
        raise ValueError('connection author input changed')
    outputs = {
        'examples/hia_bootstrap/sqlite_connection.hepta': encoded,
        'docs/HIA_SQLITE_CONNECTION_CATALOG.json': (json.dumps(value, indent=2, sort_keys=True) + '\n').encode(),
    }
    for name, raw in outputs.items():
        path = ROOT / name
        if args.check:
            if path.read_bytes() != raw:
                raise ValueError('SQLite connection generated source differs: ' + name)
        else:
            path.write_bytes(raw)
            path.chmod(0o644)
    print(json.dumps({'status': 'SOURCE_AUTHORED', 'functions': len(program['functions']),
        'blocks': sum(len(f['blocks']) for f in program['functions']),
        'operations': sum(len(b['ops']) for f in program['functions'] for b in f['blocks']),
        'outputs': {n: {'bytes': len(r), 'sha256': sha256(r).hexdigest()} for n, r in outputs.items()},
        'native_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
