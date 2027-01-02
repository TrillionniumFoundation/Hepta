"""VM and exact-serialization controls for the continuation headers and transport manifests."""
from importlib import import_module
from hashlib import sha256
import json
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_agent_contract import CONTINUATION_BUILD_FILES
from tools.build_hia_native_continuation import _checked_pack_result, build, pack_input, SCHEMA, INPROCESS_SCHEMA
from tools.generate_hia_continuation_build import OUTPUT, ROOT, generate
from tools.hia_continuation_native_build import PACKED, TAGS, RUNTIME, verify_header, verify_manifest



class ContinuationBuildSourceTests(unittest.TestCase):
    """Reproduce the tracked command before any VM or native build is selected."""

    def test_checked_in_command_matches_current_abi_sources(self):
        from tools.generate_hia_continuation_build import FAMILIES

        paths = [OUTPUT, *(ROOT / ('docs/HIA_' + kind.replace('-', '_').upper() + '_ABI.json')
                           for kind in FAMILIES)]
        captured = {path: path.read_bytes() for path in paths}
        generated = generate()
        self.assertEqual(generated, captured[OUTPUT])
        assemble_program(generated)
        for path, raw in captured.items():
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                self.assertEqual(path.read_bytes(), raw)


class ContinuationBuildTests(unittest.TestCase):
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

    def test_original_family_author_replays_framing_after_all_five_abis(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from pathlib import Path
        import tempfile
        from unittest.mock import patch
        from tools import generate_hia_continuation as author
        from tools import generate_hia_continuation_build as framing
        from tools import refresh_hia_derived as refresh

        commands = tuple(refresh.maintenance_commands())
        labels = [label for label, _ in commands]
        self.assertEqual(labels.count('core:continuation'), 1)
        self.assertEqual(dict(commands)['core:continuation'],
                         ('-m', 'tools.generate_hia_continuation'))
        for family in framing.FAMILIES:
            self.assertLess(labels.index('core:' + family.replace('-', '_')),
                            labels.index('core:continuation'))

        names = ('continuation_policy.hepta', 'continuation_packer.hepta',
                 'continuation_inprocess_packer.hepta', 'continuation_build.hepta')
        expected = {name: (ROOT / 'examples/hia_bootstrap' / name).read_bytes()
                    for name in names}
        inputs = ('tools/hia_continuation_syscalls.S', 'tools/hia_continuation_inprocess.S',
                  *('docs/HIA_' + kind.replace('-', '_').upper() + '_ABI.json'
                    for kind in framing.FAMILIES))
        originals = {name: (ROOT / name).read_bytes() for name in inputs}
        with tempfile.TemporaryDirectory(prefix='hia-continuation-family-author-') as directory:
            root = Path(directory)
            for name, raw in originals.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            output = root / 'examples/hia_bootstrap'
            output.mkdir(parents=True)
            for name in names:
                (output / name).write_bytes(b'stale generated output\n')
            logged = StringIO()
            with patch.object(author, 'ROOT', root), patch.object(framing, 'ROOT', root), \
                    redirect_stdout(logged):
                author.main()
            self.assertEqual([line.split()[0] for line in logged.getvalue().splitlines()],
                             list(names))
            self.assertEqual({path.name: path.read_bytes() for path in output.iterdir()},
                             expected)
            self.assertEqual({name: (root / name).read_bytes() for name in inputs}, originals)

    def test_rebuild_and_header_equivalence_preserve_all_unit_extents(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        self.assertEqual(len(TAGS), 5)
        for kind, tag in TAGS.items():
            with self.subTest(kind=kind):
                module = import_module('hepta.hia_' + kind.replace('-', '_') + '_selection')
                abi = module.checked_abi((ROOT / module.ABI_SOURCE).read_bytes())
                images = [b'a'*17, b'b'*9, *(bytes([i])*n for i, n in enumerate(range(1, len(abi['units'])+1)))]
                request = bytes([tag]) + b''.join(struct.pack('<Q', len(m)) for m in images)
                packet = pack_input(images[0], images[1], images[2:], abi)
                wire = packet[:-sum(map(len, images))]
                self.invoke(request, wire, capacity=len(wire))
                self.invoke(request, capacity=len(wire)-1, code=0xfffffffe)
                verify_header(wire, images, abi)
                for i in range(0, len(wire), 8):
                    with self.assertRaises(ValueError):
                        verify_header(wire[:i] + bytes([wire[i] ^ 1]) + wire[i+1:], images, abi)
                for i in range(1, len(request), 8):
                    for n in (0, (1 << 20) + 1, (1 << 64)-1):
                        self.invoke(request[:i] + struct.pack('<Q', n) + request[i+8:])
                for bad in (b'', request[:-1], request + b'x', b'\xff' + request[1:]):
                    self.invoke(bad)

    def test_independent_canonical_manifest_and_exact_transport(self):
        self.assertEqual(len(PACKED), 6)
        hashes = [bytes((i*17+j) % 256 for j in range(32)) for i in range(12)]
        for kind, transport in PACKED:
            with self.subTest(kind=kind, transport=transport):
                process = transport == 'subprocess'
                tag = 11 if process else TAGS[kind]+5
                request = bytes([tag]) + b''.join(hashes)
                item = {'schema': SCHEMA if process else INPROCESS_SCHEMA, 'kind': kind,
                        'compiler_sha256': hashes[0].hex(), 'image_sha256': hashes[1].hex(),
                        'policy_bundle_sha256': hashes[2].hex(), 'policy_bundle': 'policy/manifest.json',
                        'image_path': 'continuation.native' if process else 'continuation.image.bin',
                        'resource_sha256': {k: hashes[i].hex() for i, k in enumerate(sorted(CONTINUATION_BUILD_FILES), 3)},
                        'runtime_sha256': {k: hashes[i].hex() for i, k in enumerate(sorted(RUNTIME), 7)}}
                wire = (json.dumps(item, sort_keys=True, indent=2) + '\n').encode()
                self.invoke(request, wire, capacity=len(wire))
                self.invoke(request, capacity=len(wire)-1, code=0xfffffffe)
                for bad in (request[:-1], request+b'x', b'\x00'+request[1:]):
                    self.invoke(bad)
                verify_manifest(wire, item)
                for bad in (wire[:-1], wire+b'\n', wire.replace(b'  "schema"', b'    "schema"'),
                            wire.replace(b'": {', b'":{'), wire.replace(b'    "', b'   "', 1),
                            wire.replace(b'  },', b' },'), wire.replace(b'.v1"', b'.v2"'),
                            wire.replace(b'policy/manifest.json', b'../manifest.json'),
                            wire.replace(b'  "kind":', b'  "kind": "other",\n  "kind":')):
                    with self.assertRaises(ValueError):
                        verify_manifest(bad, item)

    def test_bad_transport_and_arguments_precede_input_or_output_access(self):
        for options in (dict(source_builder_manifest='builder'), dict(source_builder_manifest_sha256='a'*64),
                        dict(kind='bad'), dict(kind='core-lowering', in_process=False)):
            with self.assertRaises(ValueError):
                build(None, None, None, **options)

    def test_independent_guard_tail_recheck_with_matching_receipt_digest(self):
        source, image = b'packet', b'packer'
        header = bytearray(176)
        header[:8] = b'HIAINP01'
        struct.pack_into('<2Q', header, 8, 1, 176)
        struct.pack_into('<2Q', header, 96, 177, 177)
        executable = bytes(header) + b'\x01'

        def check(output, transport='inprocess'):
            receipt = dict(status='returned', abi_status=0, result_u64=177, core_u32=177,
                           source_sha256=sha256(source).hexdigest(), input_sha256=sha256(source).hexdigest(),
                           input_bytes=len(source), image_sha256=sha256(image).hexdigest(),
                           output_sha256=sha256(output).hexdigest(), source_unchanged=True,
                           input_pages_read_only=True, buffer_redzones_unchanged=True,
                           output_tail_unchanged=True, forbidden_compiler_modules_loaded=[])
            return _checked_pack_result(receipt, output, image=image, source=source,
                                        capacity=len(output), transport=transport)

        self.assertEqual(check(executable), executable)
        good = executable + b'\xa5'*33
        self.assertEqual(check(good), executable)
        for offset in (177, 191, 209):
            for transport in ('subprocess', 'inprocess'):
                with self.assertRaisesRegex(ValueError, 'output tail changed'):
                    check(good[:offset] + b'\x00' + good[offset+1:], transport)
