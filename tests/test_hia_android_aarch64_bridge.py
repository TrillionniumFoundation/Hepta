"""Pure byte/physical-source controls; no target, socket, compiler or device call."""
from __future__ import annotations
from hashlib import sha1,sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from tools import hia_android_aarch64_bridge as bridge
from tools import hia_android_aarch64_sources as sources
from tools import build_hia_android_aarch64_app as builder

ROOT=Path(__file__).resolve().parents[1]


class OriginalBridgeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # This file is the already qualified original Linux artifact, not an
        # invented success fixture. Absence is a refusal, never a skipped gate.
        path=os.environ.get("HIA_ANDROID_ORIGINAL_LINUX_ARTIFACT",
             str(ROOT/"tests/fixtures/hia_android_aarch64/original-linux-7c8.zip"))
        cls.original=Path(path).read_bytes()
        cls.selected,cls.provenance=bridge.original_inputs(cls.original)
        cls.object=cls.selected["core.o"];cls.linux=cls.selected["program.elf"]
        cls.binding,_=bridge.bind_payload(cls.linux,cls.object,kind=2,anchors=False)
        cls.retained={p.name:p.read_bytes() for p in (ROOT/"examples/hia_android_aarch64/retained").iterdir()}

    def test_complete_original_archive_denominator(self):
        self.assertEqual((self.provenance["archive_members"],self.provenance["archive_bytes"]),(904,14222061))
        self.assertEqual(sha256(self.selected["core.json"]).hexdigest(),bridge.CORE_SHA256)
        spec=json.loads(self.selected["SCENARIO.json"])
        self.assertEqual(spec["counters"],[104,104,0,0])
        self.assertEqual(len(spec["rows"]),36)

    def test_whole_original_zip_byte_changes_refused(self):
        for at in (0,512,len(self.original)//2,len(self.original)-1):
            data=bytearray(self.original);data[at]^=1
            with self.subTest(at=at),self.assertRaises(ValueError):bridge.original_inputs(bytes(data))
        with self.assertRaises(ValueError):bridge.original_inputs(self.original+b"\0")

    def test_complete_original_core_oracle(self):
        spec=json.loads(self.selected["SCENARIO.json"])
        expected=[]
        for byte,size in bridge.PAIR_INPUTS:
            digest=sha256(bytes([byte])*size).digest()
            expected.extend(int.from_bytes(digest[i:i+8],"little") for i in range(0,32,8))
        self.assertEqual([row["expected"] for row in spec["rows"]],expected)

    def test_actual_linux_131_call26_and_complete_text(self):
        code,functions,relocations=bridge.object_contract(self.object)
        self.assertEqual((len(code),len(functions),len(relocations)),(40472,7,131))
        self.assertEqual(len(self.binding["relocations"]),131)
        self.assertEqual(self.binding["payload_sha256"],"6c3ccde6de737285855e1f9e89ee6151ddb354c6f7bbb50346d74c4658614ac4")

    def test_every_actual_call26_word_mutation_refused(self):
        for row in self.binding["relocations"]:
            data=bytearray(self.linux);at=self.binding["payload_file_offset"]+row["offset"];data[at]^=1
            with self.subTest(offset=row["offset"]),self.assertRaises(ValueError):
                bridge.bind_payload(bytes(data),self.object,kind=2,anchors=False)

    def test_nonrelocated_first_last_and_interior_bytes_refused(self):
        excluded={r["offset"]+i for r in self.binding["relocations"] for i in range(4)}
        for offset in (0,1,2,3,257,8191,16385,32769,40471):
            self.assertNotIn(offset,excluded)
            data=bytearray(self.linux);data[self.binding["payload_file_offset"]+offset]^=128
            with self.subTest(offset=offset),self.assertRaises(ValueError):
                bridge.bind_payload(bytes(data),self.object,kind=2,anchors=False)

    def test_changed_original_object_refused(self):
        for at in (0,64,40000,len(self.object)-1):
            data=bytearray(self.object);data[at]^=1
            with self.subTest(at=at),self.assertRaises(ValueError):bridge.object_contract(bytes(data))

    def test_actual_runtime_symbol_address_substitution_refused(self):
        _,sections,_,symbols,_,sym_index=bridge.elf(self.linux,2)
        for name in ("abort","calloc","free","memset","digest","__hia_aarch64_fn_1"):
            indexes=[i for i,s in enumerate(symbols) if s[0]==name]
            self.assertEqual(len(indexes),1)
            at=sections[sym_index][4]+24*indexes[0]+8
            data=bytearray(self.linux);value=struct.unpack_from("<Q",data,at)[0]
            struct.pack_into("<Q",data,at,value+4)
            with self.subTest(symbol=name),self.assertRaises(ValueError):
                bridge.bind_payload(bytes(data),self.object,kind=2,anchors=False)

    def test_linux_execution_cannot_be_relabelled_android(self):
        with self.assertRaises(ValueError):bridge.inspect_android(self.linux,self.object)
        for kind,anchors in ((True,False),(2,0),(3,1)):
            with self.assertRaises(ValueError):bridge.bind_payload(self.linux,self.object,kind=kind,anchors=anchors)

    def test_android_anchors_not_implicitly_inferred(self):
        with self.assertRaises(ValueError):bridge.bind_payload(self.linux,self.object,kind=2,anchors=True)

    def test_caller_complete_36_case_body_is_unchanged(self):
        old=self.selected["runtime.c"];new=sources.runtime_source(old)
        start=old.index(b"static int smoke(void)");end=old.index(b"__attribute__((noreturn)) void _start")
        self.assertIn(old[start:end],new)
        self.assertIn(b"successful_allocations != 104 || releases != 104 || outstanding != 0 || denied_allocations != 0",new)
        self.assertEqual(new.count(b"int hia_android_finite_cases(void) { return smoke(); }"),1)

    def test_counter_wrapper_only_reads_and_original_allocators_unchanged(self):
        new=sources.runtime_source(self.selected["runtime.c"])
        for name in (b"void *malloc",b"void free",b"void *memcpy",b"void *memmove",b"void *memset"):
            self.assertIn(name,new)
        wrapper=sources.COUNTER_WRAPPER
        self.assertNotIn(b"successful_allocations =",wrapper)
        self.assertNotIn(b"outstanding =",wrapper)
        self.assertNotIn(b"releases =",wrapper)

    def test_owner_budget_and_original_cleanup_body_preserved(self):
        old=self.retained["caller.c"];new=sources.observer_source(old)
        begin=old.index(b"    int status=0,timed_out=0,reaped=0")
        end=old.index(b"__attribute__((used,noreturn,visibility",begin)
        self.assertIn(old[begin:end],new)
        for term in (b"UINT64_C(268435456)",b"UINT64_C(3000000000)",b"UINT64_C(250000000)",
                     b"set_limit(RLIMIT_CPU_VALUE,2)",b"owned parent-death signal"):
            self.assertIn(term,new)
        self.assertIn(b"hia_android_finite_cases()==0",new)

    def test_java_is_new_package_and_single_explicit_v9(self):
        raw=sources.java_source(self.retained["MainActivity.java"])
        self.assertIn(b"package org.hepta.directarm64.v9;",raw)
        self.assertNotIn(b".put(\"version\",8)",raw)
        self.assertNotIn(b"version == 8",raw);self.assertNotIn(b"version==8",raw)
        self.assertIn(b"hepta.hia.android-aarch64-v9-apk-input.v1",raw)
        self.assertIn(b"complete original allocator counters",raw)

    def test_java_original_unknown_and_atomic_commit_sequence_preserved(self):
        old=self.retained["MainActivity.java"];new=sources.java_source(old)
        for start,end in ((b'        require(!state.has("pending"),"PENDING_EXECUTION_OUTCOME_UNKNOWN");',
                           b'        JSONObject receipt = answer.put("status","EXECUTED")'),
                          (b'        byte[] encoded = (receipt.toString()+"\\n").getBytes',b'    }\n}')):
            at=old.index(start);to=old.index(end,at)
            self.assertIn(old[at:to],new)
        self.assertIn(b"recoverCommittedReceipt(state,manifest,bundleHash);",new)

    def test_all_source_recipes_refuse_unregistered_original_bytes(self):
        for function,raw in ((sources.runtime_source,self.selected["runtime.c"]),
                             (sources.observer_source,self.retained["caller.c"]),
                             (sources.java_source,self.retained["MainActivity.java"]),
                             (sources.android_manifest,self.retained["AndroidManifest.xml"])):
            with self.subTest(function=function.__name__),self.assertRaises(ValueError):function(raw+b"\n")


class SourceCustodyControls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()/"source";self.root.mkdir()
        rows={}
        for name in builder.SOURCE_PATHS:
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);raw=(name+"\n").encode()
            p.write_bytes(raw);p.chmod(0o644)
            rows[name]={"bytes":len(raw),"sha256":sha256(raw).hexdigest(),
                        "git_blob":sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),"mode":0o644}
        self.document={"schema":"hepta.hia.android-aarch64-app-source.v1","parent_source":bridge.SOURCE,
                       "retained_android_source":bridge.LEGACY_SOURCE,"files":rows}
        self.manifest=Path(self.tmp.name)/"APP_SOURCE_PINS.json"
        self.refresh()
    def refresh(self):
        self.raw=builder.canonical(self.document);self.manifest.write_bytes(self.raw);self.digest=sha256(self.raw).hexdigest()
    def admit(self):return builder.source_admission(self.root,self.manifest,self.digest)

    def test_actual_files_complete_byte_blob_mode_admission(self):
        _,got=self.admit();self.assertEqual(set(got["files"]),set(builder.SOURCE_PATHS))

    def test_missing_source_member_rejected(self):
        self.document["files"].pop(builder.SOURCE_PATHS[0]);self.refresh()
        with self.assertRaises(ValueError):self.admit()

    def test_bool_size_or_mode_not_exact_integer(self):
        for field in ("bytes","mode"):
            self.document["files"][builder.SOURCE_PATHS[0]][field]=True;self.refresh()
            with self.subTest(field=field),self.assertRaises(ValueError):self.admit()

    def test_changed_file_same_length_rejected(self):
        p=self.root/builder.SOURCE_PATHS[0];raw=p.read_bytes();p.write_bytes(b"X"+raw[1:])
        with self.assertRaises(ValueError):self.admit()

    def test_changed_mode_rejected(self):
        (self.root/builder.SOURCE_PATHS[0]).chmod(0o600)
        with self.assertRaises(ValueError):self.admit()

    def test_file_symlink_refused_without_reading_target(self):
        p=self.root/builder.SOURCE_PATHS[0];target=p.with_name("target");p.rename(target);p.symlink_to(target)
        with self.assertRaises(OSError):self.admit()

    def test_directory_symlink_refused(self):
        p=self.root/"tools";target=self.root/"other-tools";p.rename(target);p.symlink_to(target, target_is_directory=True)
        with self.assertRaises(ValueError):self.admit()

    def test_root_symlink_refused(self):
        root=self.root;self.root=root.with_name("alias");self.root.symlink_to(root,target_is_directory=True)
        with self.assertRaises(ValueError):self.admit()

    def test_manifest_original_full_hash_required(self):
        self.manifest.write_bytes(self.raw+b" ")
        with self.assertRaises(ValueError):self.admit()

    def test_parent_cannot_be_relabelled_current_common(self):
        self.document["parent_source"]="c3796719e1a57028d33ae3de28a67a39c14466d1";self.refresh()
        with self.assertRaises(ValueError):self.admit()


if __name__=="__main__":unittest.main()
