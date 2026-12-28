"""Offline positive replay and refusal controls for the retained experiment."""
import json
from pathlib import Path
import runpy
import unittest


HERE=Path(__file__).resolve().parent
FLOW=HERE.parent/"hia_records_flow"
A=runpy.run_path(str(HERE/"analyze.py"))
PINS={
    "slots.json":"f8b7aae20a3a2c12790778555a0c53ad97c48b05fd077f5ca0db94a6eea20530",
    "qualification.json":"9ca4c8a659c3d88e60798b33a3e8a7d82a769d0aa71a0f180204546bc1ba594b",
    "reader.json":"666f3f6ba5e82b42a076db9b1e3dbb57f732ae453372524d50270bd67c49d103",
}


class TestSlots(unittest.TestCase):
    def setUp(self):
        self.data,self.q,self.reader=(json.loads(A["pin"](HERE/k,v)) for k,v in PINS.items())

    def test_replay(self):
        result=A["analyze"](HERE,FLOW)
        self.assertEqual(result,json.loads((HERE/"summary.json").read_bytes()))
        self.assertEqual(result["pooled"]["commands"],66240)
        self.assertEqual(result["pooled"]["workspaces"],8928)

    def refused(self):
        with self.assertRaises(ValueError):
            A["validate"](self.data,self.q,self.reader,FLOW)

    def test_mixed_route(self):
        self.data["routes"]["cpp"][1]="slot_read"
        self.refused()

    def test_unstaged_failure(self):
        self.q["cold"]["checks"]-=12
        self.refused()

    def test_controller_inventory(self):
        self.q["compared"]["input"]["pairs"]-=1
        self.refused()

    def test_response(self):
        self.data["inventory"][0]["final"]-=1
        self.refused()

    def test_reader_transcript(self):
        self.reader["controls"]["limits"]["transcript"]="0"*64
        self.refused()

    def test_writer(self):
        self.data["additional"]["writer"]["refusals"]-=1
        self.refused()


if __name__=="__main__":
    unittest.main()
