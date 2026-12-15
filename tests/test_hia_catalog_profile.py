import json
from pathlib import Path
import unittest
from tools.hia_catalog_profile import CATALOG, SYMBOL, definitions, generate, identify, words
from hepta.hia_program import execute_program

DATA = (Path(__file__).resolve().parents[1]/"docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()


class CatalogTests(unittest.TestCase):
    def test_public_names_and_mismatched_pins(self):
        source, program = generate(DATA)
        for i, tool in enumerate(definitions(DATA),1):
            for pin, value in ((CATALOG,i), ("0"*64,0)):
                result = execute_program(program,SYMBOL,list(words(tool["name"],pin)))
                self.assertEqual(result["values"],[value])
        with self.assertRaises(ValueError):
            generate(DATA+b" ")
        with self.assertRaises(ValueError):
            words("hia_slot_status!!",CATALOG)

    def test_observation_is_not_activation(self):
        names = [p["name"] for p in json.loads(DATA)["tools"]]
        current = {"exposed":list(reversed(names)), "status":"completed", "catalog":CATALOG}
        self.assertTrue(identify(current,DATA)["name_and_pin_match"])
        self.assertFalse(identify(current,DATA)["activation_authorized"])
        for change in ({"exposed":names[:-1]}, {"exposed":names + names[:1]},
                       {"catalog":"0"*64},{"status":"unknown"}):
            self.assertFalse(identify(dict(current,**change),DATA)["name_and_pin_match"])
