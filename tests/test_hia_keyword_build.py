"""VM and artifact identity controls for the selected native keyword compiler delivery."""
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_selfhost_keyword_bundle import build, frame
from tools.generate_hia_keyword_build import OUTPUT, PACKER, ROOT, SOURCE_PATHS, generate
from tools.hia_keyword_native_build import verify_frame, verify_standalone, OUTPUTS


class KeywordBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(OUTPUT.read_bytes())

    def invoke(self, request, expected=None, *, capacity=2048, code=0xffffffff):
        untouched = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(request)), _Owner(-2, bytearray(untouched)),
                  _Owner(-3, bytearray(b'\xa5' * 8))]
        vm = _Machine(self.program, 2_000_000, 64 << 20, None, 128)
        count, = vm.invoke(self.program.as_dict()['functions'][0],
                           [_View(owner, i != 0) for i, owner in enumerate(owners)])
        self.assertEqual(owners[0].data, request)
        self.assertEqual(count, code if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + untouched[len(value):])

    def test_exact_frame_and_unchanged_delivery_limits(self):
        self.assertEqual(generate(), (OUTPUT.read_bytes(), PACKER.read_bytes()))
        initializer, semantic = b'\x00\xff', b'\xaf\xbe\xcc'
        body = initializer + semantic
        for profile, (tag, *_) in OUTPUTS.items():
            request = bytes([tag]) + len(initializer).to_bytes(8, 'little') + body
            expected = frame(initializer, semantic, output_format=profile)
            verify_frame(expected, profile, initializer, semantic)
            self.invoke(request, expected, capacity=len(expected))
            self.invoke(request, capacity=len(expected)-1, code=0xfffffffe)
            for n in (0, len(body), len(body)+1, (1 << 64)-1):
                self.invoke(request[:1] + n.to_bytes(8, 'little') + body)
            for wire in (b'', request[:10], b'\xff' + request[1:]):
                self.invoke(wire)
            for at in range(len(expected)):
                with self.assertRaises(ValueError):
                    verify_frame(expected[:at] + bytes([expected[at]^1]) + expected[at+1:],
                                 profile, initializer, semantic)

    def test_standalone_packer_uses_the_original_body(self):
        original = (ROOT / SOURCE_PATHS['packer']).read_bytes()
        cli = PACKER.read_bytes()
        verify_standalone(cli, original)
        for bad in (cli[:-1], cli+b'\n', original, cli.replace(b'program.v9', b'program.v8')):
            with self.assertRaises(ValueError):
                verify_standalone(bad, original)

    def test_paired_options_precede_input_or_output_access(self):
        for kwargs in (dict(source_builder_manifest='builder'), dict(source_builder_manifest_sha256='a'*64)):
            with self.assertRaises(ValueError):
                build(None, None, None, **kwargs)
