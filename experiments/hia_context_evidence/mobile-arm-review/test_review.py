"""Negative controls on copies in memory. No JVM, dynamic library or emulator launches."""
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review as r


def flip(data, offset, mask=1):
    return data[:offset]+bytes([data[offset]^mask])+data[offset+1:]


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = ARTIFACT.read_bytes()
        cls.java, cls.lib, cls.so = r.unpack(cls.raw)
        with ZipFile(BytesIO(cls.raw)) as z, ZipFile(BytesIO(z.read("classes.jar"))) as j:
            cls.code = j.read(r.CLASS+".class")

    def test_observation(self):
        record = json.loads((r.HERE/"observed.json").read_bytes())
        modeled = record.pop("modeled_calls")
        current = json.loads(json.dumps(r.review(ARTIFACT,False)))
        self.assertIsNone(current.pop("modeled_calls"))
        self.assertEqual(record,current)
        self.assertEqual(modeled["signed_results"],[y for _,y in self.java["cases"]])
        prior = json.loads((r.HERE.parent/"weighted-jni"/"observed.json").read_bytes())
        self.assertEqual(record["elf_contract"]["export"],prior["jni_export"])
        self.assertEqual(record["class_contract"]["descriptor"],prior["descriptor"])
        self.assertEqual(record["elf_sha256"],prior["android_library_sha256"])
        self.assertEqual(record["body_sha256"],prior["hia_body_sha256"])

    def test_binding_requires_real_method_not_matching_utf8(self):
        # Remove ACC_STATIC without altering the descriptor constant.
        self.assertIn(b"(JJJJ)J",flip(self.code,0x20a,8))
        with self.assertRaisesRegex(ValueError, "public static native"):
            r.parse(flip(self.code,0x20a,8))
        with self.assertRaisesRegex(ValueError, "descriptor"):
            r.parse(self.code.replace(b"(JJJJ)J",b"(JIJJ)J"))

    def test_library_string_and_initializer_target(self):
        with self.assertRaisesRegex(ValueError, "wrong library load"):
            r.parse(self.code.replace(b"hia_weighted_jni",b"hia_weighted_bad"))
        # Reference the weighted method rather than System.loadLibrary.
        self.assertEqual(self.code[0x2aa],44)
        with self.assertRaisesRegex(ValueError, "wrong library load"):
            r.parse(flip(self.code,0x2aa,44^15))

    def test_wrong_invocation_constant_and_branch(self):
        with self.assertRaisesRegex(ValueError, "wrong smoke call"):
            r.parse(flip(self.code,0x235,15^44))
        with self.assertRaisesRegex(ValueError, "wrong smoke constants"):
            r.parse(flip(self.code,0x229,7^9))
        for i in (0x23c,0x23e,0x270,0x272):
            with self.assertRaisesRegex(ValueError, "wrong failure branch"):
                r.parse(flip(self.code,i))

    def test_error_model_for_each_bad_result(self):
        expected = [49,-1,3298534883335,0]
        self.assertEqual(r.evaluate(self.java,expected),("returned",49))
        for i in range(4):
            wrong = expected[:]
            wrong[i] ^= 1
            self.assertEqual(r.evaluate(self.java,wrong),("AssertionError",i))

    def test_dynamic_loader_tables(self):
        for at, reason in ((0x260+1,"SONAME"),(0x231,"JNI name"),(0x1e5,"visibility"),
                           (0x208,"GNU bloom"),(0x210,"GNU bucket"),(0x214,"chain"),
                           (0x220,"SysV bucket"),(0x228,"SysV table"),(0x358,"dynamic tags")):
            with self.subTest(offset=at), self.assertRaisesRegex(ValueError,reason):
                r.resolve(flip(self.so,at),self.java,self.lib)

    def test_abi_page_and_body_changes(self):
        for at, mask, reason in ((64+56*2+4,2,"permissions"),(64+56*2+49,16,"congruence"),
                                (0x28a,2,"jlong"),(0x28b,0x80,"jlong"),(0x298,1,"BL"),
                                (0x2ac,1,"padding"),(0x2b0,1,"body")):
            with self.subTest(offset=at), self.assertRaisesRegex(ValueError,reason):
                r.resolve(flip(self.so,at,mask),self.java,self.lib)

    def test_no_emulation_for_unreviewed_data(self):
        with patch.object(r,"parse",side_effect=AssertionError("parser reached")):
            with self.assertRaisesRegex(ValueError,"AAR identity"):
                r.unpack(flip(self.raw,100))
        binding = r.resolve(self.so,self.java,self.lib)
        with self.assertRaisesRegex(ValueError,"emulation input"):
            r.emulate(flip(self.so,0x280),self.java,binding)
        with self.assertRaisesRegex(ValueError,"emulation input"):
            r.emulate(self.so,self.java,dict(binding,entry=0x42b0))


if __name__ == "__main__":
    ARTIFACT = Path(sys.argv.pop(1))
    unittest.main()
