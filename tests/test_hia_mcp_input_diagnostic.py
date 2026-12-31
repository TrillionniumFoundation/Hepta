"""Finite source, table-trace and real HIA-VM diagnostic equivalence controls.

The reference below is the original constant-table emitter and policy, not an
installed Worker. Compiler execution remains a separately owned component gate.
"""
import ast
import hashlib
import json
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View, HIAProgramTrap
from tools import generate_hia_mcp_input_diagnostic as m
from tools.hia_selfhost_limits import MAX_INSTRUCTIONS
from tests.test_hia_core_arm64_composition import _catalog_before_module_selfhost

MASK = (1 << 64) - 1


def reference_tables(tables):
    stores=[(at,int.from_bytes(tables.data[at:at+8],'little'))
            for at in range(0,len(tables.data),8) if any(tables.data[at:at+8])]
    code='\ndef initialize(w:mutbuf) -> u64:\n    base = database(w)\n    index = 0\n    while index < 65536:\n        word_store(w, base + index, 0)\n        index = index + 8\n'
    helpers=''
    for bank,start in enumerate(range(0,len(stores),256)):
        code+=f'    table_{bank}(w, base)\n'
        helpers+=f'\ndef table_{bank}(w:mutbuf, base:u64) -> u64:\n'
        rows=stores[start:start+256]
        values=[]
        for position,(at,value) in enumerate(rows):
            values.append(value)
            if position:values.append(at-rows[position-1][0])
        counts={value:values.count(value) for value in set(values)}
        common={value:'c'+str(index) for index,value in enumerate(sorted(
            value for value,count in counts.items() if count>1))}
        for value,name in common.items():helpers+=f'    {name} = {value}\n'
        helpers+=f'    cursor = base + {rows[0][0]}\n'
        for position,(at,value) in enumerate(rows):
            if position:
                delta=at-rows[position-1][0]
                helpers+=f'    cursor = cursor + {common.get(delta,str(delta))}\n'
            helpers+=f'    word_store(w, cursor, {common.get(value,str(value))})\n'
        helpers+='    return 0\n'
    return code+'    return 0\n'+helpers


def reference_source(raw):
    tables=m.Tables(raw)
    helpers=m.HELPERS.replace('URI_HEAD',str(int.from_bytes(b'hia://ar','little')))
    helpers=helpers.replace('URI_TAIL',str(int.from_bytes(b'tifacts/','little')))
    old='    # The hosted regex\'s final dollar sign also matches before a final LF.\n    if size > 0 and byte(w, start + size - 1) == 10:\n        size = size - 1\n'
    if helpers.count(old) != 1:raise ValueError('original pattern helper changed')
    helpers=helpers.replace(old,'',1)
    integer=m.PAYLOAD_HELPERS[m.PAYLOAD_HELPERS.index('\ndef unrestricted_integer('):m.PAYLOAD_HELPERS.index('\ndef unit_number(')]
    return '\n'.join((m.POLICY,reference_tables(tables),
        m.table('pinned_catalog',[(1,hashlib.sha256(raw).hexdigest())]),helpers,integer,
        m.mcp_argument_decoder(),m.decimal_program()))


class Word(int):
    def __new__(cls,value):return super().__new__(cls,int(value)&MASK)
    def __add__(self,other):return Word(int(self)+int(other))
    def __radd__(self,other):return Word(int(other)+int(self))
    def __sub__(self,other):return Word(int(self)-int(other))
    def __rsub__(self,other):return Word(int(other)-int(self))


class StoreTrap(Exception):
    pass


class TableTrace:
    def __init__(self, source, *, base=16, extent=65568, fault=None):
        self.base=Word(base);self.extent=extent;self.fault=fault
        self.memory={};self.trace=[];self.view=object()
        self.namespace={'mutbuf':object,'u64':int,'word_store':self.store,
                        'database':lambda view:self.base}
        exec(compile(source,'<bounded table trace>','exec'),self.namespace)

    def store(self, view, at, value):
        if view is not self.view:raise AssertionError('mutable view replaced')
        event=(int(at),int(value)&MASK)
        self.trace.append(event)
        if self.fault==len(self.trace) or at>self.extent or 8>self.extent-at:
            raise StoreTrap(event)
        self.memory.update((int(at)+i,b) for i,b in enumerate((int(value)&MASK).to_bytes(8,'little')))

    def run(self, name='initialize', *arguments):
        try:result=('returned',int(self.namespace[name](self.view,*arguments)))
        except StoreTrap as error:result=('trap',error.args)
        return result,tuple(self.trace),self.memory


def static_record(program):
    document=program.as_dict()
    edges={fn['name']:{op['attrs']['function'] for block in fn['blocks']
                       for op in block['ops'] if op['op']=='call'}
           for fn in document['functions']}
    done=set()
    for _ in edges:done|={name for name,calls in edges.items() if calls<=done}
    return {'functions':len(edges),'blocks':sum(len(f['blocks']) for f in document['functions']),
            'ops':sum(len(b['ops']) for f in document['functions'] for b in f['blocks']),
            'unresolved':sorted(set(edges)-done)}


class DiagnosticSourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=m.CATALOG.read_bytes();cls.tables=m.Tables(cls.catalog)
        failure_catalog=_catalog_before_module_selfhost(json.loads(cls.catalog))
        cls.failure_catalog=(json.dumps(failure_catalog,indent=2,ensure_ascii=False,
                                        allow_nan=False)+'\n').encode()
        cls.failure_dsl=reference_source(cls.failure_catalog)
        cls.failure_source=render_assembly(m.document(cls.failure_dsl,'mcp_input_diagnostic')).encode()
        cls.failure_original=assemble_program(cls.failure_source)
        # Current equivalence controls keep the current catalog identity.
        cls.original_dsl=reference_source(cls.catalog);cls.fixed_dsl=m.source_program(cls.catalog)
        cls.original_source=render_assembly(m.document(cls.original_dsl,'mcp_input_diagnostic')).encode()
        cls.fixed_source=render_assembly(m.document(cls.fixed_dsl,'mcp_input_diagnostic')).encode()
        cls.original=assemble_program(cls.original_source);cls.fixed=assemble_program(cls.fixed_source)

    def trace_pair(self, **options):
        old=TableTrace(reference_tables(self.tables),**options).run()
        new=TableTrace(self.tables.source(),**options).run()
        self.assertEqual(new,old)
        return old

    def test_01_complete_original_source_is_failure_input(self):
        self.assertEqual(len(self.failure_catalog),460430)
        self.assertEqual(hashlib.sha256(self.failure_catalog).hexdigest(),
                         'c48472aa177ddc81914cc59b10ed7a53d80d64a7aac122ad6ece1b97de0931fb')
        self.assertEqual(len(self.failure_source),454419)
        self.assertEqual(hashlib.sha256(self.failure_source).hexdigest(),
                         '9505adf8e30d7c1bc765557534c95cfe30dc468c12fc2f1be0a0d7e553988baa')

    def test_02_complete_module_budget_and_call_closure(self):
        old,new=static_record(self.original),static_record(self.fixed)
        self.assertEqual(old['ops'],8928)
        self.assertGreater(old['ops'],MAX_INSTRUCTIONS)
        self.assertLessEqual(new['ops'],MAX_INSTRUCTIONS)
        self.assertEqual(new['unresolved'],[])
        self.assertLessEqual(new['functions'],128)
        self.assertLessEqual(new['blocks'],1536)
        self.assertTrue(all(len(fn['blocks'])<=256 for fn in self.fixed.as_dict()['functions']))
        self.assertLessEqual(len(self.fixed_source),1<<20)

    def test_03_full_frozen_table_bytes(self):
        self.assertEqual(len(self.tables.data),22112)
        self.assertEqual(hashlib.sha256(self.tables.data).hexdigest(),
                         '9db0ee6223e5c1f89d9a20105b3bc8fd9c10e1dbd85efafdcb2087de5d33d158')

    def test_04_every_table_address_value_and_order(self):
        returned,trace,memory=self.trace_pair()
        self.assertEqual(returned,('returned',0))
        expected=[(16+i,0) for i in range(0,65536,8)]
        expected.extend((16+i,int.from_bytes(self.tables.data[i:i+8],'little'))
                        for i in range(0,len(self.tables.data),8) if any(self.tables.data[i:i+8]))
        self.assertEqual(trace,tuple(expected))
        self.assertEqual(len(trace),8192+1365)
        self.assertEqual(bytes(memory[16+i] for i in range(len(self.tables.data))),bytes(self.tables.data))

    def test_05_zero_padding_and_surrounding_canary(self):
        _,_,memory=self.trace_pair()
        self.assertTrue(all(memory[16+i]==0 for i in range(len(self.tables.data),65536)))
        self.assertTrue(all(i not in memory for i in (*range(16),*range(65552,65568))))

    def test_06_first_zeroing_trap(self):
        self.trace_pair(fault=1)

    def test_07_last_zeroing_trap(self):
        self.trace_pair(fault=8192)

    def test_08_first_nonzero_store_trap(self):
        self.trace_pair(fault=8193)

    def test_09_each_bank_boundary_first_trap(self):
        for fault in (8192+256,8192+257,8192+512,8192+513,8192+1280,8192+1281,9557):
            with self.subTest(fault=fault):self.trace_pair(fault=fault)

    def test_10_last_byte_extent_trap(self):
        for extent in (16,23,24,65551):
            with self.subTest(extent=extent):self.trace_pair(extent=extent)

    def test_11_complete_rule_dag_rank_decreases(self):
        edges,ranks=m.rule_layers(self.tables)
        self.assertEqual(len(edges),104);self.assertEqual(max(ranks.values()),6)
        for parent,children in edges.items():
            for child in children:self.assertLess(ranks[child],ranks[parent])

    def test_12_rule_graph_cycle_is_not_accepted(self):
        class Cyclic:
            rules=[{'items':True}];ids={'true':0}
            @staticmethod
            def key(value):return json.dumps(value)
        with self.assertRaisesRegex(ValueError,'recursive dependency'):m.rule_layers(Cyclic())

    def test_13_original_policy_and_depth_gate_are_retained(self):
        definitions={n.name:n for n in ast.parse(m.acyclic_policy(m.POLICY,self.tables)).body}
        original={n.name:n for n in ast.parse(m.POLICY).body}
        for name,node in original.items():
            if name not in ('check','check_object','check_array','values_equal'):
                self.assertEqual(ast.dump(definitions[name]),ast.dump(node))
        self.assertEqual(ast.dump(definitions['check_head'].body[0]),ast.dump(original['check'].body[0]))

    def test_14_shared_store_has_original_wrap_and_effects(self):
        fn=next(n for n in ast.parse(self.tables.source()).body if n.name=='table_advance_store')
        document=m.document(ast.unparse(fn),'diagnostic_store_control')
        functions=document['functions'];self.assertEqual(len(functions),1)
        self.assertEqual(functions[0]['effects'],['read','write','trap'])
        ops=[x for b in functions[0]['blocks'] for x in b['ops']]
        self.assertEqual([x['op'] for x in ops],['int.add.wrap','int.cast','buffer.store.u64.le'])
        self.assertEqual(ops[0]['attrs'],{})
        self.assertEqual(ops[0]['out'][0]['type'],'u64')
        self.assertEqual(ops[1]['attrs'],{'mode':'wrap'})
        self.assertEqual(functions[0]['params'][0]['type'],'mutbuf')

    def test_15_shared_store_u64_wrap_is_real_vm_behavior(self):
        fn=next(n for n in ast.parse(self.tables.source()).body if n.name=='table_advance_store')
        p=assemble_program(render_assembly(m.document(ast.unparse(fn),'diagnostic_wrap_control')).encode())
        owner=_Owner(-1,bytearray([205])*16);machine=_Machine(p,1000,1024,None,8)
        result=machine.invoke(p.as_dict()['functions'][0],[_View(owner,True),MASK-3,4,0x0102030405060708])
        self.assertEqual(result,[0]);self.assertEqual(owner.data[:8],b'\x08\x07\x06\x05\x04\x03\x02\x01')
        self.assertEqual(owner.data[8:],b'\xcd'*8)

    def test_16_shared_store_traps_before_any_byte_write(self):
        fn=next(n for n in ast.parse(self.tables.source()).body if n.name=='table_advance_store')
        p=assemble_program(render_assembly(m.document(ast.unparse(fn),'diagnostic_trap_control')).encode())
        for cursor,stride in ((MASK-3,3),(8,1),(0,9)):
            with self.subTest(cursor=cursor,stride=stride):
                owner=_Owner(-1,bytearray([205])*16);machine=_Machine(p,1000,1024,None,8)
                with self.assertRaises(HIAProgramTrap):
                    machine.invoke(p.as_dict()['functions'][0],[_View(owner,True),cursor,stride,123])
                self.assertEqual(owner.data,b'\xcd'*16)

    def invoke(self, program, raw, *, role=1, selector=0, workspace=None, output_size=None,
               function=None, arguments=None):
        source=_Owner(-1,bytearray(raw))
        output=_Owner(-2,bytearray([205])*(m.OUTPUT_BYTES if output_size is None else output_size))
        work=_Owner(-3,bytearray(m.WORKSPACE_BYTES) if workspace is None else bytearray(workspace))
        if workspace is None:
            struct.pack_into('<Q64s',work.data,0,(selector<<32)|role,
                             hashlib.sha256(self.catalog).hexdigest().encode())
        machine=_Machine(program,10_000_000,64<<20,None,256)
        document=program.as_dict()
        if function is None:
            fn=document['functions'][0]
            values=[_View(source,False),_View(output,True),_View(work,True)]
        else:
            dsl=self.original_dsl if program is self.original else self.fixed_dsl
            index=next(i for i,n in enumerate(ast.parse(dsl).body) if n.name==function)
            fn=document['functions'][index]
            values=[_View(source,False),_View(work,True),*arguments]
        result=machine.invoke(fn,values)[0]
        self.assertEqual(source.data,raw)
        self.assertEqual(machine.live_bytes,0)
        return result,output.data,work.data

    def compare_diagnostic(self, raw, *, role=1, selector=0):
        old=self.invoke(self.original,raw,role=role,selector=selector)
        new=self.invoke(self.fixed,raw,role=role,selector=selector)
        self.assertEqual(new,old)
        return old[0],bytes(old[1][:old[0]]) if old[0]<0xfffffff0 else b''

    def test_17_shallow_valid_diagnostic_real_vm(self):
        self.assertEqual(self.compare_diagnostic(b'{"section":"manifest"}')[0],0)

    def test_18_required_member_error_bytes_real_vm(self):
        result,raw=self.compare_diagnostic(b'{}')
        self.assertGreater(result,0)
        self.assertIn(b'arguments.section: required field is absent',raw)

    def test_19_type_rejection_has_same_first_diagnostic(self):
        _,raw=self.compare_diagnostic(b'{"section":false}')
        self.assertIn(b'arguments.section: unexpected JSON type',raw)

    def test_20_enum_rejection_has_same_full_json(self):
        result,raw=self.compare_diagnostic(b'{"section":"unregistered"}')
        self.assertGreater(result,0);self.assertIn(b'unsupported value',raw)

    def test_21_nested_oneof_valid_real_vm(self):
        raw=json.dumps({'catalog_sha256':'0'*64,'request_key':'r',
                        'artifact_profile':{'id':'a','sha256':'1'*64},
                        'source':{'kind':'utf8','text':'hello'}},
                       sort_keys=True,separators=(',',':')).encode()
        self.assertEqual(self.compare_diagnostic(raw,role=2)[0],0)

    def test_22_nested_oneof_first_error_and_path(self):
        raw=json.dumps({'catalog_sha256':'0'*64,'request_key':'r',
                        'artifact_profile':{'id':'a','sha256':'1'*64},
                        'source':{'kind':'utf8','text':False}},
                       sort_keys=True,separators=(',',':')).encode()
        result,error=self.compare_diagnostic(raw,role=2)
        self.assertGreater(result,0);self.assertIn(b'arguments.source: oneOf constraints',error)

    def test_23_decoder_malformed_input_unchanged(self):
        for raw in (b'{"section":',b'{"section":"manifest"}x',b'\xff'):
            with self.subTest(raw=raw):
                result,_=self.compare_diagnostic(raw)
                self.assertGreaterEqual(result,0xfffffffc)

    def test_24_duplicate_selector_remains_explicit(self):
        raw=b'{"section":"bad","section":"manifest"}'
        self.assertGreaterEqual(self.compare_diagnostic(raw,selector=0)[0],0xfffffffc)
        self.assertEqual(self.compare_diagnostic(raw,selector=1)[0],0)

    def test_25_deep_json_does_not_change_finite_schema_rank(self):
        value='deep'
        for _ in range(48):value=[value]
        raw=json.dumps({'section':'manifest','x':value},sort_keys=True,separators=(',',':')).encode()
        result,error=self.compare_diagnostic(raw)
        self.assertGreater(result,0);self.assertIn(b'arguments.x: value is forbidden',error)

    def test_26_short_output_and_original_work_bound(self):
        raw=b'{"section":"manifest"}'
        for workspace,capacity in ((bytearray(m.WORKSPACE_BYTES-1),m.OUTPUT_BYTES),
                                   (bytearray(m.WORKSPACE_BYTES),m.OUTPUT_BYTES-1)):
            a=self.invoke(self.original,raw,workspace=workspace,output_size=capacity)
            b=self.invoke(self.fixed,raw,workspace=workspace,output_size=capacity)
            self.assertEqual(a,b);self.assertEqual(a[0],0xfffffffd)
            self.assertEqual(a[2],workspace)

    def compare_values(self, left, right):
        raw,arena,a,b=value_arena(left,right)
        old=self.invoke(self.original,raw,workspace=arena,output_size=0,
                        function='values_equal',arguments=(a,b))
        new=self.invoke(self.fixed,raw,workspace=arena,output_size=0,
                        function='values_equal',arguments=(a,b))
        self.assertEqual(new,old)
        return old[0]

    def test_27_nested_equal_objects_and_arrays(self):
        value={'a':[None,True,False,7,'x',{'k':[]}],'b':{}}
        self.assertTrue(self.compare_values(value,value))

    def test_28_nested_first_difference_and_key_order(self):
        for left,right in (({'a':[1,{'x':'a'}]},{'a':[1,{'x':'b'}]}),
                           ({'a':1},{'b':1}),([[],{}],[[],[]]),
                           ({'a':1,'b':2},{'b':2,'a':1}),([1],[1,2])):
            with self.subTest(left=left,right=right):self.assertFalse(self.compare_values(left,right))

    def test_29_parent_walk_reaches_exact_subtree_root(self):
        left={'a':[]}
        for _ in range(100):left=[left]
        self.assertTrue(self.compare_values(left,left))

    def test_30_numeric_leaf_scratch_and_signed_zero(self):
        self.assertTrue(self.compare_values([0.0,-0.0,1.25],[0.0,0.0,1.25]))
        self.assertFalse(self.compare_values([1.25],[1.5]))

    def test_31_empty_and_mixed_container_equality(self):
        for value in ([],{},[[]],[{},[],[[]]],{'a':{'b':[]},'c':[]}):
            with self.subTest(value=value):self.assertTrue(self.compare_values(value,value))

    def test_32_schema_depth_64_and_65_preserved(self):
        raw,arena,left,_=value_arena(None,None)
        # Boolean rules return before reading any schema-node body. Populate
        # their real immutable table at the original database offset.
        work=bytearray(m.WORKSPACE_BYTES);work[:len(arena)]=arena
        base=len(work)-8519680;work[base:base+len(self.tables.data)]=self.tables.data
        for depth in (64,65):
            a=self.invoke(self.original,raw,workspace=work,output_size=0,
                          function='check',arguments=(1,left,9,depth))
            b=self.invoke(self.fixed,raw,workspace=work,output_size=0,
                          function='check',arguments=(1,left,9,depth))
            self.assertEqual(a,b);self.assertEqual(a[0],1 if depth==64 else 0)


    def test_33_original_recursive_body_drift_is_rejected(self):
        nodes={n.name:n for n in ast.parse(m.POLICY).body}
        changes=(('check','depth > 64','depth > 63'),
                 ('check_object','schema + 60','schema + 68'),
                 ('check_array','schema + 92','schema + 88'),
                 ('values_equal','size = get(w, left + 32)','size = get(w, left + 24)'))
        for name,before,after in changes:
            original=ast.get_source_segment(m.POLICY,nodes[name])
            self.assertEqual(original.count(before),1)
            altered=m.POLICY.replace(original,original.replace(before,after,1),1)
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'original diagnostic function changed'):
                m.acyclic_policy(altered,self.tables)


    def test_34_complete_catalog_input_and_core_relation(self):
        old_catalog=json.loads(self.failure_catalog)
        current_catalog=json.loads(self.catalog)
        self.assertNotEqual(self.failure_catalog,self.catalog)
        self.assertEqual([(t['name'],t['inputSchema']) for t in old_catalog['tools']],
                         [(t['name'],t['inputSchema']) for t in current_catalog['tools']])
        self.assertEqual(bytes(m.Tables(self.failure_catalog).data),bytes(self.tables.data))
        old_pin=m.table('pinned_catalog',[(1,hashlib.sha256(self.failure_catalog).hexdigest())])
        current_pin=m.table('pinned_catalog',[(1,hashlib.sha256(self.catalog).hexdigest())])
        self.assertEqual(self.failure_dsl.count(old_pin),1)
        self.assertEqual(self.original_dsl.count(current_pin),1)
        self.assertEqual(self.failure_dsl.replace(old_pin,current_pin,1),self.original_dsl)
        old_names=[n.name for n in ast.parse(self.failure_dsl).body]
        current_names=[n.name for n in ast.parse(self.original_dsl).body]
        self.assertEqual(old_names,current_names)
        self.assertEqual(old_names.count('pinned_catalog'),1)
        pinned=old_names.index('pinned_catalog')
        old=self.failure_original.as_dict();current=self.original.as_dict()
        self.assertEqual({k:v for k,v in old.items() if k!='functions'},
                         {k:v for k,v in current.items() if k!='functions'})
        self.assertEqual(len(old['functions']),len(old_names))
        self.assertEqual(len(current['functions']),len(current_names))
        for index,(a,b) in enumerate(zip(old['functions'],current['functions'])):
            with self.subTest(function=old_names[index]):
                if index==pinned:self.assertNotEqual(a,b)
                else:self.assertEqual(a,b)

    def test_35_matching_catalog_identities_enter_real_vm(self):
        raw=b'{"section":"manifest"}'
        cases=((self.failure_original,self.failure_catalog),
               (self.original,self.catalog),(self.fixed,self.catalog))
        for index,(program,catalog) in enumerate(cases):
            workspace=bytearray(m.WORKSPACE_BYTES)
            struct.pack_into('<Q64s',workspace,0,1,hashlib.sha256(catalog).hexdigest().encode())
            with self.subTest(program=index):
                self.assertEqual(self.invoke(program,raw,workspace=workspace)[0],0)

    def test_36_crossed_catalog_identities_refuse_before_writes_real_vm(self):
        raw=b'{"section":"manifest"}'
        cases=((self.failure_original,self.catalog),
               (self.original,self.failure_catalog),(self.fixed,self.failure_catalog))
        for index,(program,catalog) in enumerate(cases):
            workspace=bytearray(m.WORKSPACE_BYTES)
            struct.pack_into('<Q64s',workspace,0,1,hashlib.sha256(catalog).hexdigest().encode())
            with self.subTest(program=index):
                result,output,work=self.invoke(program,raw,workspace=workspace)
                self.assertEqual(result,0xfffffffd)
                self.assertEqual(output,b'\xcd'*m.OUTPUT_BYTES)
                self.assertEqual(work,workspace)


def value_arena(left,right):
    """Two valid parent-linked JSON subtrees; no Worker or native image fixture."""
    nodes=[];strings=bytearray();source=bytearray()
    def add(value,parent=MASK,key=None):
        index=len(nodes);nodes.append([0,parent,MASK,0,0,0,0])
        row=nodes[index]
        if key is not None:
            raw=key.encode();row[5]=16384+len(strings);row[6]=len(raw);strings.extend(raw)
        if value is None:row[0]=0
        elif type(value) is bool:row[0]=2 if value else 1
        elif type(value) in (int,float):
            raw=json.dumps(value,allow_nan=False).encode();row[0]=3 if type(value) is int else 7
            row[3]=len(source);row[4]=len(raw);source.extend(raw)
        elif type(value) is str:
            raw=value.encode();row[0]=4;row[3]=16384+len(strings);row[4]=len(raw);strings.extend(raw)
        else:
            row[0]=6 if type(value) is dict else 5
            items=list(value.items()) if type(value) is dict else [(None,v) for v in value]
            children=[add(v,index,k) for k,v in items];row[3]=children[0] if children else MASK;row[4]=len(children)
            for a,b in zip(children,children[1:]):nodes[a][2]=b
        return index
    add([left,right]);a=nodes[0][3];b=nodes[a][2]
    if 64+len(nodes)*56>16384 or 16384+len(strings)>24576:
        raise ValueError('finite valid arena fixture exceeds its disjoint regions')
    arena=bytearray([205])*32768
    for i,row in enumerate(nodes):struct.pack_into('<7Q',arena,64+i*56,*row)
    arena[16384:16384+len(strings)]=strings
    return bytes(source),arena,64+a*56,64+b*56


if __name__=='__main__':unittest.main()
