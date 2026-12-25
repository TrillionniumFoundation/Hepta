"""Exercise unchanged full checkout validator against an actual partial sdist.

Run independently with the complete original checkout source as the import
origin, and the exact extracted sdist as root argument. Never regenerate or
modify the extracted declaration.
"""
if not __debug__:raise SystemExit("active assertions required")
from pathlib import Path
from hashlib import sha256
import json,sys
checkout,sdist,output=map(lambda p:Path(p).resolve(),sys.argv[1:])
assert not output.exists()
sys.path.insert(0,str(checkout))
from tools import hia_selfhost_contract as owner
assert Path(owner.__file__).resolve()==checkout/'tools/hia_selfhost_contract.py'
declared=sdist/'docs/HIA_SELFHOST_CORE_SUPPORT.json'
before=declared.read_bytes()
try:
    owner.validate_contract(sdist)
except (ValueError,OSError) as e:
    refusal={'type':type(e).__name__,'message':str(e)}
else:raise AssertionError("partial sdist unexpectedly passed full original source validation")
assert declared.read_bytes()==before
output.write_text(json.dumps({'status':'ORIGINAL_FULL_SOURCE_VALIDATOR_REFUSED_PARTIAL_SDIST','actual_refusal':refusal,'actual_declared_support_sha256':sha256(before).hexdigest(),'validator_source_sha256':sha256(Path(owner.__file__).read_bytes()).hexdigest(),'original_validator_changed':False,'partial_source_admitted':False},sort_keys=True,indent=2)+'\n')
