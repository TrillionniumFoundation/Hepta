"""Materialize the unchanged trusted owner plus a private failure-test controller."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent


def pin(p):
    return sha256(p.read_bytes()).hexdigest()


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def once(s,a,b):
    require(s.count(a)==1,'missing reviewed site')
    return s.replace(a,b)


def stage(checkout,previous,adapter,output,library,expected):
    support = adapter/'qualification/stage.py'
    require(pin(support)=='e9fba594adc4c9330dd463f828b73e7c70bfd37b7b088087ce3ff7aa594b7110',
            'trusted owner staging')
    runpy.run_path(str(support))['drivers'](checkout,previous,output,library,expected)
    helper = output/'disconnect.py'
    helper.write_bytes((HERE/'disconnect.py').read_bytes())
    controller = output/'owned_controller.py'
    loopback = output/'owned_loopback.py'
    src = once(controller.read_text(),'        with client() as server:',
        """        require(sha(HERE/'disconnect.py')=='"""+pin(helper)+"""','failure harness')
        from disconnect import Interrupted
        with Interrupted(client,home,profile_sha) as server:""")
    modified = output/'interrupted_controller.py'
    modified.write_text(src)
    trial = output/'interrupted_loopback.py'
    trial.write_text(once(loopback.read_text(),'from owned_controller import','from interrupted_controller import'))
    check = (output/'ordinary_check.py').read_text()
    for old,new in [(controller,modified),(loopback,trial)]:
        check = once(check,pin(old),pin(new))
        check = once(check,"'"+old.name+"'","'"+new.name+"'")
    (output/'interrupted_check.py').write_text(check)
    for p in (modified,trial,helper):
        print(pin(p),p.name)


if __name__=='__main__':
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    for name in ('checkout','previous','adapter','output','library'):
        parser.add_argument(name,type=Path)
    parser.add_argument('expected')
    a=parser.parse_args()
    stage(a.checkout,a.previous,a.adapter,a.output,a.library,a.expected)
