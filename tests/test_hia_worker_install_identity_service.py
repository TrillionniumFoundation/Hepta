"""Current identity HIA and retained Service recipe controls.

The model and source pins in these tests are finite grammar fixtures. They do
not establish native compilation, source authority, or an installed Worker.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import json
import os
from unittest import mock
from pathlib import Path, PurePosixPath
import struct
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_worker_install_identity as identity
from tools import generate_hia_worker_install_service_slot_lease as service
from tools import generate_hia_worker_install_recipes as installation
from tools import generate_hia_worker_install_bind as binder
from tools import hia_current_worker_manifest as manifest
from tools import hia_native_worker_source_authority as authority
from tools.hia_worker_install_recipe_admission import decode_installation_recipe

ARTIFACTS = {}
VM_CALLS = []
LEGACY_FUNCTIONS = {'paths': "def paths(native_source_authority=None):\n    if native_source_authority is not None:\n        return load_native_source_authority(native_source_authority)\n    from hepta import hia_agent_contract as c\n    result={str(p.relative_to(ROOT)) for p in (ROOT/'hepta').rglob('*.py') if p.relative_to(ROOT/'hepta').parts[0]!='_data'}\n    result.update('docs/'+n for n in c.DISCOVERY_FILES)\n    for key in ('NATIVE_SOURCE_FILES','SOURCE_BUILD_FILES','COMPILER_BUILD_FILES','PUBLICATION_BUILD_FILES','BACKEND_BUILD_FILES','EMITTER_BUILD_FILES','BYTE_WRAPPER_BUILD_FILES','MACHINE_OBJECT_BUILD_FILES','EXECUTION_OBSERVATION_BUILD_FILES','CONTINUATION_BUILD_FILES'):result.update(getattr(c,key))\n    return tuple(sorted(result))", 'table_bytes': "def table_bytes(native_source_authority=None):\n    names=paths(native_source_authority)\n    if native_source_authority is not None:\n        return path_table(names)\n    return b'HIAWIS01'+struct.pack('<Q',len(names))+b''.join(struct.pack('<Q',len(p.encode()))+p.encode() for p in names)", 'policy_source': "def policy_source(raw):\n    names=('put','get','uint','uintn','copy','emit','output_byte','hex_input','hex_digit','same')\n    helpers='\\n'.join(ast.get_source_segment(HELPERS,n) for n in ast.parse(HELPERS).body if n.name in names)\n    s=SOURCE.replace('TABLE_BYTES',str(len(raw))).replace('TABLE_COUNT',str(table_count(raw))).replace('SPI_MAGIC',str(int.from_bytes(b'HIASPI01','little'))).replace('MAGIC',str(int.from_bytes(b'HIAWID01','little')))\n    s+='\\n'+helpers+'\\n'+sha_functions()+'\\ndef constants(w:mutbuf) -> u64:\\n'\n    pin=sha256(raw).digest()\n    for i in range(0,32,8):s+='    put(w, %d, %d)\\n'%(16384+i,int.from_bytes(pin[i:i+8],'little'))\n    return s+'    return 0\\n'", 'document': "def document(source,module):\n    nodes=ast.parse(source).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fns=[]\n    for n in nodes:\n        b=LinkerBuilder(n,names,sigs,total);b.statements(n.body);fns.append({'name':names[n.name],'params':[b.param(a) for a in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})\n    return compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':module,'functions':fns})", 'service_slot_lease': "def service_slot_lease(r,m=None):\n    binder=r.import_product('hia-service-slot-lease-install-bind')\n    checker=r.import_product('hia-service-slot-lease-capsule-check')\n    launcher=r.import_product('hia-service-slot-lease-launcher')\n    entry_packer=r.import_product('hia-service-slot-lease-entry-pack')\n    entry_body=r.import_product('service-slot-lease-entry.image.bin')\n    def bind(mode,kind,*parts):\n        return r.run(binder,r.wire(b'HIASIB01',(mode,kind,len(parts)),parts),operation=0)\n    def authority(body,mode,ordinal):\n        pin=r.digest(body)\n        wire=r.concat(r.literal(struct.pack('<8s2Q',b'HIASCC01',mode,ordinal)),\n                      r.length(body),pin,body)\n        reply=r.run(checker,wire,operation=0)\n        r.node(8,(reply,r.concat(r.literal(b'HIASCO01'),pin)))\n        return pin\n    rows=[]\n    for ordinal,name in enumerate(ROLES,1):\n        body=r.import_product(name)\n        rows.append(r.concat(r.q(ordinal),r.length(body),authority(body,2,ordinal)))\n    pins=r.import_product('worker-identity-pins.bin')\n    roots=r.import_product('worker-roots.bin')\n    package=r.import_product('worker-package-pin.bin')\n    profile=r.import_product('worker.json')\n    catalog=r.source('docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json')\n    docparts=[r.literal(struct.pack('<8sQ',b'HIADBF01',len(BOOTSTRAP_FILES)))]\n    for _,name in BOOTSTRAP_FILES:\n        source=r.source('docs/'+name)\n        docparts.extend((r.q(len(name)),r.length(source),r.literal(name.encode()),source))\n    documents=r.concat(*docparts)\n    # Native owner supplies the sealed request FD required by Discovery.\n    discovery=r.run(r.import_product('hia-agent-discovery'),bind(6,0,pins,roots),operation=0)\n    capsule=bind(5,1,pins,catalog,roots,r.empty,documents,discovery,r.concat(*rows))\n    authority(capsule,1,0)\n    r.publish('service-slot-lease-capsule.bin',capsule,0o400,r.digest(capsule))\n    manifest=bind(7,1,capsule,launcher,package)\n    r.publish('service-slot-lease.json',manifest,0o400,r.digest(manifest))\n    config=bind(3,0,profile,capsule,launcher,pins,roots,package)\n    code=r.concat(entry_body,config,r.length(config))\n    executable=r.run(entry_packer,r.concat(r.literal(b'HIASSE01'),r.length(code),code),operation=0)\n    packer_source=r.source('examples/hia_bootstrap/service_slot_lease_entry_packer.hepta')\n    adapter_source=r.source('tools/hia_service_slot_lease_entry.S')\n    instructions=r.literal((struct.pack('<Q',1)+b'\\xe8')*3)\n    r.node(10,(2,3,executable,code,packer_source,adapter_source,r.q(0,0,0),instructions))\n    r.publish('hia-service-slot-lease',executable,0o500,r.digest(executable))", 'sha_functions': "def sha_functions():\n    nodes = [n for n in ast.parse(source_program()).body if n.name != 'stream']\n    names = {n.name: 'sha_' + n.name for n in nodes}\n    class Rename(ast.NodeTransformer):\n        def visit_FunctionDef(self, node):\n            node = copy.deepcopy(node)\n            node.name = names[node.name]\n            return self.generic_visit(node)\n        def visit_Call(self, node):\n            node = self.generic_visit(node)\n            if isinstance(node.func, ast.Name):\n                name = node.func.id\n                if name in ('byte', 'store', 'word_load') and isinstance(node.args[0], ast.Name) and node.args[0].id == 'w':\n                    node.args[1] = ast.BinOp(left=ast.Constant(value=4096), op=ast.Add(), right=node.args[1])\n                if name in names:\n                    node.func.id = names[name]\n            return node\n    text = '\\n' + '\\n\\n'.join(ast.unparse(ast.fix_missing_locations(Rename().visit(n))) for n in nodes) + '\\n'\n    text += '\\ndef digest(s:readbuf, o:mutbuf, w:mutbuf, start:u64, count:u64, out:u64) -> u64:\\n'\n    for i, value in enumerate(ROUND):\n        text += f'    sha_put(w, {i * 8}, {value})\\n'\n    for i, value in enumerate(INITIAL):\n        text += f'    sha_put(w, {1024 + i * 8}, {value})\\n'\n    text += '''    used = 0\n    i = 0\n    while i < count:\n        store(w, 5208 + used, byte(s, start + i))\n        used = used + 1\n        if used == 64:\n            sha_compress(w)\n            used = 0\n        i = i + 1\n    store(w, 5208 + used, 128)\n    used = used + 1\n    while used != 56:\n        if used == 64:\n            sha_compress(w)\n            used = 0\n        else:\n            store(w, 5208 + used, 0)\n            used = used + 1\n    bits = count << 3\n    i = 0\n    while i < 8:\n        store(w, 5264 + i, (bits >> ((7 - i) * 8)) & 255)\n        i = i + 1\n    sha_compress(w)\n    i = 0\n    while i < 8:\n        value = sha_get(w, 1024 + i * 8)\n        j = 0\n        while j < 4:\n            store(o, out + i * 4 + j, (value >> ((3 - j) * 8)) & 255)\n            j = j + 1\n        i = i + 1\n    return 0\n'''\n    mutable = text[text.index('\\ndef digest('):].replace('digest(s:readbuf, o:mutbuf', 'digest_mut(o:mutbuf', 1).replace('byte(s, start + i)', 'byte(o, start + i)')\n    return text + mutable"}

def legacy_ast(name):
    return ast.dump(ast.parse(LEGACY_FUNCTIONS[name]).body[0], include_attributes=False)



def grammar_fixture():
    """A complete five-family grammar model, deliberately without real pins."""
    helpers = [dict(role=1, name='fixture-helper', selector='HEPTA_HIA_FIXTURE_MANIFEST',
        source='examples/hia_bootstrap/fixture_helper.hepta', schema='hepta.hia.fixture.v1',
        installed=True, image_path='fixture_helper.image.bin')]
    reports = [dict(role=i, name=name, source='examples/hia_bootstrap/' + source + '.hepta',
        schema='hepta.hia.fixture-report.v1', image_path=source.replace('_', '-') + '.image.bin')
        for i, name, source in ((1, 'policy', 'worker_report'), (2, 'wire', 'json_wire'))]
    families, ordinal = [], 1
    for i, name in enumerate(manifest.FAMILY_NAMES, 1):
        module = name.replace('-', '_')
        units = []
        for unit in (module + '_pool', module + '_unit'):
            units.append(dict(role=ordinal, name=unit,
                source='examples/hia_bootstrap/' + unit + '.hepta',
                image_path=unit + '.image.bin', schema='hepta.hia.fixture-unit.v1'))
            ordinal += 1
        abi = dict(units=[units[1]['name']], modes={'fixture': {'number': 1, 'arity': 2}},
            workspace_bytes=4096, output_bytes=4096, pool_bytes=4096, literal_count=1)
        families.append(dict(role=i, name=name, module=module,
            abi_source='examples/hia_bootstrap/' + module + '_abi.json', abi_sha256='0' * 64,
            schema='hepta.hia.fixture-policy.v1', unit_schema='hepta.hia.fixture-unit.v1',
            units=units, abi=abi))
    paths = set(manifest.NATIVE_CONTINUATION_RUNTIME)
    paths.update(h['source'] for h in helpers)
    paths.update(r['source'] for r in reports)
    for family in families:
        paths.add(family['abi_source'])
        paths.update(u['source'] for u in family['units'])
    paths = sorted(paths)
    model = dict(schema=manifest.MODEL_SCHEMA, protocol=manifest.PROTOCOL,
        core='0' * 40, core_tree='0' * 40, helpers=helpers, reports=reports, families=families,
        helpers_schema='hepta.hia.native-helpers.v1', target='linux-x86_64-lp64',
        abi='hia-byte-six-argument-v1', continuation_resources=list(manifest.NATIVE_CONTINUATION_RUNTIME),
        continuation_runtime=list(manifest.NATIVE_CONTINUATION_RUNTIME),
        runtime_files=[p for p in paths if PurePosixPath(p).suffix in manifest.SOURCE_SUFFIXES],
        native_source_authority={'schema': manifest.AUTHORITY_SCHEMA, 'paths': paths,
            'source_pins': {p: {'bytes': 1, 'sha256': '0' * 64} for p in paths}},
        complete_worker_authority=False, worker_release_qualified=False,
        installed_execution_qualified=False, request_recovery_qualified=False)
    manifest.validate_model(model)
    return model


def inventory(rows):
    return b'HIASPI01' + struct.pack('<Q', len(rows)) + b''.join(
        struct.pack('<Q', len(name)) + pin + name for name, pin in rows)


def frame(raw_inventory, table):
    return struct.pack('<8s3Q', b'HIAWID01', 1, 2, len(raw_inventory)) + raw_inventory + struct.pack('<Q', len(table)) + table


class IdentitySourceControls(unittest.TestCase):
    def test_original_policy_and_helpers_are_unchanged(self):
        functions = {n.name: n for n in ast.parse(Path(identity.__file__).read_bytes()).body
                     if isinstance(n, ast.FunctionDef)}
        for name in ('paths', 'table_bytes', 'policy_source', 'document'):
            self.assertEqual(ast.dump(functions[name], include_attributes=False), legacy_ast(name))
        self.assertEqual(sha256(json.dumps(identity.SOURCE, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest(),
                         '788b806940f25166b3d91d92588cb1a229bb76d899db22ccbf908d87d88d5079')
        self.assertEqual(sha256(binder.SOURCE.encode()).hexdigest(),
                         'd5a6ee4f386dd72270e6c4c4b9b7039668301a06685d0be95b655837279d8a70')
        node = next(n for n in ast.parse(Path(binder.__file__).read_bytes()).body
                    if isinstance(n, ast.FunctionDef) and n.name == 'sha_functions')
        self.assertEqual(ast.dump(node, include_attributes=False), legacy_ast('sha_functions'))

    def test_retained_word_read_is_exact_current_word_instruction(self):
        for offset in (0, 1, 7, 8, 18446744073709551615):
            with self.subTest(offset=offset):
                template=('def entry(s:readbuf, o:mutbuf, w:mutbuf) -> u64:\n'
                          '    return %s(s, '+str(offset)+')\n')
                old=identity.document(template%'word_load','word_read_adapter')
                current=identity.document(template%'load_word','word_read_adapter')
                self.assertEqual(old,current)
                operations=[op['op'] for f in old['functions'] for block in f['blocks'] for op in block['ops']]
                self.assertEqual(operations.count('buffer.load.u64.le'),1)
                observed=[]
                from hepta.hia_agent_assembly import render_assembly
                for doc in (old,current):
                    program=assemble_program(render_assembly(doc).encode())
                    machine=_Machine(program,50_000_000,64<<20,None,256)
                    source=_Owner(-1,bytearray(range(15)))
                    output=_Owner(-2,bytearray([205])*16)
                    work=_Owner(-3,bytearray(16))
                    try:
                        value=machine.invoke(program.as_dict()['functions'][0],
                            [_View(source,False),_View(output,True),_View(work,True)])[0]
                        result=('returned',value)
                    except Exception as error:
                        result=('trap',type(error).__module__,type(error).__name__,str(error))
                    self.assertEqual(source.data,bytearray(range(15)))
                    self.assertEqual(output.data,bytearray([205])*16)
                    self.assertEqual(work.data,bytearray(16))
                    observed.append(result)
                self.assertEqual(observed[0],observed[1])
                if offset<=7:
                    self.assertEqual(observed[0],('returned',int.from_bytes(bytes(range(15))[offset:offset+8],'little')))
                else:self.assertEqual(observed[0][0],'trap')
        for expression in ('word_load(s)','word_load(s,0,1)','word_load(s,offset=0)'):
            with self.subTest(expression=expression),self.assertRaisesRegex(ValueError,'two positional'):
                identity.document('def entry(s:readbuf, o:mutbuf, w:mutbuf) -> u64:\n    return '+expression+'\n','bad_word_read')

    def test_current_author_requires_explicit_authority(self):
        with self.assertRaisesRegex(ValueError, 'explicit native source authority'):
            identity.outputs()

    def test_python_source_cannot_enter_native_authority(self):
        with self.assertRaises(ValueError):
            authority.parse_native_source_authority(json.dumps({'schema': authority.SCHEMA, 'paths': ['hepta/hia_agent_store.py']}).encode())

    def test_duplicate_unsorted_and_traversal_paths_refused(self):
        for paths in (['a.hepta', 'a.hepta'], ['b.hepta', 'a.hepta'], ['../a.hepta'], ['.git/a.hepta'], ['/a.hepta'], ['a\\b.hepta']):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                authority.parse_native_source_authority(json.dumps({'schema': authority.SCHEMA, 'paths': paths}).encode())

    def test_duplicate_schema_and_additional_authority_fields_refused(self):
        for raw in (b'{"schema":"hepta.hia.native-source-authority.v1","schema":"hepta.hia.native-source-authority.v1","paths":["a.hepta"]}',
                    json.dumps({'schema': authority.SCHEMA, 'paths': ['a.hepta'], 'qualified': True}).encode()):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                authority.parse_native_source_authority(raw)

    def test_inventory_count_and_extent_bounds_remain(self):
        with self.assertRaises(ValueError):
            authority.path_table(['p%04d.hepta' % i for i in range(4097)])
        with self.assertRaises(ValueError):
            authority.path_table(['p%04d/' % i + 'a' * 1024 + '.hepta' for i in range(1024)])
        self.assertEqual(authority.table_count(authority.path_table(['a.hepta'])), 1)

    def test_path_table_requires_complete_frame(self):
        raw = authority.path_table(['a.hepta'])
        for value in (raw[:-1], raw + b'x', b'HIAWIS02' + raw[8:], raw[:8] + bytes(8) + raw[16:]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                authority.table_count(value)


class AuthorityReaderControls(unittest.TestCase):
    def raw(self):
        return json.dumps({'schema': authority.SCHEMA, 'paths': ['a.hepta']}).encode()

    def test_complete_regular_capture_retains_original_link_policy(self):
        with tempfile.TemporaryDirectory(prefix='authority-reader-') as folder:
            root=Path(folder).resolve();path=root/'authority.json';raw=self.raw();path.write_bytes(raw)
            self.assertEqual(authority._capture_source_bytes(path),raw)
            link=root/'link.json';link.symlink_to(path)
            self.assertEqual(authority.load_native_source_authority(link),('a.hepta',))
            with self.assertRaisesRegex(ValueError,'regular file'):authority._capture_source_bytes(link,follow_symlinks=False)
            hard=root/'hard.json';os.link(path,hard)
            self.assertEqual(authority._capture_source_bytes(hard),raw)

    def test_current_identity_refuses_leaf_parent_alias_and_hardlink(self):
        with tempfile.TemporaryDirectory(prefix='authority-strict-') as folder:
            root=Path(folder).resolve();real=root/'real';real.mkdir();path=real/'authority.json';path.write_bytes(self.raw())
            values=identity.outputs(path)
            self.assertEqual(values[identity.TABLE],authority.path_table(['a.hepta']))
            leaf=root/'leaf.json';leaf.symlink_to(path)
            alias=root/'alias';alias.symlink_to(real,target_is_directory=True)
            hard=root/'hard.json';os.link(path,hard)
            for selected in (leaf,alias/'authority.json',hard,path):
                with self.subTest(selected=selected),self.assertRaises((ValueError,OSError)):
                    identity.outputs(selected)

    def test_original_before_identity_and_nonregular_are_refused(self):
        with tempfile.TemporaryDirectory(prefix='authority-before-') as folder:
            root=Path(folder).resolve();path=root/'authority.json';path.write_bytes(self.raw());before=path.stat()
            path.write_bytes(self.raw()+b' ')
            with self.assertRaises(ValueError):authority._capture_source_bytes(path,before=before)
            fifo=root/'fifo';os.mkfifo(fifo)
            with self.assertRaises(ValueError):authority._capture_source_bytes(fifo)
            empty=root/'empty';empty.write_bytes(b'')
            with self.assertRaises(ValueError):authority.load_native_source_authority(empty)

    def test_read_time_growth_and_replacement_fail_and_close_descriptor(self):
        for kind in ('grow','replace'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory(prefix='authority-drift-') as folder:
                root=Path(folder).resolve();path=root/'authority.json';path.write_bytes(self.raw())
                bounded=authority._bounded_chunks;opened=authority._open_bound_input;streams=[]
                def tracked(*args,**kwargs):
                    stream=opened(*args,**kwargs);streams.append(stream);return stream
                def drift(stream,limit):
                    self.assertEqual(limit,len(self.raw())+1)
                    for chunk in bounded(stream,limit):
                        yield chunk
                        if kind=='grow':
                            with path.open('ab') as writer:writer.write(b'x')
                        else:
                            replacement=root/'replacement';replacement.write_bytes(self.raw());os.replace(replacement,path)
                with mock.patch.object(authority,'_open_bound_input',tracked),mock.patch.object(authority,'_bounded_chunks',drift):
                    with self.assertRaises(ValueError):authority.load_native_source_authority(path)
                self.assertEqual(len(streams),1)
                self.assertTrue(streams[0].closed)

    def test_one_mib_limit_is_enforced_before_read(self):
        with tempfile.TemporaryDirectory(prefix='authority-bound-') as folder:
            path=Path(folder).resolve()/'authority.json';path.write_bytes(b' '*(1048576+1))
            with mock.patch.object(authority,'_open_bound_input',side_effect=AssertionError('must not open oversized document')) as opened:
                with self.assertRaisesRegex(ValueError,'1 MiB'):authority.load_native_source_authority(path)
                opened.assert_not_called()
            with self.assertRaises(ValueError):identity.outputs(path)

    def test_current_identity_rechecks_after_complete_render(self):
        for kind in ('modify','replace'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory(prefix='identity-render-drift-') as folder:
                root=Path(folder).resolve();path=root/'authority.json';path.write_bytes(self.raw())
                document=identity.document
                def changed(*args,**kwargs):
                    result=document(*args,**kwargs)
                    if kind=='modify':path.write_bytes(self.raw()+b' ')
                    else:
                        replacement=root/'replacement';replacement.write_bytes(self.raw());os.replace(replacement,path)
                    return result
                with mock.patch.object(identity,'document',changed):
                    with self.assertRaises(ValueError):identity.outputs(path)


class IdentityVmControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = ('examples/hia_bootstrap/a.hepta', 'examples/hia_bootstrap/c.hepta')
        cls.table = authority.path_table(cls.names)
        document = json.dumps({'schema': authority.SCHEMA, 'paths': list(cls.names)}, separators=(',', ':')).encode()
        with tempfile.TemporaryDirectory(prefix='native-identity-finite-') as d:
            path = Path(d).resolve() / 'authority.json'
            path.write_bytes(document)
            cls.outputs = identity.outputs(path)
            if cls.outputs[identity.TABLE] != cls.table:
                raise AssertionError('explicit table changed')
        cls.source = cls.outputs['examples/hia_bootstrap/source_worker_install_identity.hepta']
        cls.program = assemble_program(cls.source)
        ARTIFACTS.update(cls.outputs)
        ARTIFACTS['finite-authority.json'] = document

    def invoke(self, raw, *, phase=1, mode=1, output_size=33554432, workspace_size=2097152):
        machine = _Machine(self.program, 50_000_000, 64 << 20, None, 256)
        source = _Owner(-1, bytearray(raw))
        output = _Owner(-2, bytearray([205]) * output_size)
        work = _Owner(-3, bytearray(workspace_size))
        if workspace_size >= 24:
            struct.pack_into('<Q', work.data, 0, phase)
            struct.pack_into('<Q', work.data, 16, mode)
        rc = machine.invoke(self.program.as_dict()['functions'][0],
            [_View(source, False), _View(output, True), _View(work, True)])[0]
        self.assertEqual(bytes(source.data), raw)
        if workspace_size >= 17000:
            self.assertEqual(work.data[17000:], bytearray(workspace_size - 17000))
        VM_CALLS.append({'method': self._testMethodName, 'input_bytes': len(raw), 'returncode': rc,
            'output_bytes': output_size, 'workspace_bytes': workspace_size,
            'input_sha256': sha256(raw).hexdigest(), 'output_sha256': sha256(output.data).hexdigest(),
            'workspace_sha256': sha256(work.data).hexdigest()})
        return rc, output.data, work.data

    def positive(self, rows):
        raw = frame(inventory(rows), self.table)
        rc, output, work = self.invoke(raw)
        selected = {name: dict(rows)[name.encode()].hex() for name in self.names}
        encoded = json.dumps(selected, separators=(',', ':')).encode()
        digest = sha256(encoded).digest()
        expected = bytearray([205]) * 33554432
        expected[:len(encoded)] = encoded
        expected[:32] = digest
        expected[16777216:16777248] = digest
        self.assertEqual(rc, 0)
        self.assertEqual(output, expected)
        self.assertEqual(struct.unpack_from('<Q', work, 88)[0], 32)
        self.assertEqual(struct.unpack_from('<Q', work, 16)[0], 3)

    def rows(self):
        return [(name.encode(), sha256(name.encode()).digest()) for name in self.names]

    def test_exact_inventory_hashes_complete_selected_map(self):
        self.positive(self.rows())

    def test_full_inventory_validates_extra_domains_and_selects_only_explicit_paths(self):
        rows = self.rows() + [(b'examples/hia_bootstrap/b.hepta', b'b' * 32), (b'prepared_products/a.elf', b'z' * 32)]
        self.positive(sorted(rows))

    def test_missing_selected_source_is_refused(self):
        rc, _, _ = self.invoke(frame(inventory(self.rows()[:1]), self.table))
        self.assertEqual(rc, 16)

    def test_duplicate_source_row_is_refused(self):
        rc, _, _ = self.invoke(frame(inventory([self.rows()[0], *self.rows()]), self.table))
        self.assertEqual(rc, 16)

    def test_unsorted_source_rows_are_refused(self):
        rc, _, _ = self.invoke(frame(inventory(list(reversed(self.rows()))), self.table))
        self.assertEqual(rc, 16)

    def test_malformed_unselected_tail_is_still_refused(self):
        rc, _, _ = self.invoke(frame(inventory(self.rows() + [(b'z".hepta', bytes(32))]), self.table))
        self.assertEqual(rc, 16)

    def test_duplicate_unselected_tail_is_still_refused(self):
        rc, _, _ = self.invoke(frame(inventory(self.rows() + [(b'z.hepta', bytes(32))] * 2), self.table))
        self.assertEqual(rc, 16)

    def test_table_substitution_is_refused(self):
        other = authority.path_table(['examples/hia_bootstrap/b.hepta', self.names[1]])
        rc, output, _ = self.invoke(frame(inventory(self.rows()), other))
        self.assertEqual(rc, 16)
        expected = bytearray([205]) * 33554432
        expected[16777216:16777248] = sha256(other).digest()
        self.assertEqual(output, expected)

    def test_inventory_count_mismatch_and_trailing_bytes_refused(self):
        valid = inventory(self.rows())
        for inv in (valid[:8] + struct.pack('<Q', 1) + valid[16:], valid + b'x'):
            with self.subTest(inv=inv):
                rc, _, _ = self.invoke(frame(inv, self.table))
                self.assertEqual(rc, 16)

    def test_wrong_magic_and_unknown_mode_do_not_write_output(self):
        valid = frame(inventory(self.rows()), self.table)
        for raw in (b'HIAWID02' + valid[8:], valid[:8] + struct.pack('<Q', 9) + valid[16:]):
            with self.subTest(raw=raw):
                rc, output, _ = self.invoke(raw)
                self.assertEqual(rc, 16)
                self.assertEqual(output, bytearray([205]) * len(output))

    def test_hex_mode_writes_exact_hex_and_full_canary(self):
        value = bytes(range(256))
        raw = struct.pack('<8s3Q', b'HIAWID01', 2, 1, len(value)) + value
        rc, output, work = self.invoke(raw)
        self.assertEqual(rc, 0)
        expected = bytearray([205]) * len(output)
        expected[:512] = value.hex().encode()
        self.assertEqual(output, expected)
        self.assertEqual(struct.unpack_from('<Q', work, 88)[0], 512)

    def test_hex_overflow_and_extra_input_are_refused(self):
        for raw in (struct.pack('<8s3Q', b'HIAWID01', 2, 1, 65537) + bytes(65537),
                    struct.pack('<8s3Q', b'HIAWID01', 2, 1, 1) + b'xx'):
            with self.subTest(size=len(raw)):
                rc, output, _ = self.invoke(raw)
                self.assertEqual(rc, 16)
                self.assertEqual(output, bytearray([205]) * len(output))

    def test_build_and_eof_phases_preserve_original_contract(self):
        rc, output, work = self.invoke(struct.pack('<2Q', 1, 5) + b'build', phase=0, mode=0)
        self.assertEqual(rc, 0)
        self.assertEqual(struct.unpack_from('<Q', work, 16)[0], 1)
        self.assertEqual(output, bytearray([205]) * len(output))
        rc, output, _ = self.invoke(b'', phase=2, mode=3)
        self.assertEqual(rc, 3)
        self.assertEqual(output, bytearray([205]) * len(output))

    def test_output_and_workspace_limits_are_not_relaxed(self):
        raw = frame(inventory(self.rows()), self.table)
        for output_size, workspace_size in ((33554431, 2097152), (33554432, 2097151)):
            with self.subTest(output_size=output_size, workspace_size=workspace_size):
                rc, output, _ = self.invoke(raw, output_size=output_size, workspace_size=workspace_size)
                self.assertEqual(rc, 17)
                self.assertEqual(output, bytearray([205]) * len(output))


class ServiceRecipeControls(unittest.TestCase):
    def recipe(self):
        return service.build_recipe(grammar_fixture())

    def test_original_service_body_roles_and_products_are_unchanged(self):
        node = next(n for n in ast.parse(Path(service.__file__).read_bytes()).body
                    if isinstance(n, ast.FunctionDef) and n.name == 'service_slot_lease')
        self.assertEqual(ast.dump(node, include_attributes=False), legacy_ast('service_slot_lease'))
        for value, pin in ((service.ROLES, '8955b82e3ea4ff1994c804ba81817070eb3c429e804c986ab969aee644304a15'),
                           (service.PRODUCTS, '4867e28da1e80faf858a433ed94a93633b84491a08fc3c7d8bbf231f950c7c57')):
            self.assertEqual(sha256(json.dumps(value, separators=(',', ':')).encode()).hexdigest(), pin)

    def test_current_model_api_matches_direct_original_stage(self):
        model = grammar_fixture()
        direct = installation.WorkerRecipe(model, protocol='03')
        service.service_slot_lease(direct, model)
        direct.release_dead_views()
        actual = service.outputs(model)
        self.assertEqual(actual, {service.RECIPE_PATH: direct.binary()})

    def test_protocol_and_stage_paths_are_closed(self):
        self.assertEqual(service.recipe_path('03', 'service_slot_lease'), service.RECIPE_PATH)
        for p in ('01', '02', '04', 3, True, None):
            with self.subTest(protocol=p), self.assertRaises(ValueError):
                service.build_recipe(grammar_fixture(), protocol=p)
        for kind in ('unknown', '../entry', '', None):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                service.recipe_path('03', kind)

    def test_qualified_or_incomplete_model_cannot_build(self):
        model = grammar_fixture()
        model['installed_execution_qualified'] = True
        with self.assertRaises(ValueError):
            service.build_recipe(model)
        with self.assertRaises(ValueError):
            service.build_recipe({})

    def test_publications_have_original_modes_and_complete_digests(self):
        recipe = self.recipe()
        parsed = decode_installation_recipe(recipe.binary())
        self.assertEqual(parsed['outputs'], ('service-slot-lease-capsule.bin', 'service-slot-lease.json', 'hia-service-slot-lease'))
        publishes = [node for node in parsed['nodes'] if node[0] == 20]
        self.assertEqual([row[2][1] for row in publishes], [0o400, 0o400, 0o500])
        self.assertTrue(all(row[2][2] for row in publishes))
        self.assertEqual(parsed['remaining_handles'], ())

    def test_all_original_roles_are_imported_in_order(self):
        parsed = decode_installation_recipe(self.recipe().binary())
        self.assertEqual([n for n in parsed['imports'] if n in service.ROLES], service.ROLES)
        self.assertEqual(len(service.ROLES), 45)
        self.assertTrue(set(service.PRODUCTS) <= set(parsed['imports']))

    def test_bootstrap_catalog_and_entry_sources_are_complete(self):
        parsed = decode_installation_recipe(self.recipe().binary())
        paths = {p for _, p in parsed['captures']}
        expected = {'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
            'examples/hia_bootstrap/service_slot_lease_entry_packer.hepta', 'tools/hia_service_slot_lease_entry.S'}
        expected.update('docs/' + name for _, name in service.BOOTSTRAP_FILES)
        self.assertEqual(len(service.BOOTSTRAP_FILES), 11)
        self.assertEqual(paths, expected)

    def test_each_role_and_capsule_receive_actual_authority_reply_check(self):
        parsed = decode_installation_recipe(self.recipe().binary())
        checker, = [handle for op, handle, _, payload in parsed['nodes']
                    if op == 11 and payload == b'hia-service-slot-lease-capsule-check']
        calls = [node for node in parsed['nodes'] if node[0] == 6 and node[2][0] == checker]
        self.assertEqual(len(calls), 46)
        self.assertEqual(sum(node[0] == 8 for node in parsed['nodes']), 46)

    def test_complete_entry_relation_is_kept(self):
        parsed = decode_installation_recipe(self.recipe().binary())
        node, = [n for n in parsed['nodes'] if n[0] == 10]
        self.assertEqual(node[2][:2], (2, 3))
        self.assertEqual(len(node[2]), 8)
        self.assertEqual(node[3], b'')
        literals = [n[3] for n in parsed['nodes'] if n[0] == 12]
        self.assertIn((struct.pack('<Q', 1) + b'\xe8') * 3, literals)

    def test_original_recipe_limits_and_closed_views_hold(self):
        r = self.recipe()
        parsed = decode_installation_recipe(r.binary())
        self.assertLessEqual(len(r.nodes), 8192)
        self.assertLessEqual(r.next_handle, 2049)
        self.assertLessEqual(len(r.binary()), 1048576)
        self.assertEqual(parsed['remaining_handles'], ())


if __name__ == '__main__':
    unittest.main()
