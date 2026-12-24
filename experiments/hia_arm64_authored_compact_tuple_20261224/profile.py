"""Explicit original HCFG6403 one-block pure u64 tuple/void source admission."""
import importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT));spec=importlib.util.spec_from_file_location('prior_tuple_profile',HERE.parent/'hia_arm64_authored_tuple_calls_20261224/profile.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
if not __debug__:raise RuntimeError('strict profile requires assertions')
def admit(doc):
    core,wire=old.admit(doc)
    for f in core.as_dict()['functions']:
        assert len(f['blocks'])==1 and f['blocks'][0]['term']['op']=='ret' and all(x['op'] in ('const','int.add.wrap','int.sub.wrap','int.mul.wrap','call') for x in f['blocks'][0]['ops'])
    return core,wire
def fixtures():return old.fixtures()
