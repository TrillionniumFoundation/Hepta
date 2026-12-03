"""Refuse mixed/foreign release compiler bindings without weakening the old DAG."""
from hashlib import sha256
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest

from tools import hia_release_compiler_bindings as bindings

ROOT=Path(__file__).resolve().parents[1]

class ReleaseCompilerBindingTests(unittest.TestCase):
    def plan(self,name):
        return (ROOT/("examples/hia_bootstrap/release_stage_"+name+".hiastd")).read_bytes()

    def test_all_fourteen_complete_inverse_and_idempotence(self):
        nodes=publications=0
        for name,authority in bindings.PLANS.items():
            with self.subTest(name=name):
                new,old,sites=bindings.projected(self.plan(name),name)
                self.assertEqual(bindings.pin(old),{key:authority[key] for key in ("bytes","sha256")})
                self.assertEqual(bindings.projected(new,name)[0],new)
                self.assertEqual(bindings.projected(new,name)[1],old)
                original=bindings.parse(old);current=bindings.parse(new)
                allowed={p for row in sites for p in range(row["offset"],row["offset"]+row["bytes"])}
                self.assertTrue(all(a==b or i in allowed for i,(a,b) in enumerate(zip(old,new,strict=True))))
                self.assertEqual([(x.ordinal,x.operation,x.identity,x.payload_offset,len(x.payload)) for x in original],
                                 [(x.ordinal,x.operation,x.identity,x.payload_offset,len(x.payload)) for x in current])
                for a,b in zip(original,current,strict=True):
                    if a.args!=b.args:
                        self.assertEqual(a.operation,15)
                        self.assertEqual(a.args[0],b.args[0])
                        self.assertTrue(a.args[1]==b.args[1]==0 or a.args[2]==b.args[2]==64)
                nodes+=len(original);publications+=sum(x.operation==7 for x in original)
        self.assertEqual((len(bindings.PLANS),nodes,publications),(14,14224,28))

    def test_mixed_old_and_new_bindings_are_refused(self):
        new,old,sites=bindings.projected(self.plan("value"),"value")
        changed=next(x for x in sites if x["old"]!=x["new"])
        mixed=bytearray(new);at=changed["offset"]
        mixed[at:at+changed["bytes"]]=bytes.fromhex(changed["old"])
        with self.assertRaises(ValueError):bindings.projected(bytes(mixed),"value")
        self.assertNotEqual(new,old)

    def test_foreign_compiler_and_noncompiler_guards_are_refused(self):
        new,old,sites=bindings.projected(self.plan("llvm_public"),"llvm_public")
        for original in (old,new):
            compiler=next(x for x in sites if x["role"]=="source_builder" and x["kind"]=="sha256")
            foreign=bytearray(original);foreign[compiler["offset"]]^=1
            with self.assertRaises(ValueError):bindings.projected(bytes(foreign),"llvm_public")
            covered={row["offset"] for row in sites}
            product=next(x for x in bindings.parse(original) if x.operation==12
                         and len(x.payload)==32 and x.payload_offset not in covered)
            foreign=bytearray(original);foreign[product.payload_offset]^=1
            with self.assertRaises(ValueError):bindings.projected(bytes(foreign),"llvm_public")

    def test_kit_body_footer_and_whole_frame_guards_are_preserved(self):
        for name in ("service_slot_lease","service_slot_lease_entry"):
            new,old,sites=bindings.projected(self.plan(name),name)
            kinds={x["kind"] for x in sites}
            self.assertTrue({"slice_extent","footer_offset","footer","sha256","bytes"}<=kinds)
            for kind in ("slice_extent","footer_offset","footer"):
                row=next(x for x in sites if x["kind"]==kind)
                bad=bytearray(new);bad[row["offset"]]^=1
                with self.assertRaises(ValueError):bindings.projected(bytes(bad),name)
            frame=next(x for x in sites if x["role"]=="small_kit_frame" and x["kind"]=="sha256")
            bad=bytearray(new);bad[frame["offset"]]^=1
            with self.assertRaises(ValueError):bindings.projected(bytes(bad),name)
            self.assertEqual(bindings.pin(old)["sha256"],bindings.PLANS[name]["sha256"])

    def test_full_topology_and_eof_are_authority(self):
        new,_,_=bindings.projected(self.plan("proof"),"proof")
        n=next(x for x in bindings.parse(new) if x.operation==8)
        bad=bytearray(new);struct.pack_into("<Q",bad,n.offset+32,n.args[1])
        with self.assertRaises(ValueError):bindings.projected(bytes(bad),"proof")
        for raw in (new[:-1],new+b"\0",new[:24]+new[25:]):
            with self.assertRaises(ValueError):bindings.projected(raw,"proof")
        with self.assertRaises(ValueError):bindings.projected(new,"proof",profile="auto")

    def test_public_depot_receipt_and_product_guard_remain_exact(self):
        new,old,sites=bindings.projected(self.plan("llvm_public"),"llvm_public")
        oldnodes=bindings.parse(old);newnodes=bindings.parse(new)
        document=b"docs/HIA_NATIVE_PROGRAM_LLVM_PUBLIC_DEPOT_RELEASE_BUILD.json"
        matches=[i for i,n in enumerate(oldnodes) if document in n.payload]
        self.assertEqual(len(matches),1)
        self.assertEqual(oldnodes[matches[0]],newnodes[matches[0]])
        changed={x["ordinal"] for x in sites}
        for original,current in zip(oldnodes,newnodes,strict=True):
            if original.ordinal not in changed:self.assertEqual(original,current)
        self.assertEqual([x.payload for x in oldnodes if x.operation==7],
                         [b"hia-program-llvm-public.so"])

    def test_exact_current_source_profile_and_each_companion_are_required(self):
        bindings.verify_sources(ROOT)
        with TemporaryDirectory() as directory:
            root=Path(directory);base=root/"examples/hia_bootstrap";base.mkdir(parents=True)
            for name in bindings.SOURCE_INPUTS:(base/name).write_bytes((ROOT/bindings.PROGRAMS/name).read_bytes())
            bindings.verify_sources(root)
            for name in bindings.SOURCE_INPUTS:
                original=(base/name).read_bytes();(base/name).write_bytes(original+b"\n")
                with self.assertRaises(ValueError):bindings.verify_sources(root)
                (base/name).write_bytes(original)


    def test_composite_guards_bind_only_exact_constructed_artifacts(self):
        self.assertEqual({name:len(rows) for name,rows in bindings.DERIVED_GUARDS.items()},
                         {"generation_sidecar":9,"generation_root":1})
        for name,guards in bindings.DERIVED_GUARDS.items():
            new,old,sites=bindings.projected(self.plan(name),name)
            nodes=bindings.parse(new)
            for guard in guards:
                row=next(x for x in sites if x["ordinal"]==guard["literal_ordinal"])
                self.assertEqual(row["target_handle"],guard["target_handle"])
                for original in (old,new):
                    bad=bytearray(original);bad[row["offset"]]^=1
                    with self.assertRaises(ValueError):bindings.projected(bytes(bad),name)
                measurement=nodes[guard["measure_ordinal"]]
                bad=bytearray(new);struct.pack_into("<Q",bad,measurement.offset+32,1)
                with self.assertRaises(ValueError):bindings.projected(bytes(bad),name)
        # The root consumes the exact published sidecar identity; its own final
        # product stays covered by the unchanged historical guard.
        imported=bindings.DERIVED_TARGETS["generation_root"]["310"]
        published=bindings.DERIVED_TARGETS["generation_sidecar"]["841"]
        self.assertEqual(imported["current"],published["current"])
        self.assertEqual(imported["legacy"],published["legacy"])
        self.assertEqual(bytes.fromhex(imported["node"]["payload_hex"]),
                         b"hia-generation-sidecar-component.so")

    def test_derived_publication_guard_cannot_authorize_another_value(self):
        name="generation_sidecar";new,_,_=bindings.projected(self.plan(name),name)
        publication=next(x for x in bindings.parse(new) if x.operation==7)
        self.assertEqual(publication.args,(841,843))
        bad=bytearray(new);struct.pack_into("<Q",bad,publication.offset+32,836)
        with self.assertRaises(ValueError):bindings.projected(bytes(bad),name)
        # A derived artifact identity cannot replace an ordinary compiler,
        # source, or independent noncompiler product guard.
        for name in ("llvm_public","generation_frontend","generation_prepare"):
            new,_,sites=bindings.projected(self.plan(name),name)
            covered={row["offset"] for row in sites}
            guard=next(x for x in bindings.parse(new) if x.operation==12
                       and len(x.payload)==32 and x.payload_offset not in covered)
            bad=bytearray(new)
            bad[guard.payload_offset:guard.payload_offset+32]=bytes.fromhex(
                bindings.DERIVED_TARGETS["generation_sidecar"]["841"]["current"]["sha256"])
            with self.assertRaises(ValueError):bindings.projected(bytes(bad),name)

if __name__=="__main__":unittest.main()
