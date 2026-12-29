"""Current real declaration/DAG/framer controls; no native product execution."""
import ast
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import unittest

from tools import generate_hia_current_worker_helper_prelude as g
from tools.hia_release_prelude_recipe import decode_prelude

ROOT = Path(g.__file__).resolve().parents[1]


def declaration_inputs(kind):
    if kind == 'machine-plan':
        return {g.PLAN_DECLARATION: (ROOT / g.PLAN_DECLARATION).read_bytes()}
    values = {g.DECLARATION: (ROOT / g.DECLARATION).read_bytes()}
    for _, module, _ in g.helper_declarations(values[g.DECLARATION]):
        path = module.replace('.', '/') + '.py'
        values[path] = (ROOT / path).read_bytes()
    return values


def run_source(table, raw, *, output_size=1048576 + 16, work_size=1114112, phase=1, mode=1):
    def store(buf, at, value):
        if not 0 <= at < len(buf) or not 0 <= value <= 255:
            raise IndexError('checked byte write')
        buf[at] = value
    def word(buf, at):
        if not 0 <= at <= len(buf) - 8:
            raise IndexError('checked word load')
        return struct.unpack_from('<Q', buf, at)[0]
    def put(buf, at, value):
        if not 0 <= at <= len(buf) - 8:
            raise IndexError('checked word write')
        struct.pack_into('<Q', buf, at, value)
    env = dict(readbuf=bytes, mutbuf=bytearray, u64=int, u32=int, u8=int,
               length=len, byte=lambda buf, at: buf[at], store=store,
               word_load=word, load_word=word, store_word=put,
               choose=lambda condition, left, right: left if condition else right)
    exec(compile(g.formatter_source(table), '<current-native-image-framer>', 'exec'), env)
    out, work = bytearray([205]) * output_size, bytearray(work_size)
    struct.pack_into('<Q', work, 0, phase);struct.pack_into('<Q', work, 16, mode)
    code = env['entry'](raw, out, work)
    size = struct.unpack_from('<Q', work, 88)[0]
    return code, bytes(out[:size]), bytes(out[-16:])


def expected(row, pieces):
    source, image, compiler = pieces
    return (json.dumps({'compiler_sha256': sha256(compiler).hexdigest(),
             'image_path': row['image_path'], 'image_sha256': sha256(image).hexdigest(),
             'schema': row['schema'], 'source_sha256': sha256(source).hexdigest()},
             sort_keys=True, indent=2) + '\n').encode()


def vm_program(document, table, wire, wanted, expected_code=0):
    from tools.generate_hia_direct_load_plan import LinkerBuilder
    from tools.generate_hia_selfhost import total_scalar_functions
    validator = '''def validate_image_manifest(e:readbuf, o:mutbuf, w:mutbuf, code:u64) -> u64:
    if code != EXPECTED_CODE:
        return 1
    if get(w, 88) != length(e):
        return 2
    i = 0
    while i < length(e):
        if byte(e, i) != byte(o, i):
            return 3
        i = i + 1
    i = length(o) - 16
    while i < length(o):
        if byte(o, i) != 205:
            return 4
        i = i + 1
    return 0
'''.replace('EXPECTED_CODE', str(expected_code))
    nodes = ast.parse(g.formatter_source(table) + '\n' + validator).body
    names = {n.name: 'f' + str(i) for i, n in enumerate(nodes)}
    names['validate_image_manifest'] = 'validate_image_manifest'
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    builder = LinkerBuilder(nodes[-1], names, signatures, total_scalar_functions(nodes))
    builder.statements(nodes[-1].body)
    result = copy.deepcopy(document)
    result['functions'].append({'name': 'validate_image_manifest',
        'params': [builder.param(a) for a in builder.params], 'returns': [builder.returns],
        'effects': ['read', 'write', 'trap'], 'entry': 'b0', 'blocks': builder.blocks})
    operations, owners, loans, number = [], [], [], 0
    def op(name, args=(), out=(), **attrs):
        operations.append({'op': name, 'args': list(args),
                           'out': [{'name': n, 'type': t} for n, t in out], 'attrs': attrs})
    def const(value, typ='usize'):
        nonlocal number
        name = 'v' + str(number);number += 1
        op('const', out=[(name, typ)], value=value);return name
    def buffer(label, size, raw=None, fill=None, readonly=False):
        owner, view = label + '_owner', label + '_mut'
        op('buffer.new', [const(size)], [(owner, 'buffer')]);owners.append(owner)
        op('borrow.mut', [owner], [(view, 'mutbuf')])
        if fill is not None:
            op('buffer.fill_range', [view, const(0), const(size), const(fill, 'u8')])
        if raw is not None:
            for at in range(0, len(raw), 8):
                part = raw[at:at+8]
                if len(part) == 8:
                    op('buffer.store.u64.le', [view, const(at), const(int.from_bytes(part, 'little'), 'u64')])
                else:
                    for i, value in enumerate(part):
                        op('buffer.store', [view, const(at+i), const(value, 'u8')])
        if readonly:
            op('loan.end', [view]);view = label + '_read'
            op('borrow.read', [owner], [(view, 'readbuf')])
        loans.append(view);return view
    inp = buffer('input', len(wire), wire, readonly=True)
    out = buffer('output', 1048576+16, fill=205)
    work = buffer('work', 1114112)
    for at in (0,16):op('buffer.store.u64.le', [work, const(at), const(1, 'u64')])
    exp = buffer('expected', len(wanted), wanted, readonly=True)
    op('call', [inp, out, work], [('policy_code','u32')], function='f0')
    op('int.cast', ['policy_code'], [('policy_code_u64','u64')], mode='wrap')
    op('call', [exp, out, work, 'policy_code_u64'], [('answer','u64')], function='validate_image_manifest')
    for loan in loans:op('loan.end', [loan])
    for owner in owners:op('owner.drop', [owner])
    result['functions'].append({'name': 'exercise_image_manifest', 'params': [], 'returns': ['u64'],
      'effects': ['alloc','read','write','trap'], 'entry': 'b0',
      'blocks': [{'id': 'b0', 'params': [], 'ops': operations, 'term': {'op': 'ret', 'values': ['answer']}}]})
    result['exports'] = ['exercise_image_manifest']
    return result


class CurrentImagePreludeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helpers = declaration_inputs('helpers');cls.plan = declaration_inputs('machine-plan')
        cls.records = g.declaration_records('helpers', cls.helpers)
        cls.plan_records = g.declaration_records('machine-plan', cls.plan)
        cls.helper_recipe, cls.helper_generated = g.build_recipe(ROOT, 'helpers')
        cls.plan_recipe, cls.plan_generated = g.build_recipe(ROOT, 'machine-plan')
        cls.raw = cls.helper_recipe.binary();cls.plan_raw = cls.plan_recipe.binary()
        cls.table = cls.helper_generated[1];cls.plan_table = cls.plan_generated[1]

    def test_actual_current_29_and_separate_machine_plan(self):
        self.assertEqual(len(self.records),29)
        self.assertEqual([r['role'] for r in self.records],list(range(1,30)))
        self.assertEqual([r['name'] for r in self.plan_records],['machine-plan'])
        self.assertNotIn('machine-plan',[r['name'] for r in self.records])
        self.assertEqual(self.plan_records[0]['image_path'],'machine-plan.image.bin')

    def test_current_journal_version_and_source_stem_are_preserved(self):
        journal=next(r for r in self.records if r['name']=='agent-journal')
        slot=next(r for r in self.records if r['name']=='slot-result')
        self.assertEqual(journal['schema'],'hepta.hia.agent-journal-native.v2')
        self.assertEqual(slot['image_path'],'slot_status_result.image.bin')
        self.assertEqual(slot['manifest_product'],'slot-result-manifest.json')

    def test_closed_helper_count_and_no_duplicate_selectors(self):
        raw=self.helpers[g.DECLARATION]
        tree=ast.parse(raw);table=ast.literal_eval(g.assigned(tree,'HELPERS'))
        for data in ({},dict(list(table.items())[:-1]),{**table,'HEPTA_HIA_MACHINE_PLAN_MANIFEST':('hia_machine_plan_native','NativeMachinePlan')}):
            with self.subTest(count=len(data)),self.assertRaises(ValueError):g.helper_declarations(('HELPERS='+repr(data)).encode())
        k,v=next(iter(table.items()));duplicate=('HELPERS={'+repr(k)+':'+repr(v)+','+','.join(repr(x)+':'+repr(y) for x,y in table.items())+'}').encode()
        with self.assertRaises(ValueError):g.helper_declarations(duplicate)

    def test_extra_missing_declaration_and_machine_domain_rejected(self):
        first=next(p for p in self.helpers if p!=g.DECLARATION)
        for value in ({k:v for k,v in self.helpers.items() if k!=first},{**self.helpers,'extra.py':b''}):
            with self.subTest(keys=len(value)),self.assertRaises(ValueError):g.declaration_records('helpers',value)
        with self.assertRaises(ValueError):g.declaration_records('machine-plan',self.helpers)
        with self.assertRaises(ValueError):g.kind_paths('legacy41')

    def test_selector_and_public_class_exact(self):
        name=next(p for p in self.helpers if p!=g.DECLARATION)
        raw=self.helpers[name];tree=ast.parse(raw);class_name=next(n.name for n in tree.body if isinstance(n,ast.ClassDef))
        for altered in (raw+b'\nSELECTOR="other"\n',raw.replace(('class '+class_name+'(').encode(),b'class Other(',1)):
            with self.subTest(sha=sha256(altered).hexdigest()),self.assertRaises(ValueError):g.declaration_records('helpers',{**self.helpers,name:altered})

    def test_nonliteral_resource_or_schema_rejected(self):
        raw=self.plan[g.PLAN_DECLARATION]
        for changed in (raw.replace(b"_source_resource_path('examples/hia_bootstrap/machine_plan.hepta')",b"_source_resource_path(str('examples/hia_bootstrap/machine_plan.hepta'))"),raw+b'\nSCHEMA="other"\n'):
            self.assertNotEqual(changed,raw)
            with self.assertRaises(ValueError):g.declaration_records('machine-plan',{g.PLAN_DECLARATION:changed})

    def test_two_complete_stage_domains_and_original_bounds(self):
        for raw,recipe,count in ((self.raw,self.helper_recipe,58),(self.plan_raw,self.plan_recipe,2)):
            decoded=decode_prelude(raw)
            self.assertEqual(len(decoded['outputs']),count)
            self.assertEqual(decoded['imports'],('selfhost.image.bin',))
            self.assertLessEqual(len(raw),1<<20);self.assertLessEqual(len(recipe.nodes),8192)
            self.assertLessEqual(recipe.next_handle-1,2048)
            self.assertTrue(all(op not in (20,21,22,23) for op,_,_,_ in recipe.nodes))

    def test_every_product_image_and_native_manifest_published(self):
        expected_products=tuple(p for r in self.records for p in (r['image_path'],r['manifest_product']))
        self.assertEqual(tuple(self.helper_recipe.published),expected_products)
        self.assertEqual(tuple(self.plan_recipe.published),('machine-plan.image.bin','machine-plan-manifest.json'))
        self.assertFalse(any(x.endswith('.hepta') for x in self.helper_recipe.published))

    def test_every_source_double_compiled_and_full_recapture_before_publish(self):
        for recipe,records,kind in ((self.helper_recipe,self.records,'helpers'),(self.plan_recipe,self.plan_records,'machine-plan')):
            self.assertTrue({r['source'] for r in records}<=recipe._verified_compilations)
            self.assertIn(g.kind_paths(kind)['source'],recipe._verified_compilations)
            first=next(i for i,n in enumerate(recipe.nodes) if n[0]==7)
            self.assertTrue(all(n[0]==7 for n in recipe.nodes[first:]))
            self.assertGreater(sum(n[0]==8 for n in recipe.nodes[:first]),2*len(records))
            self.assertEqual(sum(n[0]==9 for n in recipe.nodes),len(recipe.source_captures))
            self.assertEqual(recipe.nodes[first-1][0],8)

    def test_complete_current_policy_table_and_assembly_roundtrip(self):
        from hepta.hia_agent_assembly import assemble_program,render_assembly
        for kind,generated in (('helpers',self.helper_generated),('machine-plan',self.plan_generated)):
            source,table,document=generated
            self.assertEqual(render_assembly(assemble_program(source)).encode(),source)
            self.assertEqual(struct.unpack_from('<Q',table,24)[0],len(table))
            self.assertLessEqual(len(source),1<<20)
            self.assertLessEqual(sum(len(f['blocks']) for f in document['functions']),1536)
            self.assertIn('67108864',g.formatter_source(table))
            self.assertIn('1114112',g.formatter_source(table))

    def test_original_generated_framer_verifies_without_adapter(self):
        from hepta.hia_program import verify_program
        for generated in (self.helper_generated,self.plan_generated):
            verify_program(generated[2])

    def test_fixed_word_reader_exact_shape_and_no_wider_load(self):
        from tools.hia_current_worker_continuation_frontend import WORD_LOAD_SOURCE
        text=g.fixed_word_load_source(WORD_LOAD_SOURCE)
        self.assertEqual(len([n for n in ast.walk(ast.parse(text)) if isinstance(n,ast.Call)]),8)
        self.assertFalse(any(isinstance(n,(ast.While,ast.For)) for n in ast.walk(ast.parse(text))))
        self.assertEqual({n.func.id for n in ast.walk(ast.parse(text)) if isinstance(n,ast.Call)}, {'byte'})
        for changed in (WORD_LOAD_SOURCE.replace('i < 8','i < 7'),WORD_LOAD_SOURCE.replace('at + i','at + i + 1'),WORD_LOAD_SOURCE+'\ndef extra() -> u64:\n    return 0\n'):
            with self.subTest(sha=sha256(changed.encode()).hexdigest()),self.assertRaises(ValueError):g.fixed_word_load_source(changed)

    def test_fixed_word_reader_order_values_wrap_and_first_trap(self):
        from tools.hia_current_worker_continuation_frontend import WORD_LOAD_SOURCE
        programs=(WORD_LOAD_SOURCE,g.fixed_word_load_source(WORD_LOAD_SOURCE))
        mask=(1<<64)-1
        for start in (0,1,7,8,9,mask-3,mask):
            for available in range(9):
                for fill in (0,255,37):
                    values={((start+i)&mask):((fill+i*17)&255) for i in range(available)}
                    observed=[]
                    for source in programs:
                        reads=[]
                        def byte(buf,at):
                            at&=mask;reads.append(at)
                            if at not in buf:raise IndexError('first missing byte')
                            return buf[at]
                        scope=dict(mutbuf=dict,u64=int,byte=byte)
                        exec(compile(source,'<exact-word-reader>','exec'),scope)
                        try:outcome=('return',scope['word_load'](values,start))
                        except IndexError as exc:outcome=('trap',str(exc))
                        observed.append((outcome,reads))
                    self.assertEqual(observed[0],observed[1])
                    self.assertEqual(observed[0][1],[((start+i)&mask) for i in range(min(available+1,8))])

    def test_sha_byte_bases_exact_shape_and_untouched_functions(self):
        original=g.manifest.sha_source();changed=g.fixed_sha_byte_bases(original)
        before={n.name:n for n in ast.parse(original).body}
        after={n.name:n for n in ast.parse(changed).body}
        self.assertEqual(before.keys(),after.keys())
        for name in before:
            if name not in ('sha_get','sha_put'):
                self.assertEqual(ast.get_source_segment(original,before[name]),ast.get_source_segment(changed,after[name]))
                self.assertEqual(ast.dump(before[name]),ast.dump(after[name]))
        for name,call in (('sha_get','byte'),('sha_put','store')):
            calls=[n for n in ast.walk(after[name]) if isinstance(n,ast.Call)]
            self.assertEqual(len(calls),8)
            self.assertEqual({n.func.id for n in calls},{call})
            self.assertFalse(any(isinstance(n,(ast.While,ast.For)) for n in ast.walk(after[name])))
            segment=ast.get_source_segment(original,before[name])
            for invalid in (segment.replace('524288','524289',1),segment.replace('index + 7','index + 6',1)):
                self.assertNotEqual(invalid,segment)
                with self.assertRaises(ValueError):g.fixed_sha_byte_bases(original.replace(segment,invalid,1))
        with self.assertRaises(ValueError):g.fixed_sha_byte_bases(original+'\n'+ast.get_source_segment(original,before['sha_get']))

    def test_sha_byte_bases_access_order_wrap_partial_stores_and_first_trap(self):
        original=g.manifest.sha_source()
        programs=[]
        for source in (original,g.fixed_sha_byte_bases(original)):
            tree=ast.parse(source)
            tree.body=[n for n in tree.body if n.name in ('sha_get','sha_put')]
            programs.append(compile(tree,'<exact-sha-byte-accesses>','exec'))
        mask=(1<<64)-1
        for index in (0,1,7,mask-524288,mask-524287,mask-3,mask):
            addresses=[(524288+index+i)&mask for i in range(8)]
            for available in range(9):
                for value in (0,mask,0x0123456789ABCDEF):
                    initial={at:(i*29+17)&255 for i,at in enumerate(addresses[:available])}
                    for operation in ('sha_get','sha_put'):
                        observed=[]
                        for program in programs:
                            memory=dict(initial);accesses=[]
                            def byte(buf,at):
                                at&=mask;accesses.append(('read',at))
                                if at not in buf:raise IndexError('first missing byte')
                                return buf[at]
                            def store(buf,at,byte_value):
                                at&=mask;accesses.append(('write',at,byte_value))
                                if at not in buf:raise IndexError('first missing byte')
                                if not 0<=byte_value<=255:raise ValueError('byte range')
                                buf[at]=byte_value
                            scope=dict(mutbuf=dict,u64=int,byte=byte,store=store)
                            exec(program,scope)
                            try:result=('return',scope[operation](memory,index,*(() if operation=='sha_get' else (value,))))
                            except IndexError as exc:result=('trap',str(exc))
                            observed.append((result,accesses,memory))
                        self.assertEqual(observed[0],observed[1])
                        self.assertEqual([x[1] for x in observed[0][1]],addresses[:min(available+1,8)])

    def test_sha_first_byte_changes_only_constant_zero_identities(self):
        text=g.fixed_sha_byte_bases(g.manifest.sha_source())
        actual={n.name:n for n in ast.parse(text).body}
        getter=['def sha_get(w:mutbuf, index:u64) -> u64:',
                '    base = 524288 + index', '    value = 0']
        getter += ['    value = value | (byte(w, base + %d) << %d)'%(i,i*8) for i in range(8)]
        getter += ['    return value']
        get_node=ast.parse('\n'.join(getter)).body[0]
        self.assertEqual(ast.dump(get_node.body[1]),ast.dump(ast.parse('value = 0').body[0]))
        self.assertEqual(ast.dump(get_node.body[2]),ast.dump(ast.parse('value = value | (byte(w, base + 0) << 0)').body[0]))
        get_node.body[1:3]=ast.parse('value = byte(w, base)').body
        self.assertEqual(ast.dump(get_node),ast.dump(actual['sha_get']))
        putter=['def sha_put(w:mutbuf, index:u64, value:u64) -> u64:',
                '    base = 524288 + index']
        putter += ['    store(w, base + %d, (value >> %d) & 255)'%(i,i*8) for i in range(8)]
        putter += ['    return 0']
        put_node=ast.parse('\n'.join(putter)).body[0]
        self.assertEqual(ast.dump(put_node.body[1]),ast.dump(ast.parse('store(w, base + 0, (value >> 0) & 255)').body[0]))
        put_node.body[1]=ast.parse('store(w, base, value & 255)').body[0]
        self.assertEqual(ast.dump(put_node),ast.dump(actual['sha_put']))

    def test_integer_constants_remain_typed_block_local_and_verified(self):
        def const(name,typ,value):
            return {'op':'const','args':[],'out':[{'name':name,'type':typ}],'attrs':{'value':value}}
        source={'schema':'hepta.hia.program.v9','module':'literal_domain','exports':['literal_domain'],
            'functions':[{'name':'literal_domain','params':[],'returns':['u64'],'effects':[],
                'entry':'b0','blocks':[
                    {'id':'b0','params':[], 'ops':[const('a','u64',1),const('b','u64',1),
                        const('c','u32',1),const('d','usize',1),const('e','u8',1),
                        const('f','u16',1),const('g','u16',1)],
                     'term':{'op':'jump','target':'b1','args':['b']}},
                    {'id':'b1','params':[{'name':'x','type':'u64'}],
                     'ops':[const('a1','u64',1),const('a2','u64',1),
                        {'op':'int.add.wrap','args':['x','a2'],'out':[{'name':'answer','type':'u64'}],'attrs':{}}],
                     'term':{'op':'ret','values':['answer']}}]}]}
        saved=copy.deepcopy(source);result=g.pool_block_integer_constants(source)
        self.assertEqual(source,saved)
        blocks=result['functions'][0]['blocks']
        self.assertEqual([op['out'][0]['name'] for op in blocks[0]['ops']],['a','c','d','e','f','g'])
        self.assertEqual(blocks[0]['term']['args'],['a'])
        self.assertEqual([op['out'][0]['name'] for op in blocks[1]['ops']],['a1','answer'])
        self.assertEqual(blocks[1]['ops'][-1]['args'],['x','a1'])
        from hepta.hia_program_runtime import execute_program
        for document in (source,result):
            self.assertEqual(execute_program(document,'literal_domain',[],max_steps=1000,max_heap_bytes=1024)['result'],2)
        invalid=copy.deepcopy(source);invalid['functions'][0]['blocks'][0]['ops'][4]['attrs']['value']=256
        with self.assertRaises(ValueError):g.pool_block_integer_constants(invalid)

    def test_integer_constant_pool_actual_vm_effects_and_first_trap(self):
        from hepta.hia_program_runtime import execute_program,HIAProgramTrap
        def document(size,value):
            ops=[]
            def op(name,args,out,**attrs):
                ops.append({'op':name,'args':args,'out':[{'name':n,'type':t} for n,t in out],'attrs':attrs})
            def const(name,typ,val):op('const',[],[(name,typ)],value=val)
            const('size','usize',size);op('buffer.new',['size'],[('owner','buffer')])
            op('borrow.mut',['owner'],[('view','mutbuf')])
            const('z0','usize',0);const('z1','usize',0)
            const('v0','u8',value);const('v1','u8',value)
            op('buffer.store',['view','z0','v0'],[])
            op('buffer.load',['view','z1'],[('r0','u8')])
            const('one','usize',1)
            op('int.add.wrap',['r0','v1'],[('twice','u8')])
            op('buffer.store',['view','one','twice'],[])
            op('buffer.load',['view','one'],[('r1','u8')])
            op('int.cast',['r0'],[('a','u64')],mode='wrap')
            op('int.cast',['r1'],[('b','u64')],mode='wrap')
            const('bias0','u64',37);const('bias1','u64',37)
            op('int.add.wrap',['a','b'],[('sum0','u64')])
            op('int.add.wrap',['sum0','bias0'],[('sum1','u64')])
            op('int.add.wrap',['sum1','bias1'],[('answer','u64')])
            op('loan.end',['view'],[]);op('owner.drop',['owner'],[])
            return {'schema':'hepta.hia.program.v9','module':'literal_effects','exports':['literal_effects'],
                'functions':[{'name':'literal_effects','params':[],'returns':['u64'],
                    'effects':['alloc','read','write','trap'],'entry':'b0',
                    'blocks':[{'id':'b0','params':[],'ops':ops,'term':{'op':'ret','values':['answer']}}]}]}
        for size in (0,1,3):
            for value in (0,37,250,255):
                before=document(size,value);after=g.pool_block_integer_constants(before)
                self.assertEqual([op['op'] for op in before['functions'][0]['blocks'][0]['ops'] if op['op']!='const'],
                                 [op['op'] for op in after['functions'][0]['blocks'][0]['ops'] if op['op']!='const'])
                observed=[]
                for candidate in (before,after):
                    try:
                        record=execute_program(candidate,'literal_effects',[],max_steps=1000,max_heap_bytes=1024)
                        observed.append(('return',record['result'],record['resources']))
                    except HIAProgramTrap as exc:
                        observed.append(('trap',exc.code,str(exc),exc.report['resources']))
                self.assertEqual(observed[0],observed[1])
                if size==3:self.assertEqual(observed[0][1],value+((2*value)&255)+74)
                else:self.assertEqual(observed[0][0:2],('trap','bounds'))

    def test_actual_record_encodings_equal_current_full_formatter_rows(self):
        entries=[g.manifest.image_recipe(1,r['role'],r['schema'],r['image_path'],r['name']+'/manifest.json') for r in self.records]
        # Output path is author metadata only; native recipe bytes match full current formatter.
        self.assertEqual(self.table[32:],b''.join(r.encode() for r in entries))

    def test_same_native_source_image_compiler_json_for_all_29(self):
        for row in self.records:
            parts=(('source-'+row['name']).encode(),bytes(range(32)),b'current-compiler')
            code,raw,tail=run_source(self.table,g.request(self.table,row['role'],parts))
            self.assertEqual((code,raw),(0,expected(row,parts)))
            self.assertEqual(tail,bytes([205])*16)

    def test_independent_plan_native_json(self):
        row=self.plan_records[0];parts=(b'actual-plan-source',b'actual-plan-image',b'current-compiler')
        self.assertEqual(run_source(self.plan_table,g.request(self.plan_table,1,parts))[:2],(0,expected(row,parts)))

    def test_byte_changes_rebind_source_image_and_compiler(self):
        row=self.plan_records[0];parts=(b'source',b'image',b'compiler')
        for i in range(3):
            changed=tuple(x+b'!' if j==i else x for j,x in enumerate(parts))
            result=run_source(self.plan_table,g.request(self.plan_table,1,changed))
            self.assertEqual(result[:2],(0,expected(row,changed)))
            self.assertNotEqual(result[1],expected(row,parts))

    def test_changed_table_and_cross_domain_table_rejected(self):
        good=g.request(self.plan_table,1,(b'source',b'image',b'compiler'))
        altered=bytearray(good);altered[-1]^=1
        self.assertEqual(run_source(self.plan_table,bytes(altered))[0],16)
        cross=g.request(self.table,1,(b'source',b'image',b'compiler'))
        self.assertEqual(run_source(self.plan_table,cross)[0],16)

    def test_unknown_modes_roles_wrong_magic_and_trailing_bytes_rejected(self):
        good=g.request(self.plan_table,1,(b'source',b'image',b'compiler'))
        for offset,value in ((0,int.from_bytes(b'HIAWMF03','little')),(8,2),(16,0),(16,2),(24,3)):
            changed=bytearray(good);struct.pack_into('<Q',changed,offset,value)
            with self.subTest(offset=offset,value=value):self.assertEqual(run_source(self.plan_table,bytes(changed))[0],16)
        for changed in (good[:-1],good+b'x'):
            self.assertEqual(run_source(self.plan_table,changed)[0],16)

    def test_zero_overflow_and_incomplete_piece_bounds_rejected(self):
        good=g.request(self.plan_table,1,(b'source',b'image',b'compiler'))
        for size in (0,(1<<64)-1):
            changed=bytearray(good);struct.pack_into('<Q',changed,32,size)
            self.assertEqual(run_source(self.plan_table,bytes(changed))[0],16)
        for pieces in ((b'',b'i',b'c'),(b's',b'i'),(b's'*(1<<20|1),b'i',b'c')):
            with self.subTest(count=len(pieces)),self.assertRaises(ValueError):g.request(self.plan_table,1,pieces)

    def test_original_entry_and_output_bounds(self):
        good=g.request(self.plan_table,1,(b'source',b'image',b'compiler'))
        self.assertEqual(run_source(self.plan_table,good,output_size=1048575)[0],17)
        self.assertEqual(run_source(self.plan_table,good,work_size=1114111)[0],17)
        self.assertEqual(run_source(self.plan_table,good,phase=0,mode=0)[0],16)
        self.assertEqual(run_source(self.plan_table,b'',phase=2,mode=3)[0],3)

    def test_cli_requires_full_current_manifest_context(self):
        source=Path(g.__file__).read_text()
        self.assertIn("p.add_argument('--manifest-context', type=Path, required=True)",source)
        self.assertIn('manifest.current_model(capture, context)',source)
        with self.assertRaises(ValueError):g.bind_current_model(ROOT,'helpers',self.records,self.helper_recipe.source_captures,{'schema':'historical'})

    def vm(self,kind,wire,wanted,code=0):
        from hepta.hia_program_runtime import execute_program
        generated=self.helper_generated if kind=='helpers' else self.plan_generated
        observed=execute_program(vm_program(generated[2],generated[1],wire,wanted,code),
                    'exercise_image_manifest',[],max_steps=10_000_000,max_heap_bytes=64<<20)
        self.assertEqual(observed['status'],'returned');self.assertEqual(observed['result'],0)
        if os.environ.get('HELPER_PRELUDE_CONTROL_OUTPUT'):
            path=Path(os.environ['HELPER_PRELUDE_CONTROL_OUTPUT'])/(self._testMethodName+'.json')
            with path.open('x') as f:json.dump({'kind':kind,'vm':observed,'wire_bytes':len(wire),
                'wire_sha256':sha256(wire).hexdigest(),'expected_sha256':sha256(wanted).hexdigest(),
                'policy_code':code,'native_product_calls':0},f,sort_keys=True,indent=2)

    def test_actual_vm_helper_first_full_table(self):
        parts=(b'helper-source',b'helper-image',b'compiler')
        self.vm('helpers',g.request(self.table,1,parts),expected(self.records[0],parts))

    def test_actual_vm_independent_machine_plan(self):
        parts=(b'plan-source',b'plan-image',b'compiler')
        self.vm('machine-plan',g.request(self.plan_table,1,parts),expected(self.plan_records[0],parts))

    def test_actual_vm_changed_table_refusal(self):
        wire=bytearray(g.request(self.plan_table,1,(b's',b'i',b'c')));wire[-1]^=1
        self.vm('machine-plan',bytes(wire),b'',16)

    def test_actual_vm_cross_domain_role_refusal(self):
        wire=bytearray(g.request(self.plan_table,1,(b's',b'i',b'c')));struct.pack_into('<Q',wire,16,29)
        self.vm('machine-plan',bytes(wire),b'',16)


if __name__=='__main__':unittest.main()
