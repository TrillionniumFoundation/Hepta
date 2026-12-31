"""Run the focused complete-byte Service filter compatibility controls."""
import argparse
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if (args.baseline_root.resolve(strict=True)!=args.baseline_root
            or args.output.parent.resolve(strict=True)!=args.output.parent or os.path.lexists(args.output)):
        raise ValueError('explicit original baseline and fresh output required')
    args.output.mkdir(mode=0o700)
    path=ROOT/'tests/test_hia_retained_filter_sources.py'
    spec=importlib.util.spec_from_file_location('_retained_filter_controls',path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    modes=[]
    for name,baseline in (('standalone-CI',None),('admitted-original-emitter',Path(args.baseline_root))):
        module.BASELINE_ROOT=baseline
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(module))
        if not result.wasSuccessful() or result.testsRun!=7 or result.skipped:
            raise ValueError('complete retained Service filter controls failed: '+name)
        modes.append({'mode':name,'tests':result.testsRun,'skips':len(result.skipped)})
    from tools.generate_hia_native_filter import RETAINED_FILTER_BOUNDS,retained_template
    report={'schema':'hepta.hia.retained-filter-source-controls.v1','status':'PASS','tests':14,'skips':0,'modes':modes,
      'generated':[],'external_author_commands':[],'native_product_calls':0,
      'default_complete_original_bytes_equal':True,'ordinary_wire_bounds_unchanged':True,
      'compile_output_limit_unchanged':1048576,
      'profiles':{name:{'wire_bytes':values[0],'output_bytes':values[1],'workspace_bytes':values[2],
         'template_bytes':len(retained_template(name)[0]),'template_sha256':sha256(retained_template(name)[0]).hexdigest(),
         'call_hole':retained_template(name)[1],'complete_original_emitter_bytes_equal':True}
                  for name,values in RETAINED_FILTER_BOUNDS.items()},'release_qualified':False}
    raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
    path=args.output/'REPORT.json';path.write_bytes(raw)
    print(json.dumps({'status':'PASS','tests':14,'report':{'path':str(path),'bytes':len(raw),
                                                       'sha256':sha256(raw).hexdigest()}}))

if __name__=='__main__':main()
