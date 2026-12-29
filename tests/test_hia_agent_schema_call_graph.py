"""Regression controls for acyclic schema-property authoring."""
import ast
import unittest
from tools import generate_hia_agent_schema as author
from tests import test_hia_agent_schema_sources as existing

class SchemaPropertyCallGraphTests(unittest.TestCase):
    def _memory(self, catalog, value):
        memory = {}
        next_node = [0]
        next_key = [1024]
        next_value = [2048]

        def allocate(item, key=None):
            index = next_node[0]
            next_node[0] += 1
            record = 64 + index * 56
            kind = (6 if type(item) is dict else 5 if type(item) is list
                    else 4 if type(item) is str else 2 if item is True
                    else 1 if item is False else 0)
            memory[record] = kind
            memory[record + 16] = author.END
            if key is not None:
                pointer = next_key[0]
                next_key[0] += 8
                memory.update({record + 40: pointer, record + 48: 1,
                               pointer: catalog.keys.get(key, 0)})
            if kind in (5, 6):
                entries = list(item.items()) if kind == 6 else [(None, v) for v in item]
                children = [allocate(v, k) for k, v in entries]
                memory[record + 24] = children[0] if children else author.END
                memory[record + 32] = len(children)
                for left, right in zip(children, children[1:]):
                    memory[64 + left * 56 + 16] = right
            elif kind == 4:
                pointer = next_value[0]
                next_value[0] += 8
                memory.update({record + 24: pointer, record + 32: 1,
                               pointer: catalog.symbols.get(item, 0)})
            return index
        self.assertEqual(allocate(value), 0)
        return memory

    def test_nested_property_results_reads_and_resource_cleanup(self):
        schemas = (
            {"type": "object", "properties": {
                "child": {"type": "object", "properties": {
                    "enabled": {"type": "boolean"}, "tag": {"enum": ["yes", "no"]}},
                    "required": ["enabled"], "additionalProperties": False}},
             "required": ["child"], "additionalProperties": False},
            {"type": "object", "properties": {"enabled": {"type": "boolean"}},
             "additionalProperties": {"type": "object", "properties": {
                 "tag": {"const": "yes"}}, "required": ["tag"], "additionalProperties": False}},
            {"type": "object", "properties": {
                "items": {"type": "array", "items": {"type": "object", "properties": {
                    "enabled": {"type": "boolean"}}, "required": ["enabled"],
                    "additionalProperties": False}}},
             "required": ["items"], "additionalProperties": False},
        )
        cases = (None, True, "yes", {}, {"child": {}}, {"child": {"enabled": True}},
                 {"child": {"enabled": False, "tag": "no"}},
                 {"child": {"enabled": "yes"}}, {"child": {"enabled": True, "unknown": True}},
                 {"enabled": True}, {"enabled": True, "extra": {"tag": "yes"}},
                 {"extra": {"tag": "no"}}, {"extra": True},
                 {"items": []}, {"items": [{"enabled": True}, {"enabled": False}]},
                 {"items": [{"enabled": "no"}]}, {"items": [{"unknown": True}]})
        for schema in schemas:
            catalogs = (author.Catalog(), author.Catalog(compact_properties=True))
            names = [catalog.add(schema) for catalog in catalogs]
            self.assertEqual(catalogs[0].keys, catalogs[1].keys)
            self.assertEqual(catalogs[0].symbols, catalogs[1].symbols)
            for value in cases:
                with self.subTest(schema=schema, value=value):
                    memory = self._memory(catalogs[0], value)
                    observed = []
                    for catalog, name in zip(catalogs, names):
                        reads = []
                        def get(workspace, offset):
                            reads.append(offset)
                            self.assertIn(offset, workspace, "unexpected resource read")
                            return workspace[offset]
                        namespace = {"readbuf": dict, "mutbuf": dict, "u64": int, "get": get,
                            "choose": lambda c, yes, no: yes if c else no,
                            "property_key": lambda w, start, size: get(w, start),
                            "value_symbol": lambda w, start, size: get(w, start)}
                        source = (author.REQUIRED_PROPERTIES + author.SCHEMA_LEAF_PREDICATES
                                  + catalog.property_dispatch() + "\n".join(
                                      body for _, body in catalog.rules.values()))
                        exec(compile(source, "<nested-schema-read-equivalence>", "exec"), namespace)
                        observed.append((namespace[name]({}, memory, 64), tuple(reads)))
                    self.assertEqual(observed[0], observed[1])
            # These real Core executions own both buffers, borrow for the call,
            # end both loans, and drop both owners through the original helper.
            helper = existing.SchemaAuthorCompactionTests("runTest")
            for value in (cases[5], cases[10], cases[14], cases[15]):
                memory = self._memory(catalogs[0], value)
                name = names[0]
                namespace = {"readbuf": dict, "mutbuf": dict, "u64": int,
                    "get": lambda w, offset: w[offset],
                    "choose": lambda c, yes, no: yes if c else no,
                    "property_key": lambda w, start, size: w[start],
                    "value_symbol": lambda w, start, size: w[start]}
                exec(compile(author.REQUIRED_PROPERTIES + author.SCHEMA_LEAF_PREDICATES
                     + "\n".join(body for _, body in catalogs[0].rules.values()),
                     "<nested-schema-reference>", "exec"), namespace)
                expected = namespace[name]({}, memory, 64)
                helper.execute_lowered_schema_rule(schema, memory, expected, compact_properties=True)

    def test_packed_property_selection_and_u64_boundary_fallback(self):
        for count in (3, 62, 63, 64):
            keys = ['key' + str(index) for index in range(count)]
            schema = {'type': 'object', 'properties': {key: {'type': 'boolean'} for key in keys},
                      'required': keys, 'additionalProperties': False}
            catalogs = (author.Catalog(), author.Catalog(compact_properties=True))
            names = [catalog.add(schema) for catalog in catalogs]
            compact_body = next(body for name, body in catalogs[1].rules.values() if name == names[1])
            self.assertEqual('selection =' in compact_body, count + 2 <= 64)
            cases = [([(key, 2) for key in keys], 1),
                     ([(key, 1) for key in reversed(keys)], 1),
                     ([(keys[-1], 2)], 0), ([(key, 2) for key in keys[1:]], 0),
                     ([(key, 2) for key in keys[:-1]] + [(keys[-1], 4)], 0),
                     ([(key, 2) for key in keys] + [('unknown', 2)], 0)]
            for values, expected in cases:
                memory = {64: 6, 88: 1, 96: len(values)}
                for index, (key, kind) in enumerate(values, 1):
                    record = 64 + index * 56
                    pointer = 8192 + index * 8
                    memory.update({record: kind, record + 16: index + 1 if index < len(values) else author.END,
                                   record + 40: pointer, record + 48: 1,
                                   pointer: catalogs[0].keys.get(key, 0)})
                observed = []
                for catalog, name in zip(catalogs, names):
                    reads = []
                    def get(w, offset):
                        reads.append(offset)
                        self.assertIn(offset, w)
                        return w[offset]
                    namespace = {'readbuf': dict, 'mutbuf': dict, 'u64': int, 'get': get,
                        'choose': lambda c, yes, no: yes if c else no,
                        'property_key': lambda w, start, size: get(w, start)}
                    source = author.SCHEMA_LEAF_PREDICATES + catalog.property_dispatch() + '\n'.join(
                        body for _, body in catalog.rules.values())
                    exec(compile(source, '<packed-property-u64-boundary>', 'exec'), namespace)
                    observed.append((namespace[name]({}, memory, 64), tuple(reads)))
                with self.subTest(count=count, values=values):
                    self.assertEqual(observed[0], observed[1])
                    self.assertEqual(observed[1][0], expected)

    def test_all_five_actual_authoring_profiles_have_acyclic_calls(self):
        raw = author.CATALOG.read_bytes()
        for profile in ("input", "response", "verify", "payload", "plan"):
            with self.subTest(profile=profile):
                nodes = ast.parse(author.source_program(raw, profile=profile)).body
                functions = {node.name: node for node in nodes}
                self.assertEqual(len(functions), len(nodes))
                graph = {name: {call.func.id for call in ast.walk(node)
                    if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                    and call.func.id in functions} for name, node in functions.items()}
                active, finished = set(), set()
                def visit(name):
                    self.assertNotIn(name, active, "schema author introduced recursive calls")
                    if name in finished:
                        return
                    active.add(name)
                    for target in sorted(graph[name]):
                        visit(target)
                    active.remove(name)
                    finished.add(name)
                for name in graph:
                    visit(name)
                self.assertEqual(finished, set(graph))
