"""Stage one private copy of the prior dual-lease fixture with the opt-in local bridge."""
from hashlib import sha256
import argparse
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
REBUILT = ('owned_controller.py','owned_coordinator.py','owned_loopback.py','ordinary_audit.py')


def require(ok,why):
    if not ok:
        raise ValueError(why)


def pin(p):
    return sha256(p.read_bytes()).hexdigest()


def replace(source,old,new):
    require(source.count(old)==1,'fixture mismatch '+old)
    return source.replace(old,new)


def drivers(checkout,previous,out,library,expected):
    require(len(expected)==64 and all(c in '0123456789abcdef' for c in expected),'library digest')
    if library is not None:
        require(expected==pin(library),'trusted local build')
    require(pin(previous/'stage.py')=='c22266abeb6768e275e88268881a0138d57f424cfdc4dbc53a5b0b0eb060d5dd',
            'dual-lease driver')
    out.mkdir(mode=0o700)
    with TemporaryDirectory() as tmp:
        before = Path(tmp)/'prior'
        stage = runpy.run_path(str(previous/'stage.py'))
        stage['stage'](checkout,before)
        for p in before.glob('*.py'):
            if p.name not in REBUILT and p.name not in ('owned.py','ordinary_check.py'):
                (out/p.name).write_bytes(p.read_bytes())
        source = (before/'owned.py').read_text()
        check = (before/'ordinary_check.py').read_text()
    target = out/'libhia_local_f0.so'
    if library is not None:
        target.write_bytes(library.read_bytes())
        target.chmod(0o400)
        require(pin(target)==expected,'staged image bytes')
    (out/'local_f0.py').write_bytes((ROOT/'local_f0.py').read_bytes())
    source = replace(source, '        result = None\n        try:',
       """        result = None
        local = None
        denials = []
        try:""")
    source = replace(source, "            if name in marker:", """
            if name not in ('ordinary-release','closed-invoke'):
                verifier = SELF.with_name('local_f0.py')
                require(digest(verifier.read_bytes())=='"""+pin(out/'local_f0.py')+"""','bridge source')
                sys.path.insert(0,str(SELF.parent))
                from local_f0 import LocalF0, Refused
                pin = bytes.fromhex(sys.argv[4])
                library = bytes.fromhex('"""+expected+"""')
                def rejection(fn,label):
                    try:
                        fn()
                    except Refused:
                        denials.append(label)
                    else:
                        raise ValueError('accepted '+label)
                if name=='lookup':
                    rejection(lambda: LocalF0(session),'default-off')
                    rejection(lambda: LocalF0(session,enabled=True,session_sha256=pin,
                                               library_sha256=bytes(32)),'wrong-library')
                    rejection(lambda: LocalF0(session,enabled=True,session_sha256=bytes(32),
                                               library_sha256=library),'wrong-session')
                local = LocalF0(session,enabled=True,session_sha256=pin,library_sha256=library)
                if name=='lookup':
                    rejection(local.close,'close-with-active-lease')
            if name in marker:""")
    source = replace(source,"session.acquire('hold',r['slot'],expected_generation='1',expected_artifact=r['artifact'])",
                     'local.acquire()')
    source = replace(source,"session.invoke('hold','second' if name=='closed-invoke' else 'call1','f0',r['arguments'])",
                     "(session.invoke('hold','second','f0',r['arguments']) if name=='closed-invoke' else local.invoke())")
    source = replace(source,"result = session.release('hold')","result = local.release()")
    source = replace(source,"result = session.lookup('hold')","result = local.lookup()")
    source = replace(source,"""session.close(expected_acquisitions={'hold':dict(target_slot=r['slot'],
                                       expected_generation='1',expected_artifact=r['artifact'])})""","local.close()")
    source = replace(source,'response = dict(name=name,status=status,result=result,events=events,pid=os.getpid(),',
                     '''response = dict(name=name,status=status,result=result,events=events,pid=os.getpid(),
                        bridge_checks=list(local.checks) if local else [],bridge_denials=denials,''')
    source = replace(source,'subprocess.run(command_for(self.output,name),cwd=ROOT',
                     'subprocess.run(command_for(self.output,name)+[self.binding_sha256],cwd=ROOT')
    (out/'owned.py').write_text(source)
    runpy.run_path(str(out/'generate.py'))['generate'](out)
    for name in REBUILT:
        check = check.replace(stage['LIVE'][name],pin(out/name))
    (out/'ordinary_check.py').write_text(check)
    print(pin(out/'local_f0.py'),'local_f0.py')
    if library is not None:
        print(pin(target),target.name)


if __name__=='__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    for field in ('checkout','previous','out','library'):
        parser.add_argument(field,type=Path)
    parser.add_argument('expected')
    a = parser.parse_args()
    drivers(a.checkout,a.previous,a.out,a.library,a.expected)
