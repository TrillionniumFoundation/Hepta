"""Build the native fixed-argument entry for a separately admitted Worker.

The caller must supply the real profile, capsule and cold-built launcher. This
component does not produce a complete installation or installation receipt.
"""
from hashlib import sha256
from pathlib import Path
import os
import struct
from tempfile import NamedTemporaryFile

from hepta.hia_agent_store import wire
from hepta.hia_native_helpers import _read
from tools.build_hia_json_preflight import ROOT, admit_cold_build, current_sources
from tools.generate_hia_installed_worker_entry import SOURCE, PACKER, ADAPTER, MAGIC, CONFIG_MAGIC
from tools.hia_native_adapter_binding import read_adapter_binding, verify_adapter
from tools.qualify_hia_selfhost import compile_stage, invoke

PREFIX = ('-B', '-E', '-s', '-m', 'hepta.hia_agent_worker')
LAUNCHER_LIMIT = 1 << 20
ENTRY_LIMIT = 1 << 20

def vector(words):
    words = tuple(map(os.fsencode, words))
    if any(not word or b'\0' in word or len(word) > 4095 for word in words):
        raise ValueError('invalid installed Worker argument')
    return b''.join(word+b'\0' for word in words)

def configuration(profile, release, capsule, capsule_pin, launcher, identities, roots, install_root=None):
    profile_raw = _read(profile, 1 << 20).raw
    if sha256(profile_raw).hexdigest() != identities['native_helpers_sha256']:
        raise ValueError('installed Worker profile differs from its admitted identity')
    if sha256(_read(capsule, 2 << 20).raw).hexdigest() != capsule_pin:
        raise ValueError('installed Worker capsule differs from its admitted identity')
    def installed_path(path):
        return path if install_root is None else path.relative_to(install_root)
    def bound_vector(before, after):
        prefix = vector(before)
        return struct.pack('<Q',len(prefix))+prefix+vector(after)
    suffix = ('--expected-native-helpers-sha256', identities['native_helpers_sha256'])
    tail = []
    for key in ('worker', 'backend', 'catalog'):
        tail.extend(('--expected-'+key+'-sha256', identities[key+'_sha256']))
    for root in roots:
        tail.extend(('--artifact-root', Path(root).resolve(strict=True)))
    tail.append('--native-helpers-manifest')
    sections = (vector([installed_path(profile)]), profile_raw, vector([installed_path(release)]),
                vector([installed_path(capsule), capsule_pin]), launcher, wire(identities)+b'\n',
                bound_vector(tail, (*suffix,'--request-json-stdin')), vector(PREFIX), vector(['--state-root']),
                bound_vector(('--installation-manifest','--native-helpers-manifest'),suffix),
                vector(['--installation-manifest']))
    offsets = []
    position = 16 + 8*len(sections)
    chunks = []
    for section in sections:
        offsets.append(position)
        chunks += [struct.pack('<Q',len(section)), section]
        position += 8+len(section)
    return struct.pack('<13Q',CONFIG_MAGIC,position,*offsets)+b''.join(chunks)


def _check_call_receipt(receipt, *, artifact, source, size):
    expected_artifact, expected_source = sha256(artifact).hexdigest(), sha256(source).hexdigest()
    if (receipt.get('status') != 'returned' or type(receipt.get('abi_status')) is not int or receipt['abi_status'] != 0
            or type(receipt.get('core_u32')) is not int or receipt['core_u32'] != size
            or receipt.get('artifact_sha256') != expected_artifact
            or receipt.get('image_sha256') != expected_artifact
            or receipt.get('input_sha256') != expected_source
            or receipt.get('source_sha256') != expected_source
            or type(receipt.get('input_bytes')) is not int or receipt['input_bytes'] != len(source)
            or receipt.get('source_unchanged') is not True
            or receipt.get('forbidden_compiler_modules_loaded') != []):
        raise ValueError('actual native call identity does not match captured inputs')

def _check_pack_output(receipt, output, *, artifact, source, capacity=1 << 20):
    """Bind an ordinary flat packer's complete return and captured output.

    A returned child can still report a nonzero ABI status or changed input.
    Its low-u32 output length and a parseable ELF do not establish success.
    ``artifact`` and ``source`` are the caller's snapshots taken before invoke,
    not values reconstructed from the returned receipt.
    """
    if (type(receipt) is not dict or type(output) is not bytes
            or type(artifact) is not bytes or type(source) is not bytes
            or type(capacity) is not int or not 0 < capacity <= 2 << 20):
        raise ValueError('native pack output transport differs')
    size = receipt.get('core_u32')
    if (type(size) is not int or not 0 < size <= len(output) <= capacity
            or type(receipt.get('result_u64')) is not int
            or receipt['result_u64'] != size
            or receipt.get('format') != 'flat-x86-64'
            or receipt.get('return_encoding') != 'zero-extended-u32'
            or receipt.get('output_sha256') != sha256(output).hexdigest()):
        raise ValueError('native pack return or output bytes differ')
    _check_call_receipt(receipt, artifact=artifact, source=source, size=size)
    return output[:size]

def build(target, scratch, compiler, cold_report, *, profile, release, capsule, capsule_pin,
          expected_launcher, identities, artifact_roots):
    """Freeze the provider-visible argv, selected identities and exact cold launcher."""
    compiler_bytes=compiler.read_bytes()
    report_bytes=cold_report.read_bytes()
    admitted=admit_cold_build(compiler_bytes,report_bytes)
    sources={p:(ROOT/p).read_bytes() for p in
             (SOURCE,PACKER,ADAPTER,'tools/generate_hia_installed_worker_entry.py',
              'tools/build_hia_installed_worker_entry.py',
              'tools/hia_native_adapter_binding.py', 'tools/generate_hia_elf_linker.py')}
    if any(admitted.get(p)!=sha256(raw).hexdigest() for p,raw in sources.items()):
        raise ValueError('installed Worker source differs from cold replay')
    binding=read_adapter_binding(sources[PACKER],sources[ADAPTER],calls=3)
    launcher=_read(release/'hia-agent-evaluate-full-launcher',LAUNCHER_LIMIT).raw
    if launcher!=expected_launcher.read_bytes():
        raise ValueError('public Worker launcher differs from the cold build')
    config=configuration(profile,release,capsule,capsule_pin,launcher,identities,artifact_roots,target.parent)
    scratch.mkdir(mode=0o700)
    policy,policy_receipt=compile_stage(scratch,'entry',compiler,sources[SOURCE])
    packer,packer_receipt=compile_stage(scratch,'packer',compiler,sources[PACKER])
    app=policy.read_bytes()
    packer_bytes=packer.read_bytes()
    if sha256(app).hexdigest()!=policy_receipt['produced_sha256'] or sha256(packer_bytes).hexdigest()!=packer_receipt['produced_sha256']:
        raise ValueError('installed Worker native compiler output differs')
    code=app+config+struct.pack('<Q',len(config))
    packet=struct.pack('<2Q',MAGIC,len(code))+code
    receipt,output=invoke(scratch,'pack-executable',packer,packet,capacity=ENTRY_LIMIT)
    executable=_check_pack_output(receipt,output,artifact=packer_bytes,source=packet,capacity=ENTRY_LIMIT)
    verify_adapter(executable,code,binding,entries=(0,0,0))
    if current_sources()!=admitted or compiler.read_bytes()!=compiler_bytes or cold_report.read_bytes()!=report_bytes:
        raise ValueError('installed Worker cold authority changed during build')
    if configuration(profile,release,capsule,capsule_pin,_read(release/'hia-agent-evaluate-full-launcher',LAUNCHER_LIMIT).raw,identities,artifact_roots,target.parent)!=config:
        raise ValueError('installed Worker authority changed before publication')
    with NamedTemporaryFile(dir=target.parent, prefix='.hia-worker-entry-') as out:
        out.write(executable)
        out.flush()
        os.fchmod(out.fileno(),0o500)
        os.fsync(out.fileno())
        os.link(out.name,target)
    directory=os.open(target.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return target
