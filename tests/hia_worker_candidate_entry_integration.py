"""Explicit native entry controls with real role files and synthetic envelopes.

Requires HIA_CANDIDATE_ENTRY_COMPONENTS and HIA_CANDIDATE_ENTRY_STORE.
This component campaign does not qualify an installed Agent lifecycle.
"""
import ctypes
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_worker_candidate_flow as author
from tools.generate_hia_readonly_worker_capsule import CANDIDATE_ROLES

ROOT = Path(__file__).resolve().parents[1]
START, ROW, COUNT, BAD = 376, 40, 42, 0xfffffffd
ELF = int.from_bytes(b'\x7fELF', 'little')
JSON_HEAD = int.from_bytes(b'{"co', 'little')


def change(raw, offset, value):
    result = bytearray(raw)
    struct.pack_into('<Q', result, offset, value)
    return bytes(result)


class CandidateEntryIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = Path(os.environ['HIA_CANDIDATE_ENTRY_COMPONENTS'])
        captured = manifest.read_bytes()
        record = json.loads(captured)
        assert record['schema'] == 'hepta.hia.candidate-entry-components.v1'
        assert record['whole_native_delivery_qualified'] is False
        assert record['installed_agent_lifecycle_qualified'] is False
        cls.images = {}
        for label in ('original', 'candidate'):
            item = record['images'][label]
            raw = Path(item['path']).read_bytes()
            assert len(raw) == item['bytes'] and sha256(raw).hexdigest() == item['sha256']
            cls.images[label] = NativeHiaJsonImage(raw, item['sha256'])
        cls.source = (ROOT / author.SOURCE).read_bytes()
        assert sha256(cls.source).hexdigest() == record['source_sha256']['candidate']
        cls.checked = assemble_program(cls.source)
        store = Path(os.environ['HIA_CANDIDATE_ENTRY_STORE']).resolve(strict=True)
        assert len(CANDIDATE_ROLES) == COUNT
        assert tuple(CANDIDATE_ROLES[i] for i in (39, 40)) == (
            'hia-typed-workspace.json', 'hia-typed-workspace-nominal.json')
        cls.files, cls.roles, descriptors = {}, [], {}

        def sealed(raw):
            fd = os.memfd_create('candidate-entry-fixture', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
            cls.addClassCleanup(os.close, fd)
            at = 0
            while at < len(raw):
                at += os.write(fd, raw[at:])
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, 15)
            return fd

        # This header only tests the entry ABI. It is not a release receipt.
        dossier = bytearray(315)
        struct.pack_into('<7Q', dossier, 0, int.from_bytes(b'HIARWD01', 'little'), 0, 1, 1, 1, 1, 0)
        dossier[56:312], dossier[312:] = b'a' * 256, b'abc'
        dossier_fd, metadata_fd = sealed(dossier), sealed(bytes(224))
        packet = bytearray(START + COUNT * ROW)
        struct.pack_into('<8Q', packet, 0, int.from_bytes(b'HIADRI01', 'little'),
                         128, 315, 224, dossier_fd, metadata_fd, 15, 15)
        packet[64:376] = dossier[:312]
        for index, name in enumerate(CANDIDATE_ROLES):
            path = store / name
            before = path.lstat()
            assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            raw = path.read_bytes()
            after = path.lstat()
            assert (before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) == (
                after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
            cls.files[name] = (path, sha256(raw).hexdigest())
            if name not in descriptors:
                descriptors[name] = sealed(raw)
            fd = descriptors[name]
            found = os.fstat(fd)
            row = (fd, fcntl.fcntl(fd, fcntl.F_GET_SEALS), stat.S_IFMT(found.st_mode),
                   found.st_size, int.from_bytes(os.pread(fd, 4, 0), 'little'))
            struct.pack_into('<5Q', packet, START + index * ROW, *row)
            cls.roles.append({'index': index, 'name': name, 'bytes': len(raw),
                              'sha256': sha256(raw).hexdigest(), 'observation': row})
        cls.packet = bytes(packet)
        assert manifest.read_bytes() == captured
        (manifest.parent / 'role-observations.json').write_text(json.dumps({
            'scope': 'real role files and synthetic component request/dossier envelope',
            'roles': cls.roles, 'entry_packet_sha256': sha256(cls.packet).hexdigest(),
            'whole_native_delivery_qualified': False, 'installed_agent_lifecycle_qualified': False},
            indent=2) + '\n')

    @classmethod
    def tearDownClass(cls):
        assert (ROOT / author.SOURCE).read_bytes() == cls.source
        for path, pin in cls.files.values():
            assert sha256(path.read_bytes()).hexdigest() == pin

    def invoke(self, raw, *, image='candidate', refused=False):
        source = ctypes.create_string_buffer(raw, len(raw) + 32)
        output = ctypes.create_string_buffer(b'\xa5' * 2080, 2080)
        work = ctypes.create_string_buffer(bytes(4096) + b'\x5a' * 32, 4128)
        before = bytes(source)
        result = self.images[image]._entry(source, len(raw), output, 2048, work, 4096)
        self.assertEqual(bytes(source), before)
        self.assertEqual(bytes(output)[2048:], b'\xa5' * 32)
        self.assertEqual(bytes(work)[4096:], b'\x5a' * 32)
        if refused:
            self.assertEqual(result, BAD)
            self.assertEqual(bytes(output), b'\xa5' * 2080)
            self.assertEqual(bytes(work)[:4096], bytes(4096))
        else:
            self.assertEqual(result, 512)
            self.assertEqual(bytes(output)[:8], b'HIADFC01')
            self.assertEqual(struct.unpack_from('<2Q', output, 8), (1, 4))
            self.assertEqual(bytes(output)[512:2048], b'\xa5' * 1536)
        return result, bytes(output)[:2048], bytes(work)[:4096]

    def test_original_refusal_and_actual_release_role_entry(self):
        self.assertEqual([r['index'] for r in self.roles if r['observation'][4] != ELF], [39, 40])
        self.assertTrue(all(self.roles[i]['observation'][4] == JSON_HEAD for i in (39, 40)))
        self.invoke(self.packet, image='original', refused=True)
        self.invoke(self.packet)

    def test_physical_hia_and_complete_native_vm_result(self):
        self.assertEqual(self.source, render_assembly(document(author.program(), author.SOURCE.stem)).encode())
        roots = [_Owner(-1, bytearray(self.packet)), _Owner(-2, bytearray(b'\xa5' * 2048)),
                 _Owner(-3, bytearray(4096))]
        machine = _Machine(self.checked, 50000000, 64 << 20, None, 256)
        result = machine.invoke(self.checked.as_dict()['functions'][0],
                                [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)])[0]
        self.assertEqual(bytes(roots[0].data), self.packet)
        self.assertEqual(self.invoke(self.packet), (result, bytes(roots[1].data), bytes(roots[2].data)))

    def test_only_two_declared_data_slots_accept_json_and_neither_accepts_elf(self):
        for index in range(COUNT):
            magic = ELF if index in (39, 40) else JSON_HEAD
            self.invoke(change(self.packet, START + index * ROW + 32, magic), refused=True)
        for index in (39, 40):
            for magic in (0, int.from_bytes(b'{"xx', 'little'), ELF):
                self.invoke(change(self.packet, START + index * ROW + 32, magic), refused=True)

    def test_original_executable_bounds_and_distinct_manifest_ceilings(self):
        for index in range(COUNT):
            limit = 131072 if index == 39 else 32768 if index == 40 else 16777216
            for size in (0, 63, limit + 1, (1 << 64) - 1):
                self.invoke(change(self.packet, START + index * ROW + 24, size), refused=True)
            for size in (64, limit):
                self.invoke(change(self.packet, START + index * ROW + 24, size))

    def test_all_role_seals_regular_file_and_descriptor_domain_remain_required(self):
        for index in range(COUNT):
            start = START + index * ROW
            for offset, value in ((0, 0), (0, 2), (0, 2147483648), (8, 0), (8, 14),
                                  (16, stat.S_IFDIR), (16, 0)):
                self.invoke(change(self.packet, start + offset, value), refused=True)
            for fd in struct.unpack_from('<2Q', self.packet, 32):
                self.invoke(change(self.packet, start, fd), refused=True)

    def test_only_exact_shared_context_descriptor_is_admitted(self):
        first = struct.unpack_from('<Q', self.packet, START)[0]
        context = struct.unpack_from('<Q', self.packet, START + 14 * ROW)[0]
        self.assertEqual(struct.unpack_from('<Q', self.packet, START + 33 * ROW)[0], context)
        for index in range(1, COUNT):
            self.invoke(change(self.packet, START + index * ROW, first), refused=True)
        self.invoke(change(self.packet, START + 33 * ROW, 2147483647), refused=True)

    def test_entry_extent_request_and_dossier_custody_remain_required(self):
        for raw in (self.packet[:-1], self.packet + b'\0', b''):
            self.invoke(raw, refused=True)
        for offset, value in ((0, 0), (8, 1), (8, 8388609), (16, 311), (24, 223),
                              (24, 32769), (48, 14), (56, 14), (64, 0), (112, 1)):
            self.invoke(change(self.packet, offset, value), refused=True)
        altered = bytearray(self.packet); altered[120] = ord('g')
        self.invoke(bytes(altered), refused=True)

    def test_unrecognized_descriptor_predecessor_is_not_rewritten(self):
        with self.assertRaisesRegex(ValueError, 'predecessor differs'):
            author.candidate_descriptors('def trusted_descriptors():\n    return True\n')


if __name__ == '__main__':
    unittest.main()
