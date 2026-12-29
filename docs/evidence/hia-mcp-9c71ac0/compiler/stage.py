"""Recreate the reviewed private f0 drivers from the unmodified evidence source."""
import argparse
from hashlib import sha256
import os
from pathlib import Path


SCRIPTS = {
    "audit.py": "b98232de9b1414fa7910fc35846b96fc7a5c2b85e627bf84841406ef49cf4bbb",
    "check.py": "d905839de6b86a7cd863e0bd15bbe4e20fe0d5d5f0528c30450c0421ebb1d518",
    "controller.py": "22a6c47e592cac952b6f43583fb8a97a175044c8c61a2805505f8246efaa8536",
    "f0_coordinator.py": "109059f8904cee4db02308142e6eace945ecc5022f2293a1e39c50262e95ac06",
    "loopback.py": "27ae3e2f62dd546b72e7abe430a225d9d46e685f52bea638c0df5832c013f0a3",
    "prepare.py": "810d98f75f6a48bb2bb705ab985e70215a4a5fdb20166fb1ca69c869f3f46cc4",
    "replay_private.py": "0ede289627e0fb5cc0489cab591d3018babf23993448c464bcd2b19dcc3ec92c"
}
CANDIDATES = {
    "7ceaa79": [
        "7ceaa794f14eacc0b73c17c5d721cf328f1b687b",
        "b7a32c8c90b9223232749341d79992acdd05a967",
        "4df60c9fb775d275e0b780e6166f1aeda4c124a95c742883bfb5fc338ce1d615"
    ],
    "9c71ac0": [
        "9c71ac0fb65b2c4dc3c2965a9e5e7d5714f9f8a8",
        "94d879ef14bbb79f67b71f592781ec5fc60f72cc",
        "31b31b558a76e0312ae6ddbaec22d0dd33e3953f931abe974c51ab582fb126ad"
    ]
}
RUNTIME = '38390c14a411840473924fc1e4f115adc921e4ca'
SUPPORT = '86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def stage(checkout,output,name):
    base = checkout/'docs/evidence/hia-mcp-e61e613/compiler'
    current,tree,worker = CANDIDATES[name]
    pins = {
        'e61e6136b1751c7b596dfb9021fe8b3c0c75f43e':current,
        'e328d8229e0cfeb39a149c1518c5c253786b29f2':tree,
        'b1c73a93644d074c186c790aa8d18690ed2b343f741a434e42d1ad84779e6a02':worker,
        'ea03612e3814a02c0121e68dab66cd26e2eca0d1':RUNTIME,
    }
    files = {}
    for script,pin in SCRIPTS.items():
        data = (base/script).read_bytes()
        require(sha256(data).hexdigest()==pin,'original driver '+script)
        for old,new in pins.items():
            data = data.replace(old.encode(),new.encode())
        files[script] = data
    for script in ('controller.py','prepare.py'):
        files['check.py'] = files['check.py'].replace(SCRIPTS[script].encode(),
                                                         sha256(files[script]).hexdigest().encode())
    transport = (checkout/'tools/hia_agent_native_transport.py').read_bytes()
    require(sha256(transport).hexdigest()==SUPPORT,'transport')
    files['hia_agent_native_transport.py'] = transport
    output.mkdir(mode=0o700)
    for script,data in files.items():
        with (output/script).open('xb') as f:
            f.write(data)
        print(sha256(data).hexdigest(),script)


if __name__=='__main__':
    os.umask(0o077)
    p = argparse.ArgumentParser()
    p.add_argument('checkout',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('candidate',choices=sorted(CANDIDATES))
    args = p.parse_args()
    stage(args.checkout,args.output,args.candidate)
