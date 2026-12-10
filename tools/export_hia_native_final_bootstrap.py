"""Export final-domain evidence with every original physical export gate."""
from __future__ import annotations
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,''):sys.path.insert(0,str(ROOT))
from tools import export_hia_public_typed_bootstrap as previous
from tools import hia_native_final_source_profile as current
from tools import hia_native_final_native_prepare as preparation
SELF='tools/export_hia_native_final_bootstrap.py'
EXECUTED_SOURCE=Path(__file__).read_bytes()
PREVIOUS_PIN=(3086,'1501b1e82392c97e650c7f59fb917713f7b8e6df414ebb84e7723ab9b5fd74a2')
require,pin,service=current.require,current.pin,current.SERVICE

def checked_previous():
    current.checked_previous()
    require(pin(Path(previous.__file__).read_bytes())==PREVIOUS_PIN,'complete public export reader differs')
    previous.checked_previous()
    require((ROOT/SELF).read_bytes()==EXECUTED_SOURCE,'executing final export reader differs')

def scope():
    return dict(vars(previous),ROOT=ROOT,SELF=SELF,EXECUTED_SOURCE=EXECUTED_SOURCE,
        current=current,preparation=preparation,checked_previous=checked_previous,
        reviewed_metadata=reviewed_metadata,check_executed_sources=check_executed_sources,
        check_preparation_selection=check_preparation_selection)

def reviewed_metadata(raw):
    checked_previous()
    return previous.reviewed_metadata(raw)

def check_executed_sources(source):
    return service.retained_function(previous,'check_executed_sources',PREVIOUS_PIN,scope())(source)

def check_preparation_selection(source,prep):
    return service.retained_function(previous,'check_preparation_selection',PREVIOUS_PIN,scope())(source,prep)

def export_function():
    return service.retained_function(previous,'export_function',PREVIOUS_PIN,scope())()

def main():
    return export_function()()

if __name__=='__main__':main()
