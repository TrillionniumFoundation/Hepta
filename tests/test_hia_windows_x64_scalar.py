"""Bounded Win64 source controls and an explicit Linux Microsoft-ABI observer.

The Linux observer checks real instructions with GCC's ms_abi call convention
and an independent register sentinel wrapper. Only the dedicated Windows job
can observe PE loading and Windows virtual unwind; these tests do not grant it.
"""
from copy import deepcopy
import os
import json
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_machine_x64_coff import WindowsScalarObjectRejected, scalar_unwind_info, write_scalar_coff
from hepta.hia_program import HIAProgramRejected, execute_program, verify_program
from hepta.hia_windows_x64_scalar import (
    PROFILE, TARGET, WindowsX64ScalarRejected, emit_windows_x64_scalar_object,
    windows_x64_scalar_object_profile,
)
from hepta.hia_windows_x64_scalar_verify import WindowsX64VerificationRejected
from hepta.object_symbols import inspect_object_symbols
from tests.test_hia_arm64_scalar import scalar_document
from tools.qualify_hia_windows_x64_scalar import coff_sections, fixtures, run_observer


class WindowsX64ScalarTests(unittest.TestCase):
    def setUp(self):
        environment = patch.dict(os.environ, {k: v for k, v in os.environ.items()
            if not (k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST"))}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    @unittest.skipUnless(shutil.which("gcc"), "GCC is required for the portable C guard control")
    def test_actual_windows_mapping_guard_requires_the_complete_text_span(self):
        # Compile the production C condition itself. Mocked VirtualQuery records
        # check only this range predicate, not an actual Windows loader or page
        # permission observation. The real Windows gate remains separate.
        source = (Path(__file__).resolve().parents[1] / "tools/hia_windows_x64_observer.c").read_text()
        start = source.index("    if (!VirtualQuery(")
        stop = source.index("\n}", start)
        guard = source[start:stop]
        harness = r'''
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#define MEM_COMMIT 0x1000
#define MEM_IMAGE 0x1000000
#define PAGE_EXECUTE_READ 0x20
typedef struct {
    void *BaseAddress;
    size_t RegionSize;
    unsigned State, Type, Protect;
} MEMORY_BASIC_INFORMATION;
struct Fixture { void *entry; size_t length; const char *name; };
static MEMORY_BASIC_INFORMATION selected;
static int query_ok, rejected;
static size_t VirtualQuery(const void *entry, MEMORY_BASIC_INFORMATION *memory, size_t bytes) {
    (void)entry;
    if (!query_ok || bytes != sizeof(*memory)) return 0;
    *memory = selected;
    return sizeof(*memory);
}
static void fail(const char *reason, const char *name) {
    (void)reason; (void)name; rejected = 1;
}
static int check(uintptr_t base, size_t extent, uintptr_t entry, size_t length, unsigned defect) {
    struct Fixture value = {(void *)entry, length, "range-control"};
    const struct Fixture *f = &value;
    MEMORY_BASIC_INFORMATION memory;
    selected.BaseAddress = (void *)base; selected.RegionSize = extent;
    selected.State = defect == 1 ? 0 : MEM_COMMIT;
    selected.Type = defect == 2 ? 0 : MEM_IMAGE;
    selected.Protect = defect == 3 ? 4 : PAGE_EXECUTE_READ;
    query_ok = defect != 4; rejected = 0;
''' + guard + r'''
    return !rejected;
}
int main(void) {
    const struct {
        uintptr_t base; size_t extent; uintptr_t entry; size_t length; int accepted;
    } rows[] = {
        {0x1000, 0x1000, 0x1000, 0x1000, 1},
        {0x1000, 0x1000, 0x1800, 0x800, 1},
        {0x1000, 0x1000, 0x1800, 0x801, 0},
        {0x1000, 0x1000, 0x0fff, 1, 0},
        {0x1000, 0x1000, 0x2000, 1, 0},
        {0x1000, 0x1000, 0x2001, 1, 0},
        {0x1000, 0x1000, 0x1800, SIZE_MAX, 0},
        {0x1000, 0, 0x1000, 1, 0},
        {UINTPTR_MAX - 0xfff, 0xfff, UINTPTR_MAX - 7, 7, 1},
        {UINTPTR_MAX - 0xfff, 0xfff, UINTPTR_MAX - 7, 8, 0},
    };
    size_t i;
    unsigned defect;
    for (i = 0; i < sizeof(rows) / sizeof(rows[0]); ++i) {
        if (check(rows[i].base, rows[i].extent, rows[i].entry, rows[i].length, 0) != rows[i].accepted) {
            fprintf(stderr, "mapping span control failed at row %u\n", (unsigned)i);
            return 1;
        }
    }
    for (defect = 1; defect <= 4; ++defect)
        if (check(0x1000, 0x1000, 0x1800, 0x800, defect)) return 2;
    puts("range_controls=10 original_metadata_controls=4");
    return 0;
}
'''
        with tempfile.TemporaryDirectory(prefix="hia-win64-mapping-control-") as temporary:
            root = Path(temporary)
            (root / "guard.c").write_text(harness)
            executable = root / ("guard.exe" if os.name == "nt" else "guard")
            compilation = subprocess.run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2",
                "guard.c", "-o", str(executable)], cwd=root, text=True, capture_output=True, timeout=15)
            self.assertEqual(compilation.returncode, 0, compilation.stdout + compilation.stderr)
            observed = subprocess.run([str(executable)], cwd=root, text=True, capture_output=True, timeout=5)
            self.assertEqual(observed.returncode, 0, observed.stdout + observed.stderr)
            self.assertEqual(observed.stdout.strip(), "range_controls=10 original_metadata_controls=4")

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine().lower() in ("x86_64", "amd64")
                         and shutil.which("gcc"), "Linux x64 GCC observer control unavailable")
    def test_original_observer_main_rejects_post_call_text_change(self):
        # Execute the production observer main with a one-case control fixture.
        # The callback changes an unexecuted trailing byte after the first
        # native return, so values remain correct and only a post-call readback
        # can refuse it. This is not a replacement for the 38-function gate.
        source = Path(__file__).resolve().parents[1] / "tools/hia_windows_x64_observer.c"
        fixture = r'''
static const unsigned char text_0[] = {0xb8,7,0,0,0,0xc3,0x90};
static const unsigned char unwind_0[8] = {0};
static const struct Case cases_0[] = {{{0,0,0,0,0,0},UINT64_C(7)}};
static struct Fixture fixtures[] = {
    {"post_call_control",text_0,sizeof(text_0),unwind_0,0,NULL,cases_0,1}
};
'''
        harness = r'''
#define main original_observer_main
#include "observer.c"
#undef main
static int corrupt_after_return;
unsigned hia_win64_observe(void *entry, const uint64_t *arguments, uint64_t *actual) {
    size_t page, extent;
    if (entry != fixtures[0].entry) return 1;
    *actual = ((CompilerEntry)entry)(arguments[0],arguments[1],arguments[2],
                                     arguments[3],arguments[4],arguments[5]);
    if (!corrupt_after_return) return 0;
    page = (size_t)sysconf(_SC_PAGESIZE);
    extent = (fixtures[0].length + page - 1) / page * page;
    if (mprotect(entry,extent,PROT_READ | PROT_WRITE)) return 1;
    ((unsigned char *)entry)[fixtures[0].length - 1] ^= 1;
    if (mprotect(entry,extent,PROT_READ | PROT_EXEC)) return 1;
    fputs("control: changed text after native return\n",stderr);
    return 0;
}
int main(int argc, char **argv) {
    (void)argv;
    corrupt_after_return = argc > 1;
    return original_observer_main();
}
'''
        with tempfile.TemporaryDirectory(prefix="hia-win64-after-control-") as temporary:
            root = Path(temporary)
            (root / "observer.c").write_bytes(source.read_bytes())
            (root / "fixtures.h").write_text(fixture)
            (root / "control.c").write_text(harness)
            executable = root / "control"
            compilation = subprocess.run(["gcc","-std=c11","-Wall","-Wextra","-Werror","-O2",
                "control.c","-o",str(executable)], cwd=root, text=True, capture_output=True, timeout=15)
            self.assertEqual(compilation.returncode, 0, compilation.stdout + compilation.stderr)
            positive = subprocess.run([str(executable)], cwd=root, text=True, capture_output=True, timeout=5)
            changed = subprocess.run([str(executable),"change-after-return"], cwd=root,
                text=True, capture_output=True, timeout=5)
        self.assertEqual(positive.returncode, 0, positive.stdout + positive.stderr)
        self.assertNotEqual(changed.returncode, 0, changed.stdout + changed.stderr)
        self.assertIn("control: changed text after native return", changed.stderr)
        self.assertIn("linked/loaded HIA bytes differ after calls", changed.stderr)
        observed = json.loads(positive.stdout)
        self.assertEqual((observed["functions"],observed["cases"]), (1,1))
        self.assertEqual((observed["loaded_text_observations_before"],
                          observed["loaded_text_observations_after"]), (1,1))
        self.assertEqual((observed["windows_whole_span_rx_before"],
                          observed["windows_whole_span_rx_after"]), (0,0))

    @unittest.skipUnless(shutil.which("gcc"), "GCC is required for before/after mapping controls")
    def test_production_phase_helpers_refuse_changed_mapping_or_text(self):
        # Compile the two production helpers with controlled VirtualQuery
        # records. These are source controls, not a Windows OS observation.
        source = (Path(__file__).resolve().parents[1] / "tools/hia_windows_x64_observer.c").read_text()
        start = source.index("static void check_windows_text_region(")
        region = source[start:source.index("static unsigned check_unwind(", start)]
        start = source.index("static void check_loaded_text(")
        text = source[start:source.index("int main(void)", start)]
        harness = r'''
#define _WIN32 1
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <setjmp.h>
#define MEM_COMMIT 0x1000
#define MEM_IMAGE 0x1000000
#define PAGE_EXECUTE_READ 0x20
typedef struct {
    void *BaseAddress;
    size_t RegionSize;
    unsigned State, Type, Protect;
} MEMORY_BASIC_INFORMATION;
struct Fixture {
    const char *name;
    const unsigned char *text;
    size_t length;
    void *entry;
};
static const unsigned char expected[] = {0x48,0x31,0xc0,0xc3};
static unsigned char loaded[sizeof(expected)];
static struct Fixture fixture = {"phase-control",expected,sizeof(expected),loaded};
static MEMORY_BASIC_INFORMATION selected;
static int query_ok;
static jmp_buf refusal;
static size_t VirtualQuery(const void *entry, MEMORY_BASIC_INFORMATION *memory, size_t bytes) {
    (void)entry;
    if (!query_ok || bytes != sizeof(*memory)) return 0;
    *memory = selected;
    return sizeof(*memory);
}
static void fail(const char *reason, const char *name) {
    (void)reason; (void)name;
    longjmp(refusal,1);
}
''' + region + text + r'''
static int observe(void) {
    if (setjmp(refusal)) return 0;
    check_loaded_text(&fixture,"phase-control");
    return 1;
}
int main(void) {
    unsigned change;
    for (change = 0; change < 8; ++change) {
        memcpy(loaded,expected,sizeof(expected));
        selected.BaseAddress = loaded; selected.RegionSize = sizeof(loaded);
        selected.State = MEM_COMMIT; selected.Type = MEM_IMAGE;
        selected.Protect = PAGE_EXECUTE_READ; query_ok = 1;
        if (!observe()) return 10;
        switch (change) {
            case 1: loaded[sizeof(loaded)-1] ^= 1; break;
            case 2: selected.Protect = 4; break;
            case 3: selected.RegionSize = sizeof(loaded)-1; break;
            case 4: selected.State = 0; break;
            case 5: selected.Type = 0; break;
            case 6: query_ok = 0; break;
            case 7: selected.BaseAddress = loaded+1; break;
            default: break;
        }
        if (observe() != (change == 0)) return 20+(int)change;
    }
    puts("before_after_controls=8");
    return 0;
}
'''
        with tempfile.TemporaryDirectory(prefix="hia-win64-phase-control-") as temporary:
            root = Path(temporary)
            (root / "control.c").write_text(harness)
            executable = root / ("control.exe" if os.name == "nt" else "control")
            compilation = subprocess.run(["gcc","-std=c11","-Wall","-Wextra","-Werror","-O2",
                "control.c","-o",str(executable)], cwd=root, text=True, capture_output=True, timeout=15)
            self.assertEqual(compilation.returncode, 0, compilation.stdout + compilation.stderr)
            observed = subprocess.run([str(executable)], cwd=root, text=True, capture_output=True, timeout=5)
        self.assertEqual(observed.returncode, 0, observed.stdout + observed.stderr)
        self.assertEqual(observed.stdout.strip(), "before_after_controls=8")

    def test_direct_emission_all_widths_arities_and_maximum_frame_without_host_tools(self):
        with patch.object(subprocess, "Popen", side_effect=AssertionError("unexpected external codegen")):
            for typ in ("u8", "u32", "u64"):
                for count in range(7):
                    with self.subTest(typ=typ, count=count):
                        program = verify_program(scalar_document(typ, count=count, operations=64))
                        image = emit_windows_x64_scalar_object(program)
                        self.assertEqual(image, emit_windows_x64_scalar_object(program))
                        self.assertEqual((image.profile, image.target), (PROFILE, TARGET))
                        self.assertEqual((image.core_sha256, image.input_sha256),
                                         (program.sha256, program.input_sha256))
                        self.assertEqual(image.frame_bytes % 16, 8)
                        self.assertLessEqual(image.frame_bytes, 568)
                        self.assertEqual(coff_sections(image.object_bytes)[".text"], image.text_bytes)
                        self.assertEqual(inspect_object_symbols(image.object_bytes, "COFF", 0x8664),
                                         {"defined": frozenset({"macos_scalar"}), "undefined": frozenset()})
        self.assertEqual(image.frame_bytes, 568)

    def test_zero_operations_identity_and_short_long_export_names(self):
        for name in ("f", "eightchr", "scalar_" + "x" * 121):
            document = scalar_document(name=name)
            block = document["functions"][0]["blocks"][0]
            block["ops"] = []
            block["term"]["values"] = ["p0"]
            image = emit_windows_x64_scalar_object(verify_program(document))
            self.assertEqual(image.frame_bytes, 8)
            self.assertEqual(inspect_object_symbols(image.object_bytes, "COFF", 0x8664)["defined"],
                             frozenset({name}))
            self.assertEqual(coff_sections(image.object_bytes)[".xdata"], b"\x01\x07\x01\x00\x07\x02\x00\x00")

    def test_finite_fixtures_match_independent_current_core_interpreter(self):
        rows = fixtures()
        self.assertEqual(len(rows), 38)
        self.assertEqual(sum(len(row["cases"]) for row in rows[:11]), 868)
        for row in rows:
            program = verify_program(row["document"])
            for case in row["cases"]:
                observed = execute_program(program, row["name"], case["arguments"], max_steps=128)
                self.assertEqual((observed["status"], observed["values"]), ("returned", [case["expected"]]))

    def test_valid_core_outside_finite_contract_is_refused(self):
        old = scalar_document()
        old["schema"] = "hepta.hia.program.v1"
        multiple = scalar_document()
        extra = deepcopy(multiple["functions"][0])
        extra["name"] = "second"
        multiple["functions"].append(extra)
        for document in (old, multiple, scalar_document(count=7), scalar_document(operations=65),
                         scalar_document(name="main"), scalar_document(name="__reserved")):
            with self.subTest(document=document), self.assertRaises(WindowsX64ScalarRejected):
                emit_windows_x64_scalar_object(verify_program(document))
        with self.assertRaises(WindowsX64ScalarRejected):
            emit_windows_x64_scalar_object(scalar_document())

    def test_bad_core_cannot_reach_emission(self):
        document = scalar_document()
        document["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 256
        with self.assertRaises(HIAProgramRejected):
            emit_windows_x64_scalar_object(verify_program(document))

    def test_target_plan_foreign_exports_and_native_owner_selection_fail_closed(self):
        program = verify_program(scalar_document())
        for target in ("x86_64-unknown-linux-gnu", "aarch64-pc-windows-msvc", None, 1):
            with self.subTest(target=target), self.assertRaises(WindowsX64ScalarRejected):
                emit_windows_x64_scalar_object(program, target=target)
        for options in ({"machine_plan": {}}, {"foreign_buffer_exports": []}):
            with self.assertRaises(WindowsX64ScalarRejected):
                emit_windows_x64_scalar_object(program, **options)
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": "/selected/native-owner.json"}):
            with self.assertRaises(WindowsX64ScalarRejected):
                emit_windows_x64_scalar_object(program)

    def test_source_change_and_wrong_export_inventory_are_refused(self):
        program = verify_program(scalar_document())
        with patch("hepta.hia_windows_x64_scalar._source_snapshot", side_effect=["before", "after"]):
            with self.assertRaises(WindowsX64ScalarRejected):
                emit_windows_x64_scalar_object(program)
        with patch("hepta.hia_windows_x64_scalar.inspect_object_symbols",
                   return_value={"defined": frozenset({"other"}), "undefined": frozenset()}):
            with self.assertRaises(WindowsX64ScalarRejected):
                emit_windows_x64_scalar_object(program)

    def test_producer_cannot_return_bytes_after_independent_validation_refusal(self):
        program = verify_program(scalar_document())
        with patch("hepta.hia_windows_x64_scalar.verify_windows_x64_scalar_object",
                   side_effect=WindowsX64VerificationRejected("changed actual instruction")):
            with self.assertRaisesRegex(WindowsX64ScalarRejected, "independent translation validation refused"):
                emit_windows_x64_scalar_object(program)

    def test_profile_has_no_unearned_qualification_or_publication(self):
        first = windows_x64_scalar_object_profile()
        first["opcodes"].append("unreviewed")
        second = windows_x64_scalar_object_profile()
        self.assertNotIn("unreviewed", second["opcodes"])
        self.assertEqual(second["publication"], "immutable-in-memory-only")
        for key in ("self_hosted", "mcp_producer_available", "backend_refinement_proved",
                    "native_execution_established", "whole_native_delivery_qualified",
                    "external_assembler_used", "external_linker_used", "fallback_used"):
            self.assertIs(second[key], False, key)

    def test_writer_refuses_malformed_symbols_frames_and_prolog_relations(self):
        image = emit_windows_x64_scalar_object(verify_program(scalar_document()))
        for frame in (True, 0, 16, 128, 576, 584):
            with self.subTest(frame=frame), self.assertRaises(WindowsScalarObjectRejected):
                scalar_unwind_info(frame)
        for symbol in (None, "", "bad-name", "x" * 129, "é"):
            with self.subTest(symbol=symbol), self.assertRaises(WindowsScalarObjectRejected):
                write_scalar_coff(image.text_bytes, symbol, image.frame_bytes)
        for text in (bytearray(image.text_bytes), b"", image.text_bytes[1:], image.text_bytes[:-1],
                     b"\x90" + image.text_bytes[1:]):
            with self.assertRaises(WindowsScalarObjectRejected):
                write_scalar_coff(text, "valid", image.frame_bytes)
        with self.assertRaises(WindowsScalarObjectRejected):
            write_scalar_coff(image.text_bytes, "valid", image.frame_bytes + 16)

    def test_independent_record_inspector_rejects_relocation_unwind_and_extent_tampering(self):
        image = emit_windows_x64_scalar_object(verify_program(scalar_document(count=6, operations=64)))
        obj = image.object_bytes
        symbols = struct.unpack_from("<I", obj, 8)[0]
        text = struct.unpack_from("<I", obj, 20 + 20)[0]
        unwind = struct.unpack_from("<I", obj, 60 + 20)[0]
        relocations = struct.unpack_from("<I", obj, 100 + 24)[0]
        mutations = [(0, b"\x00\x00"), (4, b"\x01"), (12, b"\x08"), (16, b"\x01"),
                     (60 + 20, struct.pack("<I", text)), (symbols + 14, b"\x20"),
                     (relocations + 8, b"\x01\x00"), (relocations + 4, b"\x04"),
                     (unwind, b"\x09"), (unwind + 1, b"\x06"), (unwind + 4, b"\x06"),
                     (unwind + 6, b"\x01\x00"), (text + 3, b"\x00\x00\x00\x00")]
        for offset, value in mutations:
            changed = bytearray(obj)
            changed[offset:offset + len(value)] = value
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                coff_sections(bytes(changed))
        for truncated in (obj[:139], obj[:-1], obj + b"\0"):
            with self.assertRaises(ValueError):
                coff_sections(truncated)

    @unittest.skipUnless(shutil.which("objdump"), "GNU object inspection tool unavailable")
    def test_independent_gnu_coff_unwind_and_relocations(self):
        with tempfile.TemporaryDirectory(prefix="hia-win64-coff-") as temporary:
            for count, operations, frame, label in ((0, 1, 8, "alloc small"), (6, 64, 568, "alloc large")):
                image = emit_windows_x64_scalar_object(verify_program(scalar_document(count=count, operations=operations)))
                path = Path(temporary, "program.obj")
                path.write_bytes(image.object_bytes)
                observed = subprocess.run(["objdump", "-x", str(path)], stdout=subprocess.PIPE,
                                          stderr=subprocess.STDOUT, check=True, text=True, timeout=10,
                                          env={**os.environ, "LC_ALL": "C"}).stdout
                self.assertIn("file format pe-x86-64", observed)
                self.assertIn(label, observed)
                self.assertIn("rsp = rsp - 0x" + format(frame, "x"), observed)
                self.assertEqual(observed.count("IMAGE_REL_AMD64_ADDR32NB"), 3)

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine().lower() in ("x86_64", "amd64")
                         and shutil.which("gcc"), "Linux x64 GCC observer unavailable")
    def test_actual_linux_microsoft_abi_execution_and_corrupt_register_negative_controls(self):
        with tempfile.TemporaryDirectory(prefix="hia-win64-native-") as temporary:
            result = run_observer(Path(temporary, "observation"), "linux-ms-abi-observer")
        self.assertEqual(result["observation"], {"functions": 38, "cases": 1942,
            "abi_observations": 1942, "compiler_abi_calls": 1942, "unwind_observations": 0,
            "loaded_bytes_match": True, "code_pages_read_execute": True,
            "loaded_text_observations_before": 38, "loaded_text_observations_after": 38,
            "windows_whole_span_rx_before": 0, "windows_whole_span_rx_after": 0,
            "observer_negative_controls": 18})
        self.assertFalse(result["windows_native_observed"])
        self.assertFalse(result["whole_native_delivery_qualified"])
        self.assertFalse(result["backend_refinement_proved"])

    def test_windows_mode_cannot_turn_a_linux_observation_into_native_evidence(self):
        with patch("tools.qualify_hia_windows_x64_scalar.platform.system", return_value="Linux"):
            with tempfile.TemporaryDirectory() as temporary, self.assertRaises(ValueError):
                run_observer(Path(temporary, "observation"), "windows-x64-native")


if __name__ == "__main__":
    unittest.main()
