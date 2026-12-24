"""Exact two original HCFG6405 source fixtures; no widened Core profile."""
import importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT));spec=importlib.util.spec_from_file_location('original_unified_profile',HERE.parent/'hia_arm64_authored_unified_pure_20261224/profile.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
PIN={'hia_unified_branch':'fa0a6c0c96a25cb480db63c65c01085ba7c7b6bbf4d1fad267e3220f61367747','hia_unified_loop':'00c353c4ca807a574d62e2019dba37b623dcb90d9476d25dd44c3128853ac10d'}
if not __debug__:raise RuntimeError('strict profile requires assertions')
def admit(doc):
    p,wire=old.admit(doc);assert p.sha256==PIN[p.as_dict()['exports'][0]];return p,wire
def fixtures():return old.fixtures()
