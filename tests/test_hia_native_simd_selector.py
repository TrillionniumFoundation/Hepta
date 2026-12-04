"""Finite neutral VM controls for the explicit native SSE2 selector source.

These inputs are developer component fixtures. No ParentAdmission, physical
readback capability, whole proof receipt, installed package or performance
claim is created. The existing independent Core VM interprets checked HIA;
generated x86 bytes are compared as data and are never mapped/executed.
"""
from __future__ import annotations

import ast
from contextlib import redirect_stdout, redirect_stderr
import ctypes
from hashlib import sha256
import json
import io
import os
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_cli_native import _frame, CliSession
from hepta.hia_program import scalar_value_valid
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_verified_simd import emit_verified_simd, simd_kernel_program
from hepta.hia_verified_simd_check import decode_simd
from tools import generate_hia_supplied_safe_core_proof as proof_author
from tools import generate_hia_safe_core_machine_observe as machine_author
from tools import generate_hia_safe_core_binder as binder_author
from tools import generate_hia_cli_control as grammar

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1
CALLS = []


def q(data, offset):
    return struct.unpack_from("<Q", data, offset)[0]


def put(data, offset, value):
    struct.pack_into("<Q", data, offset, value)


class VM:
    def __init__(self, relative):
        self.relative = relative
        self.source = (ROOT / relative).read_bytes()
        self.program = assemble_program(self.source)
        self.functions = {f["name"]: f for f in self.program.as_dict()["functions"]}

    def call(self, args, name="f0", *, steps=5_000_000):
        fn = self.functions[name]
        if len(args) != len(fn["params"]):
            raise AssertionError("fixture arity differs from actual HIA")
        machine = _Machine(self.program, steps, 64 << 20, None, 128)
        if machine.scalar_reference is not None or machine.package_scalar_reference() is not None:
            raise AssertionError("this test admits no native VM image")
        actual, copied = [], []
        for index, (arg, param) in enumerate(zip(args, fn["params"], strict=True)):
            typ = param["type"]
            if typ in ("readbuf", "mutbuf"):
                if type(arg) not in (bytes, bytearray) or (typ == "mutbuf" and type(arg) is not bytearray):
                    raise AssertionError("fixture buffer type differs from actual HIA")
                owner = _Owner(-index - 1, bytearray(arg))
                actual.append(_View(owner, typ == "mutbuf"))
                if typ == "mutbuf":
                    copied.append((arg, owner))
            else:
                if not scalar_value_valid(arg, typ):
                    raise AssertionError("fixture scalar type differs from actual HIA")
                actual.append(arg)
        result = machine.invoke(fn, actual)[0]
        for target, owner in copied:
            target[:] = owner.data
        CALLS.append({"source": self.relative, "source_sha256": sha256(self.source).hexdigest(),
                      "function": name, "steps": machine.steps, "native_image_loaded": False})
        return result


VMS = {}


def vm(relative):
    if relative not in VMS:
        VMS[relative] = VM(relative)
    return VMS[relative]


OBJECT = "examples/hia_bootstrap/verified_simd_sse2_object.hepta"
CHECKER = "examples/hia_bootstrap/verified_simd_sse2_check.hepta"
MACHINE = "examples/hia_bootstrap/safe_core_machine_observe.hepta"
PROOF = "examples/hia_bootstrap/supplied_safe_core_proof.hepta"
REPORT = "examples/hia_bootstrap/core_cli/shared_build_report.hepta"
ARGUMENTS = "examples/hia_bootstrap/core_cli/arguments.hepta"
TRANSPORT = "examples/hia_bootstrap/core_cli/argument_payload.hepta"
DISPATCH = "examples/hia_bootstrap/core_cli/dispatch.hepta"
KINDS = ("sum_u8", "all_zero_u8", "copy_u8")


def object_frame(shape, *, unroll=None, isa=1, tail=1, name=b"calculate"):
    magic = b"HIASIMC1" if unroll is None else b"HIASIMC2"
    result = struct.pack("<8sQQ", magic, shape, len(name)) + name + struct.pack("<Q", isa)
    if unroll is not None:
        result += struct.pack("<2Q", unroll, tail)
    return result


def produce(frame):
    output, workspace = bytearray(2048), bytearray(2048)
    count = vm(OBJECT).call([frame, output, workspace])
    return bytes(output[:count])


def neutral_binding(shape, unroll):
    """A grammar-only byte frame, with no binder/process/capability authority."""
    machine = emit_verified_simd(simd_kernel_program(KINDS[shape - 1]), unroll=unroll)
    text = bytearray(machine.text_bytes)
    call, = [row for row in decode_simd(bytes(text)) if row.op == "call"]
    final_offset, abort_address = 4096, 8192
    displacement = abort_address - (final_offset + call.pc + 5)
    struct.pack_into("<i", text, call.pc + 1, displacement)
    header = struct.pack("<8s9Q", b"HIAEBNR1", final_offset, final_offset,
                         len(text), 0, 0, abort_address, 1, 56, 0)
    relocation = struct.pack("<7Q", 0, 1, 0, call.pc + 1, 1, abort_address, displacement & MASK)
    return header + text + relocation


def checked(shape, unroll, binding, *, legacy=False):
    selector = shape if legacy else shape | (unroll << 8)
    output, workspace = bytearray(64), bytearray(2048)
    count = vm(CHECKER).call([struct.pack("<Q", selector) + binding, output, workspace])
    return bytes(output[:count])


def argument_frame(argv):
    return _frame(argv, "hia neutral-selector-fixture", {"TERM": "dumb"}, 312, 80, False, True, 4300)


def parse(argv):
    raw = argument_frame(argv)
    output = bytearray(128)
    workspace = bytearray(65536 + len(argv) * 80 + len(raw))
    result = vm(ARGUMENTS).call([raw, output, workspace])
    return result, raw, workspace


def private_command(raw, workspace):
    output = bytearray(16384)
    result = vm(TRANSPORT).call([raw, output, workspace])
    if result == 4294967293:
        return None
    count = q(output, 16)
    return [bytes(output[q(output, 32 + 16*i):q(output, 32 + 16*i) + q(output, 40 + 16*i)]).decode()
            for i in range(count)]


def proof_function(name):
    return "f" + str(next(i for i, n in enumerate(ast.parse(proof_author.SOURCE).body) if n.name == name))


def report_fixture(unroll, *, selected=True):
    """Only formatting fields; this raw fixture is never treated as proof."""
    packet = bytearray(464)
    struct.pack_into("<8s8Q", packet, 0, b"HIASIMR3" if selected else b"HIASIMR1",
                     1, 1, 1, 16, unroll, 100, 150, 9)
    packet[208:217] = b"calculate"
    workspace = bytearray(65536)
    for at, val in ((64, 512), (72, 1), (80, 1), (120, 1),
                    (4224, 1), (4232, 123456789), (4240, 13 if selected else 1),
                    (4288, unroll if selected else 0), (4352, 0), (4360, 1)):
        put(workspace, at, val)
    workspace[128] = ord("x")
    return packet, workspace


class NativeSelectorVMControls(unittest.TestCase):
    def test_legacy_all_nine_object_bytes_remain_exact(self):
        for shape, kind in enumerate(KINDS, 1):
            for isa, name in enumerate(("sse2", "avx2", "avx512"), 1):
                with self.subTest(shape=shape, isa=isa):
                    expected = emit_verified_simd(simd_kernel_program(kind), isa=name).object_bytes
                    self.assertEqual(produce(object_frame(shape, isa=isa)), expected)

    def test_selected_one_and_four_object_bytes_match_independent_reference(self):
        for shape, kind in enumerate(KINDS, 1):
            for unroll in (1, 4):
                with self.subTest(shape=shape, unroll=unroll):
                    expected = emit_verified_simd(simd_kernel_program(kind), unroll=unroll).object_bytes
                    self.assertEqual(produce(object_frame(shape, unroll=unroll)), expected)

    def test_selected_four_is_byte_identical_to_original_default(self):
        for shape in (1, 2, 3):
            self.assertEqual(produce(object_frame(shape, unroll=4)), produce(object_frame(shape)))

    def test_selected_frame_refuses_missing_extra_and_unknown_fields(self):
        good = object_frame(1, unroll=1)
        bad = [good[:-1], good+b"\0", object_frame(1, unroll=1, isa=2),
               object_frame(1, unroll=1, isa=3), object_frame(1, unroll=0),
               object_frame(1, unroll=2), object_frame(1, unroll=8),
               object_frame(1, unroll=1, tail=0), object_frame(1, unroll=1, tail=2)]
        for frame in bad:
            with self.subTest(frame=frame.hex()):
                self.assertEqual(produce(frame), b"")

    def test_grammar_observes_every_selected_text_and_original_four(self):
        for shape in (1, 2, 3):
            for unroll in (1, 4):
                binding = neutral_binding(shape, unroll)
                answer = checked(shape, unroll, binding)
                self.assertEqual(answer[:8], b"HIASIMV1")
                self.assertEqual(struct.unpack_from("<3Q", answer, 8), (shape, 1, q(binding, 24)))
                if unroll == 4:
                    self.assertEqual(checked(shape, unroll, binding, legacy=True), answer)

    def test_grammar_rejects_wrong_unroll_even_with_consistent_link_fields(self):
        for shape in (1, 2, 3):
            self.assertEqual(checked(shape, 4, neutral_binding(shape, 1)), b"")
            self.assertEqual(checked(shape, 1, neutral_binding(shape, 4)), b"")
            self.assertEqual(checked(shape, 1, neutral_binding(shape, 1), legacy=True), b"")

    def test_grammar_rejects_guard_stack_tail_and_abort_mutations(self):
        binding = neutral_binding(1, 1)
        text = binding[80:80+q(binding, 24)]
        changes = [0, text.index(bytes.fromhex("0f87"))+1,
                   text.index(bytes.fromhex("4883ec08"))+3,
                   text.index(bytes.fromhex("0fb6"))+2]
        for at in changes:
            changed = bytearray(binding)
            changed[80+at] ^= 1
            with self.subTest(offset=at):
                self.assertEqual(checked(1, 1, bytes(changed)), b"")
        changed = bytearray(binding)
        put(changed, len(changed)-8, q(changed, len(changed)-8)+1)
        self.assertEqual(checked(1, 1, bytes(changed)), b"")
        self.assertEqual(checked(1, 1, binding[:-1]), b"")

    def test_selected_machine_query_keeps_exact_profile_and_actual_text(self):
        for shape in (1, 2, 3):
            binding = neutral_binding(shape, 1)
            raw = struct.pack("<8s3Q", b"HIASMOC2", 65793, shape, 43) + binding
            out, work = bytearray(binder_author.OUTPUT_LIMIT), bytearray(binder_author.WORK_LIMIT)
            count = vm(MACHINE).call([raw, out, work], steps=10_000_000)
            self.assertGreater(count, 80)
            self.assertEqual(q(out, 0), proof_author.CIRCUIT_REQUEST)
            self.assertEqual(q(work, machine_author.SD_UNROLL), 1)
            altered = bytearray(raw)
            put(altered, 8, 66561)
            self.assertEqual(vm(MACHINE).call([bytes(altered), bytearray(binder_author.OUTPUT_LIMIT), bytearray(binder_author.WORK_LIMIT)], steps=10_000_000), 0)

    def test_machine_query_refuses_omitted_roles_and_unknown_selector_bits(self):
        binding = neutral_binding(2, 1)
        for profile, role in ((65793, 42), (65793, 44), (1, 43), (66049, 43), (65794, 43), (65793 | (1 << 24), 43)):
            raw = struct.pack("<8s3Q", b"HIASMOC2", profile, 2, role) + binding
            with self.subTest(profile=profile, role=role):
                self.assertEqual(vm(MACHINE).call([raw, bytearray(binder_author.OUTPUT_LIMIT), bytearray(binder_author.WORK_LIMIT)], steps=10_000_000), 0)

    def test_selected_proof_request_admits_only_explicit_header_before_any_role(self):
        for profile, accepted in ((65793, True), (66561, True), (1, False), (65794, False),
                                  (66049, False), (65793 | (1 << 24), False)):
            for magic in (b"HIASP003", b"HIASP004"):
                raw = struct.pack("<8s5Q", magic, profile, 10000, 1, 64, 64) + b"x" + bytes(128)
                work = bytearray(proof_author.WORK_LIMIT)
                result = vm(PROOF).call([raw, work], proof_function("admit"))
                with self.subTest(profile=profile, magic=magic):
                    self.assertEqual(result == 1, accepted)
                    if accepted:
                        self.assertEqual(q(work, proof_author.SIMD_UNROLL_SLOT), (profile >> 8) & 255)
                        self.assertEqual(q(work, proof_author.SIMD_SELECTED_SLOT), 1)
                        self.assertEqual(q(work, 0), 1)
                        self.assertEqual(q(work, 8), 6)  # Initial digest role only.
                        self.assertEqual(q(work, 128), 10_000_000_000)

    def test_proof_roles_preserve_original_nine_sequences_and_selected_three(self):
        expected = {
            (1,1): [1,2,3,4,5,6,31,32,42,43,47,52],
            (1,2): [1,2,3,4,5,6,31,32,42,43,44,47,52],
            (1,3): [1,2,3,4,5,6,31,32,42,43,52,53],
            (2,1): [1,2,4,5,6,9,30,31,32,33,40,41,42,43,44,45,46,47,48,49,50,51],
            (2,2): [1,2,4,5,6,9,30,31,32,33,40,41,42,43,44,45,46,47,48,49,50,51],
            (2,3): [1,2,4,5,7,16,24,17,25,18,26,19,27,20,28,30,31,32,42,43,53],
            (3,1): [1,2,4,5,6,9,30,31,32,33,40,41,42,43,44,45,46,47,48,49,50,51],
            (3,2): [1,2,4,5,6,9,30,31,32,33,40,41,42,43,44,45,46,47,48,49,50,51],
            (3,3): [1,2,4,5,7,16,24,17,25,18,26,19,27,20,28,21,29,30,31,32,42,43,53],
        }
        selections = [(isa, shape, 4, roles) for (isa,shape),roles in expected.items()]
        selections += [(1,shape,1,[1,2,3,5,6,31,32,43]+([47,52] if shape != 3 else [52,53]))
                       for shape in (1,2,3)]
        for isa,shape,unroll,roles in selections:
            w = bytearray(proof_author.WORK_LIMIT)
            for at,val in ((proof_author.SIMD_ISA_SLOT,isa),(proof_author.SIMD_KIND_SLOT,shape),
                           (proof_author.SIMD_UNROLL_SLOT,unroll)):
                put(w,at,val)
            actual,role = [],1
            while role:
                self.assertLess(len(actual),32)
                actual.append(role)
                role = vm(PROOF).call([w,role],proof_function("next_simd_ordinal"))
            self.assertEqual(actual,roles)

    def test_proof_machine_query_carries_same_profile_and_original_binding_extent(self):
        for unroll in (1,4):
            w = bytearray(proof_author.WORK_LIMIT)
            for at,val in ((proof_author.SIMD_ISA_SLOT,1),(proof_author.SIMD_KIND_SLOT,2),
                           (proof_author.SIMD_UNROLL_SLOT,unroll),(proof_author.SIMD_SELECTED_SLOT,1),(192,321)):
                put(w,at,val)
            self.assertEqual(vm(PROOF).call([w,43],proof_function("send_machine_simd")),1)
            self.assertEqual(bytes(w[proof_author.HEADER:proof_author.HEADER+8]),b"HIASMOC2")
            self.assertEqual(q(w,proof_author.HEADER+8),65537+(unroll<<8))
            self.assertEqual(q(w,48),proof_author.WORK_OFFSET+proof_author.BINDING)
            self.assertEqual(q(w,56),321)

    def test_public_cli_combination_and_private_token(self):
        for unroll in ("1","4"):
            argv=["build","fixture.hia","-o","out.so","--kind","shared","--target-isa","sse2",
                  "--simd-unroll",unroll,"--simd-tail","byte"]
            code,raw,w=parse(argv)
            self.assertEqual((code,q(w,8)),(0,0))
            command=private_command(raw,w)
            self.assertIn("sse2-u"+unroll+"-byte",command)
            self.assertNotIn("--simd-unroll",command)
            self.assertNotIn("--simd-tail",command)
            self.assertNotIn("--target-isa",command)
            token=("sse2-u"+unroll+"-byte").encode()
            self.assertEqual(vm(DISPATCH).call([token,0,len(token),45],"verified_shared_kind"),1)
            suffix=vm(DISPATCH).call([token,0,len(token)],"verified_role_suffix")
            self.assertEqual(suffix,int.from_bytes(b"ed1a" if unroll=="1" else b"ed1d","little"))

    def test_cli_refuses_missing_pair_wrong_target_backend_and_object(self):
        base=["build","fixture.hia","-o","out.so","--kind","shared","--target-isa","sse2"]
        requests=[base+["--simd-unroll","1"],base+["--simd-tail","byte"],
                  base+["--simd-unroll","2","--simd-tail","byte"],
                  base+["--simd-unroll","1","--simd-tail","bounded"],
                  ["build","x","-o","x.so","--kind","shared","--simd-unroll","1","--simd-tail","byte"],
                  ["build","x","-o","x.o","--simd-unroll","1","--simd-tail","byte"]]
        for target in ("native","avx2","avx512"):
            requests.append(base[:-1]+[target,"--simd-unroll","1","--simd-tail","byte"])
        requests.append(base+["--backend","native","--simd-unroll","1","--simd-tail","byte"])
        for argv in requests:
            with self.subTest(argv=argv):
                code,raw,w=parse(argv)
                self.assertEqual(code,0)
                self.assertEqual(q(w,8),3)
                self.assertIsNone(private_command(raw,w))

    def test_legacy_private_command_keeps_original_kind_and_default(self):
        for target,expected in (("sse2","sse2"),("avx2","avx2"),("avx512","avx512"),("native","shared")):
            code,raw,w=parse(["build","x","-o","x.so","--kind","shared","--target-isa",target])
            self.assertEqual((code,q(w,8)),(0,0))
            self.assertEqual(private_command(raw,w),["build","--output","x.so","--kind",expected,"--","x"])

    def test_transport_refuses_changed_selector_after_parser(self):
        code,raw,w=parse(["build","x","-o","x.so","--kind","shared","--target-isa","sse2",
                          "--simd-unroll","1","--simd-tail","byte"])
        self.assertEqual((code,q(w,8)),(0,0))
        for field in (grammar.FIELDS.index("simd_unroll"),grammar.FIELDS.index("simd_tail")):
            changed=bytearray(w)
            put(changed,256+field*32,1)
            self.assertIsNone(private_command(raw,changed))
        changed=bytearray(w)
        put(changed,256+grammar.FIELDS.index("simd_unroll")*32+8,len(raw)+4)
        self.assertIsNone(private_command(raw,changed))

    def test_private_dispatch_rejects_unknown_selection_tokens(self):
        for token in (b"sse2-u0-byte",b"sse2-u2-byte",b"sse2-u1-byteX",b"avx2-u1-byte",b"sse2-u1-word"):
            self.assertEqual(vm(DISPATCH).call([token,0,len(token),45],"verified_shared_kind"),0)
        token=b"sse2-u1-byte"
        self.assertEqual(vm(DISPATCH).call([token,0,len(token),44],"verified_shared_kind"),0)

    def test_report_format_preserves_actual_selection_and_no_scalar_attempt(self):
        for unroll in (1,4):
            packet,w=report_fixture(unroll)
            output=bytearray(65536)
            count=vm(REPORT).call([bytes(packet),output,w])
            self.assertGreater(count,0)
            report=json.loads(output[:count])
            self.assertEqual(report["schema"],"hepta.hia.verified-simd-build.v2")
            self.assertEqual(report["simd_unroll"],unroll)
            self.assertEqual(report["selection_requested"],{"isa":"sse2","unroll":unroll,"tail":"byte"})
            self.assertEqual(report["selection_refusals"],[])

    def test_report_refuses_profile_magic_or_observer_mismatch(self):
        packet,w=report_fixture(1)
        cases=[]
        wrong=bytearray(w);put(wrong,4288,4);cases.append((packet,wrong))
        wrong=bytearray(w);put(wrong,4240,1);cases.append((packet,wrong))
        wrong=bytearray(packet);wrong[:8]=b"HIASIMR1";cases.append((wrong,w))
        wrong=bytearray(packet);wrong[:8]=b"HIASIMR4";cases.append((wrong,w))
        wrong=bytearray(packet);put(wrong,16,2);cases.append((wrong,w))
        for record,state in cases:
            expected = 4294967293 if bytes(record[:8]) == b"HIASIMR4" else 0
            self.assertEqual(vm(REPORT).call([bytes(record),bytearray(65536),bytearray(state)]),expected)
        legacy,state=report_fixture(4,selected=False)
        output=bytearray(65536)
        count=vm(REPORT).call([bytes(legacy),output,state])
        self.assertGreater(count,0)
        report=json.loads(output[:count])
        self.assertEqual(report["schema"],"hepta.hia.verified-simd-build.v1")
        self.assertNotIn("selection_requested",report)


    def test_embedded_nominal_adapter_binds_the_current_selector_assembly(self):
        # Read and interpret the checked template; never execute its ELF object.
        path = "examples/hia_bootstrap/core_edit/nominal_build_adapter.hepta"
        tree = ast.parse((ROOT / "tools/build_hia_core_edit.py").read_text())
        images = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == "NOMINAL_CLI_IMAGES"
                              for target in node.targets))
        self.assertEqual(ast.literal_eval(images.keys[0]), "build_object")
        source = (ROOT / "tools/hia_core_edit_build_object.S").read_bytes()
        marker = b'.include "hia_core_edit_register_relay.inc"\n'
        self.assertEqual(source.count(marker), 1)
        source = source.replace(marker, (ROOT / "tools/hia_core_edit_register_relay.inc").read_bytes())
        output = bytearray(72 + 65536)
        count = vm(path).call([struct.pack("<Q", 0), output, bytearray(4096)])
        self.assertGreater(count, 72)
        self.assertLessEqual(count, len(output))
        record = bytes(output[:count])
        self.assertEqual(record[:32], sha256(source).digest())
        self.assertEqual(record[32:64], sha256(record[72:]).digest())
        self.assertEqual(q(record, 64), count - 72)
        self.assertEqual(record[72:79], b"\x7fELF\x02\x01\x01")
        self.assertEqual(struct.unpack_from("<HH", record, 72 + 16), (1, 62))
        self.assertFalse(any(output[count:]))
        self.assertEqual(vm(path).call([struct.pack("<Q", 1), bytearray(len(output)), bytearray(4096)]), 0)


    def test_nominal_link_policy_requires_both_complete_current_hashes(self):
        output = bytearray(72 + 65536)
        count = vm("examples/hia_bootstrap/core_edit/nominal_build_adapter.hepta").call(
            [struct.pack("<Q", 0), output, bytearray(4096)])
        self.assertGreater(count, 72)
        policy = vm("examples/hia_bootstrap/source_core_edit_link.hepta")
        old = (
            bytes.fromhex("c1ca70ee089e371c99348fc9d2db3a144770327a907e0199e652a5e9bbc276f0"),
            bytes.fromhex("a2bdb6446f9e27b82a81f465b2a2e1b8e6f4cf6afaa47bbe1bdfcddd993bc086"),
        )
        for kind in (0, 1):
            digest = bytes(output[32 * kind:32 * (kind + 1)])
            with self.subTest(kind=kind, case="actual complete digest"):
                self.assertEqual(policy.call([bytearray(digest), 0, 0, kind], name="pin"), 1)
            for index in range(32):
                changed = bytearray(digest)
                changed[index] ^= 1
                with self.subTest(kind=kind, changed_byte=index):
                    self.assertEqual(policy.call([changed, 0, 0, kind], name="pin"), 0)
            with self.subTest(kind=kind, case="stale original digest"):
                self.assertEqual(policy.call([bytearray(old[kind]), 0, 0, kind], name="pin"), 0)
            self.assertEqual(policy.call([bytearray(digest), 0, 0, 2], name="pin"), 0)
            self.assertEqual(policy.call([bytearray(digest), 0, 99, kind], name="pin"), 0)

    def test_nominal_link_policy_changes_only_eight_role_zero_digest_words(self):
        import re
        policy = (ROOT / "examples/hia_bootstrap/source_core_edit_link.hepta").read_text()
        start = policy.index("fn pin_0(")
        end = policy.index("\nfn ", start + 1)
        block = policy[start:end]
        for name in ("v28", "v34", "v41", "v48", "v79", "v85", "v92", "v99"):
            expression = r"(" + name + r':u64 = const\(\) \{"value":)\d+(\})'
            block, count = re.subn(expression, lambda match: match[1] + "0" + match[2], block)
            self.assertEqual(count, 1)
        normalized = policy[:start] + block + policy[end:]
        self.assertEqual(sha256(normalized.encode()).hexdigest(),
                         "f9a8565b240e9afd9bad55cdf952893d4a6372fc5c506a4f0972786a2594d830")

    def test_generated_sources_fit_original_normal_compiler_bounds(self):
        from tools.hia_selfhost_limits import MAX_FUNCTIONS,MAX_BLOCKS,MAX_INSTRUCTIONS
        self.assertEqual((MAX_FUNCTIONS,MAX_BLOCKS,MAX_INSTRUCTIONS),(128,1536,8192))
        for path in (OBJECT,CHECKER,MACHINE,PROOF,REPORT,ARGUMENTS,TRANSPORT,DISPATCH,
                     "examples/hia_bootstrap/cli_control.hepta","examples/hia_bootstrap/cli_format.hepta",
                     "examples/hia_bootstrap/core_edit/nominal_build_adapter.hepta",
                     "examples/hia_bootstrap/source_core_edit_link.hepta"):
            functions=vm(path).program.as_dict()["functions"]
            with self.subTest(path=path):
                self.assertLessEqual(len(functions),MAX_FUNCTIONS)
                self.assertLessEqual(sum(len(f["blocks"]) for f in functions),MAX_BLOCKS)
                self.assertLessEqual(sum(len(b["ops"]) for f in functions for b in f["blocks"]),MAX_INSTRUCTIONS)

    def test_hosted_namespace_keeps_both_new_fields(self):
        code,raw,w=parse(["build","x","-o","x.so","--kind","shared","--target-isa","sse2",
                          "--simd-unroll","1","--simd-tail","byte"])
        self.assertEqual((code,q(w,8)),(0,0))
        session=object.__new__(CliSession)
        session.raw=raw
        session.workspace=ctypes.create_string_buffer(bytes(w),len(w))
        ns=session._namespace()
        self.assertEqual((ns.simd_unroll,ns.simd_tail),("1","byte"))

    def test_hosted_effect_forwards_explicit_selection_without_fallback(self):
        # The builder is replaced only to inspect arguments: no file/build/native side effects.
        from hepta import hia_verified_kernel as kernel
        for unroll in ("1","4"):
            args=SimpleNamespace(output="unused.so",backend="auto",kind="shared",target_isa="sse2",
                                 simd_unroll=unroll,simd_tail="byte")
            session=object.__new__(CliSession)
            session.value=lambda handle: {1:object(),2:args}[handle]
            session.field=lambda handle,index: {3:args.output,19:args.target_isa}[index]
            session.register=lambda result: 7
            with patch.object(kernel,"build_verified_kernel",return_value={"ok":False}) as build:
                self.assertEqual(session._effect(43,1,2,0,0),(7,0,0))
                self.assertEqual(build.call_args.kwargs,{"strategy":"simd","simd_isa":"sse2",
                    "simd_unroll":int(unroll),"simd_copy_tail":"byte","simd_reduce_tail":"byte"})
        args.simd_tail=None
        with patch.object(kernel,"build_verified_kernel") as build:
            with self.assertRaises(ValueError):
                session._effect(43,1,2,0,0)
            build.assert_not_called()

    def test_retained_cli_uses_same_explicit_parameters_and_default(self):
        from hepta import cli, hia_program_tools, hia_verified_kernel as kernel
        source = simd_kernel_program("sum_u8").canonical_bytes
        base = ["build", "unused.hia", "-o", "unused.so", "--kind", "shared", "--target-isa", "sse2"]
        for unroll in (None, "1", "4"):
            argv = base + ([] if unroll is None else ["--simd-unroll", unroll, "--simd-tail", "byte"])
            with patch.object(hia_program_tools, "read_bounded", return_value=source), \
                 patch.object(kernel, "build_verified_kernel", return_value={"ok": False}) as build, \
                 patch.object(cli, "output_json"), \
                 redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(cli._reference_hia_main(argv), 1)
                expected = {"simd_isa": "sse2", "strategy": "auto"}
                if unroll is not None:
                    expected.update(strategy="simd", simd_unroll=int(unroll), simd_copy_tail="byte", simd_reduce_tail="byte")
                self.assertEqual(build.call_args.kwargs, expected)
        for args in (["--simd-unroll", "1"], ["--simd-tail", "byte"]):
            with patch.object(hia_program_tools, "read_bounded") as read, \
                 patch.object(kernel, "build_verified_kernel") as build, \
                 redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    cli._reference_hia_main(base + args)
                self.assertEqual(exc.exception.code, 2)
                read.assert_not_called()
                build.assert_not_called()


if __name__ == "__main__":
    unittest.main()
