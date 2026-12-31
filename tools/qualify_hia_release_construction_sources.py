"""Check explicit plans and complete source-author output relationships."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
BOOTSTRAP='import runpy,sys\nsys.path.insert(0,sys.argv[1])\nauthor=sys.argv[2]\nsys.argv=[author,*sys.argv[3:]]\nrunpy.run_path(author,run_name="__main__")\n'

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module

def pin(path):
    raw=path.read_bytes();return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-root',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();base=args.baseline_root;out=args.output
    if base.resolve(strict=True)!=base or out.parent.resolve(strict=True)!=out.parent or os.path.lexists(out):
        raise ValueError('explicit baseline and fresh independent output required')
    out.mkdir(mode=0o700)
    suite=unittest.TestSuite()
    for name in ('test_hia_release_source_plan','test_hia_release_prelude_recipe',
                 'test_hia_current_selected_release_members','test_hia_current_collection_release'):
        module=load('_construction_'+name,ROOT/'tests'/(name+'.py'));suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.testsRun!=32 or result.skipped:
        raise RuntimeError('complete construction source controls failed')
    from tools import generate_hia_release_owner as release
    from tools import generate_hia_worker_install_owner as worker
    from tools import generate_hia_native_filter as native_filter
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_artifact_publication import document
    old_release=load('_construction_original_release',base/'tools/generate_hia_release_owner.py')
    old_worker=load('_construction_original_worker',base/'tools/generate_hia_worker_install_owner.py')
    old_filter=load('_construction_original_filter',base/'tools/generate_hia_native_filter.py')
    old_release.ROOT=ROOT;old_worker.ROOT=ROOT;old_worker.base=old_release
    generated=[]
    for prefix,current,original in (('release',release,old_release),('worker_install',worker,old_worker)):
        for suffix,kwargs in (('owner',{}),('dag',{'stage':True}),('owner_packer',None)):
            actual=current.packer_source() if kwargs is None else current.policy_source(**kwargs)
            expected=original.packer_source() if kwargs is None else original.policy_source(**kwargs)
            if actual!=expected:raise ValueError('complete original author source differs: '+prefix+'_'+suffix)
            name=prefix+'_'+suffix;doc=document(actual,name);raw=render_assembly(doc).encode()
            if len(doc['functions'])>256 or sum(len(f['blocks']) for f in doc['functions'])>1536:
                raise ValueError('original native source budget exceeded')
            target=out/(name+'.hepta');target.write_bytes(raw)
            generated.append(dict(pin(target),module=name,complete_original_policy_source_equal=True,
                functions=len(doc['functions']),blocks=sum(len(f['blocks']) for f in doc['functions'])))
    if native_filter.template()!=old_filter.template() or native_filter.source_program()!=old_filter.source_program():
        raise ValueError('default complete native filter template or source changed')
    for bad in (True,(8<<20)-1,(64<<20)+1):
        try:native_filter.template(wire_bytes=bad)
        except ValueError:pass
        else:raise ValueError('invalid explicit wire extent was accepted')
    wide=render_assembly(native_filter.document(wire_bytes=64<<20,module='native_filter_wide_packer')).encode()
    target=out/'native_filter_wide_packer.hepta';target.write_bytes(wide);generated.append(pin(target))
    plan={'schema':'hepta.hia.release-source-plan.v1',
          'member_recipe':'examples/hia_bootstrap/current_selected_release_member_sources.tsv',
          'stage_paths':['examples/hia_bootstrap/release_stage_prepared_current_service_products.hiastd',
                         'examples/hia_bootstrap/release_stage_current_worker_service_products.hiastd']}
    plan_path=out/'SOURCE_PLAN.json';plan_path.write_text(json.dumps(plan,sort_keys=True)+'\n')
    commands=[]
    for script,stem in (('generate_hia_release_owner.py','release'),('generate_hia_worker_install_owner.py','worker_install')):
        destination=out/('current_'+stem);destination.mkdir(mode=0o700)
        argv=[sys.executable,'-I','-B','-c',BOOTSTRAP,str(ROOT),str(ROOT/'tools'/script),
              '--source-plan',str(plan_path),'--output-directory',str(destination),'--output-stem','current_'+stem]
        process=subprocess.run(argv,cwd=ROOT,capture_output=True,check=False)
        stdout=out/(stem+'.stdout');stderr=out/(stem+'.stderr');stdout.write_bytes(process.stdout);stderr.write_bytes(process.stderr)
        commands.append({'argv':argv,'returncode':process.returncode,'stdout':pin(stdout),'stderr':pin(stderr)})
        if process.returncode or process.stderr:raise ValueError('explicit external author failed: '+script)
        expected={'current_'+stem+'_'+suffix+'.hepta' for suffix in ('owner','dag','owner_packer')}
        if {p.name for p in destination.iterdir()}!=expected:raise ValueError('external output domain differs')
        generated.extend(pin(p) for p in sorted(destination.iterdir()))
    selected=out/'selected';selected.mkdir(mode=0o700)
    collection=out/'collection';collection.mkdir(mode=0o700)
    extra=(
        ('generate_hia_current_selected_release_members.py',
         ['--core-root',str(ROOT),'--release-output-directory',str(out/'current_release'),
          '--worker-output-directory',str(out/'current_worker_install'),'--source-plan',str(plan_path),
          '--output',str(selected/'current_selected_release_member_sources.tsv')],
         selected/'current_selected_release_member_sources.tsv'),
        ('generate_hia_current_collection_release.py',
         ['--core-root',str(ROOT),'--output',str(collection/'release_stage_current_collection.hiastd')],
         collection/'release_stage_current_collection.hiastd'),
    )
    for script,arguments,target in extra:
        argv=[sys.executable,'-I','-B','-c',BOOTSTRAP,str(ROOT),str(ROOT/'tools'/script),*arguments]
        process=subprocess.run(argv,cwd=ROOT,capture_output=True,check=False)
        stdout=out/(script+'.stdout');stderr=out/(script+'.stderr')
        stdout.write_bytes(process.stdout);stderr.write_bytes(process.stderr)
        commands.append({'argv':argv,'returncode':process.returncode,'stdout':pin(stdout),'stderr':pin(stderr)})
        if process.returncode or process.stderr:raise ValueError('explicit selected/collection author failed: '+script)
        generated.append(pin(target))
    report={'schema':'hepta.hia.release-construction-source-controls.v1','status':'PASS',
            'tests':result.testsRun,'skips':len(result.skipped),'baseline_root':str(base),'source_root':str(ROOT),
            'original_author_source_paths':[str(base/'tools'/name) for name in
                ('generate_hia_release_owner.py','generate_hia_worker_install_owner.py','generate_hia_native_filter.py')],
            'generated':generated,'external_author_commands':commands,'native_product_calls':0,
            'mechanical_template_tools_used':True,'cold_qualified':False,'installed_worker_qualified':False}
    path=out/'REPORT.json';path.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'report':pin(path),'tests':result.testsRun,'actual_hia_author_outputs':len(generated)}))
    return 0

if __name__=='__main__':raise SystemExit(main())
