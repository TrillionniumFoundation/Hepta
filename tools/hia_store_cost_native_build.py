"""Opt-in Store cost companion, using the current cold compiler and HIA-produced packets."""
import ctypes
import json
from hashlib import sha256
from pathlib import Path
import stat
import struct

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.build_hia_controller_install_tools import capture
from tools.hia_candidate_native_build import encode
from tools.hia_controller_tools_native_build import OBSERVER, ObservedBuild
from tools.hia_native_store_build_support import (
    CANARY, DRIVER, EMBED_MAGIC, EMBED_SOURCE, EXECUTABLE_LIMIT, LINK_OUTPUT, LINK_WORKSPACE,
    OBJECT_LIMIT, STATIC_LINKER, STATIC_OBJECT_LIMIT, STATIC_OBJECT_RECORD, verify_executable,
)
from tools.hia_native_store_contract import validate_original_sources
from tools.hia_release_native_pack import LIMIT, ROOT, digest

PROGRAM = 'examples/hia_bootstrap/store_cost_build.hepta'
COMMAND = 'f3f3a808855dbca895371d472b039fca4f5891b20bc0544acad37449208f7f52'
UNIT = 'sqlite-agent-cost-sequence'
EXECUTABLE = 'hia-' + UNIT
PRODUCT = '38e25a6d686369a2330914699bd232fa6042712d6257ff956e77ba8126037927'
IMAGES = {
    'linker': '86b554f693c3d04092b5940529d2be2bd3d2f2b24e30b8085ac96476955d7dca',
    'embedder': 'b52206bd0a9b307d3b0dfeb6ad28f249fa57f2499386585fe4ed5f97ac014c1f',
    'adapter-templates': 'e13f0b3643920c523e1a31bb58a5cda456558bd46dca43086db3d3c9c7a82d6e',
    UNIT: 'e05939e6b731548b38f55bec385e1480a50cc2a46b396ffaeaaca626efda57e5',
}
OBJECTS = (
    '5de417f5a462d05c140659c57d2c8dbe35b5a3fbc3207b9c6b09ba92cbea0be6',
    '85482cac9fae7fa13209cdcfb1d24f0399850f002b0ffc039b8e271907351b94',
    '2bb7d10bef6667c81ab07bb7277f4d68cb9dc379b08432c9df4de6d1253514cb',
)
LINK_FRAME = 'dbb8267b7fe12d35f69a372e359115e9e5ad0672909d230d8f467031ca13113c'
LINK_BUFFERS = [
    '905c54487ce478b6373fda420ba3c78076efb4f39762215233039c43fbdf040d',
    '4f6cb6ef1033ffd7ef68cabd66f5a4c93c2379a77ae617dd91cd6e2b1671064a',
    'b46e414650a16774a13b176d89369d40f1ee4f9f401ffc9a9f0c54d4032b820f',
]


def check_embed(packet, image):
    if (type(packet) is not bytes or len(packet) != 47 + len(image)
            or struct.unpack_from('<8s3Q', packet) != (EMBED_MAGIC, 15, len(image), 0)
            or packet[32:47] != b'component_image' or packet[47:] != image):
        raise ValueError('cost embedding frame differs')


def check_link(packet, objects):
    if (type(packet) is not bytes or len(objects) != 3 or len(packet) != 62 + sum(map(len, objects))
            or struct.unpack_from('<8s3Q', packet) != (b'HIALNK01', 3, 6, 0) or packet[32:38] != b'_start'):
        raise ValueError('cost link header differs')
    pos = 38
    for obj in objects:
        if struct.unpack_from('<Q', packet, pos)[0] != len(obj) or not packet.startswith(obj, pos + 8):
            raise ValueError('cost link length, order or content differs')
        pos += 8 + len(obj)


def checked_entry(image, packet, capacity, workspace, bound):
    """Run the admitted HIA image with the original capacities, guard regions and zero tail."""
    pad = len(CANARY)
    buffers = [bytearray(CANARY + packet + CANARY), bytearray(CANARY + bytes(capacity) + CANARY)]
    if workspace:
        buffers.append(bytearray(CANARY + bytes(workspace) + CANARY))
    pointers = [ctypes.addressof(ctypes.c_ubyte.from_buffer(b)) + pad for b in buffers]
    count = int(image._entry(pointers[0], len(packet), pointers[1], capacity,
                             pointers[2] if workspace else None, workspace))
    receipt = {'status': count, 'input_sha256': digest(packet), 'buffer_sha256': [digest(b) for b in buffers]}
    if (not 0 < count <= min(bound, capacity)
            or any(buf[:pad] != CANARY or buf[-pad:] != CANARY for buf in buffers)
            or buffers[0][pad:-pad] != packet or any(memoryview(buffers[1])[pad+count:-pad])):
        raise ValueError('cost HIA image refused or changed protected bytes')
    return bytes(buffers[1][pad:pad+count]), receipt


def adapter(record, source, role):
    if not STATIC_OBJECT_RECORD.size < len(record) <= STATIC_OBJECT_RECORD.size + STATIC_OBJECT_LIMIT:
        raise ValueError('cost adapter record extent differs')
    source_sha, object_sha, size = STATIC_OBJECT_RECORD.unpack_from(record)
    raw = record[STATIC_OBJECT_RECORD.size:]
    if (source_sha != sha256(source).digest() or size != len(raw) or object_sha != sha256(raw).digest()
            or not raw.startswith(b'\x7fELF\x02\x01\x01') or role not in (0, 1) or digest(raw) != OBJECTS[role]):
        raise ValueError('cost adapter source or role differs')
    return raw


class CostBuild(ObservedBuild):
    build_kind = 'store-cost-sequence'
    seed_schema = 'hepta.hia.store-cost-admitted-seed.v1'
    reference_stage = 'before_store_cost_compilation'

    def __init__(self, compiler, cold_report, manifest, pin):
        super().__init__(compiler, cold_report, manifest, pin, capture)

    def _compile_cost(self, output, source_paths):
        self.start(output, {Path(name).stem: self.inputs[ROOT / name][0] for name in source_paths.values()})
        images = {}
        for role, name in source_paths.items():
            source = self.inputs[ROOT / name][0]
            receipt, raw = self._observe(role, self.seed, source, LIMIT, IMAGES[role])
            data = raw[:receipt['core_u32']]
            self.files[(UNIT + '/' if role == UNIT else '') + role + '.image.bin'] = data
            images[role] = data
        if self.calls != list(IMAGES):
            raise ValueError('incomplete cost compilation')
        return images

    def _package(self, output, images, adapters):
        command = self._flat(output, 'cost-command', self.inputs[ROOT / PROGRAM][0], COMMAND)
        templates = NativeHiaJsonImage(images['adapter-templates'], IMAGES['adapter-templates'])
        extent = STATIC_OBJECT_RECORD.size + STATIC_OBJECT_LIMIT
        objects = []
        for role, source in enumerate(adapters):
            request = self._run(output, 'select-' + str(role), command, bytes((65, role)))
            if len(request) != 8 or int.from_bytes(request, 'little') != role:
                raise ValueError('cost adapter selector differs')
            record, _ = checked_entry(templates, request, extent, 0, extent)
            objects.append(adapter(record, source, role))
        image = images[UNIT]
        payload = self._record(output, 'component-length', image)
        wire = self._run(output, 'embed-frame', command, b'E' + payload)
        check_embed(wire, image)
        embedder = NativeHiaJsonImage(images['embedder'], IMAGES['embedder'])
        component, _ = checked_entry(embedder, wire, OBJECT_LIMIT, 0, OBJECT_LIMIT)
        if component[64:64+len(image)] != image or digest(component) != OBJECTS[2]:
            raise ValueError('cost embedded image differs')
        objects.append(component)
        records = [self._record(output, 'object-length-' + str(i), obj) for i, obj in enumerate(objects)]
        packet = self._run(output, 'link-frame', command, b'L' + b''.join(records))
        check_link(packet, objects)
        if digest(packet) != LINK_FRAME:
            raise ValueError('unreviewed cost link frame')
        self.phase = 'static-link'
        linker = NativeHiaJsonImage(images['linker'], IMAGES['linker'])
        binary, receipt = checked_entry(linker, packet, LINK_OUTPUT, LINK_WORKSPACE, EXECUTABLE_LIMIT)
        verify_executable(binary, image)
        if digest(binary) != PRODUCT or receipt['buffer_sha256'] != LINK_BUFFERS:
            raise ValueError('cost executable or linker memory differs')
        self.files[UNIT + '/' + UNIT + '.embedded.elf'] = image
        self.files[UNIT + '/embed_component_image.o'] = component
        self.files[UNIT + '/link.input.bin'] = packet
        self.files[UNIT + '/link.json'] = (json.dumps(receipt, indent=2) + '\n').encode()
        self.files[EXECUTABLE] = binary

    def build(self, output):
        from tools.build_hia_agent_store_cost_sequence import (
            ADAPTER_ROLES, COMPONENT_DRIVER, COMPONENT_TEMPLATES, INPUT, START, UNITS,
        )
        if UNITS != (UNIT,) or ADAPTER_ROLES != {START: 0, INPUT: 1}:
            raise ValueError('unexpected cost unit or adapter roles')
        paths = dict(zip(IMAGES, (STATIC_LINKER, EMBED_SOURCE, COMPONENT_TEMPLATES,
                                  'examples/hia_bootstrap/sqlite_agent_cost_sequence.hepta'), strict=True))
        sources = {}
        for name in (*paths.values(), DRIVER, COMPONENT_DRIVER, START, INPUT, PROGRAM):
            path = ROOT / name
            self.inputs[path] = capture(path)
            sources[name] = digest(self.inputs[path][0])
            if sources[name] != self.sources.get(name):
                raise ValueError('cost source differs from cold report: ' + name)
        output = Path(output)
        output.mkdir(mode=0o700)
        try:
            (output / UNIT).mkdir(mode=0o700)
            images = self._compile_cost(output, paths)
            self._package(output, images, [self.inputs[ROOT / name][0] for name in (START, INPUT)])
            self.phase = 'publication'
            validate_original_sources()
            proof = {'schema': 'hepta.hia.store-cost-native-build.v1',
                     'source_builder_manifest_sha256': digest(self.selection['manifest']),
                     'source_builder_image_sha256': digest(self.selection['image']),
                     'observer_sha256': OBSERVER, 'commands': self.commands, 'source_envelopes': self.envelopes,
                     'fresh_abi_calls': self.calls, 'python_compiler_children_started': 0,
                     'hosted_frame_fallback': False, 'hosted_verification_and_publication': True,
                     'link_input_sha256': LINK_FRAME, 'link_buffer_sha256': LINK_BUFFERS}
            self.files['build.json'] = encode({
                'schema': 'hepta.hia.agent-store-cost-sequence-build.v1',
                'status': 'NATIVE_AGENT_STORE_COST_SEQUENCE_BUILT', 'source_sha256': sources,
                'compiler_sha256': digest(self.compiler), 'cold_report_sha256': digest(self.cold),
                'executable_manifest': {UNIT: {'name': EXECUTABLE, 'sha256': PRODUCT,
                                               'bytes': len(self.files[EXECUTABLE])}},
                'runtime_python_or_libc': False, 'agent_store_replaced': False, 'native_build_receipt': proof,
            })
            self._publish_observed(output, proof, {}, {EXECUTABLE})
        except BaseException as error:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(encode({'status': 'FAILED', 'phase': self.phase, 'error_type': type(error).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes}))
            raise
        return output / EXECUTABLE


def verify_cost(path, pin, compiler, cold):
    """Bind the executable used by the original Store suite to the selected build."""
    raw = (path.parent / 'build.json').read_bytes()
    report = json.loads(raw)
    proof = report['native_build_receipt']
    binary = capture(path)[0]
    if (encode(report) != raw or report['status'] != 'NATIVE_AGENT_STORE_COST_SEQUENCE_BUILT'
            or proof['source_builder_manifest_sha256'] != pin or proof['observer_sha256'] != OBSERVER
            or proof['fresh_abi_calls'] != list(IMAGES) or proof['hosted_frame_fallback'] is not False
            or proof['python_compiler_children_started'] != 0 or proof['link_input_sha256'] != LINK_FRAME
            or proof['link_buffer_sha256'] != LINK_BUFFERS or report['agent_store_replaced'] is not False
            or report['runtime_python_or_libc'] is not False or report['compiler_sha256'] != digest(compiler)
            or report['cold_report_sha256'] != digest(cold) or path.name != EXECUTABLE or digest(binary) != PRODUCT
            or stat.S_IMODE(path.stat().st_mode) != 0o500
            or report['executable_manifest'] != {UNIT: {'name': EXECUTABLE, 'sha256': PRODUCT, 'bytes': len(binary)}}
            or (path.parent / 'native-pack/receipt.json').read_bytes() != encode(proof)):
        raise ValueError('missing or changed native Store cost receipts')
    return digest(raw)
