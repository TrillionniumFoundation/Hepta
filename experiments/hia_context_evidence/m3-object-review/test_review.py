"""Refusal controls. Mutated bytes never reach a decoder or emulator."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from review import emulate
from model import analyze
from subject import PINS, inputs, decode, core


class M3Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.programs, cls.objects = inputs(FOLDER)
        cls.original = decode("original",cls.objects["original"])
        cls.revised = decode("revised",cls.objects["revised"])

    def test_wrong_transcript(self):
        with patch.object(Path,"read_bytes",return_value=b"other"), self.assertRaisesRegex(
                ValueError,"unreviewed inputs"):
            inputs(FOLDER)

    def test_changed_or_interchanged_object(self):
        obj = self.objects["original"]
        with patch("subject.subprocess.check_output",side_effect=AssertionError("decoded")):
            for wrong in [self.objects["revised"],obj[:-1],obj[:64]+bytes(1)+obj[65:]]:
                with self.assertRaisesRegex(ValueError,"wrong ET_REL"):
                    decode("original",wrong)

    def test_unreviewed_text_or_internal_entry(self):
        text, entry, _ = self.original
        with patch("review.u.Uc",side_effect=AssertionError("emulated")):
            for wrong,at in ((text,0),(text[:-1],entry),(self.revised[0],entry)):
                with self.assertRaisesRegex(ValueError,"emulation identity"):
                    emulate("original",wrong,at,{},{})

    def test_core_control(self):
        for x in range(256):
            self.assertEqual(core(self.programs["original"],x),x)
            self.assertEqual(core(self.programs["revised"],x),x)
            self.assertEqual(core(self.programs["wrong"],x),(x+1)%256)

    def test_missing_stack_word(self):
        for name,(_,entry,listing) in (("original",self.original),("revised",self.revised)):
            with self.assertRaisesRegex(ValueError,"allocated qword"):
                analyze(entry,listing,PINS[name][3]-8,self.programs[name],self.programs["wrong"])

    def test_wrong_add_is_detected(self):
        # Symbolic control only. Change 233 to 232 in the parsed arithmetic.
        _, entry, listing = self.original
        changed = listing.copy()
        self.assertEqual(changed[69],(10,"movabs","rcx","0xe9"))
        changed[69] = (10,"movabs","rcx","0xe8")
        with self.assertRaisesRegex(ValueError,"unexpected Z3 result"):
            analyze(entry,changed,776,self.programs["original"],self.programs["wrong"])

    def test_argument_pointer_must_be_private(self):
        _,entry,listing = self.revised
        changed = listing.copy()
        changed[86] = (7,"lea","rdi","[rbp+0x20]")
        with self.assertRaisesRegex(ValueError,"outside allocated qword"):
            analyze(entry,changed,712,self.programs["revised"],self.programs["wrong"])

    def test_unexpected_call_or_register_clobber(self):
        _,entry,listing = self.revised
        changed = listing.copy()
        changed[100] = (5,"call","1")
        with self.assertRaisesRegex(ValueError,"direct internal call"):
            analyze(entry,changed,712,self.programs["revised"],self.programs["wrong"])
        changed = listing.copy()
        changed[11] = (4,"mov","rbx","[rsp]")
        with self.assertRaisesRegex(ValueError,"unexpected Z3 result"):
            analyze(entry,changed,712,self.programs["revised"],self.programs["wrong"])


if __name__ == "__main__":
    FOLDER = Path(sys.argv.pop(1))
    unittest.main()
