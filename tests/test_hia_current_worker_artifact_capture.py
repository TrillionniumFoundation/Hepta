"""Finite original-policy/ELF controls; no Worker or native product is run."""
from __future__ import annotations

import copy
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import hia_current_worker_artifact_capture as contract
from tools import generate_hia_current_worker_artifact_capture as author
from tools import generate_hia_agent_artifact_capture as original
from tools import hia_current_worker_products as products
from tools import hia_current_worker_producer_prelude as producer
from tools import hia_current_worker_prepared_inputs as prepared
from tools.hia_native_adapter_binding import read_adapter_binding, elf_header
from tools.hia_release_prelude_recipe import decode_prelude

TAG = int.from_bytes(b"HIACAP01", "little")
CANARY = b"\xa7" * 32


def call(checked, raw, capacity, *, workspace=256):
    owners, backing = [], []
    for ident, data in ((-1, raw), (-2, b"\xcd" * capacity), (-3, bytes(workspace))):
        retained = bytearray(CANARY + data + CANARY)
        backing.append(retained)
        owners.append(_Owner(ident, memoryview(retained)[32:-32]))
    machine = _Machine(checked, 10_000_000, 64 << 20, None, 256)
    try:
        value = machine.invoke(checked.as_dict()["functions"][0],
                               [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0]
    finally:
        if bytes(owners[0].data) != raw or any(x[:32] != CANARY or x[-32:] != CANARY for x in backing):
            raise AssertionError("reference VM changed input or complete guarded boundaries")
    return value, bytes(owners[1].data), bytes(owners[2].data), machine.steps


def path_frame(root, user, limit=b"8192"):
    return struct.pack("<5Q", TAG, 1, len(root), len(user), len(limit)) + root + user + limit


def stat_bytes(*, size=3, mode=0o100600):
    raw = bytearray(144)
    for at, value in ((0, 11), (8, 22), (16, 1), (24, mode), (48, size),
                      (88, 101), (96, 102), (104, 103), (112, 104)):
        struct.pack_into("<Q", raw, at, value)
    return bytes(raw)


class ArtifactCaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(contract.__file__).resolve().parents[1]
        cls.start = (root / contract.START).read_bytes()
        cls.reader = (root / contract.READ).read_bytes()
        cls.source = contract.adapter_source(cls.start, cls.reader)
        cls.generated, cls.generation = author.render(cls.start, cls.reader)
        cls.policy = assemble_program(cls.generated[contract.POLICY])
        cls.packer = assemble_program(cls.generated[contract.PACKER])
        cls.binding = read_adapter_binding(cls.generated[contract.PACKER], cls.source, calls=1)

    def pack(self, image=b"\x31\xc0\xc3", capacity=8192):
        value, raw, work, steps = call(self.packer, contract.pack_request(image), capacity)
        self.assertGreater(value, 176)
        self.assertEqual(raw[value:], b"\xcd" * (capacity - value))
        self.assertEqual(work, bytes(len(work)))
        self.assertLess(steps, 10_000_000)
        return raw[:value]

    def policy_result(self, raw, wanted, capacity=256):
        value, out, work, steps = call(self.policy, raw, capacity)
        self.assertEqual(value, wanted)
        self.assertEqual(work, bytes(len(work)))
        self.assertLess(steps, 10_000_000)
        return out

    def test_01_original_two_transport_sources_are_exact(self):
        self.assertEqual((len(self.start), sha256(self.start).hexdigest()),
                         (3809, "14072c79f1892cafe5770a4f48b138b70ba0170c5ac2236c13a74b7aeed5c01b"))
        self.assertEqual((len(self.reader), sha256(self.reader).hexdigest()),
                         (539, "1af04ad83355fbbb3a5a8760b1c900e5d4b9b1f0d163ce8dea89a7e2cae7bf2a"))

    def test_02_projection_preserves_full_original_transport(self):
        second = self.reader.replace(b"capture_read_to_limit:\n", b"capture_read_to_limit:\n.Lcapture_read_to_limit:\n")
        suffix = b"\n.text\n" + second
        self.assertTrue(self.source.endswith(suffix))
        first = self.source[:-len(suffix)]
        first = first.replace(b" .byte 0xe8\ncapture_policy_hole:\n .long 0\n", b" call pager_hia_entry\n")
        first = first.replace(b" call .Lcapture_read_to_limit\n", b" call capture_read_to_limit\n")
        second = second.replace(b"capture_read_to_limit:\n.Lcapture_read_to_limit:\n", b"capture_read_to_limit:\n")
        self.assertEqual((first, second), (self.start, self.reader))

    def test_03_missing_duplicate_and_changed_application_calls_refused(self):
        needle = b" call pager_hia_entry\n"
        for value in (self.start.replace(needle, b""), self.start + needle,
                      self.start.replace(needle, b" jmp pager_hia_entry\n")):
            with self.subTest(case=sha256(value).hexdigest()), self.assertRaises(ValueError):
                contract.adapter_source(value, self.reader)

    def test_04_read_symbol_and_embedded_call_frame_must_remain_exact(self):
        for start, reader in ((self.start, self.reader + b"capture_read_to_limit:\n"),
                              (self.start.replace(b" call capture_read_to_limit\n", b""), self.reader),
                              (b".set HIA_COMPONENT_EMBEDDED_OBJECTS,1\n" + self.start, self.reader)):
            with self.subTest(size=len(start)+len(reader)), self.assertRaises(ValueError):
                contract.adapter_source(start, reader)

    def test_05_actual_assembler_has_one_policy_hole(self):
        self.assertEqual(len(self.binding[2]), 1)
        self.assertEqual(self.binding[1], self.generation["adapter_bytes"])
        self.assertEqual(self.binding[0].hex(), self.generation["adapter_sha256"])
        self.assertEqual(self.binding[2][0], self.generation["application_call_hole"])

    def test_06_policy_is_full_original_current_author_output(self):
        self.assertEqual(self.generated[contract.POLICY], render_assembly(original.document()).encode())
        raw = Path(original.__file__).read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "c6f8495eb6af15f24cae054e20eeaf2d2af83b0b019cb85510ba328179b9920c")

    def test_07_adapter_binding_rejects_one_source_byte_change(self):
        with self.assertRaises(ValueError):
            read_adapter_binding(self.generated[contract.PACKER], self.source + b"\n", calls=1)
        with self.assertRaises(ValueError):
            read_adapter_binding(self.generated[contract.PACKER], self.source, calls=2)

    def test_08_actual_vm_emits_complete_exact_elf(self):
        image = b"\x31\xc0\xc3"
        raw = self.pack(image)
        geometry = contract.verify_product(raw, image, self.binding)
        self.assertEqual(geometry["entry"], 0x4000b0)
        self.assertEqual(raw[-len(image):], image)
        self.assertEqual(struct.unpack_from("<2Q", raw, 96), (len(raw), len(raw)))

    def test_09_each_image_byte_is_preserved(self):
        for size in (1, 31, 257, 1025):
            image = bytes((i * 37) & 255 for i in range(size))
            with self.subTest(size=size):
                raw = self.pack(image)
                contract.verify_product(raw, image, self.binding)
                self.assertEqual(raw[-size:], image)

    def test_10_invalid_protocol_and_short_frames_do_not_write(self):
        for raw in (b"", b"HIACPK01", b"X" * 17, b"HIAFLT01" + struct.pack("<Q", 1) + b"x"):
            with self.subTest(raw=raw):
                status, out, _, _ = call(self.packer, raw, 256)
                self.assertEqual(status, 0xffffffff)
                self.assertEqual(out, b"\xcd" * 256)

    def test_11_extent_mismatch_is_not_a_valid_capture_product(self):
        for size in (0, 2, (1 << 64)-1):
            raw = contract.FRAME + struct.pack("<Q", size) + b"x"
            with self.subTest(size=size):
                status, out, _, _ = call(self.packer, raw, 256)
                self.assertEqual((status, out), (0xffffffff, b"\xcd" * 256))

    def test_12_exact_output_shortage_retains_all_bytes(self):
        raw = contract.pack_request(b"x")
        size = 176 + self.binding[1] + 1
        status, out, _, _ = call(self.packer, raw, size-1)
        self.assertEqual((status, out), (0xfffffffe, b"\xcd" * (size-1)))

    def test_13_original_one_mib_native_bound_is_preserved(self):
        image = b"x" * (contract.MAX_IMAGE - 16)
        raw = contract.FRAME + struct.pack("<Q", len(image)) + image
        status, out, _, _ = call(self.packer, raw, 256)
        self.assertEqual((status, out), (0xfffffffe, b"\xcd" * 256))
        status, out, _, _ = call(self.packer, raw + b"x", 256)
        self.assertEqual((status, out), (0xffffffff, b"\xcd" * 256))
        for image in (b"", bytearray(b"x"), b"x" * contract.MAX_IMAGE):
            with self.subTest(kind=type(image).__name__,size=len(image)), self.assertRaises(ValueError):
                contract.pack_request(image)

    def test_14_any_elf_envelope_corruption_is_rejected(self):
        image=b"image"; raw=self.pack(image)
        for at in (0, 16, 24, 64, 96, 104, 120):
            changed=bytearray(raw);changed[at]^=1
            with self.subTest(at=at), self.assertRaises(ValueError):
                contract.verify_product(bytes(changed),image,self.binding)

    def test_15_call_displacement_and_application_tail_are_exact(self):
        image=b"image"; raw=self.pack(image)
        for at in (176+self.binding[2][0]-1,176+self.binding[2][0],len(raw)-1):
            changed=bytearray(raw);changed[at]^=1
            with self.subTest(at=at), self.assertRaises(ValueError):
                contract.verify_product(bytes(changed),image,self.binding)

    def test_16_path_authorization_returns_all_original_components(self):
        out=self.policy_result(path_frame(b"/owned",b"/owned/a/./b",b"8388608"),0)
        self.assertEqual(struct.unpack_from("<2Q",out),(8388608,4))
        self.assertEqual(out[16:20],b"a\0b\0")
        self.assertEqual(out[20:],b"\xcd"*(len(out)-20))

    def test_17_outside_root_and_nonabsolute_path_are_refused(self):
        for root,path,status in ((b"/owned",b"/other/x",66),(b"",b"/x",66),
                                 (b"/owned",b"relative",65),(b"/owned",b"/owned",66)):
            with self.subTest(root=root,path=path):
                self.policy_result(path_frame(root,path),status)

    def test_18_parent_traversal_and_nul_are_refused(self):
        for path in (b"/owned/../x",b"/owned/x\0y"):
            with self.subTest(path=path):
                self.policy_result(path_frame(b"/owned",path),69)

    def test_19_canonical_root_and_double_slash_style_are_retained(self):
        for root,path,status in ((b"/owned/",b"/owned/x",70),(b"/a//b",b"/a/b/x",70),
                                 (b"/owned",b"//owned/x",66),(b"//owned",b"//owned/x",0)):
            with self.subTest(root=root,path=path):
                self.policy_result(path_frame(root,path),status)

    def test_20_capture_limit_remains_one_to_eight_mib(self):
        for limit in (b"0",b"8388609",b"-1",b"x",b"99999999"):
            with self.subTest(limit=limit):
                self.policy_result(path_frame(b"/owned",b"/owned/x",limit),64)

    def test_21_unknown_phase_and_wrong_lengths_are_refused(self):
        for raw in (b"",bytes(16),struct.pack("<2Q",TAG,4),struct.pack("<2Q",TAG,2),
                    struct.pack("<2Q",TAG,3)):
            with self.subTest(raw=raw):
                self.policy_result(raw,64)

    def test_22_before_read_is_regular_and_bounded(self):
        for size,mode,limit,status in ((3,0o100600,3,0),(4,0o100600,3,67),
                                       (3,0o040700,3,67),(3,0o100600,0,64),
                                       (3,0o100600,8388609,64)):
            raw=struct.pack("<3Q",TAG,2,limit)+stat_bytes(size=size,mode=mode)
            with self.subTest(size=size,mode=mode,limit=limit):
                self.policy_result(raw,status)

    def test_23_after_read_accepts_same_observed_file(self):
        metadata=stat_bytes()
        raw=struct.pack("<3Q",TAG,3,3)+metadata+metadata
        self.policy_result(raw,0)

    def test_24_after_read_identity_and_mutation_fields_are_checked(self):
        before=stat_bytes()
        for offset in (0,8,48,88,96,104,112):
            after=bytearray(before);after[offset]^=1
            with self.subTest(offset=offset):
                self.policy_result(struct.pack("<3Q",TAG,3,3)+before+after,68)

    def test_25_size_plus_one_and_truncation_are_rejected(self):
        metadata=stat_bytes()
        for read_count in (0,2,4):
            with self.subTest(read_count=read_count):
                self.policy_result(struct.pack("<3Q",TAG,3,read_count)+metadata+metadata,68)

    def test_26_capture_material_domain_has_exact_four_sources(self):
        self.assertEqual(products.ARTIFACT_CAPTURE,contract.MATERIALS)
        rows={name:{"path":"/captured/"+name,"bytes":1,"sha256":"0"*64,
                    "blob":"1"*40,"origin_commit":"2"*40} for name in contract.MATERIALS}
        encoded=lambda value:json.dumps({"schema":products.MATERIAL_SCHEMA,"sources":value}).encode()
        self.assertEqual(products.select_materials(encoded(rows),["artifact-capture"]),rows)
        for value in (dict(list(rows.items())[1:]),{**rows,"hia-artifact":next(iter(rows.values()))}):
            with self.subTest(size=len(value)),self.assertRaises(ValueError):
                products.select_materials(encoded(value),["artifact-capture"])

    def test_27_original_two_product_declarations_are_not_replaced(self):
        self.assertEqual(producer.PREREQUISITES,("owned-reference","read-carrier","artifact-capture"))
        self.assertEqual(len(products.OWNED)+len(products.READ),17)
        self.assertEqual(producer.PREREQUISITE_NAMES["owned-reference"],"hia-owned-reference-wire")
        self.assertEqual(producer.PREREQUISITE_NAMES["read-carrier"],"hia-agent-read-carrier")
        self.assertEqual(producer.PREREQUISITE_NAMES["artifact-capture"],contract.PRODUCT)

    def test_28_capture_is_not_an_alias_for_other_artifact_products(self):
        names=set(producer.PREREQUISITE_NAMES.values())
        self.assertIn(contract.PRODUCT,names)
        self.assertFalse(names&{"hia-artifact","hia-artifact-capture","hia-source-capture","hia-agent-discovery"})
        self.assertEqual(prepared.aliases("prerequisites")[contract.PRODUCT],
                         "current-producer-"+contract.PRODUCT)

    def test_29_same_prepared_pair_carries_all_three_products(self):
        names=tuple(producer.PREREQUISITE_NAMES.values())
        references={"current-producer-"+name:{"path":"/explicit/"+name,"bytes":1,"sha256":"a"*64} for name in names}
        first=decode_prelude(prepared.prepared_recipe("prerequisites",references).binary())
        selected=producer.AdmittedProducts("prerequisites",{},{},{},None,{},
            {name:{"path":"/explicit/"+name,"bytes":1,"sha256":"a"*64} for name in names},{},{})
        with mock.patch.object(producer.AdmittedProducts,"recheck",autospec=True) as check:
            second=decode_prelude(selected.prelude().binary())
        self.assertEqual(check.call_count,2)
        self.assertEqual(first["outputs"],second["imports"])
        self.assertEqual(second["outputs"],names)
        self.assertEqual(len(prepared.STAGE_PATHS["prerequisites"]),2)
        self.assertEqual(sum(node[0]==9 for node in first["nodes"]),3)

    def test_30_missing_third_producer_is_refused_before_dispatch(self):
        with mock.patch.object(producer,"current_context",side_effect=AssertionError("must not admit incomplete producers")):
            with self.assertRaisesRegex(ValueError,"all three"):
                producer.admit_prerequisites({},{},{},{"owned-reference":"/old1","read-carrier":"/old2"})

    def test_31_actual_build_method_keeps_full_three_stage_relation(self):
        with tempfile.TemporaryDirectory(prefix="capture-build-relationship-") as temporary:
            folder=Path(temporary)
            image=b"\x31\xc0\xc3"; packer_image=b"finite-pack-fixture"
            expected_product=self.pack(image)
            sources={contract.POLICY:self.generated[contract.POLICY],contract.PACKER:self.generated[contract.PACKER],
                     contract.START:self.start,contract.READ:self.reader}
            observations=[]
            class FiniteBuild(products.NativeBuild):
                def compile(inner,label,source,*,image=None,observe=False):
                    observations.append((label,source,image,observe))
                    raw={"capture-application":b"\x31\xc0\xc3","capture-packer":packer_image,
                         "capture-final":expected_product}[label]
                    path=folder/(label+".image.bin");path.write_bytes(raw)
                    return path,raw,{"finite_source_control":True,"produced_sha256":sha256(raw).hexdigest()}
            built,details=FiniteBuild(folder,folder/"B3",b"finite-compiler",sources,{}).artifact_capture()
            self.assertEqual(built,expected_product)
            self.assertEqual([x[0] for x in observations],["capture-application","capture-packer","capture-final"])
            self.assertEqual(observations[0][1],sources[contract.POLICY])
            self.assertEqual(observations[1][1],sources[contract.PACKER])
            self.assertEqual(observations[2][1],contract.pack_request(image))
            self.assertEqual(observations[2][2],folder/"capture-packer.image.bin")
            self.assertEqual(details["profile"],contract.PROFILE)
            self.assertEqual(details["transport"]["capture_limit_bytes"],8<<20)

    def test_32_actual_build_method_refuses_changed_predecessor(self):
        with tempfile.TemporaryDirectory(prefix="capture-build-drift-") as temporary:
            folder=Path(temporary); image=b"image"; product=self.pack(image)
            sources={contract.POLICY:self.generated[contract.POLICY],contract.PACKER:self.generated[contract.PACKER],
                     contract.START:self.start,contract.READ:self.reader}
            class FiniteBuild(products.NativeBuild):
                def compile(inner,label,source,*,image=None,observe=False):
                    raw={"capture-application":b"image","capture-packer":b"finite-packer","capture-final":product}[label]
                    path=folder/(label+".image.bin");path.write_bytes(raw)
                    if label=="capture-final":
                        (folder/"capture-application.image.bin").write_bytes(b"changed")
                    return path,raw,{}
            with self.assertRaisesRegex(ValueError,"complete ELF changed"):
                FiniteBuild(folder,folder/"B3",b"compiler",sources,{}).artifact_capture()


if __name__ == "__main__":
    unittest.main()
