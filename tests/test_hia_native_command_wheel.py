"""Custody and readback controls for the native collection wheel interface."""
from pathlib import Path
from hashlib import sha256
import ast
from contextlib import contextmanager
import json
import os
import tempfile
import unittest
from unittest import mock

from tools import build_hia_native_command_wheel as builder
from tools import qualify_native_wheel_dispatch as dispatch
from tools.generate_hia_source_release_cold_admit import CONTRACT_PATH
from tests.test_hia_native_wheel_collection import (
    ARTIFACTS, collection, request, elf, construct_packer_binary,
)


@contextmanager
def metadata_fixture():
    # Stub only the separately tested release-contract validator so these
    # controls exercise the additional selected-profile binding in isolation.
    with tempfile.TemporaryDirectory(prefix="hia-wheel-metadata-test-") as folder:
        root=Path(folder)
        catalog=("\n".join([
            "stage\t33\t144","stage\t33\tnative-release-dag-collection",
            "resource\t33\t"+builder.STAGE,
            *["output\t33\t"+name for name in ("hia-release-set","hia-directory-release-set",
                                               "hia-release-set-finalize","hia-subprocess-set")]
        ])+"\n").encode()
        files={}
        for name in (builder.CATALOG,builder.STAGE,builder.POLICY,builder.PACKER,builder.CARRIER):
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True)
            raw=catalog if name==builder.CATALOG else name.encode()
            path.write_bytes(raw);files[name]=sha256(raw).hexdigest()
        contract={"source_identity":{"files":files}}
        contract_path=root/CONTRACT_PATH
        contract_path.parent.mkdir(parents=True,exist_ok=True)
        contract_path.write_text(json.dumps(contract))
        with mock.patch.object(builder,"ROOT",root),mock.patch(
                "tools.hia_release_contract.validate_release_contract",return_value=contract):
            yield root,contract


class NativeWheelInterfaceCustodyTests(unittest.TestCase):
    def test_metadata_is_selected_by_checked_source(self):
        with metadata_fixture() as (root,contract):
            self.assertEqual(builder.expected_wheel_metadata(root),(builder.METADATA,builder.WHEEL))

    def test_metadata_rejects_stale_native_owner(self):
        with metadata_fixture() as (root,contract):
            (root/builder.POLICY).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"absent or stale"):
                builder.expected_wheel_metadata(root)

    def test_metadata_rejects_unselected_collection(self):
        with metadata_fixture() as (root,contract):
            raw=(root/builder.CATALOG).read_bytes().replace(b"native-release-dag-collection",b"native-release-dag-other")
            (root/builder.CATALOG).write_bytes(raw)
            contract["source_identity"]["files"][builder.CATALOG]=sha256(raw).hexdigest()
            with self.assertRaisesRegex(ValueError,"select one collection"):
                builder.expected_wheel_metadata(root)

    def test_metadata_rejects_product_mismatch(self):
        with metadata_fixture() as (root,contract):
            raw=(root/builder.CATALOG).read_bytes().replace(b"output\t33\thia-subprocess-set\n",b"")
            (root/builder.CATALOG).write_bytes(raw)
            contract["source_identity"]["files"][builder.CATALOG]=sha256(raw).hexdigest()
            with self.assertRaisesRegex(ValueError,"publication contract"):
                builder.expected_wheel_metadata(root)

    def test_metadata_rejects_missing_authority_entry(self):
        with metadata_fixture() as (root,contract):
            del contract["source_identity"]["files"][builder.CARRIER]
            with self.assertRaisesRegex(ValueError,"absent or stale"):
                builder.expected_wheel_metadata(root)

    def test_native_compile_receipt_binds_actual_flat_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);compiler=root/"compiler";compiler.write_bytes(b"compiler")
            source=root/"source";path=source/builder.POLICY;path.parent.mkdir(parents=True);path.write_bytes(b"source")
            produced=root/"produced";produced.write_bytes(b"flat")
            receipt={"status":"returned","abi_status":0,"core_u32":4,
                     "artifact_sha256":sha256(b"compiler").hexdigest(),
                     "image_sha256":sha256(b"compiler").hexdigest(),
                     "input_sha256":sha256(b"source").hexdigest(),
                     "source_sha256":sha256(b"source").hexdigest(),
                     "input_bytes":6,"source_unchanged":True,
                     "forbidden_compiler_modules_loaded":[],
                     "produced_bytes":4,"produced_sha256":"00"*32}
            with mock.patch("tools.qualify_hia_selfhost.compile_stage",return_value=(produced,receipt)):
                with self.assertRaisesRegex(ValueError,"actual produced bytes"):
                    builder._construct_writer(source,compiler,root/"output",
                                               {builder.POLICY:sha256(b"source").hexdigest()})

    def test_regular_input_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/"source").write_bytes(b"x")
            (root/"link").symlink_to(root/"source")
            with self.assertRaises(OSError):
                builder.pin(root/"link")

    def test_legacy_inventory_and_all_original_native_gates_remain_exact(self):
        tree=ast.parse(Path(dispatch.__file__).read_text())
        build=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="build")
        profile=next(n for n in build.body if isinstance(n,ast.If)
                     and ast.unparse(n.test)=="release_format == 'package'")
        self.assertEqual(sha256(ast.dump(profile.body[0]).encode()).hexdigest(),
                         "ee507c37837b91c054c37f7b60ab5615d27b8c8c111989ed33215bb365ea5fcf")
        original_gates=next(n for n in build.body if isinstance(n,ast.Try))
        self.assertEqual(sha256(ast.dump(original_gates).encode()).hexdigest(),
                         "77ffabf450f540503dd48fe228fe6750f0faf6513c5113ecf0f1083f16d34788")


@unittest.skipUnless(ARTIFACTS,"set HIA_NATIVE_WHEEL_SET_ARTIFACTS to compiled native images")
class NativeWheelInterfaceExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary=construct_packer_binary(ARTIFACTS)
        cls.original=elf(b"ordinary")
        cls.replacement=elf(b"wheel-qualified")
        cls.groups=[[(b"a.data",0o400,b"alpha"),(b"hia",0o500,cls.original)],
                    [(b"z.data",0o400,b"omega")]]
        cls.package=collection(cls.groups)
        cls.inventory=[{"name":name.decode(),"mode":mode,"bytes":len(data),"sha256":sha256(data).hexdigest()}
                       for group in cls.groups for name,mode,data in group]
        cls.original_pin={"bytes":len(cls.original),"sha256":sha256(cls.original).hexdigest()}
        cls.replacement_pin={"bytes":len(cls.replacement),"sha256":sha256(cls.replacement).hexdigest()}
        cls.package_pin={"bytes":len(cls.package),"sha256":sha256(cls.package).hexdigest()}

    @contextmanager
    def native_output(self):
        with tempfile.TemporaryDirectory(prefix="hia-wheel-interface-native-") as folder:
            root=Path(folder);package=root/"store.hiapack";package.write_bytes(self.package)
            wire=root/"request";volumes=builder._request_file(
                package,self.package_pin,self.original_pin,self.replacement,wire)
            self.assertEqual(wire.read_bytes(),request(self.package,self.original,self.replacement))
            self.assertEqual(volumes,2)
            wheel=root/"wheel";execution=builder._run_writer(self.binary,wire,wheel,root/"stderr")
            self.assertEqual(execution["returncode"],0)
            yield wheel

    def test_actual_native_stream_and_complete_builder_readback(self):
        with self.native_output() as wheel:
            members=builder._verify_wheel(wheel,self.inventory,self.original_pin,
                                          self.replacement_pin,self.package_pin,2)
            self.assertEqual(len(members),len(self.inventory)+4)
            self.assertEqual(next(m for m in members if m["name"]==builder.PREFIX+"hia")["sha256"],
                             self.replacement_pin["sha256"])

    def test_readback_rejects_omitted_release_member(self):
        with self.native_output() as wheel:
            with self.assertRaisesRegex(ValueError,"complete ordered release"):
                builder._verify_wheel(wheel,self.inventory[:-1],self.original_pin,
                                      self.replacement_pin,self.package_pin,2)

    def test_readback_rejects_wrong_qualified_dispatcher(self):
        with self.native_output() as wheel:
            wrong=dict(self.replacement_pin,sha256="00"*32)
            with self.assertRaisesRegex(ValueError,"member bytes or mode"):
                builder._verify_wheel(wheel,self.inventory,self.original_pin,wrong,self.package_pin,2)

    def test_request_rejects_wrong_package_capture(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);package=root/"store.hiapack";package.write_bytes(self.package)
            wrong=dict(self.package_pin,sha256="00"*32)
            with self.assertRaisesRegex(ValueError,"package bytes changed"):
                builder._request_file(package,wrong,self.original_pin,self.replacement,root/"request")


if __name__=="__main__":
    unittest.main()
