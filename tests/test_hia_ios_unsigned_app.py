"""Pure Mach-O/data and real-file refusal controls; no Apple code executes."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import stat
import struct
import tempfile
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("_ios_builder_tested",ROOT/"tools/build_hia_ios_unsigned_app.py")
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)


def image(*, executable=False, platform=2, signature=False, original_symbol="_hia_apple_rt_malloc"):
    """Neutral two-instruction data; never compiled, loaded or called."""
    names=["_digest","_local_tail",original_symbol]
    if executable:names += ["_irrelevant_duplicate","_irrelevant_duplicate"]
    strings=bytearray(b"\0");offsets=[]
    for name in names:
        offsets.append(len(strings));strings.extend(name.encode()+b"\0")
    command_bytes=152+24+24+(24 if executable else 0)+(16 if signature else 0)
    text_at=(32+command_bytes+15)&-16
    base=0x100000000+text_at if executable else 0
    code=bytearray(struct.pack("<II",0x94000000,0xd65f03c0))
    if executable:
        # External malloc is a neutral return at the same text offset 16.
        struct.pack_into("<I",code,0,0x94000004)
        code.extend(b"\0"*8+struct.pack("<I",0xd65f03c0))
    raw=bytearray(b"\0"*text_at);raw.extend(code)
    raw.extend(b"\0"*(-len(raw)%8))
    reloc_at=len(raw)
    if not executable:raw.extend(struct.pack("<II",0,2|(0x2d<<24)))
    sym_at=len(raw)
    for i,name in enumerate(names):
        if executable:
            address=base+({0:0,1:4,2:16}.get(i,16))
            raw.extend(struct.pack("<IBBHQ",offsets[i],0x0f if i in (0,2) else 0x0e,1,0,address))
        elif i==2:raw.extend(struct.pack("<IBBHQ",offsets[i],1,0,0,0))
        else:raw.extend(struct.pack("<IBBHQ",offsets[i],0x0f if i==0 else 0x0e,1,0,i*4))
    string_at=len(raw);raw.extend(strings)
    if executable:
        segment=struct.pack("<II16sQQQQiiII",0x19,152,b"__TEXT",0x100000000,4096,0,len(raw),5,5,1,0)
    else:
        segment=struct.pack("<II16sQQQQiiII",0x19,152,b"",0,len(code),text_at,len(code),5,5,1,0)
    section=struct.pack("<16s16sQQIIIIIIII",b"__text",b"__TEXT",base,len(code),text_at,4,
                        0 if executable else reloc_at,0 if executable else 1,0x80000400,0,0,0)
    symbols=struct.pack("<6I",2,24,sym_at,len(names),string_at,len(strings))
    version=struct.pack("<6I",0x32,24,platform,15<<16,0,0)
    commands=segment+section+symbols+version
    if executable:commands+=struct.pack("<II",0x1b,24)+bytes(range(1,17))
    if signature:commands+=struct.pack("<IIII",0x1d,16,len(raw),0)
    raw[:32]=struct.pack("<8I",0xfeedfacf,0x100000c,0,2 if executable else 1,
                         3+int(executable)+int(signature),command_bytes,0x200000 if executable else 0,0)
    raw[32:32+len(commands)]=commands
    return bytes(raw)


class MachOFileBindingControls(unittest.TestCase):
    def test_whole_original_atom_and_only_declared_external_bl_are_bound(self):
        original=image();final=image(executable=True)
        row=b.bind_hia_text(original,final)
        self.assertEqual(row["bytes"],8)
        self.assertEqual(row["defined_symbols"],2)
        self.assertEqual(len(row["external_bl_fixups"]),1)
        self.assertTrue(row["original_text_all_bytes_compared"])
        self.assertFalse(row["actual_mapped_bytes_proved"])
        self.assertFalse(row["native_ios_execution"])

    def test_actual_final_ret_bytes_cannot_change(self):
        final=bytearray(image(executable=True));at=b.macho(bytes(final),2)["text"]["offset"]
        for offset in (0,4,5,6,7):
            changed=bytearray(final);changed[at+offset]^=1
            with self.subTest(offset=offset),self.assertRaises(ValueError):
                b.bind_hia_text(image(),bytes(changed))

    def test_original_relocation_must_be_exact_bl_and_runtime_symbol(self):
        original=bytearray(image());view=b.macho(bytes(original),1);t=view["text"]
        for offset in (t["offset"],t["reloc_offset"],t["reloc_offset"]+7):
            changed=bytearray(original);changed[offset]^=1
            with self.subTest(offset=offset),self.assertRaises(ValueError):
                b.bind_hia_text(bytes(changed),image(executable=True))
        with self.assertRaises(ValueError):
            b.bind_hia_text(image(original_symbol="_malloc"),image(executable=True,original_symbol="_malloc"))

    def test_original_symbol_cannot_be_reordered_inside_atom(self):
        final=bytearray(image(executable=True));commands=32;symbol_cmd=commands+152
        sym_at=struct.unpack_from("<I",final,symbol_cmd+8)[0]
        address=struct.unpack_from("<Q",final,sym_at+16+8)[0]
        struct.pack_into("<Q",final,sym_at+16+8,address+4)
        with self.assertRaises(ValueError):b.bind_hia_text(image(),bytes(final))

    def test_isa_platform_and_signature_are_not_inferred(self):
        for final in (image(executable=True,platform=1),image(executable=True,platform=7),
                      image(executable=True,signature=True),b"\x7fELF"+b"\0"*100):
            with self.assertRaises(ValueError):b.bind_hia_text(image(),final)
        changed=bytearray(image(executable=True));struct.pack_into("<I",changed,4,0x1000007)
        with self.assertRaises(ValueError):b.macho(bytes(changed),2)

    def test_unsigned_final_requires_uuid_pie_nonexec_stack_and_no_wx(self):
        final=image(executable=True)
        for at,value in ((24,0),(24,0x220000),(32+60,7)):
            changed=bytearray(final);struct.pack_into("<I",changed,at,value)
            with self.subTest(at=at,value=value),self.assertRaises(ValueError):b.macho(bytes(changed),2)
        changed=bytearray(final);uuid_at=32+152+24+24;changed[uuid_at+8:uuid_at+24]=b"\0"*16
        with self.assertRaises(ValueError):b.macho(bytes(changed),2)

    def test_macho_truncation_and_duplicate_relocation_are_refused(self):
        raw=image()
        for length in (0,31,32,80,len(raw)-1):
            with self.subTest(length=length),self.assertRaises((ValueError,struct.error)):
                b.bind_hia_text(raw[:length],image(executable=True))
        changed=bytearray(raw);struct.pack_into("<I",changed,32+72+60,2)
        with self.assertRaises(ValueError):b.bind_hia_text(bytes(changed),image(executable=True))

    def test_original_indivisible_atom_cannot_enable_subsections(self):
        original=bytearray(image());struct.pack_into("<I",original,24,0x2000)
        with self.assertRaises(ValueError):b.bind_hia_text(bytes(original),image(executable=True))


class PhysicalSourceControls(unittest.TestCase):
    def test_file_reader_reads_complete_real_bytes_and_rejects_symlink_fifo(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);path=root/"input";raw=b"first"+b"x"*131072+b"last";path.write_bytes(raw)
            actual,pin=b.read(path,len(raw));self.assertEqual(actual,raw);self.assertEqual(pin["bytes"],len(raw))
            with self.assertRaises(ValueError):b.read(path,len(raw)-1)
            alias=root/"alias";alias.symlink_to(path)
            with self.assertRaises(OSError):b.read(alias)
            fifo=root/"fifo";os.mkfifo(fifo)
            with self.assertRaises(ValueError):b.read(fifo)

    def test_complete_fd_and_path_replacement_is_detected(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"input";path.write_bytes(b"ordinary")
            real=os.read; changed=False
            def replace(fd,n):
                nonlocal changed
                part=real(fd,n)
                if part and not changed:
                    changed=True
                    other=Path(t)/"new";other.write_bytes(b"ordinary");os.replace(other,path)
                return part
            with mock.patch.object(b.os,"read",side_effect=replace),self.assertRaises(ValueError):
                b.read(path)

    def test_exact_directory_inventory_retains_new_member_and_remove_restore_events(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/"one").write_bytes(b"one")
            before=b.directory_inventory(root)
            (root/"extra").write_bytes(b"extra")
            self.assertNotEqual(before,b.directory_inventory(root))
            (root/"extra").unlink()
            self.assertNotEqual(before,b.directory_inventory(root))
            (root/"link").symlink_to(root/"one")
            with self.assertRaises(ValueError):b.directory_inventory(root)

    def test_relative_names_digest_and_integer_types_are_strict(self):
        for path in ("", "../x","/x","a//b","a/./b","a/../b","a\\b","a\0b",True):
            with self.subTest(path=path),self.assertRaises(ValueError):b.relative_name(path)
        for value in (True,1.0,"1",None):
            with self.assertRaises(ValueError):b.integer(value,0,2)
        for value in ("0"*64,"A"*64,"a"*63,True,None):
            with self.assertRaises(ValueError):b.digest(value)

    def test_app_source_manifest_cannot_omit_required_source_or_change_parent(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);manifest=root/"sources.json"
            for document in (
                {"schema":"hepta.hia.ios-app-sources.v1","parent":b.PARENT,"files":[]},
                {"schema":"hepta.hia.ios-app-sources.v1","parent":"1"*40,"files":[]},
                {"schema":"hepta.hia.ios-app-sources.v1","parent":b.PARENT,"files":[],"extra":True},
            ):
                raw=b.canonical(document);manifest.write_bytes(raw)
                with self.assertRaises(ValueError):b.admit_app_sources(root,manifest,sha256(raw).hexdigest())
            with self.assertRaises(ValueError):b.admit_app_sources(root,manifest,"f"*64)

    def test_app_metadata_requires_scene_and_no_signing_or_network_exception(self):
        value=b.application_plist("a"*64)
        self.assertEqual(value["UIApplicationSceneManifest"]["UISceneConfigurations"]["UIWindowSceneSessionRoleApplication"][0]
                         ["UISceneDelegateClassName"],"HIASceneDelegate")
        self.assertIn("NSLocalNetworkUsageDescription",value)
        self.assertNotIn("NSAppTransportSecurity",value)
        self.assertNotIn("NSBonjourServices",value)
        self.assertEqual(value["UIDeviceFamily"],[1,2])

    def test_bundle_refuses_self_described_scope_count_and_missing_full_inventory(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);manifest=root/"BUNDLE.json"
            for changes in ({"source_files":True},{"source_files":3925},{"native_apple_execution":True},
                            {"source_bytes":53264774}):
                value={"schema":"hepta.hia.apple-aarch64-prepared-bundle.v1","prepared":True,
                       "native_apple_execution":False,"source_files":3926,"source_bytes":53264775,"files":[]}
                value.update(changes);raw=b.canonical(value);manifest.write_bytes(raw)
                with self.assertRaises(ValueError):b.admit_bundle(root,sha256(raw).hexdigest())

    def test_parent_manifest_digest_is_not_relabelable(self):
        with self.assertRaises(ValueError):
            b.admit_parent_sources(Path("/not-opened"),b'{"schema":"hepta.hia.ios-prepared-parent-sources.v1"}')


if __name__=="__main__":
    unittest.main()
