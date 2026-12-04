"""Replay original Apple observer failures without executing target code."""
from __future__ import annotations
from hashlib import sha256
import io
import json
from pathlib import Path
import unittest
import zipfile

from tools.hia_apple_aarch64_direct_fixtures import scenarios
from tools.qualify_hia_apple_aarch64_native import check_output, inspect_executable

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/"docs/evidence/hia-apple-native-uuid-observer-failure-20261204"
FIRST=ROOT/"docs/evidence/hia-apple-native-original-failure-20261204"


class OriginalNativeObserverControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=(EVIDENCE/"NATIVE-ORIGINAL-FAILED.zip").read_bytes()
        if len(raw)!=424801 or sha256(raw).hexdigest()!="52aab01eadede5df1e050ce63121fc2c0ec4bf027d365562a6759c62afc19c87":
            raise AssertionError("complete original native archive differs")
        inventory_raw=(EVIDENCE/"NATIVE-ORIGINAL-FAILED-INVENTORY.json").read_bytes()
        if len(inventory_raw)!=21867 or sha256(inventory_raw).hexdigest()!="4c924fbb1593819dfbf593d7f2481cbb718edc6e8f20ebb004b64a615c08bfa0":
            raise AssertionError("complete original physical inventory differs")
        inventory=json.loads(inventory_raw)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries=archive.infolist()
            if len(entries)!=55 or len({item.filename for item in entries})!=55 or archive.testzip() is not None:
                raise AssertionError("original member count or CRC differs")
            cls.files={item.filename:archive.read(item) for item in entries}
            modes={item.filename:(item.external_attr>>16)&0o777 for item in entries}
        if set(cls.files)!={row["path"] for row in inventory["files"]}:
            raise AssertionError("original member domain differs")
        for row in inventory["files"]:
            content=cls.files[row["path"]]
            if len(content)!=row["bytes"] or sha256(content).hexdigest()!=row["sha256"] or modes[row["path"]]!=row["mode"]:
                raise AssertionError("full original bytes or mode differs")
        report_raw=cls.files["REPORT.json"]
        if len(report_raw)!=2489219 or sha256(report_raw).hexdigest()!="a3dcbdcce5151a223d3167484e2bcac094f027c26517970604e466ef1803431d":
            raise AssertionError("original native report differs")
        cls.report=json.loads(report_raw)
        if cls.report["passed"] is not False or cls.report["status"]!="failed":
            raise AssertionError("original failure was relabeled")
        if len(cls.report["commands"])!=12 or not all(c["complete"] and c["terminal_echild"] for c in cls.report["commands"]):
            raise AssertionError("an original child is not terminal")
        if [row["name"] for row in cls.report["results"]]!=["abi-matrix-single","abi-matrix-multi"]:
            raise AssertionError("actual successful original scenario domain differs")
        cls.specs={row["name"]:row for row in scenarios()}

    def original_stdout(self, index):
        number=5+3*index
        command=self.report["commands"][number]
        self.assertEqual(command["label"],"execute-"+str(index))
        raw=self.files["commands/"+str(number).zfill(4)+"-execute-"+str(index)+"/stdout"]
        self.assertEqual(len(raw),command["stdout_bytes"])
        self.assertEqual(sha256(raw).hexdigest(),command["stdout_sha256"])
        self.assertEqual(command["stderr_bytes"],0)
        return raw,command

    def test_actual_wrong_sum_is_the_retained_expected_negative(self):
        raw,command=self.original_stdout(2)
        self.assertEqual(command["returncode"],11)
        self.assertEqual(raw,b"HIA_DIRECT_AARCH64 case 0 113\n")
        self.assertEqual(sha256(raw).hexdigest(),"42fe1bc8de17748ffb15bac3154336068f5cea0b7a1bcda12a754df484dd96c7")
        result=check_output(self.specs["wrong-sum-rejected"],raw)
        self.assertEqual(result,{"case_observations":[(0,113)],"resource_observations":[]})

    def test_good_sum_duplicate_or_extra_output_cannot_pass_the_negative(self):
        raw,_=self.original_stdout(2)
        spec=self.specs["wrong-sum-rejected"]
        self.assertEqual(spec["rows"][0]["expected"],112)
        for bad in (raw.replace(b"113\n",b"112\n"),raw+raw,
                    raw+b"HIA_AARCH64 resources 4 4 0 1\n",b""):
            with self.subTest(output=bad),self.assertRaises(ValueError):
                check_output(spec,bad)

    def test_both_original_successful_ABI_streams_remain_accepted(self):
        for index,name in enumerate(("abi-matrix-single","abi-matrix-multi")):
            with self.subTest(scenario=name):
                raw,command=self.original_stdout(index)
                self.assertEqual(command["returncode"],0)
                result=check_output(self.specs[name],raw)
                stored=self.report["results"][index]
                self.assertEqual([list(row) for row in result["case_observations"]],stored["case_observations"])
                self.assertEqual(result["resource_observations"],stored["resource_observations"])

    def test_first_actual_dyld_failure_is_rejected_before_execution(self):
        raw=(FIRST/"NATIVE-ORIGINAL-FAILED.zip").read_bytes()
        self.assertEqual(len(raw),385003)
        self.assertEqual(sha256(raw).hexdigest(),"f8c803d91442896d9a96134d1d1f89eba468800b70985b418fcf105456f54b8c")
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            program=archive.read("00-abi-matrix-single/program")
        self.assertEqual(sha256(program).hexdigest(),"98657d6ba6f8548b2bcc7a5b72e0ed7d38546d495a650a70a92ef5f34ec7a70d")
        with self.assertRaisesRegex(ValueError,"exactly one LC_UUID"):
            inspect_executable(program)

    def test_three_actual_repaired_images_have_UUID_and_correct_platform(self):
        for index,name in enumerate(("abi-matrix-single","abi-matrix-multi","wrong-sum-rejected")):
            with self.subTest(scenario=name):
                program=self.files[str(index).zfill(2)+"-"+name+"/program"]
                image=inspect_executable(program)
                self.assertEqual(image["platform"],1)
                self.assertEqual(len(bytes.fromhex(image["uuid"])),16)
                self.assertTrue(any(bytes.fromhex(image["uuid"])))
                self.assertIs(image["actual_mapped_bytes_proved"],False)
                with self.assertRaisesRegex(ValueError,"platform"):
                    inspect_executable(program,expected_platform=2)


if __name__=="__main__":
    unittest.main()

