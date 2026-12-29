"""Derive a private dual-lease trial from the pinned ordinary compiler evidence."""
from hashlib import sha256
from pathlib import Path
import os,sys


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def changed(src,a,b):
    if src.count(a)!=1:
        raise ValueError(a)
    return src.replace(a,b)


def generate(d):
    co = d/'f0_coordinator.py'
    ctrl = d/'controller.py'
    assert_sha = {'f0_coordinator.py':'109059f8904cee4db02308142e6eace945ecc5022f2293a1e39c50262e95ac06',
                  'controller.py':'7f8524f601615d6994fb13c28e9728b3549b5212158e294cf69aef4696cc9768',
                  'prepare.py':'0bce5b1fd0ec7f68eac13851d6d28b5ba0252673dcb7de10471e74c1ce8bb7f7',
                  'loopback.py':'27ae3e2f62dd546b72e7abe430a225d9d46e685f52bea638c0df5832c013f0a3',
                  'audit.py':'b98232de9b1414fa7910fc35846b96fc7a5c2b85e627bf84841406ef49cf4bbb'}
    if not all(sha(d/p)==pin for p,pin in assert_sha.items()):
        raise ValueError('baseline')
    source = changed(co.read_text(),
        '    report = run(d / \'inputs/selfhost.hepta\', frozen, d / \'trial\')',
        """    private = Path(__file__).resolve().parent
    require(digest(private/'owned.py')=='"""+sha(d/'owned.py')+"""','owned consumer source')
    sys.path.insert(0,str(private))
    import owned
    owned.initialize(root)
    ColdConsumer = owned.ColdConsumer
    with owned.selection(d):
        report = run(d / 'inputs/selfhost.hepta', frozen, d / 'trial')""")
    source = changed(source,'        snapshot("held", "1", "1", 1)',
        """        managed = owned.Managed(output,slot,candidate_build["native_artifact"],
                                cases[0]["arguments"],evaluation["evaluation_receipt"])
        managed.acquire()
        snapshot("held", "1", "1", 2)""")
    source = changed(source,'        snapshot("restored", "0", "2", 1)',
        """        snapshot("restored", "0", "2", 2)
        second = managed.invoke()""")
    source = changed(source,'        size = invocation["values"][0]',
        """        require(second['generation']==invocation['generation'] and
                second['artifact']==invocation['artifact'] and second['values']==invocation['values']
                and next(a['artifact']['sha256'] for a in second['buffers'] if a['argument']==1)
                ==next(a['artifact']['sha256'] for a in invocation['buffers'] if a['argument']==1),
                'owned and ordinary buffer output differs')
        size = invocation["values"][0]""")
    source = changed(source,'        snapshot("released", "0", "2", 0)',
                            '        managed.release()\n        snapshot("released", "0", "2", 0)')
    target = d/'owned_coordinator.py'
    with target.open('x') as f:
        f.write(source)
    controller = changed(ctrl.read_text(),assert_sha['f0_coordinator.py'],sha(target))
    controller = changed(controller,"'f0_coordinator.py'","'owned_coordinator.py'")
    controller = changed(controller,"('worker_sha256', 'backend_sha256', 'catalog_sha256')",
                         "('worker_sha256', 'backend_sha256', 'catalog_sha256', 'native_helpers_sha256')")
    with (d/'owned_controller.py').open('x') as f:
        f.write(controller)
    with (d/'owned_loopback.py').open('x') as f:
        f.write(changed((d/'loopback.py').read_text(),'from controller import','from owned_controller import'))
    audit = changed((d/'audit.py').read_text(),'(25,"held","1","1",1)','(25,"held","1","1",2)')
    audit = changed(audit,'(27,"restored","0","2",1)','(27,"restored","0","2",2)')
    with (d/'ordinary_audit.py').open('x') as f:
        f.write(audit)
    for name in ('owned.py','owned_coordinator.py','owned_controller.py','owned_loopback.py','ordinary_audit.py'):
        print(sha(d/name),name)


if __name__=='__main__':
    os.umask(0o077)
    generate(Path(sys.argv[1]))
