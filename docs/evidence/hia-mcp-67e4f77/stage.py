"""Rebuild the private scripts and verifier using digests of the executed sources."""
import argparse
from hashlib import sha256
from pathlib import Path
import os
import runpy

HERE = Path(__file__).resolve().parent
BASE = Path('docs/evidence/hia-mcp-e61e613')
ORIGINAL = {
    "compiler/audit.py": "b98232de9b1414fa7910fc35846b96fc7a5c2b85e627bf84841406ef49cf4bbb",
    "compiler/check.py": "d905839de6b86a7cd863e0bd15bbe4e20fe0d5d5f0528c30450c0421ebb1d518",
    "compiler/controller.py": "22a6c47e592cac952b6f43583fb8a97a175044c8c61a2805505f8246efaa8536",
    "compiler/f0_coordinator.py": "109059f8904cee4db02308142e6eace945ecc5022f2293a1e39c50262e95ac06",
    "compiler/loopback.py": "27ae3e2f62dd546b72e7abe430a225d9d46e685f52bea638c0df5832c013f0a3",
    "compiler/prepare.py": "810d98f75f6a48bb2bb705ab985e70215a4a5fdb20166fb1ca69c869f3f46cc4",
    "compiler/replay_private.py": "0ede289627e0fb5cc0489cab591d3018babf23993448c464bcd2b19dcc3ec92c",
    "checked/checked_prepare.py": "76e20e2315ef2ff444de497f51ad9e82ed1f7d55de26b930679acb49a2eb74db",
    "checked/checked_controller.py": "6724b833ae51b5ebc6cd4869bfac4f49c1b86f1902ed2227266b1036667db3d2",
    "checked/checked_sources.py": "5dcca32c1dadf4a52cbaa1aa07507b1c9d2860ea049943e3800018fea80a1308",
    "preflight/official.py": "66600784677f345e7631e5dafe093ac0de3d29378587019c3b18c6d3b6ed3abd",
    "preflight/probe.py": "0d89bb5c9024a09dde1d225a16ed98f9719527b130a15c3114544911c9b071e4"
}
LIVE = {
    "generate.py": "8a3dabf39f86d65cd5a604d78cec79954f245d087f17d6cdff409599e7d24898",
    "controller.py": "7f8524f601615d6994fb13c28e9728b3549b5212158e294cf69aef4696cc9768",
    "checked_prepare.py": "4d8f531313cb93aa0890a586dc41ee892fee67a66f9be97d63681d5165290758",
    "official.py": "c6948ec3263767df7ee4495f7acdf6119d54b916da3d9119390abf5e4a2d2cce",
    "prepare.py": "0bce5b1fd0ec7f68eac13851d6d28b5ba0252673dcb7de10471e74c1ce8bb7f7",
    "owned.py": "0d309f2dd81ec0498b7a4cc271718383578c27f59fb038a7596825b1edf6819d",
    "owned_controller.py": "1cea0e5585dedb40e5622ca393496648b1696c16fc73c1f68633b3ef8c8550e7",
    "owned_coordinator.py": "6910c23fc6d5890b7630b2d494516d813788ea3e50ef04e3c22661c929165656",
    "owned_loopback.py": "5c899e25e7c0fd44ffd2d58ad64c532a5cf8fb8a7d3bf1927d4eea5f214263a8",
    "ordinary_audit.py": "a5b92d226a3a984d58f6bc06ece8c173c0df047ef6115288028506d7a00d1554"
}
TRANSPORT = '86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4'
PINS = {
    "e61e6136b1751c7b596dfb9021fe8b3c0c75f43e": "67e4f7714b5761a7d63ad91ecd181858b5827835",
    "e328d8229e0cfeb39a149c1518c5c253786b29f2": "724b9105f7df9de892b6039b742fe1f320fc2dca",
    "b1c73a93644d074c186c790aa8d18690ed2b343f741a434e42d1ad84779e6a02": "df78dae2c2f286ff3fef921ae98eb0032d14cd85c48fda681b2c9037d8668869",
    "ea03612e3814a02c0121e68dab66cd26e2eca0d1": "38390c14a411840473924fc1e4f115adc921e4ca"
}
BUNDLE = '87e46f15eb3696a3a8826baa21d8a487ac0c74ca9e2afb71594f7bb4c53fad62'


def read(source,pin):
    data = source.read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError('script pin '+source.name)
    return data.decode()


def write(path,source):
    with path.open('xb') as f:
        f.write(source.encode())


def stage(checkout,d):
    d.mkdir(mode=0o700)
    files = {Path(k).name:read(checkout/BASE/k,v) for k,v in ORIGINAL.items()}
    files['hia_agent_native_transport.py'] = read(checkout/'tools/hia_agent_native_transport.py',TRANSPORT)
    for file in ('generate.py','owned.py'):
        files[file] = read(HERE/file,LIVE[file])
    for file in ('checked_prepare.py','controller.py','prepare.py','check.py'):
        for old,new in PINS.items():
            if file=='checked_prepare.py' and not old.startswith('e61e613'):
                continue  # original Linux discovery fixture base
            files[file] = files[file].replace(old,new)
    for file in ('prepare.py','official.py'):
        files[file] = files[file].replace('str(py.parent),',"str(py.parent),str(HERE.parent/'helpers'),")
        files[file] = files[file].replace('timeout_seconds=120,',
            "timeout_seconds=120,native_helpers_manifest=str(HERE.parent/'helpers/bundle.json'),\n"
            "                native_helpers_sha256='"+BUNDLE+"',")
    files['prepare.py'] = files['prepare.py'].replace('def sha(p):',
                                      'HERE = Path(__file__).resolve().parent\n\ndef sha(p):')
    check = files.pop('check.py')
    for name,source in files.items():
        write(d/name,source)
    runpy.run_path(str(d/'generate.py'))['generate'](d)
    for name,pin in LIVE.items():
        read(d/name,pin)
    for old,new in [('f0_coordinator.py','owned_coordinator.py'),('controller.py','owned_controller.py'),
                    ('audit.py','ordinary_audit.py'),('loopback.py','owned_loopback.py'),('prepare.py','prepare.py')]:
        check = check.replace(ORIGINAL['compiler/'+old],LIVE[new]).replace("'"+old+"'","'"+new+"'")
    check = check.replace('        worker_sha256=',"        native_helpers_sha256='"+BUNDLE+"',\n        worker_sha256=")
    check = check.replace('(0,1,1,0)','(0,2,2,0)')
    write(d/'ordinary_check.py',check)


if __name__=='__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('checkout',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    stage(args.checkout.resolve(),args.output.resolve())
