"""Current-source Core kits with complete original native receipts.

Each HIA input is compiled by the selected cold B3 under the original20
transport. The current three-source builder also compiles each kit and its
full returned source/image directory must equal those independent calls.
Its original120 ELF window is kept inside a separate owner180/cleanup3.
No historical executable, removed ``sources`` command or mutable source kit
is substituted for current source.
"""
from __future__ import annotations
from pathlib import Path
import struct
import sys

from tools import hia_current_worker_producer_prelude as c
from tools import hia_current_worker_native_build as native
from tools import hia_current_worker_core_elf_child as child
from tools import hia_selfhost_process_owner as owner
from tools.qualify_hia_selfhost_cli import inspect_executable

ROOT = Path(__file__).resolve().parents[1]
DRIVER = 'tools/hia_current_worker_core_kits.py'
CHILD = 'tools/hia_current_worker_core_elf_child.py'
BOOT = 'examples/hia_bootstrap/'
SELFHOST = BOOT + 'selfhost.hepta'
GENERIC = (BOOT + 'source_build_policy.hepta', SELFHOST, BOOT + 'source_build_packer.hepta')
ROLE_NAMES = ('source_build_policy.hepta', 'selfhost.hepta', 'source_build_packer.hepta')
SOURCE_INPUTS = (DRIVER, CHILD, 'tools/build_hia_source_build.py', 'tools/generate_hia_source_build.py',
                'tools/hia_source_build_syscalls.S', 'tools/qualify_hia_selfhost_cli.py', *GENERIC)
MAGIC = int.from_bytes(b'HIAREL01', 'little')

def source_bundle(sources, images=None):
    c.require(type(sources) is dict and 1 <= len(sources) <= 128, 'closed complete source directory required')
    if images is not None: c.require(type(images) is dict and set(images) == set(sources), 'complete compiled source image set required')
    members = []
    for name, raw in sources.items():
        native.fixed_name(name)
        c.require(len(name) <= 123, 'native paired image name exceeds original directory bound')
        c.require(type(raw) is bytes and 0 < len(raw) <= 1 << 20, 'original source bound exceeded')
        members.append((name, raw))
        if images is not None:
            image = images[name]
            c.require(type(image) is bytes and 0 < len(image) <= 1 << 20, 'original image bound exceeded')
            members.append((name + '.bin', image))
    wire = bytearray(struct.pack('<3Q', MAGIC, len(members), 0))
    for name, raw in members:
        encoded = name.encode('ascii')
        wire += struct.pack('<3Q', len(encoded), 0o400, len(raw)) + encoded + raw
    c.require(len(wire) <= 64 << 20, 'native source directory exceeds original capacity')
    return bytes(wire)

def compiled_sources(raw, sources):
    expected = set(sources) | {name + '.bin' for name in sources}
    c.require(type(raw) is bytes and 24 <= len(raw) <= 64 << 20
      and struct.unpack_from('<3Q', raw) == (MAGIC, len(expected), 0), 'native source directory header differs')
    cursor, members = 24, {}
    for _ in expected:
        c.require(len(raw) - cursor >= 24, 'truncated native source directory')
        name_size, mode, size = struct.unpack_from('<3Q', raw, cursor); cursor += 24
        stop = cursor + name_size + size
        c.require(1 <= name_size <= 127 and mode == 0o400 and 0 < size <= 1 << 20
          and stop <= len(raw), 'native source member extent differs')
        name = raw[cursor:cursor + name_size].decode('ascii')
        c.require(name in expected and name not in members, 'unknown or duplicate native source member')
        members[name] = raw[cursor + name_size:stop]; cursor = stop
    c.require(cursor == len(raw) and set(members) == expected
      and all(members[name] == data for name, data in sources.items()), 'native source directory changed its input bytes')
    return {name: members[name + '.bin'] for name in sources}

def template_binding(binary, images):
    """Derive only the four original call relocations from the native seed."""
    c.require(len(images) == 3 and all(type(x) is bytes and x for x in images), 'three complete kit images required')
    inspect_executable(binary)
    prefix_size = len(binary) - sum(map(len, images))
    c.require(prefix_size > 176 and binary[prefix_size:] == b''.join(images), 'seed kit opaque images differ')
    starts = (prefix_size, prefix_size + len(images[0]), prefix_size + len(images[0]) + len(images[1]))
    holes = []
    for at in range(177, prefix_size - 3):
        if binary[at - 1] == 0xe8:
            target = at + 4 + struct.unpack_from('<i', binary, at)[0]
            if target in starts: holes.append((at, starts.index(target)))
    c.require(len(holes) == 4 and [sum(role == i for _, role in holes) for i in range(3)] == [2, 1, 1],
              'seed kit has ambiguous or incomplete original call sites')
    return binary[:prefix_size], tuple(holes)

def verify_kit(binary, binding, images):
    prefix, holes = binding
    expected = bytearray(prefix)
    starts = (len(prefix), len(prefix) + len(images[0]), len(prefix) + len(images[0]) + len(images[1]))
    for at, role in holes: struct.pack_into('<i', expected, at, starts[role] - at - 4)
    expected += b''.join(images)
    struct.pack_into('<2Q', expected, 96, len(expected), len(expected))
    c.require(binary == bytes(expected), 'native kit changed its complete source-bound template or images')
    return inspect_executable(binary)

def read_owned(capture, folder, command, returned, implementation):
    raw = c.read_bounded(capture, folder / 'owner.json', 1 << 20)
    persisted = c.document(raw)
    req_raw = c.read_bounded(capture, folder / 'owner.json.request.json', 1 << 20); req = c.document(req_raw)
    c.require(set(req) == {'schema', 'command', 'cwd', 'env', 'stdout_path', 'stderr_path', 'receipt_path',
      'parent_pid', 'started_ns', 'deadline_ns', 'qualification_seconds', 'cleanup_seconds', 'implementation_sha256'}
      and req['schema'] == owner.SCHEMA and req['command'] == command and req['cwd'] == str(folder)
      and c.same(req['env'], native.ENV) and req['qualification_seconds'] == 180 and req['cleanup_seconds'] == 3
      and type(req['started_ns']) is int and req['deadline_ns'] - req['started_ns'] == 180_000_000_000
      and req['implementation_sha256'] == c.digest(implementation)
      and all(req[k + '_path'] == str(folder / v) for k, v in (('stdout','stdout.bin'),('stderr','stderr.bin'),('receipt','owner.json'))),
      'original complete ELF observer request differs')
    c.require(type(returned) is dict and set(returned) == set(persisted) | {'supervisor_returncode','receipt_sha256'}
      and all(c.same(returned[k],v) for k,v in persisted.items()) and returned['receipt_sha256'] == c.digest(raw)
      and type(returned['supervisor_returncode']) is int and returned['supervisor_returncode'] == 0
      and returned['schema'] == owner.SCHEMA and returned['status'] == 'OWNED_PROCESS_COMPLETED'
      and type(returned['returncode']) is int and returned['returncode'] == 0
      and returned['request_sha256'] == c.digest(req_raw) and returned['implementation_sha256'] == c.digest(implementation)
      and returned['parent_pid'] == req['parent_pid'] and returned['qualification_seconds'] == 180
      and returned['cleanup_seconds'] == 3 and returned['timed_out'] is False
      and returned['exit_observed_before_deadline'] is True and returned['cleanup']['complete'] is True
      and returned['cleanup']['observed_echild'] is True and returned['cleanup']['remaining_direct_children'] == []
      and returned['cleanup']['deadline_exceeded'] is False, 'ELF construction owner did not close')
    for name in ('owner.json.stdout.log','owner.json.stderr.log','stderr.bin'):
        c.require(c.read_bounded(capture, folder / name, 1 << 20) == b'', 'ELF supervisor or child stderr differs')
    return {'request':c.pin(folder/'owner.json.request.json',req_raw),'receipt':c.pin(folder/'owner.json',raw),'returned':returned}

def elf_call(session, label, image, raw, operation, wire):
    native.fixed_name(label)
    c.require(label not in session.calls and (operation is None or type(operation) is str and operation in ('build','pack'))
      and type(wire) is bytes and 0 < len(wire) <= 64 << 20, 'closed original ELF call required')
    folder = session.folder / label
    request = {'schema':child.SCHEMA,'operation':operation,'image':str(image),'image_sha256':c.digest(raw),
      'input':str(folder/'input.bin'),'input_sha256':c.digest(wire),'output_directory':str(folder)}
    command=[sys.executable,'-I','-S','-B',str(ROOT/CHILD),str(folder/'request.json')]
    if session.execute:
        folder.mkdir(mode=0o700)
        c.modules()[0].write_new(folder/'input.bin',wire)
        c.modules()[0].write_new(folder/'request.json',c.encoded(request))
        returned=owner.run_owned(command,cwd=folder,env=native.ENV,stdout_path=folder/'stdout.bin',
          stderr_path=folder/'stderr.bin',receipt_path=folder/'owner.json',qualification_seconds=180,cleanup_seconds=3)
        c.modules()[0].write_new(folder/'OWNER_RETURN.json',c.encoded(returned))
    capture=session.capture
    req_raw=c.read_bounded(capture,folder/'request.json',65536)
    c.require(c.same(c.document(req_raw),request) and c.read_bounded(capture,folder/'input.bin',64<<20)==wire
      and c.read_bounded(capture,image,64<<20)==raw,'ELF selected complete inputs differ')
    returned=c.document(c.read_bounded(capture,folder/'OWNER_RETURN.json',1<<20))
    owned=read_owned(capture,folder,command,returned,session.held[native.OWNER])
    output=c.read_bounded(capture,folder/'output.bin',64<<20)
    error=c.read_bounded(capture,folder/'native-stderr.bin',64<<20)
    call_raw=c.read_bounded(capture,folder/'CALL.json',1<<20); call=c.document(call_raw)
    elapsed=call.get('native_elapsed_ns')
    expected={'schema':child.SCHEMA,'status':'returned','operation':operation,'request_sha256':c.digest(req_raw),
      'image_sha256':c.digest(raw),'input_sha256':c.digest(wire),'input_bytes':len(wire),
      'native_seconds':120,'native_elapsed_ns':elapsed,'returncode':0,'environment':{'PATH':''},
      'seal_mask':15,'input_unchanged':True,'complete_selected_elf_rechecked':True,
      'files':{'output':c.pin(folder/'output.bin',output),'native_stderr':c.pin(folder/'native-stderr.bin',error)},
      'native_input_identity':{'request':capture.held[str(folder/'request.json')][1],
        'image':capture.held[str(image)][1],'input':capture.held[str(folder/'input.bin')][1]},'installed_worker_qualified':False}
    c.require(type(elapsed) is int and 0 < elapsed < 120_000_000_000 and output and not error
      and c.same(call,expected),'complete original ELF receipt differs')
    stdout=c.read_bounded(capture,folder/'stdout.bin',1<<20)
    c.require(c.same(c.document(stdout),{'schema':child.SCHEMA,'status':'returned','receipt':c.pin(folder/'CALL.json',call_raw)}),
      'ELF child complete stdout differs')
    files={'request.json','input.bin','output.bin','native-stderr.bin','CALL.json','OWNER_RETURN.json',
      'owner.json','owner.json.request.json','owner.json.stdout.log','owner.json.stderr.log','stdout.bin','stderr.bin'}
    c.require(native.inventory(folder)==files,'ELF construction file domain differs')
    session.calls[label]={'kind':'source-builder-elf-120','request':c.pin(folder/'request.json',req_raw),
      'receipt':c.pin(folder/'CALL.json',call_raw),'owner':owned,'complete_files':expected['files']}
    session.expected.update(label+'/'+n for n in files)
    return output

class NativeKits:
    def __init__(self, session):
        self.session=session; self.images={}; self.programs={}; self.kits={}; self.next_call=0
        images=tuple(self.compile(name)[1] for name in GENERIC)
        c.require(images[1]==session.seed,'current selfhost fixed point differs from selected cold B3')
        packer_path=self.images[GENERIC[2]][0]
        wire=struct.pack('<4Q',int.from_bytes(b'HIASBL01','little'),*map(len,images))+b''.join(images)
        c.require(len(wire)<=1<<20,'original bootstrap pack input capacity exceeded')
        label='core-bootstrap-pack'; api=c.modules()[0].compiler_api
        if session.execute: api.compile_stage(session.folder,label,packer_path,wire)
        path,raw,receipt,files=c.native_stage(session.capture,session.folder,label,packer_path,images[2],wire,
          c.digest(session.held['tools/hia_selfhost_child.py']))
        session.expected.update(Path(ref['path']).name for ref in files.values())
        session.calls[label]={'kind':'original-flat-bootstrap-pack','receipt':receipt,'complete_files':files}
        self.seed=raw; self.binding=template_binding(raw,images)
        built=self.call(raw,'build',source_bundle(dict(zip(ROLE_NAMES,(self.source(n) for n in GENERIC),strict=True))))
        expected=dict(zip(ROLE_NAMES,images,strict=True))
        c.require(compiled_sources(built,dict(zip(ROLE_NAMES,(self.source(n) for n in GENERIC),strict=True)))==expected,
                  'native source builder differs from independent original B3 compiles')
        c.require(self.call(raw,'pack',built)==raw,'current source builder failed complete self-repack')

    def source(self,name):
        c.require(name in self.session.held,'source is outside this closed construction')
        raw=self.session.capture.read(ROOT/name)
        c.require(raw==self.session.held[name] and c.digest(raw)==self.session.sources[name], 'current construction source changed')
        return raw

    def compile(self,name):
        if name not in self.images: self.images[name]=self.session.compile(f'core-image-{len(self.images):03}',name)
        self.source(name)
        return self.images[name]

    def compile_sources(self,named):
        c.require(type(named) is dict and 1<=len(named)<=128,'explicit bounded source group required')
        sources={name:self.source(BOOT+path) for name,path in named.items()}
        images={name:self.compile(BOOT+path)[1] for name,path in named.items()}
        return source_bundle(sources,images),images,sources

    def call(self,program,operation,wire):
        c.require(type(program) is bytes and 176<=len(program)<=64<<20,'complete ELF construction program required')
        digest=c.digest(program)
        if digest not in self.programs:
            inspect_executable(program)
            path=self.session.publish(f'core-program-{len(self.programs):03}',program)
            self.programs[digest]=(path,program)
        path,known=self.programs[digest]
        c.require(known==program,'ELF program digest collision')
        label=f'core-call-{self.next_call:04}';self.next_call+=1
        return elf_call(self.session,label,path,program,operation,wire)

    def kit(self,policy,packer):
        key=(policy,packer)
        if key not in self.kits:
            paths=(BOOT+policy,SELFHOST,BOOT+packer)
            sources=dict(zip(ROLE_NAMES,(self.source(n) for n in paths),strict=True))
            independent=dict(zip(ROLE_NAMES,(self.compile(n)[1] for n in paths),strict=True))
            built=self.call(self.seed,'build',source_bundle(sources))
            c.require(compiled_sources(built,sources)==independent,'complete kit native compilation differs from B3')
            program=self.call(self.seed,'pack',built)
            verify_kit(program,self.binding,tuple(independent[n] for n in ROLE_NAMES))
            self.kits[key]=program
        return self.kits[key]

    def __iter__(self): return iter((self.seed,self.compile_sources,self.call))
