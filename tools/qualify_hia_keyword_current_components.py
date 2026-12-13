"""Replay current keyword HIA components from seven committed native roots.

This finite component experiment builds independently twice, executes the full
106-token table inventory, compares three actual successor generations, runs
current v9 word-memory programs and executes all original historical tests.
It does not import historical cold qualification or publish a whole release.
Use build_hia_keyword_current for a build admitted by a matching native cold run.
"""
from __future__ import annotations
import argparse
from pathlib import Path
from hashlib import sha1, sha256
import json
import os
import stat
import struct
import subprocess
import sys
import time

from tools.hia_native_cold_preseed import Builder, ROOT_NAMES, pin
from tools.hia_native_prepare_process import capture
from tools.build_hia_selfhost_keyword_bundle import frame, inspect_bundle
from tools.generate_hia_selfhost_keyword_modules import SOURCE_PATHS
from tools.hia_selfhost_keyword_cases import lookup_source
from tools.hia_selfhost_keywords import lookup_program
from tools.hia_selfhost_keyword_current_cases import case_plan, observe, check_observations
from tools.hia_keyword_source_history import SourceHistory
from tools.generate_hia_keyword_release import template as release_template

ROOT=Path(__file__).resolve().parents[1]

def require(value,message):
    if not value:
        raise ValueError(message)

def capture_input(path):
    path=Path(path).absolute()
    parent=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    leaf=None
    fields=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
    directories=('st_dev','st_ino','st_mode','st_uid','st_gid')
    try:
        ancestors=[tuple(getattr(os.fstat(parent),key) for key in directories)]
        for part in path.parts[1:-1]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent)
            os.close(parent)
            parent=child
            info=os.fstat(parent)
            ancestors.append(tuple(getattr(info,key) for key in directories))
        leaf=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
        before=os.fstat(leaf)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1
                and stat.S_IMODE(before.st_mode) in (0o644,0o755)
                and before.st_uid==os.getuid() and before.st_size<=8<<20,
                'component input is not a bounded owned regular file')
        chunks=[]
        count=0
        while True:
            block=os.read(leaf,65536)
            if not block:break
            count+=len(block)
            require(count<=before.st_size,'component input grew during descriptor capture')
            chunks.append(block)
        raw=b''.join(chunks)
        row=tuple(getattr(before,key) for key in fields)
        require(len(raw)==before.st_size and row==tuple(getattr(os.fstat(leaf),key) for key in fields),
                'component input changed during descriptor capture')
        return raw,(tuple(ancestors),row)
    finally:
        if leaf is not None:os.close(leaf)
        os.close(parent)


def inspect_release_executable(raw,initializer,semantic):
    prefix,holes=release_template(ROOT)
    expected=bytearray(prefix)
    size=len(prefix)+len(initializer)+len(semantic)
    struct.pack_into('<Q',expected,96,size)
    struct.pack_into('<Q',expected,104,size)
    for role,at in holes.items():
        target=len(prefix)+(len(initializer) if role=='semantic' else 0)
        struct.pack_into('<i',expected,at,target-at-4)
    require(raw==bytes(expected)+initializer+semantic,
            'actual executable differs from the independently interpreted HIA release prefix')


def generation_observations(SOURCE,OUTPUT,initial):
    OUTPUT.mkdir(mode=0o700)
    roots=SOURCE/'native/bootstrap/linux-x86_64/bin'
    calls=[]
    def pin(raw):return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
    def invoke(label,executable,raw):
        process,owner=capture([str(executable)],cwd=OUTPUT,env={'PATH':'','LANG':'C','LC_ALL':'C'},output=OUTPUT,label=label,raw=raw,timeout=30)
        calls.append({'label':label,'executable':str(executable),'executable_pin':pin(executable.read_bytes()),'input':pin(raw),'stdout':pin(process.stdout),'stderr':pin(process.stderr),'owner':owner})
        (OUTPUT/'calls.json').write_text(json.dumps(calls,indent=2,sort_keys=True)+'\n')
        print(label,process.returncode,len(process.stdout),owner['preparation_completed'],flush=True)
        if not (owner['preparation_completed'] and process.returncode==0 and not process.stderr and process.stdout):raise ValueError('native generation failed: '+label)
        return process.stdout
    def publish(label,raw):
        path=OUTPUT/label;path.write_bytes(raw);path.chmod(0o500);return path
    def wrap(label,raw):
        return publish(label+'.elf',invoke(label+'-wrap',roots/'hia-seed-filter-pack',b'HIAFLT01'+struct.pack('<Q',len(raw))+raw))

    sources={key:(SOURCE/path).read_bytes() for key,path in SOURCE_PATHS.items()}
    native_packer=initial/'selfhost_keyword_bundle_packer-v1.tool'
    initial_table=(initial/'selfhost_keyword_table-v1.flat').read_bytes()
    initial_semantic=(initial/'selfhost_keyword_core-v1.flat').read_bytes()
    previous=publish('N0.elf',invoke('N0-pack-executable',native_packer,frame(initial_table,initial_semantic,output_format='elf-executable')))
    generations=[]
    for number in range(1,4):
        current={key:invoke(f'B{number}-{key}',previous,raw) for key,raw in sources.items()}
        images={key:publish(f'B{number}-{key}.flat',raw) for key,raw in current.items()}
        packer=wrap(f'B{number}-packer',current['packer'])
        bundle=invoke(f'B{number}-bundle',packer,frame(current['initializer'],current['semantic']))
        inspect_bundle(bundle,current['initializer'],current['semantic'])
        bundle_path=publish(f'B{number}-bundle.flat',bundle)
        previous=publish(f'B{number}-compiler.elf',invoke(f'B{number}-pack-executable',packer,frame(current['initializer'],current['semantic'],output_format='elf-executable')))
        inspect_release_executable(previous.read_bytes(),current['initializer'],current['semantic'])
        generations.append({'components':{key:pin(raw) for key,raw in current.items()},'bundle':pin(bundle)})
    if not all(row==generations[0] for row in generations):raise ValueError('three current semantic generations differ')

    header='hia-asm.v1 hepta.hia.program.v9 selfhost\nfn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\nblock b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n  v3:usize = const() {"value":0}\n'
    programs={}
    for load in ('le','be'):
        for store in ('le','be'):
            key=f'word-{load}-{store}'
            programs[key]=(header+f'  v4:u64 = buffer.load.u64.{load}(v0,v3)\n  _ = buffer.store.u64.{store}(v1,v3,v4)\n  v5:u32 = const() {{"value":8}}\n  ret(v5)\nend\n').encode()
    programs['flat-u64']=(header.replace('selfhost\n','selfhost_flat_u64\n').replace('-> (u32)','-> (u64)')+'  v4:u64 = buffer.load.u64.be(v0,v3)\n  ret(v4)\nend\n').encode()
    baseline=publish('baseline-with-current-init.elf',invoke('baseline-pack-executable',native_packer,frame(initial_table,(initial/'selfhost-v1.flat').read_bytes(),output_format='elf-executable')))
    images={};cases=[];pins={}
    sample=bytes.fromhex('0123456789abcdef')
    for key,raw in programs.items():
        a=invoke('v9-'+key+'-baseline',baseline,raw)
        b=invoke('v9-'+key+'-bundle',previous,raw)
        if a!=b:raise ValueError('current v9 emission differs: '+key)
        images[key]=publish('v9-'+key+'.flat',b)
        cases.append({'id':key,'image':key,'source_hex':sample.hex(),'capacity':8})
        pins[key]=pin(b)
    observed=observe(OUTPUT/'word-observer',images,cases)
    for row in observed['cases']:
        key=row['id']
        if key=='flat-u64':
            if row['result_u64']!=int.from_bytes(sample,'big') or not row['output_unchanged']:raise ValueError('u64 entry differs')
        else:
            _,load,store=key.split('-')
            expected=sample if load==store else sample[::-1]
            if row['result_u64']!=8 or row['produced_sha256']!=sha256(expected).hexdigest():raise ValueError('word memory output differs')
        if not row['source_unchanged']:raise ValueError('current v9 input changed')
    if any((SOURCE/SOURCE_PATHS[key]).read_bytes()!=raw for key,raw in sources.items()):raise ValueError('component source changed')
    report={'schema':'hepta.hia.keyword-current-generation-component.v1','passed':True,'generations':generations,'three_native_component_and_bundle_generations_identical':True,'word_memory_and_u64_native_programs':pins,'native_compiler_emission_equals_current_baseline':True,'independent_HIA_interpreted_release_prefix_matches':True,'original_inputs_unchanged':True,'whole_cold_qualified':False,'whole_native_delivery_qualified':False,'historical_qualification_transferred':False}
    (OUTPUT/'result.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    return report


def build(output):
    SOURCE=ROOT
    OUTPUT=Path(output).absolute()
    require(__debug__,"the existing development preseed builder requires normal assertion checks")
    OUTPUT.mkdir(mode=0o700)
    environment = {'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
    def git(*args):
        return subprocess.check_output(['/usr/bin/git','--no-replace-objects','-C',str(SOURCE),*args],env=environment,timeout=30)
    head=git('rev-parse','HEAD').decode().strip()
    bootstrap=[]
    captured={}
    for name in ROOT_NAMES:
        relative='native/bootstrap/linux-x86_64/bin/'+name
        path=SOURCE/relative
        raw=path.read_bytes()
        committed=git('cat-file','blob',head+':'+relative)
        require(raw==committed,"native root bytes differ from the actual Git commit")
        captured[relative]=pin(raw)
        bootstrap.append({'name':name,'path':str(path),**pin(raw),'git_blob':sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()})
    for name in ('selfhost_keyword_table','selfhost_keyword_core','selfhost_keyword_bundle_packer','selfhost'):
        relative='examples/hia_bootstrap/'+name+'.hepta'
        captured[relative]=pin((SOURCE/relative).read_bytes())
    for relative in ('tools/qualify_hia_keyword_current_components.py','tools/hia_native_cold_preseed.py',
                     'tools/hia_native_prepare_process.py','tools/hia_selfhost_process_owner.py',
                     'tools/hia_selfhost_keyword_current_cases.py','tools/hia_selfhost_keyword_child_v2.py',
                     'tools/generate_hia_selfhost_keyword_modules.py','tools/hia_selfhost_keyword_cases.py',
                     'tools/hia_selfhost_keywords.py','tools/build_hia_selfhost_keyword_bundle.py'):
        captured[relative]=pin((SOURCE/relative).read_bytes())
    for relative in ('tools/generate_hia_keyword_release.py',
                     'examples/hia_bootstrap/release_stage_keyword.hiastd'):
        captured[relative]=pin((SOURCE/relative).read_bytes())
    physical_inputs={name:capture_input(SOURCE/name) for name in captured}
    require(all(pin(row[0])==captured[name] for name,row in physical_inputs.items()),
            'component input changed before the first native build')
    receipt=OUTPUT/'root-inputs.json'
    receipt.write_text(json.dumps({'schema':'hepta.hia.observed-committed-root-component-inputs.v1','source_head':head,'bootstrap':bootstrap},indent=2,sort_keys=True)+'\n')

    class OwnedBuilder(Builder):
        def invoke(self,label,executable,raw,arguments=(),timeout=30):
            number=len(self.record['invocations'])
            key='%03d-'%number+label
            start=time.monotonic_ns()
            child,owner=capture([str(executable),*arguments],cwd=self.output,env={'PATH':'','LANG':'C','LC_ALL':'C'},output=self.calls,label=key,raw=raw,timeout=timeout)
            row={'label':label,'executable':str(executable),'executable_pin':pin(Path(executable).read_bytes()),'arguments':list(arguments),'input':pin(raw),'stdout':pin(child.stdout),'stderr':pin(child.stderr),'returncode':child.returncode,'wall_elapsed_ns':time.monotonic_ns()-start,'process_owner':owner}
            self.record['invocations'].append(row)
            self.save()
            print('NATIVE_KEYWORD_COMPONENT',label,child.returncode,len(child.stdout),owner['preparation_completed'],flush=True)
            require(owner['preparation_completed'] and child.returncode==0 and not child.stderr and child.stdout,
                    "native component invocation did not complete: "+label)
            return child.stdout

    builders=[]
    for index in range(2):
        b=OwnedBuilder(SOURCE,OUTPUT/('build-'+str(index+1)),receipt)
        for role in ('selfhost_keyword_table','selfhost_keyword_core','selfhost_keyword_bundle_packer'):
            b.flat(role,'v1')
        initial=b.flats[('selfhost_keyword_table','v1')]
        semantic=b.flats[('selfhost_keyword_core','v1')]
        packer=b.tool('selfhost_keyword_bundle_packer','v1')
        bundle=b.invoke('pack-current-keyword-bundle',packer,frame(initial,semantic))
        inspect_bundle(bundle,initial,semantic)
        b.publish('current-keyword-bundle.flat',bundle,False)
        b.record['passed']=True
        b.save()
        builders.append(b)
    for key in builders[0].flats:
        require(builders[0].flats[key]==builders[1].flats[key],"independent native component bytes differ: "+str(key))
    require((builders[0].products_dir/'current-keyword-bundle.flat').read_bytes()==(builders[1].products_dir/'current-keyword-bundle.flat').read_bytes(),
            'independent complete native bundle bytes differ')
    b=builders[0]
    b.flat('selfhost','v1')
    for offset in (0,3):
        for kind,source in (('table',lookup_source(offset)),('packed',lookup_program(offset).encode())):
            label='probe-'+kind+'-'+str(offset)
            (OUTPUT/(label+'.hepta')).write_bytes(source)
            core=b.invoke(label+'-core',b.roots['hia-seed-assembly'],source,('--agent-compact',))
            projected=b.invoke(label+'-project',b.roots['hia-seed-projector'],b'['+core+b',"f0",1]')
            flat=b.invoke(label+'-flat',b.roots['hia-seed-backend'],projected)
            b.publish(label+'.flat',flat,False)
    for name,before in captured.items():
        require(pin((SOURCE/name).read_bytes())==before,"current native source changed: "+name)
    require(git('rev-parse','HEAD').decode().strip()==head,'current source HEAD changed')
    report={'schema':'hepta.hia.keyword-current-native-component-build.v1','passed':True,'source_head':head,'captured_inputs':captured,'independent_component_builds':2,'independent_native_invocations':[len(item.record['invocations']) for item in builders],'complete_component_bytes_identical':True,'complete_bundle_bytes_identical':True,'native_keyword_profile_qualified':False,'whole_cold_qualified':False,'whole_native_delivery_qualified':False,'historical_qualification_transferred':False}
    products=builders[0].products_dir
    images={'initializer':products/'selfhost_keyword_table-v1.flat',
            'semantic':products/'selfhost_keyword_core-v1.flat',
            'bundle':products/'current-keyword-bundle.flat','baseline':products/'selfhost-v1.flat'}
    images.update({f'{kind}-{offset}':products/f'probe-{kind}-{offset}.flat'
                   for kind in ('table','packed') for offset in (0,3)})
    plan=case_plan((SOURCE/'examples/hia_bootstrap/bytesum.hepta').read_bytes())
    observations=observe(OUTPUT/'current-observer',images,plan[0])
    initialization=check_observations(OUTPUT/'current-observer',observations,plan,{})
    if initialization['status']!='PASS':
        raise ValueError('current keyword initialization observations failed')
    generations=generation_observations(SOURCE,OUTPUT/'generations',products)
    historical=SourceHistory().run(OUTPUT/'retained-original',compiler=products/'selfhost-v1.flat')
    for name,before in captured.items():
        if pin((SOURCE/name).read_bytes())!=before:
            raise ValueError('current keyword source changed after component observations: '+name)
    if git('rev-parse','HEAD').decode().strip()!=head:
        raise ValueError('current keyword source HEAD changed after observations')
    require(all(capture_input(SOURCE/name)==row for name,row in physical_inputs.items()),
            'complete component input physical lifetime changed')
    report.update(initialization=initialization,generations=generations,
                  historical_original_tests={'count':historical['original_tests_executed'],
                      'complete_inputs':historical['complete_historical_inputs'],
                      'passed':historical['passed']},
                  completed_current_keyword_component_observation=True)
    (OUTPUT/'result.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    report=build(args.output)
    print(json.dumps({'passed':report['passed'],
                      'native_observer_cases':report['initialization']['observer_cases'],
                      'historical_original_tests':report['historical_original_tests']['count'],
                      'whole_native_delivery_qualified':False},sort_keys=True))
