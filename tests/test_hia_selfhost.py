"""Real fixed-Core self-hosting, independently observable machine behavior."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import struct
import tempfile
import unittest
import zipfile

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import HIAProgramRejected
from tools.qualify_hia_selfhost import (INVALID, NO_SPACE, SAMPLE, SOURCE,
    compile_stage, invalid_sources, invoke, mutate_compiler, qualify, readonly_call_source,
    inspect_selfhost_object)
from tools.hia_selfhost_contract import validate_contract
from tools.hia_selfhost_limits import MAX_INSTRUCTIONS
from tools.hia_selfhost_cases import (backward_bytesum_source, backward_chain_source,
                                     call_graph_invalid_sources, recursion_refusals)

NATIVE = platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"} and shutil.which("ld")


def retained_compilation_bytes(compilation):
    """Read the exact observed output, including its sealed lossless stage.

    Archive recovery does not rebuild, substitute a new compiler or admit an
    artifact. The original produced digest remains the independent binding.
    """
    path = Path(compilation['produced_image'])
    if path.exists():
        data = path.read_bytes()
    else:
        from tools.hia_evidence_archive import verify_archive
        receipt = json.loads((path.parent / 'ARCHIVED.json').read_bytes())
        archive = path.parent.with_name(path.parent.name + '.zip')
        if (receipt['schema'] != 'hepta.hia.archived-stage.v1'
                or receipt['archive'] != str(archive)
                or receipt['every_original_byte_verified_before_retirement'] is not True
                or receipt['raw_paths_available'] is not False
                or archive.is_symlink()
                or archive.stat().st_size != receipt['packed_bytes']
                or sha256(archive.read_bytes()).hexdigest() != receipt['archive_sha256']):
            raise ValueError('retained compilation archive identity mismatch')
        manifest = verify_archive(archive)
        if (manifest['source_directory'] != str(path.parent)
                or sha256(json.dumps(manifest, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                != receipt['manifest_sha256']
                or manifest['files'][path.name]['sha256'] != compilation['produced_sha256']):
            raise ValueError('retained compilation member identity mismatch')
        with zipfile.ZipFile(archive) as packed:
            data = packed.read(path.name)
    if (len(data) != compilation['produced_bytes']
            or sha256(data).hexdigest() != compilation['produced_sha256']):
        raise ValueError('observed compilation output identity mismatch')
    return data


class SelfhostSourceTests(unittest.TestCase):
    def test_derived_type_code_offset_preserves_actual_parser_values_and_refusals(self):
        from unittest.mock import patch
        from tools import generate_hia_selfhost as author
        from hepta.hia_program import verify_program
        from hepta.hia_program_runtime import _Machine, _Owner, _View

        self.assertEqual(author.W['u64'], 323)
        self.assertEqual(author.TYPE_CODE_BIAS, author.W['u64'] - 1)
        self.assertEqual(author.TYPE_CODE_BIAS, 322)
        current, names = author.document()
        self.assertEqual(author.SOURCE.count('return t - TYPE_CODE_BIAS'), 1)
        original_source = author.SOURCE.replace(
            'return t - TYPE_CODE_BIAS', 'return t - @u64@ + 1')
        with patch.object(author, 'SOURCE', original_source):
            original, original_names = author.document()
        self.assertEqual(names, original_names)
        changed = [left['name'] for left, right in zip(
            original['functions'], current['functions'], strict=True) if left != right]
        self.assertEqual(changed, [names['read_type']])
        count = lambda doc: sum(len(block['ops']) for fn in doc['functions']
                                for block in fn['blocks'])
        self.assertEqual(count(original) - count(current), 2)
        self.assertLessEqual(count(current), MAX_INSTRUCTIONS)
        programs = tuple(verify_program(doc) for doc in (original, current))
        selected = [next(fn for fn in program.as_dict()['functions']
                         if fn['name'] == names['read_type']) for program in programs]
        cases = [(author.W[word], code) for word, code in author.TYPES.items()]
        cases += [(0, 0), (author.W['u64'] - 1, 0),
                  (author.W['unit'] + 1, 0), (0xffffffff, 0)]
        for schema in (author.W['hepta.hia.program.v6'], author.W['hepta.hia.program.v9']):
            for mode in range(4):
                for token, code in cases:
                    workspace = bytearray(1 << 20)
                    for at, value in ((8, token), (232, mode), (author.SCHEMA_STATE, schema)):
                        workspace[at:at + 8] = value.to_bytes(8, 'little')
                    observations = []
                    for program, function in zip(programs, selected, strict=True):
                        source = _Owner(-1, bytearray())
                        state = _Owner(-2, bytearray(workspace))
                        machine = _Machine(program, 1000000, 64 << 20, None, 256)
                        values = machine.invoke(function, [_View(source, False), _View(state, True)])
                        observations.append((values, bytes(state.data)))
                    with self.subTest(schema=schema, mode=mode, token=token):
                        self.assertEqual(observations[0], observations[1])
                        error = 41 if code == 0 else 0
                        if code == 9 and schema == author.W['hepta.hia.program.v6']:
                            error = 64
                        if code in (8, 9) and (mode not in (1, 2) or (code == 9 and mode != 1)):
                            error = 64
                        self.assertEqual(observations[1][0], [0 if error else code])
                        self.assertEqual(int.from_bytes(observations[1][1][40:48], 'little'), error)

    def test_historical_witness_factories_keep_the_complete_original_fixture_and_origin(self):
        from unittest.mock import patch
        from tools import hia_compiler_scalar_helper_workspace as scalar
        from tools import hia_compiler_borrowed_workspace as borrowed
        from tools import hia_compiler_borrowed_write_workspace as write
        from tools import hia_compiler_borrowed_cfg_workspace as cfg

        root = Path(__file__).resolve().parents[1]
        relative = 'tests/fixtures/hia_selfhost_afe63724.hepta'
        fixture = root / relative
        raw = fixture.read_bytes()
        self.assertEqual(len(raw), 466227)
        self.assertEqual(sha256(raw).hexdigest(),
                         'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76')
        pairs = ((scalar, scalar.compiler_helper_workspace),
                 (borrowed, borrowed.compiler_borrowed_workspace),
                 (write, write.compiler_borrowed_write_workspace),
                 (cfg, cfg.compiler_borrowed_cfg_workspace))
        with tempfile.TemporaryDirectory(prefix='hia-historical-witness-') as folder:
            changed = Path(folder) / 'changed.hepta'
            changed.write_bytes(raw + b'\n')
            for module, factory in pairs:
                with self.subTest(module=module.__name__):
                    self.assertEqual(module.COMPILER_SOURCE, fixture)
                    _, provenance = factory()
                    self.assertEqual(provenance['compiler_source_path'], relative)
                    self.assertEqual(provenance['compiler_source_bytes'], len(raw))
                    self.assertEqual(provenance['compiler_source_sha256'], sha256(raw).hexdigest())
                    self.assertEqual(provenance['compiler_origin_revision'],
                                     '1f42d962952a9ab76ac9d09be453d074e587b7fb')
                    self.assertEqual(provenance['compiler_origin_path'],
                                     'examples/hia_bootstrap/selfhost.hepta')
                    self.assertTrue(provenance['original_bodies_and_declarations_preserved'])
                    self.assertFalse(provenance['executed'])
                    with patch.object(module, 'COMPILER_SOURCE', changed):
                        with self.assertRaisesRegex(ValueError, 'exact.*compiler'):
                            factory()

    def test_private_scanner_words_preserve_full_value_and_zero_high_bytes_in_Core_VM(self):
        import ast
        from tools.generate_hia_selfhost import Builder, source_program
        from tools.hia_selfhost_bulk import Body
        from hepta.hia_program import execute_program
        nodes=[n for n in ast.parse(source_program()).body
               if isinstance(n,ast.FunctionDef) and n.name in {'get','put','state_get32','state_put32'}]
        names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
        signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
        functions=[]
        for n in nodes:
            b=Builder(n,names,signatures);b.statements(n.body)
            functions.append(dict(name=names[n.name],params=[b.param(v) for v in b.params],
                returns=[b.returns],effects=['read','write','trap'],entry='b0',blocks=b.blocks))
        tail=render_assembly(dict(schema='hepta.hia.program.v9',module='scanner_words',functions=functions)).split('\n',1)[1]
        values=(0,1,255,256,65535,65536,(1<<20)-1,1<<20,1<<24,(1<<32)-1)
        for at in (0,8,24,40,56,80,88,96,104,112,120,136,224,240,248):
            for value in values:
                b=Body(0)
                owner=b.value('buffer','buffer.new',[b.const('usize',256)])
                view=b.value('mutbuf','borrow.mut',[owner])
                b.effect('buffer.fill',[view,b.const('u8',0)])
                b.value('u64','call',[view,b.const('u64',at),b.const('u64',value)],{'function':names['state_put32']})
                narrow=b.value('u64','call',[view,b.const('u64',at)],{'function':names['state_get32']})
                wide=b.value('u64','call',[view,b.const('u64',at)],{'function':names['get']})
                high=[b.value('u8','buffer.load',[view,b.const('usize',at+i)]) for i in range(4,8)]
                b.effect('loan.end',[view]);b.effect('owner.drop',[owner])
                source=('hia-asm.v1 hepta.hia.program.v9 scanner_words\n'
                    'fn reference_entry() -> (u64,u64,u8,u8,u8,u8) effects(alloc,read,write,trap) entry(b0)\n'
                    'block b0()\n'+b.text()+'  ret('+','.join([narrow,wide,*high])+')\nend\n'+tail)
                result=execute_program(assemble_program(source),'reference_entry',[])
                self.assertEqual(result['values'],[value,value,0,0,0,0],(at,value))
                self.assertEqual(result['resources']['live_owners'],0)
                self.assertEqual(result['resources']['live_local_loans'],0)

    def test_private_scanner_narrowing_does_not_touch_numeric_payload_or_generic_word_ABI(self):
        import ast,re
        from tools.generate_hia_selfhost import source_program,SOURCE as authored,WORDS
        nodes={n.name:n for n in ast.parse(source_program()).body}
        for name in ('get','put'):
            fragment=re.search(r'\ndef '+name+r'\(.*?(?=\ndef |\Z)',authored,re.S).group()
            self.assertEqual(ast.dump(nodes[name]),ast.dump(ast.parse(fragment).body[0]))
        self.assertLess(len(WORDS)+300,1<<32)
        allowed={0,8,24,40,56,80,88,96,104,112,120,136,224,240,248}
        # These functions have the reviewed private name-field reads. The value
        # interner also retains its original scanner error read at offset 40.
        # This exact inventory does not expand the scanner offset whitelist.
        name_calls={
            'same_identifier': ('state_get32(w, 456)', 'state_get32(w, base)'),
            'lookup_identifier': ('state_get32(w, 472)', 'state_get32(w, record + 16)'),
            'read_value_name': ('state_get32(w, 40)', 'state_get32(w, 472)',
                                'state_get32(w, 480)',
                                'state_get32(w, 456)', 'state_get32(w, base + 16)'),
        }
        expected_names={name: sorted(ast.dump(ast.parse(call,mode='eval').body)
                                    for call in calls)
                        for name,calls in name_calls.items()}

        def check_inventory(functions):
            reads=0;writes=0
            observed_names={name: [] for name in name_calls}
            for name,function in functions.items():
                for node in ast.walk(function):
                    if not (isinstance(node,ast.Call) and isinstance(node.func,ast.Name)
                            and node.func.id in {'state_get32','state_put32'}):
                        continue
                    if name in name_calls:
                        self.assertEqual(node.func.id,'state_get32')
                        observed_names[name].append(ast.dump(node))
                        continue
                    self.assertIsInstance(node.args[1],ast.Constant)
                    self.assertIn(node.args[1].value,allowed)
                    reads+=node.func.id=='state_get32';writes+=node.func.id=='state_put32'
            self.assertEqual({name: sorted(calls) for name,calls in observed_names.items()},
                             expected_names)
            self.assertGreater(reads,40);self.assertGreater(writes,10)

        check_inventory(nodes)
        # Source-only controls: no other name fields, buffers, writes, duplicate
        # reads, or unrelated callers may use the narrow name-field exception.
        for function,before,after in (
                ('same_identifier','state_get32(w, 456)','state_get32(w, 464)'),
                ('same_identifier','state_get32(w, base)','state_get32(w, base + 8)'),
                ('lookup_identifier','state_get32(w, 472)','state_get32(w, 480)'),
                ('lookup_identifier','state_get32(w, record + 16)','state_get32(w, record + 24)'),
                ('same_identifier','state_get32(w, 456)','state_get32(o, 456)'),
                ('same_identifier','state_get32(w, 456)','state_put32(w, 456, 0)'),
                ('read_value_name','state_get32(w, 472)','state_get32(w, 464)'),
                ('read_value_name','state_get32(w, 480)','state_get32(w, 488)'),
                ('read_value_name','state_get32(w, 456)','state_get32(w, 464)'),
                ('read_value_name','state_get32(w, base + 16)','state_get32(w, base + 24)'),
                ('read_value_name','state_get32(w, 456)','state_get32(o, 456)'),
                ('read_value_name','state_get32(w, 480)','state_put32(w, 480, 0)')):
            changed=deepcopy(nodes)
            matching=[node for node in ast.walk(changed[function])
                      if isinstance(node,ast.Call)
                      and ast.dump(node)==ast.dump(ast.parse(before,mode='eval').body)]
            self.assertEqual(len(matching),1)
            substitute=ast.parse(after,mode='eval').body
            matching[0].func=substitute.func;matching[0].args=substitute.args
            with self.assertRaises(AssertionError,msg=(function,before,after)):
                check_inventory(changed)
        for function in ('same_identifier','get'):
            changed=deepcopy(nodes)
            changed[function].body.append(ast.Expr(
                value=ast.parse('state_get32(w, 456)',mode='eval').body))
            with self.assertRaises(AssertionError,msg=function):
                check_inventory(changed)
        # Numeric tokens retain the ordinary full-width word at offset16.
        self.assertIn('put(w, 16, value)',source_program())

    def test_value_intern_private_reads_restore_the_complete_original_body(self):
        import ast,re
        from tools.generate_hia_selfhost import source_program
        from tools.hia_selfhost_names import SOURCE as names_source
        fragment=re.search(r'\ndef read_value_name\(.*?(?=\ndef |\Z)',names_source,re.S).group()
        for call in ('get(w, 472)','get(w, 480)','get(w, 456)','get(w, base + 16)'):
            bounded_call=call.replace('get(','state_get32(',1)
            self.assertEqual(fragment.count(bounded_call),1)
            fragment=fragment.replace(bounded_call,call,1)
        self.assertEqual(len(fragment.encode()),952)
        self.assertEqual(sha256(fragment.encode()).hexdigest(),
            '26f483a939a7b54697c123d98df9733656cc5e8efa85e413ce62ed99982c7ed9')
        functions={n.name:n for n in ast.parse(source_program()).body}
        writers={456:[],472:[],480:[]}
        for name,fn in functions.items():
            for node in ast.walk(fn):
                if (isinstance(node,ast.Call) and isinstance(node.func,ast.Name)
                        and node.func.id in {'put','state_put32','store'}
                        and len(node.args)>1 and isinstance(node.args[0],ast.Name)
                        and node.args[0].id=='w' and isinstance(node.args[1],ast.Constant)
                        and node.args[1].value in writers):
                    writers[node.args[1].value].append((name,ast.unparse(node)))
        self.assertEqual({at:sorted(rows) for at,rows in writers.items()}, {
            456:[('identifier','put(w, 456, begin)'),
                 ('validate_exports','put(w, 456, get(w, record))')],
            472:[('identifier','put(w, 472, h)'),
                 ('validate_exports','put(w, 472, get(w, record + 16))')],
            480:[('parse_function','put(w, 480, 0)'),
                 ('read_value_name','put(w, 480, index + 1)')]})
        parse=ast.unparse(functions['parse_function'])
        self.assertLess(parse.index('put(w, 480, 0)'),
                        parse.index('fill_range(w, 955152, 49152, 0)'))
        self.assertLess(parse.index('fill_range(w, 955152, 49152, 0)'),
                        parse.index('parse_params(s, w, 1)'))
        # expect is shared with header punctuation. Preserve its exact dispatch
        # and inspect each actual literal kind instead of inventing a value
        # read on every header-token call.
        dispatch=ast.parse('if kind == 256 or kind == 260:\n'
                           '    return read_value_name(s, w, kind)').body[0]
        self.assertEqual(ast.dump(functions['expect'].body[0]),ast.dump(dispatch))
        remainder=functions['expect'].body[1:]
        def calls_in(statements):
            targets=set()
            for statement in statements:
                for node in ast.walk(statement):
                    if not (isinstance(node,ast.Call) and isinstance(node.func,ast.Name)):
                        continue
                    if node.func.id=='expect':
                        self.assertEqual(len(node.args),3)
                        self.assertIsInstance(node.args[2],ast.Constant)
                        if node.args[2].value in (256,260):
                            targets.add('read_value_name')
                        else:
                            targets.update(calls_in(remainder))
                    else:
                        targets.add(node.func.id)
            return targets
        def reachable(seeds,excluded=()):
            seen=set();pending=list(seeds)
            while pending:
                name=pending.pop()
                if name in seen or name in excluded or name not in functions:
                    continue
                seen.add(name)
                pending.extend(calls_in(functions[name].body))
            return seen
        self.assertNotIn('read_value_name',reachable({'compile'},{'parse_function'}))
        before_clear=[]
        for statement in functions['parse_function'].body:
            if ast.unparse(statement)=='fill_range(w, 955152, 49152, 0)':
                break
            before_clear.append(statement)
        else:
            self.fail('the full per-function table initialization is missing')
        early_calls=calls_in(before_clear)
        self.assertNotIn('read_value_name',reachable(early_calls))
        self.assertIn('read_value_name',reachable(calls_in(
            ast.parse('expect(s, w, 256)').body)))
        self.assertEqual(955152+2048*24,1004304)
        self.assertLessEqual(1004304,1048576)

    def test_value_intern_full_word_writes_match_bounded_reads_in_Core_VM(self):
        import ast
        from tools.generate_hia_selfhost import Builder,source_program
        from tools.hia_selfhost_bulk import Body
        from hepta.hia_program import execute_program
        nodes=[n for n in ast.parse(source_program()).body
               if isinstance(n,ast.FunctionDef) and n.name in {'get','put','state_get32'}]
        names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
        signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
        functions=[]
        for node in nodes:
            b=Builder(node,names,signatures);b.statements(node.body)
            functions.append(dict(name=names[node.name],params=[b.param(v) for v in b.params],
                returns=[b.returns],effects=['read','write','trap'],entry='b0',blocks=b.blocks))
        tail=render_assembly(dict(schema='hepta.hia.program.v8',module='intern_words',
                                 functions=functions)).split('\n',1)[1]
        domains=((472,(0,1,255,65535,65536,(1<<32)-1)),
                 (456,(0,1,65535,(1<<20)-1,1<<20)),
                 (480,(0,1,255,256,2047,2048)),
                 (955152+16,(0,1,255,256,2047)),
                 (955152+2047*24+16,(0,2047)),
                 (16,((1<<64)-1,)))
        for at,values in domains:
            for value in values:
                with self.subTest(at=at,value=value):
                    b=Body(0)
                    owner=b.value('buffer','buffer.new',[b.const('usize',1048576)])
                    view=b.value('mutbuf','borrow.mut',[owner])
                    b.effect('buffer.fill',[view,b.const('u8',165)])
                    b.value('u64','call',[view,b.const('u64',at),b.const('u64',value)],
                            {'function':names['put']})
                    narrow=b.value('u64','call',[view,b.const('u64',at)],{'function':names['state_get32']})
                    wide=b.value('u64','call',[view,b.const('u64',at)],{'function':names['get']})
                    high=[b.value('u8','buffer.load',[view,b.const('usize',at+i)]) for i in range(4,8)]
                    b.effect('loan.end',[view]);b.effect('owner.drop',[owner])
                    source=('hia-asm.v1 hepta.hia.program.v8 intern_words\n'
                        'fn reference_entry() -> (u64,u64,u8,u8,u8,u8) effects(alloc,read,write,trap) entry(b0)\n'
                        'block b0()\n'+b.text()+'  ret('+','.join([narrow,wide,*high])+')\nend\n'+tail)
                    result=execute_program(assemble_program(source),'reference_entry',[])
                    if at==16:
                        self.assertEqual(result['values'],[(1<<32)-1,value,255,255,255,255])
                        self.assertNotEqual(result['values'][0],result['values'][1])
                    else:
                        self.assertEqual(result['values'],[value,value,0,0,0,0])
                    self.assertEqual(result['resources']['live_owners'],0)
                    self.assertEqual(result['resources']['live_local_loans'],0)

    def test_authoring_forwarders_preserve_parallel_values_and_ordered_effects(self):
        import ast
        from tools.generate_hia_selfhost import Builder, compact_authoring_cfg
        from tools.hia_selfhost_loans import reference_source
        from hepta.hia_program import execute_program, verify_program
        node = ast.parse('''def example(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    a = 17
    b = 73
    n = byte(s, 0)
    while n > 0:
        old = a
        if n > 0:
            a = b
            b = old
        store(o, 0, a)
        store(o, 1, b)
        n = n - 1
    return a * 256 + b
''').body[0]
        builder = Builder(node, {'example': 'f0'}, {})
        builder.statements(node.body)
        original = {'schema': 'hepta.hia.program.v8', 'module': 'forwarding_values', 'functions': [{
            'name': 'f0', 'params': [builder.param(v) for v in builder.params],
            'returns': ['u32'], 'effects': ['read', 'write', 'trap'], 'entry': 'b0', 'blocks': builder.blocks}]}
        frozen = deepcopy(original)
        compacted = compact_authoring_cfg(original)
        self.assertEqual(original, frozen)
        self.assertLess(sum(len(f['blocks']) for f in compacted['functions']),
                        sum(len(f['blocks']) for f in original['functions']))
        self.assertEqual(compacted['functions'][0]['blocks'][0], original['functions'][0]['blocks'][0])
        for n in (0, 1, 2, 3, 8):
            a, b = (73, 17) if n % 2 else (17, 73)
            expected = [a * 256 + b] + ([a, b] if n else [201, 202])
            for doc in (original, compacted):
                verify_program(doc)
                case = {'source': render_assembly(doc), 'source_hex': bytes([n]).hex(), 'initial_hex': 'c9ca'}
                result = execute_program(assemble_program(reference_source(case)), 'reference_entry', [])
                self.assertEqual(result['values'], expected)
                self.assertEqual(result['resources']['live_owners'], 0)
                self.assertEqual(result['resources']['live_local_loans'], 0)

    def test_authoring_forwarders_keep_resource_joins_return_origins_and_loops(self):
        from tools.generate_hia_selfhost import compact_authoring_cfg
        from tools.hia_selfhost_cfg_worklist import cases as cfg_cases
        from tools.hia_selfhost_loans import loan_cases, reference_source
        from tools.hia_selfhost_returned_loans import cases as returned_cases
        from tools.hia_selfhost_owned_flow_cases import cases as owned_cases
        from hepta.hia_program import execute_program
        rows = [row for row in cfg_cases() if '256' not in row['id'] and '1536' not in row['id']]
        rows += [row for row in loan_cases() if row['id'] in
                 {'nested-mutable', 'call-shared-root-aliases', 'shared-siblings-under-mutable'}]
        from tools.hia_selfhost_owned_flow_cases import INITIAL
        rows += [{**row, 'source_hex': '', 'initial_hex': INITIAL.hex(),
                  'expected_hex': row['expected_output_hex']} for row in owned_cases() if row['id'] in
                 {'flow-owner-and-loan-loop', 'flow-chain-loop', 'flow-buffer-through-two-branches'}]
        rows += returned_cases()[:4]
        self.assertGreaterEqual(len(rows), 15)
        for row in rows:
            with self.subTest(row=row['id']):
                original = assemble_program(row['source']).as_dict()
                # Independently introduce two permuting transfers on every edge.
                # Resource-bearing parameters and their parents move together.
                routed = deepcopy(original)
                for fn in routed['functions']:
                    blocks = {b['id']: b for b in fn['blocks']}
                    serial = 0
                    for block in list(fn['blocks']):
                        term = block['term']
                        edges = ([term] if term['op'] == 'jump' else
                                 [term['then'], term['else']] if term['op'] == 'branch' else [])
                        for edge in edges:
                            destination = blocks[edge['target']]
                            for _ in range(2):
                                name = 'relay_' + str(serial)
                                serial += 1
                                params = [{'name': name + '_p' + str(i), 'type': p['type']}
                                          for i, p in enumerate(reversed(destination['params']))]
                                relay = {'id': name, 'params': params, 'ops': [], 'term': {
                                    'op': 'jump', 'target': edge['target'],
                                    'args': [p['name'] for p in reversed(params)]}}
                                edge['target'], edge['args'] = name, list(reversed(edge['args']))
                                fn['blocks'].append(relay)
                                destination = relay
                compacted = compact_authoring_cfg(routed)
                for doc in (original, routed, compacted):
                    case = {**row, 'source': render_assembly(doc)}
                    result = execute_program(assemble_program(reference_source(case)), 'reference_entry', [])
                    self.assertEqual(result['values'], [row['expected_result'], *bytes.fromhex(row['expected_hex'])])
                    self.assertEqual(result['resources']['live_owners'], 0)
                    self.assertEqual(result['resources']['live_local_loans'], 0)

    def test_authoring_forwarders_leave_entry_and_empty_cycles_intact(self):
        from tools.generate_hia_selfhost import compact_authoring_cfg
        from hepta.hia_program import execute_program
        from hepta.hia_program_runtime import HIAProgramBudgetExceeded
        source = '''hia-asm.v1 hepta.hia.program.v8 cycle
fn f0(x:u64) -> (u64) effects(trap) entry(start)
block start(x:u64)
  jump left(x)
block left(a:u64)
  jump right(a)
block right(b:u64)
  jump left(b)
end
'''
        doc = assemble_program(source).as_dict()
        compact_cycle = compact_authoring_cfg(doc)
        self.assertEqual([b['id'] for b in compact_cycle['functions'][0]['blocks']], ['start', 'left', 'right'])
        self.assertEqual([b['term']['target'] for b in compact_cycle['functions'][0]['blocks']], ['left', 'right', 'left'])
        self_loop = deepcopy(doc)
        self_loop['functions'][0]['blocks'][2]['term']['target'] = 'right'
        compacted = compact_authoring_cfg(self_loop)
        self.assertEqual([b['id'] for b in compacted['functions'][0]['blocks']], ['start', 'right'])
        for candidate in (doc, compact_cycle, self_loop, compacted):
            with self.assertRaises(HIAProgramBudgetExceeded) as trapped:
                execute_program(candidate, 'f0', [17], max_steps=20)
            self.assertEqual(trapped.exception.code, 'steps')

    def test_authoring_scalar_liveness_retains_unobserved_checked_operations(self):
        from tools.generate_hia_selfhost import compact_authoring_cfg
        from hepta.hia_program import execute_program
        from hepta.hia_program_runtime import HIAProgramTrap
        source = '''hia-asm.v1 hepta.hia.program.v8 scalar_liveness
fn f0(x:u64) -> (u64) effects(trap) entry(start)
block start(x:u64)
  jump work(x,x)
block work(dead:u64,live:u64)
  one:u64 = const() {"value":1}
  ignored:u64 = int.div.checked(one,live)
  jump finish(dead)
block finish(forwarded_dead:u64)
  result:u64 = const() {"value":42}
  ret(result)
end
'''
        original = assemble_program(source).as_dict()
        compacted = compact_authoring_cfg(original)
        blocks = compacted['functions'][0]['blocks']
        self.assertEqual([p['name'] for p in blocks[1]['params']], ['live'])
        self.assertEqual(blocks[2]['params'], [])
        self.assertEqual([b['ops'] for b in blocks], [b['ops'] for b in original['functions'][0]['blocks']])
        self.assertEqual(compacted['functions'][0]['params'], original['functions'][0]['params'])
        for doc in (original, compacted):
            self.assertEqual(execute_program(doc, 'f0', [1])['values'], [42])
            with self.assertRaises(HIAProgramTrap) as trapped:
                execute_program(doc, 'f0', [0])
            self.assertEqual(trapped.exception.code, 'division_by_zero')

    def test_shared_failure_guards_preserve_conditional_effects_and_argument_laziness(self):
        import ast
        from tools.generate_hia_selfhost import Builder, source_program
        from tools.hia_selfhost_loans import reference_source
        from hepta.hia_program import execute_program, verify_program
        guard = next(n for n in ast.parse(source_program()).body if n.name == 'guard_failure')
        helper = ast.parse('''def fail(o:mutbuf, code:u64) -> u64:
    old = byte(o, 0)
    store(o, 0, old + code)
    return code
''').body[0]

        def program(body, enabled):
            entry = ast.parse(body).body[0]
            nodes = [entry, helper, guard]
            names = {n.name: 'f' + str(i) for i, n in enumerate(nodes)}
            signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
            functions = []
            for node in nodes:
                mapping = dict(names)
                if not enabled:
                    mapping.pop('guard_failure')
                builder = Builder(node, mapping, signatures)
                builder.statements(node.body)
                functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
                    'returns': [builder.returns], 'effects': ['read', 'write', 'trap'], 'entry': 'b0',
                    'blocks': builder.blocks})
            doc = {'schema': 'hepta.hia.program.v8', 'module': 'guard_controls', 'functions': functions}
            verify_program(doc)
            return doc

        body = '''def example(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if byte(s, 0) > 1:
        fail(o, 5)
    if byte(s, 0) > 2:
        fail(o, 7)
    return 0
'''
        original, shared = (program(body, enabled) for enabled in (False, True))
        self.assertLess(len(shared['functions'][0]['blocks']), len(original['functions'][0]['blocks']))
        # The helper must not turn its own conditional call into recursion.
        self.assertFalse(any(op['op'] == 'call' and op['attrs']['function'] == 'f2'
            for block in shared['functions'][2]['blocks'] for op in block['ops']))
        for byte, initial, expected in ((0, '', [0]), (1, '', [0]), (0, '03', [0, 3]),
                (1, '03', [0, 3]), (2, '03', [0, 8]), (3, '03', [0, 15]), (255, '03', [0, 15])):
            for doc in (original, shared):
                case = {'source': render_assembly(doc), 'source_hex': bytes([byte]).hex(), 'initial_hex': initial}
                result = execute_program(assemble_program(reference_source(case)), 'reference_entry', [])
                self.assertEqual(result['values'], expected)
                self.assertEqual(result['resources']['live_owners'], 0)
                self.assertEqual(result['resources']['live_local_loans'], 0)
        # A memory argument is deliberately not eligible: evaluating byte(s,1)
        # before its false guard would trap with this one-byte input.
        effectful = body.replace('fail(o, 5)', 'fail(o, byte(s, 1))')
        for enabled in (False, True):
            doc = program(effectful, enabled)
            case = {'source': render_assembly(doc), 'source_hex': '00', 'initial_hex': ''}
            result = execute_program(assemble_program(reference_source(case)), 'reference_entry', [])
            self.assertEqual(result['values'], [0])
        # True guards with empty output still trap; sharing does not fabricate
        # a successful failure-store or suppress the original bounds check.
        for doc in (original, shared):
            case = {'source': render_assembly(doc), 'source_hex': '02', 'initial_hex': ''}
            from hepta.hia_program_runtime import HIAProgramTrap
            with self.assertRaises(HIAProgramTrap) as trapped:
                execute_program(assemble_program(reference_source(case)), 'reference_entry', [])
            self.assertEqual(trapped.exception.report['error']['code'], 'bounds')

    def test_inferred_total_helpers_refuse_loops_checked_shifts_memory_and_recursion(self):
        import ast
        from tools.generate_hia_selfhost import total_scalar_functions
        source = '''
def leaf(x:u64) -> u64:
    return x + 1
def parent(x:u64) -> u64:
    if leaf(x) == 0:
        return 7
    return leaf(x)
def checked(x:u64) -> u64:
    return 1 << x
def recursive(x:u64) -> u64:
    return recursive(x)
def cycle_a(x:u64) -> u64:
    return cycle_b(x)
def cycle_b(x:u64) -> u64:
    return cycle_a(x)
def memory(s:readbuf) -> u64:
    return byte(s,0)
def loop(x:u64) -> u64:
    while x > 0:
        x = x - 1
    return x
def disguised(x:u64) -> u64:
    return checked(x)
'''
        nodes = ast.parse(source).body
        self.assertEqual(total_scalar_functions(nodes), {"leaf", "parent"})
        changed = ast.parse(source.replace("return x + 1", "return 1 << x")).body
        self.assertEqual(total_scalar_functions(changed), set())

    def test_constant_sharing_stays_block_local_and_preserves_all_arithmetic(self):
        import ast
        from tools.generate_hia_selfhost import Builder
        from hepta.hia_program import verify_program, execute_program
        source = '''def example(x:u64) -> u64:
    a = x + 1
    b = x * 1
    if x > 0:
        c = a + 1
        d = b + 1
    else:
        c = a - 1
        d = b - 1
    return c + d
'''
        node = ast.parse(source).body[0]
        builder = Builder(node, {"example": "f0"}, {})
        builder.statements(node.body)
        checked = verify_program({"schema": "hepta.hia.program.v8", "module": "constant_sharing",
            "functions": [{"name": "f0", "params": [builder.param(p) for p in builder.params],
                "returns": ["u64"], "effects": ["trap"], "entry": "b0", "blocks": builder.blocks}]})
        for block in builder.blocks:
            keys = [(op["out"][0]["type"], type(op["attrs"]["value"]), op["attrs"]["value"])
                    for op in block["ops"] if op["op"] == "const"]
            self.assertEqual(len(keys), len(set(keys)))
        arithmetic = [op for block in builder.blocks for op in block["ops"]
                      if op["op"] in {"int.add.wrap", "int.sub.wrap", "int.mul.wrap"}]
        self.assertEqual(len(arithmetic), 7)
        for value in (0, 1, 63, 64, (1 << 64) - 1):
            expected = ((value + 1) + value + (2 if value > 0 else -2)) & ((1 << 64) - 1)
            self.assertEqual(execute_program(checked, "f0", [value])["values"], [expected])

    def test_total_scalar_if_conversion_preserves_values_without_speculating_traps(self):
        import ast
        from tools.generate_hia_selfhost import Builder
        from hepta.hia_program import verify_program, execute_program
        cases = (
            ("    y = 7\n    if x > 4:\n        y = x + 1\n    return y\n",
             [(0, 7), (4, 7), (5, 6), ((1 << 64) - 1, 0)], True),
            ("    if x > 7:\n        return x + 1\n    return 1\n",
             [(0, 1), (8, 9), ((1 << 64) - 1, 0)], True),
            ("    if x > 7:\n        return x + 1\n    else:\n        return 1\n",
             [(0, 1), (8, 9), ((1 << 64) - 1, 0)], True),
            ("    y = 7\n    if x < 64:\n        y = 1 << x\n    return y\n",
             [(0, 1), (63, 1 << 63), (64, 7), ((1 << 64) - 1, 7)], False),
        )
        for body, observations, fused in cases:
            node = ast.parse("def example(x:u64) -> u64:\n" + body).body[0]
            builder = Builder(node, {"example": "f0"}, {})
            builder.statements(node.body)
            checked = verify_program({"schema": "hepta.hia.program.v8", "module": "if_conversion",
                "functions": [{"name": "f0", "params": [builder.param(p) for p in builder.params],
                    "returns": ["u64"], "effects": ["trap"], "entry": "b0", "blocks": builder.blocks}]})
            self.assertEqual(len(builder.blocks) == 1, fused)
            for value, expected in observations:
                self.assertEqual(execute_program(checked, "f0", [value])["values"], [expected])

    def test_reference_process_envelopes_refuse_changed_identity_payload_and_provenance(self):
        from copy import deepcopy
        from tools.hia_selfhost_references import validate_envelope, digest, SCHEMA
        payload = {"cases": [{"id": "input-0", "expected_hex": "80"}]}
        report = {"schema": SCHEMA, "family": "signed", "before_B0": True,
                  "source_manifest_sha256": "pinned-source", "worker_pid": 123,
                  "reference": payload, "reference_sha256": digest(payload)}
        self.assertEqual(validate_envelope(report, "signed", "pinned-source"), payload)
        changes = ({"schema": "other"}, {"family": "keyword"}, {"before_B0": False},
                   {"source_manifest_sha256": "other-source"}, {"worker_pid": True},
                   {"reference_sha256": "changed"}, {"reference": {"cases": []}})
        for change in changes:
            changed = deepcopy(report); changed.update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_envelope(changed, "signed", "pinned-source")

    def test_authoring_short_circuit_cfg_preserves_trap_order_and_join_values(self):
        import ast
        from tools.generate_hia_selfhost import Builder
        from hepta.hia_program import verify_program, execute_program

        expressions = (
            ("x < 64 and (1 << x) == 2", lambda x: x < 64 and (1 << x) == 2, 3),
            ("x >= 64 or (1 << x) == 2", lambda x: x >= 64 or (1 << x) == 2, 3),
            ("x < 64 and (1 << x) != 0 and (255 >> x) == 0",
             lambda x: x < 64 and (1 << x) != 0 and (255 >> x) == 0, 5),
            ("x >= 64 or (1 << x) == 2 or (255 >> x) == 0",
             lambda x: x >= 64 or (1 << x) == 2 or (255 >> x) == 0, 5),
        )
        for expression, oracle, expected_blocks in expressions:
            node = ast.parse("def example(x:u64) -> bool:\n    return " + expression).body[0]
            builder = Builder(node, {"example": "f0"}, {})
            builder.statements(node.body)
            program = verify_program({"schema": "hepta.hia.program.v8", "module": "shortcircuit",
                "functions": [{"name": "f0", "params": [builder.param(x) for x in builder.params],
                    "returns": ["bool"], "effects": ["trap"], "entry": "b0", "blocks": builder.blocks}]})
            self.assertEqual(len(builder.blocks), expected_blocks)
            for value in [*range(71), (1 << 64) - 1]:
                with self.subTest(expression=expression, value=value):
                    observed = execute_program(program, "f0", [value])
                    self.assertEqual(observed["status"], "returned")
                    self.assertEqual(observed["result"], oracle(value))

    def test_qualification_phase_merge_requires_complete_disjoint_boolean_results(self):
        from tools.qualify_hia_selfhost import QUALIFICATION_FAMILIES, _merge_qualification_phases
        rows = [({"family": family, "compiler_label": label, "status": "PASS",
                  "checks": {family + "-" + label: True}}, {})
                for family in QUALIFICATION_FAMILIES for label in ("original", "modified")]
        checks = {"generation_chain": True}
        self.assertEqual(len(_merge_qualification_phases(rows, checks)), 2 * len(QUALIFICATION_FAMILIES))
        self.assertEqual(len(checks), 2 * len(QUALIFICATION_FAMILIES) + 1)
        variants = [rows[:-1], [*rows[:-1], rows[0]]]
        for mutation in ("nonboolean", "overwritten", "empty", "inconsistent-status"):
            broken = deepcopy(rows)
            if mutation == "nonboolean":
                broken[-1][0]["checks"] = {"bad": 1}
            elif mutation == "overwritten":
                broken[-1][0]["checks"] = {"generation_chain": True}
            elif mutation == "empty":
                broken[-1][0]["checks"] = {}
            else:
                broken[-1][0]["status"] = "FAIL"
            variants.append(broken)
        for broken in variants:
            original = {"generation_chain": True}
            with self.assertRaises(AssertionError):
                _merge_qualification_phases(broken, original)
            self.assertEqual(original, {"generation_chain": True})
        failed = deepcopy(rows)
        failed[-1][0]["status"] = "FAIL"
        failed[-1][0]["checks"] = {"actual_failure": False}
        accepted = {}
        _merge_qualification_phases(failed, accepted)
        self.assertFalse(all(accepted.values()))

    def test_qualification_phase_inputs_require_pinned_bytes_and_closed_inventory(self):
        from tools.qualify_hia_selfhost import _read_phase_inputs, qualification_phase
        with tempfile.TemporaryDirectory(prefix="hia-phase-input-") as temporary:
            from hashlib import sha256
            path = Path(temporary) / "input"
            path.write_bytes(b"original bytes")
            identity = {"compiler": {"path": str(path), "sha256": sha256(path.read_bytes()).hexdigest()}}
            self.assertEqual(_read_phase_inputs(identity), {"compiler": b"original bytes"})
            path.write_bytes(b"changed bytes")
            with self.assertRaisesRegex(ValueError, "input changed"):
                _read_phase_inputs(identity)
            request = Path(temporary) / "request.json"
            for value in ({}, {"schema": "hepta.hia.selfhost-phase-request.v1", "family": "unknown",
                              "compiler_label": "original", "directory": temporary,
                              "inputs": {}, "source_manifest_sha256": "0" * 64}):
                request.write_text(json.dumps(value))
                with self.assertRaisesRegex(ValueError, "unknown qualification phase"):
                    qualification_phase(request)

    def test_qualification_phase_process_failures_preserve_logs_and_refuse_merge(self):
        from concurrent.futures import Future
        from hashlib import sha256
        from unittest.mock import patch
        from tools import qualify_hia_selfhost as module
        with tempfile.TemporaryDirectory(prefix="hia-phase-failure-") as temporary:
            root = Path(temporary)
            image = root / "inert-image"
            image.write_bytes(b"not executed")
            inputs = {"compiler": {"path": str(image), "sha256": sha256(image.read_bytes()).hexdigest()}}
            for failure in ("nonzero", "missing-report", "wrong-identity"):
                directory = root / failure
                directory.mkdir()

                class FakeProcess:
                    pid = 12345

                    def __init__(self, command, **kwargs):
                        kwargs["stdout"].write(b"retained phase stdout\n")
                        kwargs["stderr"].write(b"retained phase failure\n")
                        if failure == "wrong-identity":
                            Path(command[-1]).write_text(json.dumps({
                                "schema": "hepta.hia.selfhost-phase.v1", "family": "bulk",
                                "compiler_label": "original", "worker_pid": self.pid,
                                "source_manifest_sha256": "different source"}))

                    def __enter__(self):
                        return self

                    def __exit__(self, *args):
                        pass

                    def wait(self):
                        return 1 if failure == "nonzero" else 0

                with patch.object(module, "_phase_inputs", return_value=inputs), \
                        patch.object(module.subprocess, "Popen", FakeProcess), \
                        self.assertRaises(AssertionError):
                    module._run_qualification_phase(directory, "bulk", "original", image, "0" * 64)
                stem = directory / "phase-bulk-original"
                self.assertEqual(stem.with_suffix(".stdout.log").read_bytes(), b"retained phase stdout\n")
                self.assertEqual(stem.with_suffix(".stderr.log").read_bytes(), b"retained phase failure\n")
                receipt = json.loads(stem.with_suffix(".process.json").read_text())
                self.assertEqual(receipt["returncode"], 1 if failure == "nonzero" else 0)
                self.assertTrue(stem.with_suffix(".request.json").is_file())
                self.assertTrue((directory / "phase-runs/bulk-original").is_dir())
            scheduled = []
            for family, outcome in (("capacity", RuntimeError("first phase failed")),
                                    ("cfg", FileNotFoundError("second phase failed before launch")),
                                    ("elf", ({"status": "PASS"}, {}))):
                future = Future()
                if isinstance(outcome, Exception):
                    future.set_exception(outcome)
                else:
                    future.set_result(outcome)
                scheduled.append((family, "original", future))
            with self.assertRaisesRegex(AssertionError, "qualification_phase_exceptions"):
                module._collect_qualification_phases(root, scheduled)
            index = json.loads((root / "phase-index.json").read_text())
            self.assertEqual(index["completed"], 3)
            self.assertEqual(index["exceptions"], 2)
            self.assertEqual([row["state"] for row in index["phases"]], ["exception", "exception", "completed"])
            self.assertEqual([row["exception_message"] for row in index["phases"][:2]],
                             ["first phase failed", "second phase failed before launch"])

    def test_archive_queue_bounds_pending_work_and_uses_one_thread(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event, get_ident
        from tools.qualify_hia_selfhost import _PhaseArchivePool
        started = [Event() for _ in range(3)]
        release = [Event() for _ in range(3)]
        threads = set()

        def seal(index):
            threads.add(get_ident())
            started[index].set()
            if not release[index].wait(5):
                raise RuntimeError("test did not release archive barrier")
            return index

        with _PhaseArchivePool() as archives, ThreadPoolExecutor(max_workers=1) as submitter:
            first = archives.submit(seal, 0)
            self.assertTrue(started[0].wait(5))
            second = archives.submit(seal, 1)
            attempted, accepted = Event(), Event()

            def third():
                attempted.set()
                result = archives.submit(seal, 2)
                accepted.set()
                return result

            submission = submitter.submit(third)
            try:
                self.assertTrue(attempted.wait(5))
                self.assertFalse(accepted.wait(.05))
                self.assertFalse(started[1].is_set())
                release[0].set()
                self.assertTrue(accepted.wait(5))
                self.assertTrue(started[1].wait(5))
                self.assertFalse(started[2].is_set())
            finally:
                for event in release:
                    event.set()
            third_result = submission.result(timeout=5)
            self.assertEqual([future.future.result(timeout=5) for future in (first, second, third_result)],
                             [0, 1, 2])
        self.assertEqual(len(threads), 1)

    def test_unsealed_phase_stays_pending_until_archive_completion(self):
        from concurrent.futures import Future, ThreadPoolExecutor
        from threading import Event
        from unittest.mock import patch
        from tools.qualify_hia_selfhost import _PendingPhaseArchive, _collect_qualification_phases
        with tempfile.TemporaryDirectory(prefix="hia-seal-index-") as temporary:
            root = Path(temporary)
            worker, seal = Future(), Future()
            worker.set_result(_PendingPhaseArchive(seal))
            written = Event()
            real_replace = Path.replace

            def observe_index(path, destination):
                result = real_replace(path, destination)
                if Path(destination) == root / "phase-index.json":
                    written.set()
                return result

            with patch.object(Path, 'replace', observe_index), ThreadPoolExecutor(max_workers=1) as pool:
                collected = pool.submit(_collect_qualification_phases, root, [("names", "original", worker)])
                try:
                    self.assertTrue(written.wait(5))
                    index = json.loads((root / "phase-index.json").read_text())
                    self.assertEqual(index['completed'], 0)
                    self.assertEqual(index['phases'][0]['state'], 'pending')
                    self.assertFalse(collected.done())
                finally:
                    seal.set_result(({'status': 'PASS'}, {'unit_control_only': True}))
                self.assertEqual(len(collected.result(timeout=5)), 1)
            index = json.loads((root / "phase-index.json").read_text())
            self.assertEqual(index['completed'], 1)
            self.assertEqual(index['phases'][0]['state'], 'completed')

    def test_archive_failure_is_retained_while_other_completions_are_observed(self):
        from concurrent.futures import Future
        from tools.qualify_hia_selfhost import _PendingPhaseArchive, _collect_qualification_phases
        with tempfile.TemporaryDirectory(prefix="hia-seal-fail-") as temporary:
            root = Path(temporary)
            scheduled = []
            for family, failed in (('names', True), ('exports', False)):
                worker, seal = Future(), Future()
                worker.set_result(_PendingPhaseArchive(seal))
                if failed:
                    seal.set_exception(ValueError('actual archive replay refused'))
                else:
                    seal.set_result(({'status': 'PASS'}, {'unit_control_only': True}))
                scheduled.append((family, 'original', worker))
            with self.assertRaisesRegex(AssertionError, 'qualification_phase_exceptions'):
                _collect_qualification_phases(root, scheduled)
            index = json.loads((root / 'phase-index.json').read_text())
            self.assertEqual(index['completed'], 2)
            self.assertEqual(index['exceptions'], 1)
            self.assertEqual([row['state'] for row in index['phases']], ['exception', 'completed'])
            self.assertEqual(index['phases'][0]['exception_message'], 'actual archive replay refused')

    def test_complete_compiler_is_valid_core_and_reproducible_source(self):
        from tools.generate_hia_selfhost import document
        source = SOURCE.read_bytes()
        checked = assemble_program(source)
        doc, names = document()
        self.assertEqual(render_assembly(checked).encode(), source)
        self.assertEqual(render_assembly(doc).encode(), source)
        self.assertEqual(names["compile"], "f0")
        self.assertEqual(names["wrapper"], validate_contract()["compiler_symbols"]["mutation_wrapper"])
        self.assertTrue(any(int(o["attrs"]["function"][1:]) < int(f["name"][1:])
            for f in doc["functions"] for b in f["blocks"] for o in b["ops"] if o["op"] == "call"))
        self.assertGreater(len(source), 200000)
        self.assertLess(sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"]), MAX_INSTRUCTIONS)
        self.assertLessEqual(sum(len(f["blocks"]) for f in doc["functions"]), 1536)
        self.assertLessEqual(max(len(f["blocks"]) for f in doc["functions"]), 256)
        import re
        self.assertLessEqual(max(map(int, re.findall(rb"\bv(\d+)", source))), 2047)
        self.assertLessEqual(max(len(b["params"]) for f in doc["functions"] for b in f["blocks"]), 16)

    def test_native_effect_table_matches_independent_core_instruction_contract(self):
        from hepta.hia_opcodes import OPCODES
        from tools.generate_hia_selfhost import WORDS
        from tools.hia_selfhost_effects import EFFECT_BITS, OPERATION_EFFECTS
        for word in set(WORDS) & OPCODES.keys():
            # int.cast adds its trap condition when checked mode is parsed;
            # calls use complete retained callee declarations.
            expected = sum(EFFECT_BITS[effect] for effect in OPCODES[word].effects)
            self.assertEqual(OPERATION_EFFECTS.get(word, 0), expected, word)

    def test_effect_witnesses_compare_all_declarations_and_refusals_with_general_core(self):
        from tools.hia_selfhost_effects import independent_reference
        reference = independent_reference()
        declarations = [row for row in reference["cases"] if row["id"].startswith("declaration-")]
        self.assertEqual(len(declarations), 65)
        self.assertEqual(len({frozenset(row["effects"]) for row in declarations}), 16)
        self.assertEqual(len(reference["cases"]), 101)
        self.assertEqual(len(reference["native_case_ids"]), 52)
        batch = next(row for row in reference["cases"] if row["id"] == "all-declaration-permutations-called")
        self.assertEqual(batch["expected_result"], 455)
        self.assertEqual(set(batch["declaration_case_ids"]), {row["id"] for row in declarations})
        self.assertEqual(len(reference["refusals"]), 64)
        for row in reference["refusals"]:
            if not row["id"].startswith("malformed-"):
                self.assertEqual(row["code"], "E_HIA_EFFECT", row)
        self.assertFalse(reference["all_input_correctness_proved"])

    def test_compiler_itself_fits_declared_per_function_block_and_ssa_limits(self):
        # General Core accepts larger functions than this native input profile.
        # Total instruction/block counts alone do not make its own source admissible.
        doc = assemble_program(SOURCE.read_bytes()).as_dict()
        limits = validate_contract()["limits"]
        self.assertLessEqual(len(doc["functions"]), limits["functions"])
        for function in doc["functions"]:
            with self.subTest(function=function["name"]):
                self.assertLessEqual(len(function["blocks"]), limits["blocks_per_function"])
                values = list(function["params"])
                for block in function["blocks"]:
                    values.extend(block["params"])
                    values.extend(value for op in block["ops"] for value in op["out"])
                self.assertLessEqual(max(int(value["name"][1:]) for value in values), limits["ssa_index_max"])

    def test_codegen_mutation_is_valid_core_and_changes_one_literal(self):
        source = SOURCE.read_bytes()
        changed = mutate_compiler(source)
        assemble_program(changed)
        self.assertEqual(len(source), len(changed))
        self.assertEqual(sum(a != b for a, b in zip(source, changed)), 2)

    def test_native_rejection_fixtures_also_fail_independent_core_frontend(self):
        for label, source in invalid_sources(SAMPLE.read_bytes()).items():
            with self.subTest(label=label), self.assertRaises(HIAProgramRejected):
                assemble_program(source)

    def test_readonly_alias_rules_distinguish_calls_from_linear_edges(self):
        assemble_program(readonly_call_source())
        invalid = invalid_sources(SAMPLE.read_bytes())
        for name in ("readonly-jump-alias", "readonly-branch-alias"):
            with self.subTest(case=name), self.assertRaisesRegex(HIAProgramRejected, "E_HIA_RESOURCE"):
                assemble_program(invalid[name])

    def test_resource_reference_and_refusals_are_independent_core_observations(self):
        from tools.hia_selfhost_resources import independent_resource_reference
        result = independent_resource_reference()
        self.assertEqual(len(result["cases"]), 9)
        self.assertEqual(sum(row["trap"] for row in result["cases"]), 5)
        self.assertEqual(len(result["rejections"]), 5)
        for row in result["cases"]:
            self.assertEqual(row["reference_result"]["status"], "trapped" if row["trap"] else "returned")

    def test_call_graph_admission_distinguishes_general_core_from_fixed_profile(self):
        assemble_program(backward_bytesum_source(SAMPLE.read_bytes()))
        assemble_program(backward_chain_source())
        for name, source in recursion_refusals().items():
            with self.subTest(case=name):
                assemble_program(source)  # same original bytes; native completion/budget evidence is checked below
        for name, source in call_graph_invalid_sources(SAMPLE.read_bytes()).items():
            with self.subTest(case=name), self.assertRaises(HIAProgramRejected):
                assemble_program(source)

    def test_boolean_equality_admits_bool_but_rejects_ordering_and_mixed_types(self):
        from tools.hia_selfhost_select import independent_boolean_equality_reference
        result = independent_boolean_equality_reference()
        self.assertEqual(len(result["cases"]), 32)
        self.assertEqual(len(result["rejections"]), 13)
        for opcode in ("compare.eq", "compare.ne"):
            cases = [row for row in result["cases"] if row["opcode"] == opcode]
            self.assertEqual(len(cases), 16)
            self.assertEqual({row["expected"] for row in cases}, {False, True})
            self.assertTrue(all(row["reference_result"]["status"] == "returned" for row in cases))

    def test_tail_reference_uses_real_recursion_and_preserves_vm_budget_refusal(self):
        from tools.hia_selfhost_tailcalls import independent_tail_reference
        result = independent_tail_reference()
        self.assertEqual(len(result["scalar_cases"]), 5)
        self.assertEqual(len(result["buffer_cases"]), 3)
        self.assertEqual(len(result["rejections"]), 6)
        self.assertEqual(sum(r["general_core"] == "accepted" for r in result["rejections"]), 3)
        self.assertEqual(result["deep_case"]["reference_result"]["status"], "budget_exceeded")
        self.assertGreater(result["deep_case"]["native_frame_bytes"] * result["deep_case"]["count"], 8 << 20)

    def test_expanded_capacity_has_independent_execution_and_exact_structural_boundary(self):
        from tools.hia_selfhost_capacity import independent_capacity_reference
        from tools.hia_selfhost_limits import MAX_CORE_NODES
        rows = {row["case"]: row for row in independent_capacity_reference()["observations"]}
        maximum = rows["instructions-" + str(MAX_INSTRUCTIONS)]
        self.assertEqual(maximum["expected_result"], 8176)
        self.assertEqual(maximum["reference_result"]["result"], 8176)
        self.assertEqual(rows["instructions-" + str(MAX_INSTRUCTIONS + 1)]["general_core"], "accepted")
        self.assertEqual(rows["structural-nodes-" + str(MAX_CORE_NODES)]["general_core"], "accepted")
        self.assertEqual(rows["structural-nodes-" + str(MAX_CORE_NODES + 1)]["code"], "E_HIA_LIMIT")
        self.assertEqual(rows["structural-alloc-nodes-" + str(MAX_CORE_NODES)]["general_core"], "accepted")
        self.assertEqual(rows["structural-alloc-nodes-" + str(MAX_CORE_NODES + 1)]["code"], "E_HIA_LIMIT")

    def test_select_reference_covers_all_scalar_types_and_rejects_bad_signatures(self):
        from tools.hia_selfhost_select import independent_select_reference
        result = independent_select_reference()
        self.assertEqual(len(result["cases"]), 78)
        self.assertEqual(len(result["rejections"]), 13)
        self.assertEqual({row["type"] for row in result["cases"]}, {"u8", "u16", "u32", "u64", "usize", "bool"})
        for typ in ("u8", "u16", "u32", "u64", "usize", "bool"):
            self.assertEqual({row["condition"] for row in result["cases"] if row["type"] == typ}, {False, True})

    def test_loan_reference_covers_live_capability_graphs_and_lifecycle_refusals(self):
        from tools.hia_selfhost_loans import independent_loan_reference
        result = independent_loan_reference()
        self.assertEqual(len(result["cases"]), 29)
        self.assertEqual(len(result["rejected"]), 39)
        self.assertEqual(len(result["outside_profile"]), 0)
        from tools.hia_selfhost_loans import historical_loan_profile_refusals
        self.assertEqual({r["id"] for r in result["cases"] if r["id"].startswith("loan-profile-")},
                         {"loan-profile-" + x for x in historical_loan_profile_refusals()})
        names = {row["id"] for row in result["cases"]}
        self.assertTrue({"loan-through-loop-backedge", "incoming-from-later-source-block",
                         "root-parent-index-fifteen", "nested-graph-through-permuted-edge"} <= names)
        self.assertTrue(all(row["reference_result"]["status"] == "returned" for row in result["cases"]))
        codes = {row["id"]: row["code"] for row in result["rejected"]}
        for name in ("merge-disagrees-root", "merge-disagrees-parent", "end-parent-before-child"):
            self.assertEqual(codes[name], "E_HIA_LOAN")
        self.assertFalse(result["claims"]["all_input_proof"])

    def test_cfg_worklist_preserves_the_review_subjects_and_block_boundaries(self):
        from hashlib import sha256
        from tools.hia_selfhost_cfg_worklist import reverse_source, future_capability_source, cases
        subjects = (
            (reverse_source(), "5d26b74b3609f213e5205e22a68ad9b284ff4643fcf2fc8b60c439d85dd3b555"),
            (reverse_source(loan=True), "2e42fb643c05d95ff9860d1f9d967f3214c0fa58b7266746b615b6a20f804ede"),
            (future_capability_source(), "13346fbc7217cdce1c449a0b1d38de6f1ccfcf6eeb6db2a6cddc88365889b2fb"),
        )
        for source, expected in subjects:
            self.assertEqual(sha256(source).hexdigest(), expected)
        for source, _ in subjects[:2]:
            function = assemble_program(source).as_dict()["functions"][0]
            self.assertEqual(len(function["blocks"]), 256)
            self.assertEqual(function["blocks"][0]["term"]["target"], "b255")
            for index in range(2, 256):
                self.assertEqual(function["blocks"][index]["term"]["target"], "b" + str(index - 1))
        boundary = next(row for row in cases() if row["id"] == "reverse-1536-six-functions")
        functions = assemble_program(boundary["source"].encode()).as_dict()["functions"]
        self.assertEqual([len(fn["blocks"]) for fn in functions], [256] * 6)

    def test_cfg_worklist_reference_covers_replays_and_late_join_refusals(self):
        from tools.hia_selfhost_cfg_worklist import independent_reference
        result = independent_reference()
        self.assertEqual(len(result["cases"]), 12)
        self.assertEqual(len(result["refusals"]), 14)
        self.assertTrue(all(row["reference_result"]["status"] == "returned" for row in result["cases"]))
        codes = {row["id"]: row["code"] for row in result["refusals"]}
        for name in ("late-inconsistent-root-join", "late-inconsistent-parent-join",
                     "queued-owner-consumed-with-live-child"):
            self.assertEqual(codes[name], "E_HIA_LOAN")
        self.assertFalse(result["all_input_correctness_or_performance_proved"])



class DisposableChildIoSourceTests(unittest.TestCase):
    """Exercise the real child's file helpers without executing its native main."""
    @classmethod
    def setUpClass(cls):
        import types
        path = Path(__file__).resolve().parents[1] / "tools/hia_selfhost_child.py"
        cls.child = types.ModuleType("_hia_disposable_child_io_source_control")
        cls.child.__file__ = str(path)
        exec(compile(path.read_bytes(), str(path), "exec"), cls.child.__dict__)

    @staticmethod
    def observed(call):
        try:
            return ("returned", call())
        except Exception as error:
            return ("raised", type(error), str(error),
                    getattr(error, "errno", None), getattr(error, "filename", None))

    def test_private_request_paths_keep_exact_bytes_without_pathlib_import(self):
        import builtins
        import os
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            request_path = root / "request.json"
            image, source, output = root / "image-λ.bin", root / "source.bin", root / "output.bin"
            image_bytes, source_bytes = b"\x00\xff\r\nimage", b"\x80source\x00\r\n"
            image.write_bytes(image_bytes); source.write_bytes(source_bytes)
            output.write_bytes(b"old bytes must be truncated")
            output.chmod(0o640)
            request = {"format": "linked-selfhost", "image": str(image),
                       "image_sha256": sha256(image_bytes).hexdigest(),
                       "source": str(source), "source_sha256": sha256(source_bytes).hexdigest(),
                       "output": str(output), "capacity": 8, "workspace_size": 0,
                       "workspace_fill": 0}
            raw = json.dumps(request, sort_keys=True) + "\n"
            request_path.write_text(raw)
            real_import = builtins.__import__
            def importing(name, *args, **kwargs):
                if name == "pathlib":
                    raise AssertionError("resolved private paths imported pathlib")
                return real_import(name, *args, **kwargs)
            with patch.object(builtins, "__import__", side_effect=importing):
                # No child main, executable mapping, process launch, or limit change.
                text = self.child._read_text(str(request_path))
                self.assertEqual(text, raw)
                self.assertEqual(json.loads(text), request)
                self.assertEqual(self.child._read_bytes(request["image"]), image_bytes)
                self.assertEqual(self.child._read_bytes(request["source"]), source_bytes)
                self.assertEqual(self.child._write_bytes(request["output"], b"\x00\xffnew"), 5)
            self.assertEqual(output.read_bytes(), b"\x00\xffnew")
            self.assertEqual(os.stat(output).st_mode & 0o777, 0o640)

    def test_path_normalization_and_pathlike_inputs_keep_original_behavior(self):
        import os
        class Text(str):
            pass
        class PathLike:
            def __init__(self, path):
                self.path = path
            def __fspath__(self):
                return self.path
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            (root / "sub").mkdir()
            target = root / "data.bin"
            raw = b"\xff\x00path bytes"
            target.write_bytes(raw)
            values = (str(target), str(root) + "//data.bin",
                      str(root) + "/./data.bin", str(root) + "/sub/../data.bin",
                      str(target) + "/", str(target) + "/.",
                      target, Text(str(target)), PathLike(str(target)))
            for value in values:
                with self.subTest(value=repr(value)):
                    self.assertEqual(os.fspath(self.child._io_path(value)), str(Path(value)))
                    self.assertEqual(self.observed(lambda: self.child._read_bytes(value)),
                                     self.observed(lambda: Path(value).read_bytes()))
                    target.write_bytes(raw)
                    expected = self.observed(lambda: Path(value).write_bytes(b"replacement"))
                    expected_bytes, expected_mode = target.read_bytes(), target.stat().st_mode
                    target.write_bytes(raw)
                    actual = self.observed(lambda: self.child._write_bytes(value, b"replacement"))
                    self.assertEqual(actual, expected)
                    self.assertEqual((target.read_bytes(), target.stat().st_mode),
                                     (expected_bytes, expected_mode))

    def test_invalid_path_types_are_rejected_before_opening_file_descriptors(self):
        from unittest.mock import patch
        class BadPathLike:
            def __fspath__(self):
                return 7
        values = (None, True, 0, 7, 1.5, b"bytes-path", [], {}, BadPathLike())
        for value in values:
            with self.subTest(value=repr(value)):
                expected_read = self.observed(lambda: Path(value).read_bytes())
                expected_write = self.observed(lambda: Path(value).write_bytes(b"data"))
                with patch("builtins.open", side_effect=AssertionError("invalid path reached open")):
                    self.assertEqual(self.observed(lambda: self.child._read_bytes(value)),
                                     expected_read)
                    self.assertEqual(self.observed(lambda: self.child._write_bytes(value, b"data")),
                                     expected_write)

    def test_text_newlines_and_io_failures_match_path_methods(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            data = root / "text.json"
            for raw in (b'{"value":"line\\ntext"}\r\n', "λ\r\ntext\rline\n".encode(),
                        b"\xffinvalid UTF-8", b'{"invalid":}\n'):
                with self.subTest(raw=raw):
                    data.write_bytes(raw)
                    self.assertEqual(self.observed(lambda: self.child._read_text(str(data))),
                                     self.observed(lambda: data.read_text()))
                    self.assertEqual(self.observed(lambda: json.loads(self.child._read_text(str(data)))),
                                     self.observed(lambda: json.loads(data.read_text())))
            for value in ("", root, str(root / "missing"), str(data / "child"), str(data) + "\x00"):
                with self.subTest(path=repr(value)):
                    self.assertEqual(self.observed(lambda: self.child._read_bytes(value)),
                                     self.observed(lambda: Path(value).read_bytes()))

    def test_write_payload_validation_modes_and_failure_order_match_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            target = root / "existing.bin"
            for data in (b"", b"\x00\xff", bytearray(b"bytes"), memoryview(b"view"),
                         "not binary", None, [1, 2]):
                with self.subTest(data=repr(data)):
                    target.write_bytes(b"retained preimage")
                    target.chmod(0o640)
                    expected = self.observed(lambda: target.write_bytes(data))
                    expected_bytes, expected_mode = target.read_bytes(), target.stat().st_mode
                    target.write_bytes(b"retained preimage")
                    actual = self.observed(lambda: self.child._write_bytes(str(target), data))
                    self.assertEqual(actual, expected)
                    self.assertEqual((target.read_bytes(), target.stat().st_mode),
                                     (expected_bytes, expected_mode))
            for value in (None, str(root / "missing" / "file"), root):
                # Invalid data must retain Path's ordering relative to path conversion/open.
                self.assertEqual(self.observed(lambda: self.child._write_bytes(value, None)),
                                 self.observed(lambda: Path(value).write_bytes(None)))
            baseline, actual = root / "baseline-new", root / "actual-new"
            self.assertEqual(baseline.write_bytes(b"created"),
                             self.child._write_bytes(str(actual), b"created"))
            self.assertEqual((actual.read_bytes(), actual.stat().st_mode),
                             (baseline.read_bytes(), baseline.stat().st_mode))


@unittest.skipUnless(NATIVE, "Linux x86-64 and GNU ld seed linker required")
class SelfhostNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-selfhost-test-")
        cls.output = Path(cls.temporary.name) / "qualification.json"
        cls.report = qualify(cls.output)
        cls.directory = cls.output.with_suffix(".evidence")
        cls.compiler = cls.directory / "B3.image.bin"

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_B1_B2_B3_are_executed_self_compilations(self):
        self.assertEqual(self.report["status"], "SELF_HOSTED_FIXED_CORE_PASS", self.report["checks"])
        generations = self.report["generations"]
        self.assertEqual(len(generations), 3)
        self.assertEqual(len({x["produced_sha256"] for x in generations}), 1)
        for generation in generations:
            self.assertEqual(generation["input_sha256"], self.report["source_sha256"])
            self.assertGreater(generation["produced_bytes"], 300000)
            self.assertEqual(generation["workspace_header"]["48"], 2)
            self.assertEqual(generation["forbidden_compiler_modules_loaded"], [])
        for earlier, later in zip(generations, generations[1:]):
            self.assertEqual(earlier["produced_sha256"], later["artifact_sha256"])
        scheduling = self.report["qualification_scheduling"]
        self.assertEqual(scheduling["maximum_host_oracle_workers"], 2)
        self.assertTrue(scheduling["fresh_seed_and_generation_chain_sequential"])
        self.assertFalse(scheduling["native_child_processes_reused"])
        self.assertTrue(scheduling["independent_references_completed_before_B0"])
        from tools.hia_selfhost_references import BUILDERS
        references = scheduling["reference_processes"]
        self.assertEqual({r["family"] for r in references}, set(BUILDERS))
        self.assertEqual(len({r["worker_pid"] for r in references}), len(BUILDERS))
        for row in references:
            self.assertEqual(row["returncode"], 0)
            self.assertLessEqual(row["completed_monotonic_ns"], scheduling["seed_started_monotonic_ns"])
            self.assertEqual(row["command"][1:4], ["-I", "-S", "-B"])
        from tools.qualify_hia_selfhost import QUALIFICATION_FAMILIES
        self.assertEqual(len(scheduling["phase_inventory"]), 2 * len(QUALIFICATION_FAMILIES))
        self.assertEqual(len(scheduling["phases"]), 2 * len(QUALIFICATION_FAMILIES))
        intervals = []
        for phase in scheduling["phases"]:
            self.assertEqual(phase["returncode"], 0)
            self.assertEqual(phase["command"][1:4], ["-I", "-S", "-B"])
            intervals += [(phase["started_monotonic_ns"], 1), (phase["completed_monotonic_ns"], -1)]
        active = 0
        for _, delta in sorted(intervals):
            active += delta
            self.assertLessEqual(active, 2)
        self.assertEqual(active, 0)

    def test_loans_keep_live_graphs_through_native_original_and_mutated_compilers(self):
        selected = {name: value for name, value in self.report["checks"].items()
                    if name.startswith(("original-loan-", "modified-loan-"))}
        self.assertEqual(len(selected), 142)
        self.assertTrue(all(selected.values()), [name for name, value in selected.items() if not value])

    def test_entry_last_and_middle_whole_compilers_self_reproduce_and_preserve_owned_flow(self):
        from tools.hia_selfhost_names import qualify_entry_layout
        directory = self.directory / 'entry-layout'
        directory.mkdir()
        report = qualify_entry_layout(directory, [('original', self.compiler),
            ('modified', self.directory / 'M3.image.bin')])
        (directory / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
        self.assertTrue(report['references_completed_before_native_compilation'])
        self.assertEqual(len(report['references']), 4)
        self.assertEqual(len(report['checks']), 20)
        self.assertTrue(all(report['checks'].values()), report['checks'])
        self.assertFalse(report['whole_stack_rewrite_complete'])

    def test_cfg_worklist_checks_reverse_order_replays_and_refusals_with_both_compilers(self):
        selected = {name: value for name, value in self.report["checks"].items()
                    if name.startswith(("original-cfg-worklist-", "modified-cfg-worklist-"))}
        self.assertEqual(len(selected), 52)
        self.assertTrue(all(selected.values()), [name for name, value in selected.items() if not value])
        reference = self.report["independent_cfg_worklist_reference"]
        self.assertEqual(len(reference["cases"]), 12)
        self.assertEqual(len(reference["refusals"]), 14)
        for row in self.report["cfg_worklist_observations"]:
            observed = row.get("build", row)
            self.assertEqual(observed["limits"]["cpu_seconds"], 10)
            self.assertEqual(observed["limits"]["workspace_bytes"], 1048576)

    def test_native_effect_contracts_match_core_for_original_and_mutated_compilers(self):
        selected = {name: value for name, value in self.report["checks"].items()
                    if name.startswith(("original-effect-contract-", "modified-effect-contract-"))}
        self.assertEqual(len(selected), 232)
        self.assertTrue(all(selected.values()), [name for name, value in selected.items() if not value])
        reference = self.report["independent_effect_reference"]
        self.assertEqual(len(reference["cases"]), 101)
        self.assertEqual(len(reference["native_case_ids"]), 52)
        self.assertEqual(len(reference["refusals"]), 64)

    def test_native_capacity_boundary_and_original_modified_node_accounting(self):
        from tools.hia_selfhost_capacity import count_nodes
        from tools.hia_selfhost_limits import MAX_CORE_NODES
        nodes = count_nodes(assemble_program(SOURCE.read_bytes()).as_dict())
        for generation in self.report["generations"]:
            self.assertEqual(generation["workspace_header"]["248"], nodes)
        for name, accepted in self.report["checks"].items():
            if "-capacity-" in name:
                self.assertTrue(accepted, name)
        rows = {r["case"]: r for r in self.report["expanded_capacity_observations"]}
        for compiler in ("original", "modified"):
            limit = rows[compiler + "-capacity-" + str(MAX_INSTRUCTIONS)]
            self.assertEqual(limit["workspace_header"]["112"], MAX_INSTRUCTIONS)
            self.assertGreater(limit["produced_bytes"], 100000)
            rejected = rows[compiler + "-capacity-over-limit"]
            self.assertEqual(rejected["core_u32"], INVALID)
            self.assertTrue(rejected["output_unchanged"])
            for prefix in ("-capacity-nodes-", "-capacity-alloc-nodes-"):
                allowed = rows[compiler + prefix + str(MAX_CORE_NODES)]
                self.assertEqual(allowed["core_u32"], NO_SPACE)
                self.assertEqual(allowed["workspace_header"]["248"], MAX_CORE_NODES)
                self.assertEqual(allowed["workspace_header"]["40"], 0)
                refused = rows[compiler + prefix + str(MAX_CORE_NODES + 1)]
                self.assertEqual(refused["core_u32"], INVALID)
                self.assertEqual(refused["workspace_header"]["248"], MAX_CORE_NODES + 1)
                self.assertEqual(refused["workspace_header"]["40"], 58)
                for observed in (allowed, refused):
                    self.assertTrue(observed["output_unchanged"])
                    self.assertTrue(observed["source_unchanged"])

    def test_modified_emitter_propagates_and_rebuilds_modified_self(self):
        m1, m2, m3 = self.report["modified_generations"]
        self.assertNotEqual(m1["produced_sha256"], m2["produced_sha256"])
        self.assertEqual(m2["produced_sha256"], m3["produced_sha256"])
        self.assertNotEqual(m3["produced_sha256"], self.report["generations"][2]["produced_sha256"])
        self.assertTrue(self.report["checks"]["modified_wrapper_machine_bytes"])
        for name, good in self.report["checks"].items():
            if "behavior" in name:
                self.assertTrue(good, name)

    def test_bad_sources_and_small_output_never_write_output(self):
        for result in self.report["rejection_observations"]:
            self.assertEqual(result["core_u32"], INVALID, result)
            self.assertTrue(result["output_unchanged"], result)
        for result in self.report["capacity_observations"]:
            self.assertEqual(result["core_u32"], NO_SPACE, result)
            self.assertTrue(result["output_unchanged"], result)

    def test_native_edges_reject_readonly_duplicates_but_calls_keep_legal_aliases(self):
        rejected = {row["case"]: row for row in self.report["rejection_observations"]}
        for name in ("readonly-jump-alias", "readonly-branch-alias"):
            result = rejected["reject-" + name]
            self.assertEqual(result["core_u32"], INVALID, result)
            self.assertTrue(result["output_unchanged"], result)
        self.assertTrue(self.report["checks"]["readonly_call_alias_remains_legal"])
        self.assertEqual(self.report["readonly_call_observations"][1]["core_u32"], 28)

    def test_backward_calls_and_full_depth_execute_in_original_and_modified_compilers(self):
        for compiler in ("original", "modified"):
            self.assertTrue(self.report["checks"][compiler + "_128_function_backward_chain"])
            for index in range(3):
                self.assertTrue(self.report["checks"][compiler + "_backward_call_behavior_" + str(index)])
        self.assertTrue(self.report["checks"]["own_compiler_uses_backward_direct_calls"])
        references = self.report["independent_core_reference"]["general_core_observations"]
        self.assertEqual(references[-1]["result"], 127)

    def test_non_tail_recursion_and_bad_backward_signatures_are_transactionally_refused(self):
        results = [row for row in self.report["call_graph_observations"] if "-reject-" in row["case"]]
        # Preserve this historical test ID and every malformed-source assertion.
        # The six former recursive rejections now have actual execution receipts.
        self.assertEqual(len(results), 8)
        original = {"recursion-" + name for name in recursion_refusals()}
        promoted = [row for row in self.report["tail_call_observations"] if row["case"] in original]
        self.assertEqual(len(promoted), 6)
        for row in promoted:
            self.assertNotEqual(row["build"]["core_u32"], INVALID)
            if row["case"] == "recursion-unreachable-cycle":
                self.assertEqual(row["native"]["core_u32"], 7)
            else:
                self.assertTrue(row["native_budget_trap"])
                self.assertEqual(row["native"]["returncode"], -4)
        for result in results:
            self.assertEqual(result.get("core_u32"), INVALID, result)
            self.assertTrue(result.get("output_unchanged"), result)
            self.assertTrue(result.get("source_unchanged"), result)
        differences = self.report["independent_core_reference"]["admission_differences"]
        self.assertEqual(sum(row["general_core"] == "accepted" for row in differences), 3)

    def test_tail_self_calls_bootstrap_and_keep_frame_resource_and_capacity_boundaries(self):
        self.assertTrue(self.report["checks"]["own_compiler_uses_direct_tail_self_calls"])
        for name, accepted in self.report["checks"].items():
            if "-tail-" in name:
                self.assertTrue(accepted, name)
        rejections = [r for r in self.report["tail_call_observations"] if "-tail-refuse-" in r["case"]]
        self.assertEqual(len(rejections), 6)
        for result in rejections:
            self.assertEqual(result["core_u32"], INVALID)
            self.assertTrue(result["output_unchanged"])

    def test_hia_writes_elf_objects_that_link_and_rebuild_the_compiler(self):
        rows = [row for row in self.report["elf_object_observations"] if "inventory" in row]
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertEqual(row["inventory"]["exports"], ["f0"])
            self.assertEqual(row["inventory"]["undefined_symbols"], [])
            self.assertEqual(row["inventory"]["external_relocations"], [])
            self.assertTrue(row["inventory"]["nonexecuting_stack_note"])
        for name, accepted in self.report["checks"].items():
            if "elf" in name:
                self.assertTrue(accepted, name)
        self.assertTrue(self.report["claims"]["HIA_successor_ELF_writer_used"])
        self.assertFalse(self.report["claims"]["Python_successor_ELF_writer_used"])
        self.assertFalse(self.report["claims"]["external_linker_in_flat_bootstrap_chain"])
        self.assertFalse(self.report["claims"]["python_parser_or_codegen_in_successor_compilation"])
        self.assertTrue(self.report["claims"]["host_reference_codegen_after_B0"])
        self.assertTrue(self.report["claims"]["python_parser_or_codegen_after_B0"])
        self.assertTrue(self.report["claims"]["external_assembler_after_B0"])
        self.assertFalse(self.report["claims"]["external_assembler_in_successor_compilation"])
        self.assertTrue(self.report["claims"]["host_native_fixture_compilation_after_B0"])

    def test_independent_elf_inspector_refuses_changed_class_flags_symbols_and_extent(self):
        row = next(row for row in self.report["elf_object_observations"]
                   if row["case"] == "original-elf-bytesum")
        from hashlib import sha256
        import zipfile
        from tools.hia_evidence_archive import verify_archive
        path = Path(row["compilation"]["produced_image"])
        if path.is_file():
            data = path.read_bytes()
        else:
            # Completed phase ownership seals raw bytes losslessly. Replay the
            # actual archive rather than dropping this independent inspector
            # witness or recompiling a substitute artifact.
            receipt = json.loads((path.parent / "ARCHIVED.json").read_bytes())
            archive = path.parent.with_name(path.parent.name + ".zip")
            self.assertEqual(Path(receipt["archive"]), archive)
            self.assertEqual(sha256(archive.read_bytes()).hexdigest(), receipt["archive_sha256"])
            manifest = verify_archive(archive)
            self.assertEqual(manifest["source_directory"], str(path.parent))
            self.assertIn(path.name, manifest["files"])
            with zipfile.ZipFile(archive) as packed:
                data = packed.read(path.name)
        self.assertEqual(sha256(data).hexdigest(), row["compilation"]["produced_sha256"])
        self.assertEqual(len(data), row["compilation"]["produced_bytes"])
        inspect_selfhost_object(data)
        shoff = struct.unpack_from("<Q", data, 40)[0]
        symoff = struct.unpack_from("<Q", data, shoff + 2 * 64 + 24)[0]
        for label, offset, replacement in (("class", 4, b"\x01"),
                ("executable-stack", shoff + 5 * 64 + 8, struct.pack("<Q", 4)),
                ("undefined-f0", symoff + 48 + 6, b"\0\0"),
                ("bad-header-extent", 40, struct.pack("<Q", len(data)))):
            with self.subTest(case=label), self.assertRaises(ValueError):
                inspect_selfhost_object(data[:offset] + replacement + data[offset + len(replacement):])

    def test_swap_effects_bounds_refusals_and_trap_observer_positive_control(self):
        rows = self.report["resource_observations"]
        observations = [r for r in rows if "shared_output_observation" in r]
        self.assertEqual(len(observations), 20)
        for result in observations:
            self.assertTrue(result["shared_output_observation"]["available"], result)
            if result["status"] == "child_failed":
                self.assertEqual(result["returncode"], -4)
                # The positive control stores before a trapping swap; its
                # mutation must remain observable when the child has died.
                self.assertEqual(result["shared_output_observation"]["unchanged"],
                                 not result["case"].endswith("observer-control"), result)
        for name, accepted in self.report["checks"].items():
            if "swap" in name:
                self.assertTrue(accepted, name)

    def test_generated_byte_bounds_and_checked_shift_really_trap(self):
        sample = self.directory / "original-bytesum.image.bin"
        result, _ = invoke(self.directory, "bounds-trap", sample, b"x", capacity=0, workspace_size=1)
        self.assertEqual(result["status"], "child_failed", result)
        self.assertEqual(result["returncode"], -4, result)  # UD2 / SIGILL
        source = SAMPLE.read_bytes().replace(b'{"value":33}', b'{"value":32}').replace(b"int.mul.wrap(v0,v2)", b"int.shl.checked(v0,v2)")
        executable, _ = compile_stage(self.directory, "shift-trap-code", self.compiler, source)
        result, _ = invoke(self.directory, "shift-trap", executable, b"x", capacity=1, workspace_size=1)
        self.assertEqual(result["status"], "child_failed", result)
        self.assertEqual(result["returncode"], -4, result)

    def test_boolean_and_unsigned_comparison_encodings(self):
        cases = [
            '  v3:bool = const() {"value":true}\n'
            '  v4:bool = const() {"value":false}\n'
            '  v5:bool = bool.or(v3,v4)\n'
            '  v6:bool = bool.not(v5)\n'
            '  v7:bool = bool.and(v3,v6)\n',
            '  v3:u64 = const() {"value":18446744073709551615}\n'
            '  v4:u64 = const() {"value":1}\n'
            '  v7:bool = compare.lt(v3,v4)\n',
        ]
        for index, operations in enumerate(cases):
            source = ("hia-asm.v1 hepta.hia.program.v8 selfhost\n"
                "fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n"
                "block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n" + operations +
                "  branch v7 b1() b2()\nblock b1()\n"
                '  v8:u32 = const() {"value":1}\n  ret(v8)\nblock b2()\n'
                '  v9:u32 = const() {"value":2}\n  ret(v9)\nend\n').encode()
            executable, _ = compile_stage(self.directory, "bool-code-" + str(index), self.compiler, source)
            result, _ = invoke(self.directory, "bool-" + str(index), executable, b"", capacity=0, workspace_size=0)
            self.assertEqual(result["status"], "returned", result)
            self.assertEqual(result["core_u32"], 2, result)

    def test_width_normalization_uses_real_generated_machine_code(self):
        cases = [("u8", 250, 10, "int.add.wrap", 4),
                 ("u32", 0x80000000, 1, "int.shl.checked", 0),
                 ("u64", 0xffffffffffffffff, 2, "int.add.wrap", 1),
                 ("u64", 0xffffffffffffffff, 63, "int.shr.checked", 1)]
        for index, (typ, left, right, operation, expected) in enumerate(cases):
            source = ("hia-asm.v1 hepta.hia.program.v8 selfhost\n"
                "fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n"
                "block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n"
                f'  v3:{typ} = const() {{"value":{left}}}\n'
                f'  v4:{typ} = const() {{"value":{right}}}\n'
                f"  v5:{typ} = {operation}(v3,v4)\n"
                '  v6:u32 = int.cast(v5) {"mode":"wrap"}\n'
                "  ret(v6)\nend\n").encode()
            executable, _ = compile_stage(self.directory, "width-code-" + str(index), self.compiler, source)
            result, _ = invoke(self.directory, "width-" + str(index), executable, b"", capacity=0, workspace_size=0)
            self.assertEqual(result["status"], "returned", result)
            self.assertEqual(result["core_u32"], expected, result)

    def test_native_select_uses_input_dependent_values_and_full_width_outputs(self):
        rows = self.report["select_observations"]
        for compiler in ("original", "modified"):
            cases = [row for row in rows if row["case"].startswith(compiler + "-select-") and "-case-" in row["case"]]
            self.assertEqual(len(cases), 78)
            for row in cases:
                self.assertTrue(self.report["checks"][row["case"]], row)
                self.assertEqual(row["core_u32"], int(row["expected"]) & 0xffffffff)
            for typ in ("u8", "u16", "u32", "u64", "usize", "bool"):
                chosen = [row for row in cases if row["type"] == typ]
                self.assertEqual({row["condition"] for row in chosen}, {False, True})
                self.assertGreater(len({row["input_sha256"] for row in chosen}), 1)
                self.assertGreater(len({row["core_u32"] for row in chosen}), 1)
            for key, accepted in self.report["checks"].items():
                if key.startswith(compiler + "-select-"):
                    self.assertTrue(accepted, key)


if __name__ == "__main__":
    unittest.main()
