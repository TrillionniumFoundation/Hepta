"""Native source, frame and ELF construction for the opt-in filesystem publisher."""
from hashlib import sha256
import json
import os
import stat
import struct

from tools.build_hia_cli_native import _native_selection
from tools.build_hia_release_install import _release_source_result
from tools.hia_release_native_pack import ReleasePack
from tools.hia_source_envelope import form

PROGRAM = 'examples/hia_bootstrap/publication_build.hepta'
FRAMER = '7d8fd3cd1378dc1eab85882f546bff977dec52996f128cb3251d785fc4b1ebe2'
PACKER = 'e6b039179cf0aa6a15e059c49f1486c9cc466d5bdb558cb597422be2f736e79d'
PRODUCT = '9a2b309742fa705a10367a5bfa4529d1238a0f922ccacc6c916405192ad8b613'
IMAGES = {
    'policy': 'b966b604a18ae030ca521d7615164413de5e2ec76dfd0aac766f26f795f0546c',
    'packer': '1ffecd5b92a1d1d95f6ac977fdfea631afa284de5e9bacb5c9211fa0f3a5990c',
    'sha256': '8d5827ea98ef546f19df2cd4c2a24ebcdd9a106a41e4ff24d40aafcb1f685ad0',
}


def digest(raw):
    return sha256(raw).hexdigest()


def check_frame(raw, policy, sha):
    if (type(raw) is not bytes or not policy or not sha or len(raw) > 1 << 20
            or len(raw) != 24 + len(policy) + len(sha)
            or struct.unpack_from('<8s2Q', raw) != (b'HIAPUB01', len(policy), len(sha))
            or not raw.startswith(policy, 24) or not raw.endswith(sha)):
        raise ValueError('HIA publication frame differs from the verified policy and SHA images')


class PublisherBuild(ReleasePack):
    framing_source = PROGRAM
    framing_image = FRAMER
    packer_profiles = {'publication': (b'P', b'F', PACKER, PRODUCT)}
    payload_counts = {'publication': 2}

    def __init__(self, manifest, pin, compiler, cold, sources):
        selection = _native_selection(manifest, pin, compiler, cold, sources)
        if 'source_envelope' not in selection:
            raise ValueError('native publisher construction requires native source envelopes')
        if os.environ.get('HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST'):
            raise ValueError('publisher bootstrap requires unselected artifact publication')
        super().__init__('publication', selection, sources)
        self.phase = 'admitted'

    def _run(self, output, label, binary, data, *, batch=False):
        self.phase = label
        with (self.folder / (label + '.stdin.bin')).open('xb') as stream:
            stream.write(data)
        result = super()._run(output, label, binary, data, batch=batch)
        if label == 'frame':
            check_frame(result, self.images['policy'], self.images['sha256'])
            self.frame = result
        return result

    def construct(self, output, sources):
        self.folder = output / 'native-pack'
        self.folder.mkdir(mode=0o700)
        self.phase = 'source-envelope'
        inputs = dict(zip(IMAGES, sources, strict=True))
        # Reuse the three-member release transport. The publisher retains
        # separate source identities, component pins and operation authority.
        wire, self.envelopes['publication'] = form(self.selection, output, 'I', inputs)
        raw = self._run(output, 'publication', self.selection['image'], wire, batch=True)
        self.images = _release_source_result(raw, inputs)
        if {k: digest(v) for k, v in self.images.items()} != IMAGES:
            raise ValueError('native publication component differs from its reviewed image')
        receipts = {k: {'schema': 'hepta.hia.publication-native-source-member.v1',
                        'input_sha256': digest(inputs[k]), 'produced_sha256': digest(v),
                        'produced_bytes': len(v)}
                    for k, v in self.images.items()}
        proof, code = self.pack(output, inputs['packer'], (self.images['policy'], self.images['sha256']))
        self.phase = 'readback'
        self.capture = (json.dumps(proof, sort_keys=True, indent=2) + '\n').encode()
        self.recheck()
        return self.images, receipts, proof, self.frame, code

    def recheck(self):
        self.check()
        if (os.environ.get('HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST')
                or (self.folder / 'receipt.json').read_bytes() != self.capture):
            raise ValueError('native publisher selection or receipt changed')
        for row in self.commands:
            label = row['label']
            if (digest((self.folder / (label + '.stdin.bin')).read_bytes()) != row['input_sha256']
                    or digest((self.folder / label / 'stdout.bin').read_bytes()) != row['output_sha256']
                    or (self.folder / label / 'stderr.bin').read_bytes()):
                raise ValueError('native publisher evidence changed at ' + label)

    def publish(self, path, code, report, recheck):
        from tools.build_hia_machine_encoding import _publish
        self.phase = 'publication'
        files = {label + '.image.bin': image for label, image in self.images.items()}
        files[path.name] = code
        files['build.json'] = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()

        def verify():
            self.recheck()
            recheck()
            if path.exists() and stat.S_IMODE(path.stat().st_mode) != 0o700:
                raise ValueError('native publisher mode differs')

        _publish(path.parent, files, verify, executable=path.name)

    def failure(self, output, error):
        record = {'schema': 'hepta.hia.publication-native-failure.v1', 'status': 'FAILED',
                  'phase': self.phase, 'error_type': type(error).__name__,
                  'completed_commands': self.commands, 'source_envelopes': self.envelopes}
        with (output / 'failure.json').open('x') as stream:
            json.dump(record, stream, indent=2, sort_keys=True)
            stream.write('\n')
