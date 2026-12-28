"""Reconcile the checked reader trial and pair every schedule position against the previous HIA profile."""
import argparse
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE/"compare_reader.py"))
A = C["previous"]("analyze_reader.py")
CONTROL = "b53c6d8d0b31f0e9f6384048df4ecc7db648ba4a5d2d1db47a7d1303f3c509b5"
LIMITS = "a0210c373c8bba4d600819eb1215880cc865ac57574c175eff7d3335abc24af9"
PAIRS = [("octets","both"),("tokens","both"),("full","octets"),("full","tokens"),
         ("full","both"),("full","cpp"),("full","rust")]


def analyze(flow, records, controls):
    pin = C["loaded"](flow)["pin"]
    pin(HERE/"full.hepta", C["PINS"]["full"][0])
    limits=json.loads(pin(controls.parent/"limits.json",LIMITS))
    if limits["images"]!=json.loads(controls.read_bytes())["images"] or limits["programs"]!=10:
        raise ValueError("limit programs")
    audit = C["bind"](A["analyze"], HERE=HERE, C=C, PAIRS=PAIRS, CONTROL=CONTROL)
    return audit(flow, records, controls)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--flow",type=Path,default=HERE.parent/"hia_records_flow")
    p.add_argument("--records",type=Path,default=HERE)
    p.add_argument("--controls",type=Path,default=HERE/"validation.json")
    print(json.dumps(analyze(**vars(p.parse_args())),sort_keys=True,indent=2))
