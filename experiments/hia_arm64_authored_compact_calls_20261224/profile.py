"""Explicit host semantic admission for original native HCFG6402 one-block packet."""
import importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('original_call_profile',HERE.parent/'hia_arm64_authored_calls_cfg_20261224/profile.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
if not __debug__:raise RuntimeError('strict profile requires assertions')
def admit(document):
    p,wire=old.admit(document)
    for f in p.as_dict()['functions']:
        assert len(f['blocks'])==1 and f['blocks'][0]['term']['op']=='ret'
        assert all(x['op'] in ('const','int.add.wrap','int.sub.wrap','int.mul.wrap','call') for x in f['blocks'][0]['ops'])
    return p,wire
def fixtures():return old.fixtures()
