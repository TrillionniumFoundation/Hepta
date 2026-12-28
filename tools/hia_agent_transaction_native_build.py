"""Build the three native Agent transaction executables through the sealed HIA observer."""
import json
import struct

from tools.build_hia_controller_install_tools import capture
from tools.hia_candidate_native_build import encode
from tools.hia_controller_tools_native_build import OBSERVER, ObservedBuild
from tools.hia_release_native_pack import LIMIT, ROOT, digest
from tools.hia_native_store_contract import validate_original_sources

PROGRAM = 'examples/hia_bootstrap/agent_transaction_build.hepta'
COMMAND = '2cd148fdb9429a30057010d5ebc1aab0020c22eaf2dd874536bd1161d1bbeabd'
PARTS = {
    'writer': '910e04cd16742bf3eb71d3307806a08bce09d659c3ef09b389fea14bc19df2e7',
    'stager': '8fd3ef7ab96d0b45ce98b8ac61c2937ca584fab3d73f44110cbed2a9334e5709',
    'producer': '3a69390942d1af436cbdc82df95272eb0122cb3f890ba51209049a3da8dbd174',
    'namespace': '7e1b6a9e51a4cfc07b594151f99770c9522d0794945f13fb889d437efedec0f6',
}
# Each mode pins an ordered input sequence, its own packer and the historical ELF.
PROFILES = {
    'batch': (b'B', ('writer', 'stager', 'producer'),
              '7452dc2640a2a32818af8d7436819c53af45c265412d189db57820ca270d187f',
              '8fe2d7cf27c24d8b304e29ea5a3b761812b895afd0628c9a743eb29fdb5f7985'),
    'sealed': (b'S', ('writer',),
               '3119b2066863027f2eb320be967eed2fcebc7fd02237196b008245ea8bb6f142',
               'd9b63ff7de54bd126e4055529d1c0416ebd007fb4d0198ddf67a000ee02e32ab'),
    'initialize': (b'I', ('namespace',),
                   '4225ccd187d2b1258e8d12ec1b9a86271d8daf5243c6fb2213d11f6c74f1a275',
                   '091475d6bb521c69541a10438f45fe17a28c58a36c6f3046c439516e6d0bd6e2'),
}


def check_wire(wire, tag, parts):
    header = 8 + 8 * len(parts)
    if (type(wire) is not bytes or not header < len(wire) <= LIMIT
            or wire[:8] != tag or struct.unpack_from('<' + 'Q' * len(parts), wire, 8) != tuple(map(len, parts))
            or wire[header:] != b''.join(parts)):
        raise ValueError('native transaction frame differs from selected components')


class TransactionBuild(ObservedBuild):
    build_kind = 'agent-transaction'
    seed_schema = 'hepta.hia.agent-transaction-admitted-seed.v1'
    reference_stage = 'before_agent_transaction_compilation'

    def __init__(self, compiler, cold_report, manifest, pin):
        super().__init__(compiler, cold_report, manifest, pin, capture)

    def select(self, kind, admitted, sources, compiler, cold):
        if (self.sources != admitted or self.compiler != compiler or self.cold != cold):
            raise ValueError('native transaction cold inputs changed')
        self.variant = kind
        for name in (*sources, PROGRAM):
            path = ROOT / name
            self.inputs[path] = capture(path)
            raw = self.inputs[path][0]
            if digest(raw) != admitted.get(name) or (name != PROGRAM and raw != sources[name]):
                raise ValueError('native transaction source changed: ' + name)

    def _image(self, output, label, image, source, extension, expected):
        receipt, raw = self._observe(label, image, source, LIMIT, expected)
        data = raw[:receipt['core_u32']]
        filename = label + extension
        self.files[filename] = data
        receipt.update(produced_image=str(output / filename), produced_bytes=len(data), produced_sha256=expected)
        return self._store(filename, data), receipt

    def compile(self, output, label, source):
        expected = PROFILES[self.variant][2] if label == 'packer' else PARTS[label]
        return self._image(output, label, self.seed, source, '.image.bin', expected)

    def pack_tool(self, output, name, tag, parts, packer):
        mode, order, expected, product = PROFILES[self.variant]
        if (tuple(parts) != order or digest(packer.read_bytes()) != expected
                or any(digest(raw) != PARTS[label] for label, raw in parts.items())):
            raise ValueError('transaction packer or role order differs')
        command = self._flat(output, 'transaction-command', self.inputs[ROOT / PROGRAM][0], COMMAND)
        records = [self._record(output, label + '-length', raw) for label, raw in parts.items()]
        wire = self._run(output, 'transaction-frame', command, b'F' + mode + b''.join(records))
        check_wire(wire, tag, tuple(parts.values()))
        return self._image(output, name, packer, wire, '.elf', product)

    def publish_transaction(self, output, report, name, binary):
        self.phase = 'publication'
        if self.calls != [*PROFILES[self.variant][1], 'packer', name] or binary != self.files[name + '.elf']:
            raise ValueError('incomplete native transaction production')
        validate_original_sources()
        proof = {'schema': 'hepta.hia.agent-transaction-native-build.v1', 'kind': self.variant,
                 'source_builder_manifest_sha256': digest(self.selection['manifest']),
                 'source_builder_image_sha256': digest(self.selection['image']),
                 'observer_sha256': OBSERVER, 'commands': self.commands, 'source_envelopes': self.envelopes,
                 'fresh_abi_calls': self.calls, 'python_compiler_children_started': 0,
                 'hosted_frame_fallback': False, 'hosted_verification_and_publication': True}
        report['native_build_receipt'] = proof
        self.files[name] = binary
        self.files['build.json'] = encode(report)
        self._publish_observed(output, proof, {}, {name})

    def failed(self, output, error):
        with (output / 'failure.json').open('xb') as stream:
            stream.write(encode({'status': 'FAILED', 'phase': self.phase, 'error_type': type(error).__name__,
                                 'commands': self.commands, 'envelopes': self.envelopes}))


def verify_companion(path, kind, pin, compiler, cold):
    """Verify the same observed output the Store will execute and retain its receipt digest."""
    raw = (path.parent / 'build.json').read_bytes()
    report = json.loads(raw)
    proof = report['native_build_receipt']
    if (encode(report) != raw or proof['kind'] != kind
            or proof['source_builder_manifest_sha256'] != pin or proof['observer_sha256'] != OBSERVER
            or proof['fresh_abi_calls'] != [*PROFILES[kind][1], 'packer', path.name]
            or proof['hosted_frame_fallback'] is not False or proof['python_compiler_children_started'] != 0
            or report['agent_store_replaced'] is not False or report['compiler_sha256'] != digest(compiler)
            or report['cold_report_sha256'] != digest(cold) or report['executable_path'] != path.name
            or report['executable_sha256'] != PROFILES[kind][3] or digest(path.read_bytes()) != PROFILES[kind][3]
            or (path.parent / 'native-pack/receipt.json').read_bytes() != encode(proof)):
        raise ValueError('Store transaction fixture lacks the selected native receipts')
    return digest(raw)
