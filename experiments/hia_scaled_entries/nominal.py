"""Bind the checked-in nominal host protocols to byte-exact VM/native adapters."""
from contextlib import ExitStack
import json
from unittest.mock import patch
import drive
from drive import need,digest,MIB
from scaled import probe

HOST={
    'program':'be01d89f00518a23ebd229a6fa906fec9fac00607f4b451b501a37c8b61ede11',
    'bounded_memory':'3413e3f7dfb77b7672eba6b99b1a2320cb6bd61c3842f37976ee4507ed1a4a3d',
    'json_preflight_native':'d5c3cefcaf95d90369bb77f1b96bf0cfde2579831ee9c1224e0d695768e50dff',
    'composite_types_native':'18a7ad425674355559db78186a7bf4d993e0aff6a6e3fc45e4988ee4847905fb',
    'composite_constructor_native':'30dfbd3d89466b102512e8d9ef547eddb5982dff3f8a1da6f0b2f56b26db889d',
    'composite_functions_native':'5937cfc67acb33e74775bb5bb96ed4d735cc282a0dbd8afdcb178fdd83de8d1d',
    'composite_outer_native':'acd0e3907035abf0df884746a06c0998a361182a54edc100de2f743b55f0fe37',
    'program_composite':'937e76e8c77622120cb0851a1535198e04e28eb91dbb9d53a0650dc073d50a8c',
    'task_helpers_native':'9dc0223190e45f08f93eb01c914eed3e73d2c4d2fb2a79f4efde1b19b72f9da7',
    'composite_function_tokens':'d60f6e87242d85adbf752d7a3fdebc84bfb3949b0c0d11fb338ddfae679b6906',
    'core_module_graph_native':'ba8b39565bede5f2bc9848f9d31ee41ed588a516afbcf499778d6d0b5b130f80',
    'agent_journal_native':'f9f52835efeae72dfe85c7b40250069b48c48b37616f63a93e275bbf70319984',
}
FIXTURE='examples/hia_program/partial_record.hepta'
SOURCE='9c9f18f21e7d202ba9f3a75c7fb23df41e53aa1df85989ec87d50d6289d5558d'


def pin_modules():
    for name,pin in HOST.items():
        drive.rs.pin(drive.rs.root/'hepta'/('hia_'+name+'.py'),pin)


class NoTask:
    def _entry(self,*args):
        raise ValueError('no task helper in this record-only fixture')

    generate=_entry


class Session:
    def __init__(self):
        self.index=0
        self.events=[]

    def image(self,name):
        owner=self
        class Transport:
            def _entry(self,source,n,output,o,workspace,w):
                packet=memoryview(source).cast('B')[:n].toreadonly()
                views=(memoryview(output).cast('B')[:o],memoryview(workspace).cast('B')[:w])
                need(len(packet)==n and n<=192*MIB,'borrow shape')
                index=owner.index
                owner.index+=1
                need(index<512 and sum(e['vm_steps'] for e in owner.events)<600_000_000,'nominal invocation count')
                status,out,work,obs=probe(name,str(index),packet,o,w,buffers=views)
                need(0<status<=o,'kernel status')
                obs['facts']=dict(index=index,body=digest(out[:status]),header=bytes(out[:8]).hex(),
                                  next=packet[:8]==b'HIAFNX01')
                owner.events.append(obs)
                return status
        return Transport()

    def images(self,group,names):
        return {k:self.image('composite_'+group+'_'+k) for k in names}


def record():
    pin_modules()
    from hepta.hia_program import verify_program
    from hepta import hia_composite_types_native as types
    from hepta import hia_composite_constructor_native as ctor
    from hepta import hia_composite_functions_native as funcs
    from hepta import hia_composite_outer_native as outer
    src=drive.rs.pin(drive.rs.root/FIXTURE,SOURCE)
    expected=verify_program(json.loads(src)).canonical_bytes
    run=Session()
    def select(defs,**flags):
        return types.NativeCompositeTypeSession(run.image('composite_types'),defs,**flags)
    dep=dict(types_source_sha256=digest(types.SOURCE.read_bytes()))
    constructor=ctor.NativeCompositeConstructor(run.images('constructor',ctor.KERNELS),**dep)
    dep['helpers_source_sha256']=digest(funcs.HELPER_SOURCE.read_bytes())
    functions=funcs.NativeCompositeFunctions(run.images('function',funcs.KERNELS),**dep)
    dep['function_sources_sha256']={key:digest(p.read_bytes()) for key,p in funcs.SOURCES.items()}
    final=outer.NativeCompositeOuter(run.images('outer',outer.KERNELS),**dep)
    with ExitStack() as stack:
        for mod,selector,fn in [(types,'selected_composite_types',select),
                                (ctor,'selected_composite_constructor',lambda:constructor),
                                (funcs,'selected_composite_functions',lambda:functions),
                                (funcs,'selected_task_helpers',NoTask),
                                (outer,'selected_composite_outer',lambda:final)]:
            stack.enter_context(patch.object(mod,selector,fn))
        actual=verify_program(json.loads(src)).canonical_bytes
    need(actual==expected and run.index>0,'canonical Core')
    run.events[-1]['facts'].update(input_sha256=SOURCE,canonical=digest(actual),canonical_size=len(actual))
