"""Exact original pure acyclic diamond Core, no general branch claim."""
import importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT));spec=importlib.util.spec_from_file_location('original_cfg_profile',HERE.parent/'hia_arm64_authored_pure_cfg_20261224/profile.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
if not __debug__:raise RuntimeError('strict profile requires assertions')
def admit(doc):
    c,w=old.admit(doc);assert c.sha256=='44e4e1aa68c68e61134f05466ea32f4875d5203ec349b633738d951a32b5a45f';return c,w
def fixtures():return [f for f in old.fixtures() if f['name']=='hia_cfg_diamond']
