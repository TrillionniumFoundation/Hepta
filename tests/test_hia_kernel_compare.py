"""Real compiler/loaded-byte controls for the added comparison components.

These tests produce no performance conclusion and never substitute for v7 or
the full 139-scenario campaign. A supplied output directory preserves every
compiler stream, binary and ISA closure, including failed controls.
"""
from __future__ import annotations

import ctypes
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import benchmark_hia_kernel_compare as runner
from tools import read_hia_kernel_compare as reader
from tools.hia_kernel_compare_loaded import Image, ELF, canonical, isa_closure, pin, recheck_slots, maps


class InventoryControls(unittest.TestCase):
    def test_complete_original_and_added_denominators(self):
        protocol = runner.read_protocol()
        self.assertEqual(len(runner.scenarios()), 139)
        cells = sum(len(runner.arms_for(s['mode'])) for s in runner.scenarios())
        self.assertEqual((cells, cells * 21), (1800, 37800))
        self.assertEqual((protocol['total_cases'], protocol['total_samples']), (4081, 85701))

    def test_every_arm_every_batch_is_retained_without_selection(self):
        for index, scenario in enumerate(runner.scenarios()):
            orders = runner.batch_orders(index, scenario['mode'])
            self.assertEqual(len(orders), 24)
            for order in orders:
                self.assertEqual(set(order), set(runner.arms_for(scenario['mode'])))
                self.assertEqual(len(order), len(set(order)))
            self.assertGreater(len({tuple(order) for order in orders}), 1)

    def test_actual_layout_rejects_shifted_boolean_and_swapped_addresses(self):
        scenario = dict(mode='copy', length=17, gap=131136, address_order='src-high')
        layout = dict(arena_base=0x100000, source_base=0x100000 + 4096 + 131136,
                      destination_base=0x100000 + 4096, gap=131136, length=17, cpu=0,
                      arena_bytes=262144, page_bytes=4096, arena_before_business_dlopen=True)
        runner.validate_layout(layout, scenario, 0)
        for name, value in (('arena_base', layout['arena_base'] + 64), ('cpu', False),
                            ('source_base', layout['destination_base']), ('gap', 131072),
                            ('arena_before_business_dlopen', False)):
            with self.subTest(field=name), self.assertRaises(ValueError):
                runner.validate_layout(dict(layout, **{name: value}), scenario, 0)

    def test_elf_observer_rejects_bad_identity_truncation_and_writable_text(self):
        for raw in (b'', b'\x7fELF' + b'\0' * 100):
            with self.assertRaises(ValueError):
                ELF(raw)

    def test_reader_accepts_actual_eight_word_worker_shape_and_refuses_missing_or_extra_arguments(self):
        script = ROOT / 'tools/benchmark_hia_kernel_compare.py'
        config, output = Path('/owned/scenario-000.json'), Path('/owned/scenario-000')
        good = [sys.executable, '-I', '-B', str(script), '--worker', str(config), '--output', str(output)]
        reader.check_worker_command(good, sys.executable, script, config, output)
        for bad in (good[:-1], good + ['--resume'], good[:4] + good[5:],
                    [sys.executable, '-I', '-B', '/other/script.py', *good[4:]]):
            with self.subTest(argv=bad), self.assertRaises(ValueError):
                reader.check_worker_command(bad, sys.executable, script, config, output)

    def test_reader_rejects_duplicate_fields_nonfinite_values_and_incomplete_source_inventory(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}'):
            with self.assertRaises(ValueError):
                reader.strict_json(raw)
        self.assertEqual(reader.SOURCE_PATHS, runner.SOURCE_PATHS)
        self.assertEqual(set(runner.read_protocol()['source_sha256']), reader.SOURCE_PATHS)


class ActualNativeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sys.platform != 'linux':
            raise unittest.SkipTest('actual Linux loaded-file controls required')
        required = ('gcc', 'g++', 'clang++', 'rustc')
        if any(shutil.which(x) is None for x in required):
            raise unittest.SkipTest('all four actual release toolchains required')
        cls.previous_affinity = os.sched_getaffinity(0)
        os.sched_setaffinity(0, {min(cls.previous_affinity)})
        cls.addClassCleanup(os.sched_setaffinity, 0, cls.previous_affinity)
        supplied = os.environ.get('HIA_COMPARE_CONTROLS_DIR')
        if supplied:
            cls.output = Path(supplied)
            cls.output.mkdir(exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix='hia-compare-component-controls-')
            cls.addClassCleanup(temporary.cleanup)
            cls.output = Path(temporary.name)
        protocol = runner.read_protocol()
        source = ROOT / 'benchmarks/hia_verified_kernels'
        commands = [
            ['gcc', *protocol['driver_flags'], str(source / 'driver_compare.c'), '-o', str(cls.output / 'driver.so')],
            ['g++', *protocol['cpp_flags'], str(source / 'reference_cpp.cpp'), '-o', str(cls.output / 'cpp-gcc.so')],
            ['clang++', *protocol['cpp_flags'], str(source / 'reference_cpp.cpp'), '-o', str(cls.output / 'cpp-clang.so')],
            ['gcc', '-O3', '-march=native', '-fPIC', '-shared', str(source / 'reference.c'), '-o', str(cls.output / 'c.so')],
            ['rustc', '--crate-type', 'cdylib', '--edition=2021', '-C', 'opt-level=3', '-C', 'target-cpu=native',
             '-C', 'panic=abort', str(source / 'reference.rs'), '-o', str(cls.output / 'rust.so')],
        ]
        for index, command in enumerate(commands):
            actual = subprocess.run(command, capture_output=True, timeout=120, cwd=ROOT)
            (cls.output / ('build-%d.stdout' % index)).write_bytes(actual.stdout)
            (cls.output / ('build-%d.stderr' % index)).write_bytes(actual.stderr)
            if actual.returncode:
                raise RuntimeError('actual component build failed: ' + repr(command) + ': ' + actual.stderr.decode())
        (cls.output / 'COMMANDS.json').write_bytes(canonical(commands))
        cls.images, cls.dependencies = [], []
        cls.addClassCleanup(lambda: [image.close() for image in [*cls.images, *cls.dependencies]])
        cls.references = {}
        for name in ('cpp-gcc', 'cpp-clang', 'c', 'rust'):
            path = cls.output / (name + '.so')
            image = Image(path, ['reference_madd', 'reference_sum', 'reference_zero', 'reference_copy'], pin(path.read_bytes()))
            cls.images.append(image)
            cls.references[name] = image
            for kind in ('sum', 'zero'):
                function = image.functions['reference_' + kind]
                function.argtypes, function.restype = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64], ctypes.c_uint64
            function = image.functions['reference_copy']
            function.argtypes, function.restype = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_void_p,
                                                    ctypes.c_uint64, ctypes.c_uint64], ctypes.c_uint64
            function = image.functions['reference_madd']
            function.argtypes, function.restype = [ctypes.c_uint64] * 3, ctypes.c_uint64
        path = cls.output / 'driver.so'
        cls.driver = Image(path, ['hia_compare_create', 'hia_compare_layout', 'hia_compare_batch',
                                  'hia_compare_destroy'], pin(path.read_bytes()))
        cls.images.append(cls.driver)

    def test_both_real_cpp_compilers_cover_all_original_lengths_offsets_and_bytes(self):
        for name in ('cpp-gcc', 'cpp-clang'):
            functions = self.references[name].functions
            for length in runner.v7.LENGTHS:
                source = (ctypes.c_uint8 * (length + 32))(*((i * 73 + 191) & 255 for i in range(length + 32)))
                destination = (ctypes.c_uint8 * (length + 32))()
                zeros = (ctypes.c_uint8 * (length + 32))()
                for offset in range(1, 17):
                    pointer = ctypes.addressof(source) + offset
                    self.assertEqual(functions['reference_sum'](pointer, length, length), sum(source[offset:offset + length]))
                    self.assertEqual(functions['reference_zero'](ctypes.addressof(zeros) + offset, length, length), 1)
                    ctypes.memset(destination, 0xa5, len(destination))
                    self.assertEqual(functions['reference_copy'](ctypes.addressof(destination) + offset, length,
                                                                  pointer, length, length), length)
                    self.assertEqual(bytes(destination[offset:offset + length]), bytes(source[offset:offset + length]))
                    self.assertEqual(bytes(destination[:offset]), b'\xa5' * offset)
                    self.assertEqual(bytes(destination[offset + length:]), b'\xa5' * (32 - offset))
                if length:
                    for position in (0, length // 2, length - 1):
                        zeros[position] = 255
                        self.assertEqual(functions['reference_zero'](ctypes.addressof(zeros), length, length), 0)
                        zeros[position] = 0
                self.assertEqual(functions['reference_sum'](None, 0, 0), 0)
                self.assertEqual(functions['reference_zero'](None, 0, 0), 1)
                self.assertEqual(functions['reference_copy'](None, 0, None, 0, 0), 0)

    def test_wrapping_u64_scalar_edges_are_equal_for_all_real_references(self):
        inputs = ((0, 0, 0), ((1 << 64) - 1, (1 << 64) - 1, (1 << 64) - 1),
                  (1 << 63, 2, 17), (0xdeadbeef12345678, 0x9e3779b97f4a7c15, 257))
        for image in self.references.values():
            for a, b, c in inputs:
                self.assertEqual(image.functions['reference_madd'](a, b, c), (a * b + c) & ((1 << 64) - 1))

    def test_actual_same_arena_driver_reuses_exact_addresses_and_retains_canaries(self):
        create, layout, batch, destroy = (self.driver.functions[n] for n in
            ('hia_compare_create', 'hia_compare_layout', 'hia_compare_batch', 'hia_compare_destroy'))
        create.argtypes, create.restype = [ctypes.c_uint, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint], ctypes.c_void_p
        layout.argtypes, layout.restype = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint64), ctypes.c_uint64], ctypes.c_int
        batch.argtypes, batch.restype = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint64, ctypes.POINTER(runner.Sample)], ctypes.c_int
        destroy.argtypes, destroy.restype = [ctypes.c_void_p], None
        for mode in ('sum', 'zero', 'copy'):
            layouts = [(131072, 0), (131072, 1), (131136, 0), (131136, 1)] if mode == 'copy' else [(131072, 0)]
            for gap, high in layouts:
                opaque = create(runner.MODES[mode], 257, gap, high)
                self.assertTrue(opaque)
                try:
                    numbers = (ctypes.c_uint64 * 5)()
                    self.assertEqual(layout(opaque, numbers, 5), 0)
                    addresses = tuple(numbers)
                    for image in self.references.values():
                        sample = runner.Sample()
                        self.assertEqual(batch(opaque, ctypes.cast(image.functions['reference_' + mode], ctypes.c_void_p),
                                               16, ctypes.byref(sample)), 0)
                        self.assertEqual((sample.source_base, sample.destination_base), addresses[1:3])
                        self.assertEqual(layout(opaque, numbers, 5), 0)
                        self.assertEqual(tuple(numbers), addresses)
                finally:
                    destroy(opaque)

    def test_real_isa_closures_include_actual_ifunc_and_match_every_loaded_rx_byte(self):
        summaries = []
        for name, image in self.references.items():
            for symbol in ('reference_madd', 'reference_sum', 'reference_zero', 'reference_copy'):
                closure, slots = isa_closure(image, symbol, self.dependencies)
                (self.output / (name + '-' + symbol + '.isa.json')).write_bytes(canonical(closure))
                self.assertGreater(closure['instruction_count'], 0)
                self.assertFalse(closure['unresolved'], repr(closure['unresolved']))
                self.assertTrue(closure['same_ceiling_qualified'], repr(closure['outside_ceiling']))
                files = {x.identity['sha256']: x.raw for x in [*self.images, *self.dependencies]}
                self.assertTrue(reader.audit_isa_closure(closure, symbol, image.identity, files))
                reader.check_loaded_observation(image.before, image.raw, list(image.functions))
                recheck_slots(slots)
                self.assertEqual(image.observe(), image.before)
                summaries.append({k: value for k, value in closure.items() if k != 'instructions'})
        for dependency in self.dependencies:
            self.assertEqual(dependency.observe(), dependency.before)
            reader.check_loaded_observation(dependency.before, dependency.raw)
        self.assertTrue(any(row['imported_implementations'] for row in summaries), 'actual memcpy/memmove must not disappear from the audit')
        (self.output / 'ISA-SUMMARIES.json').write_bytes(canonical(summaries))

    def test_reader_rebuilds_cfg_and_refuses_omission_changed_bytes_and_forged_fatal_bindings(self):
        image = self.references['cpp-gcc']
        closure, _ = isa_closure(image, 'reference_copy', self.dependencies)
        files = {x.identity['sha256']: x.raw for x in [*self.images, *self.dependencies]}
        self.assertTrue(reader.audit_isa_closure(closure, 'reference_copy', image.identity, files))
        self.assertTrue(closure['fatal_imported_implementations'])
        changes = []
        value = deepcopy(closure); value['instructions'].pop(); value['instruction_count'] -= 1; changes.append(value)
        value = deepcopy(closure); value['instructions'][0]['bytes_hex'] = '90'; changes.append(value)
        value = deepcopy(closure); value['features'] = []; changes.append(value)
        value = deepcopy(closure); value['fatal_imported_implementations'] = []; changes.append(value)
        value = deepcopy(closure); value['fatal_imported_implementations'][0]['same_process_dlsym_equal'] = False; changes.append(value)
        value = deepcopy(closure); value['fatal_imported_implementations'][0]['callee_vaddr'] += 1; changes.append(value)
        value = deepcopy(closure); value['whole_language_semantics_proved'] = True; changes.append(value)
        for index, value in enumerate(changes):
            with self.subTest(control=index), self.assertRaises(ValueError):
                reader.audit_isa_closure(value, 'reference_copy', image.identity, files)
        observed = deepcopy(image.before)
        observed['executable_segments'][0]['ranges'][0]['start_offset'] = 1
        with self.assertRaises(ValueError):
            reader.check_loaded_observation(observed, image.raw, list(image.functions))
        observed = deepcopy(image.before); observed['entry_mapping']['seals'] = 0
        with self.assertRaises(ValueError):
            reader.check_loaded_observation(observed, image.raw, list(image.functions))

    def test_actual_cpu_reader_refuses_empty_duplicate_and_other_core_observations(self):
        from hepta.hia_verified_cpu import require_host_isa
        observed = require_host_isa(['avx512f', 'avx512bw', 'avx512dq', 'avx512vl'], 0xe6)
        affinity = sorted(os.sched_getaffinity(0))
        reader.check_cpu_observation(observed, affinity, ROOT)
        (self.output / 'CPU-OBSERVATION.json').write_bytes(canonical(observed))
        changes = []
        value = deepcopy(observed); value['cpus'] = []; changes.append(value)
        value = deepcopy(observed); value['cpus'] *= 2; changes.append(value)
        value = deepcopy(observed); value['cpus'][0]['cpu'] += 1; changes.append(value)
        value = deepcopy(observed); value['cpus'][0]['cpu'] = False; changes.append(value)
        value = deepcopy(observed); value['common_xcr0'] = 0; changes.append(value)
        for index, value in enumerate(changes):
            with self.subTest(control=index), self.assertRaises(ValueError):
                reader.check_cpu_observation(value, affinity, ROOT)

    def test_actual_fatal_got_rebinding_refuses_noreturn_claim_without_executing_modified_code(self):
        import struct
        raw = bytearray(self.references['cpp-gcc'].raw)
        elf = ELF(bytes(raw))
        slots = [slot for slot, row in elf.relocations.items() if row['name'] == 'abort' and not row['section']]
        self.assertEqual(len(slots), 1)
        symbol = elf.export('reference_madd'); offset, _ = elf.executable_offset(symbol['value'])
        # A standalone call through the existing real abort import, then ret.
        # Neither the valid nor rebound version of this entry is executed.
        replacement = b'\xff\x15' + struct.pack('<i', slots[0] - symbol['value'] - 6) + b'\xc3'
        self.assertGreaterEqual(symbol['size'], len(replacement))
        raw[offset:offset + len(replacement)] = replacement
        path = self.output / 'fatal-got-control.so'; path.write_bytes(raw)
        image = Image(path, ['reference_madd'], pin(bytes(raw))); self.images.append(image)
        before, _ = isa_closure(image, 'reference_madd', self.dependencies)
        self.assertTrue(before['same_ceiling_qualified'])
        self.assertTrue(before['fatal_imported_implementations'])
        address = image.bias + slots[0]
        original = ctypes.string_at(address, 8)
        matches = [row for row in maps() if row['low'] <= address < row['high']]
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]['inode'], os.fstat(image.fd).st_ino)
        permissions = matches[0]['permissions']; self.assertEqual(permissions[3], 'p')
        protection = (1 if permissions[0] == 'r' else 0) | (2 if permissions[1] == 'w' else 0) | (4 if permissions[2] == 'x' else 0)
        self.assertFalse(protection & 4)
        protect = ctypes.CDLL(None, use_errno=True).mprotect
        protect.argtypes, protect.restype = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int], ctypes.c_int
        page = address & ~4095
        try:
            self.assertEqual(protect(page, 4096, protection | 2), 0)
            ctypes.memmove(address, (image.bias + symbol['value']).to_bytes(8, 'little'), 8)
            self.assertEqual(protect(page, 4096, protection), 0)
            rebound, _ = isa_closure(image, 'reference_madd', self.dependencies)
            self.assertFalse(rebound['same_ceiling_qualified'])
            self.assertEqual(rebound['fatal_imported_implementations'], [])
            self.assertEqual([row['reason'] for row in rebound['unresolved']], ['unbound actual fatal import'])
            files = {x.identity['sha256']: x.raw for x in [*self.images, *self.dependencies]}
            self.assertFalse(reader.audit_isa_closure(rebound, 'reference_madd', image.identity, files))
            forged = deepcopy(rebound); forged['same_ceiling_qualified'] = True
            with self.assertRaises(ValueError):
                reader.audit_isa_closure(forged, 'reference_madd', image.identity, files)
            (self.output / 'fatal-got-before.isa.json').write_bytes(canonical(before))
            (self.output / 'fatal-got-rebound.isa.json').write_bytes(canonical(rebound))
        finally:
            self.assertEqual(protect(page, 4096, protection | 2), 0)
            ctypes.memmove(address, original, 8)
            self.assertEqual(protect(page, 4096, protection), 0)
        restored, _ = isa_closure(image, 'reference_madd', self.dependencies)
        self.assertEqual(restored, before)
        self.assertEqual(image.observe(), image.before)

    def test_loaded_file_pin_mismatch_rejects_before_new_image_loading(self):
        path = self.output / 'cpp-gcc.so'
        with self.assertRaisesRegex(ValueError, 'same-build'):
            Image(path, ['reference_sum'], {'bytes': path.stat().st_size, 'sha256': '0' * 64})

    def test_final_elf_observer_rejects_actual_writable_executable_header(self):
        raw = bytearray((self.output / 'cpp-gcc.so').read_bytes())
        import struct
        offset, entry_size, count = struct.unpack_from('<Q', raw, 32)[0], struct.unpack_from('<H', raw, 54)[0], struct.unpack_from('<H', raw, 56)[0]
        for index in range(count):
            at = offset + entry_size * index
            typ, flags = struct.unpack_from('<II', raw, at)
            if typ == 1 and flags == 5:
                struct.pack_into('<I', raw, at + 4, 7)
                break
        else:
            self.fail('actual executable load absent')
        with self.assertRaisesRegex(ValueError, 'writable executable'):
            ELF(bytes(raw))

    def test_outside_ceiling_instruction_refuses_isa_claim_without_native_execution(self):
        raw = bytearray((self.output / 'cpp-gcc.so').read_bytes())
        elf = ELF(bytes(raw))
        symbol = elf.export('reference_madd')
        offset, _ = elf.executable_offset(symbol['value'])
        # vpdpbusd zmm0,zmm0,zmm1; ret. AVX512_VNNI is beyond x86-64-v4.
        # This test only decodes the loaded entry; it never calls this function.
        replacement = bytes.fromhex('62f27d4850c1c3')
        self.assertGreaterEqual(symbol['size'], len(replacement))
        raw[offset:offset + len(replacement)] = replacement
        path = self.output / 'outside-ceiling-control.so'
        path.write_bytes(raw)
        image = Image(path, ['reference_madd'], pin(bytes(raw)))
        self.images.append(image)
        closure, _ = isa_closure(image, 'reference_madd', self.dependencies)
        self.assertFalse(closure['same_ceiling_qualified'])
        self.assertTrue(closure['outside_ceiling'])
        self.assertEqual(closure['unresolved'], [])
        (self.output / 'outside-ceiling-control.isa.json').write_bytes(canonical(closure))

    def test_private_live_rx_change_is_detected_with_unchanged_sealed_file(self):
        path = self.output / 'cpp-gcc.so'
        image = Image(path, ['reference_madd'], pin(path.read_bytes()))
        self.images.append(image)
        address = ctypes.cast(image.functions['reference_madd'], ctypes.c_void_p).value
        original = ctypes.string_at(address, 1)
        page = address & ~4095
        protect = ctypes.CDLL(None, use_errno=True).mprotect
        protect.argtypes, protect.restype = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int], ctypes.c_int
        try:
            self.assertEqual(protect(page, 4096, 3), 0)
            ctypes.memmove(address, bytes([original[0] ^ 1]), 1)
            self.assertEqual(protect(page, 4096, 5), 0)
            with self.assertRaisesRegex(ValueError, 'whole RX bytes differ'):
                image.observe()
        finally:
            self.assertEqual(protect(page, 4096, 3), 0)
            ctypes.memmove(address, original, 1)
            self.assertEqual(protect(page, 4096, 5), 0)
        self.assertEqual(image.observe(), image.before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
