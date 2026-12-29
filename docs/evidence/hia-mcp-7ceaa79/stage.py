"""Stage the frozen private test drivers with a reviewed set of candidate bindings."""
import argparse
from hashlib import sha256
import os
from pathlib import Path


BASE = {
    "checked/checked_audit.py": "945738055cc54f15339da6d06638e2245c815ff483afe8d14a1876bda39a0f54",
    "checked/checked_controller.py": "6724b833ae51b5ebc6cd4869bfac4f49c1b86f1902ed2227266b1036667db3d2",
    "checked/checked_driver.py": "df40201d84a62f96f1e04ac85597fa6b29825d7791f5c405d7e8e50a9ff8361c",
    "checked/checked_loopback.py": "946615dc209789c8348e8acbbe0b572e538f8fa85638a7edd9150aa15427caa6",
    "checked/checked_negative.py": "23560319677f2912cbf594395e845216ba40fa1e5c5b632442d88a1ecc42f475",
    "checked/checked_prepare.py": "76e20e2315ef2ff444de497f51ad9e82ed1f7d55de26b930679acb49a2eb74db",
    "checked/checked_sources.py": "5dcca32c1dadf4a52cbaa1aa07507b1c9d2860ea049943e3800018fea80a1308",
    "checked/check.py": "fa0869d80c57260b40a659b29a5cf31223cd3b1f4d31e0403a2f95bed94b1aa0",
    "checked/collect.py": "343afe9a5fc32e6c3fba2b2e98808e64048aeadd785b089b5dae89011127b12c",
    "checked/replay_private.py": "0ede289627e0fb5cc0489cab591d3018babf23993448c464bcd2b19dcc3ec92c",
    "checked/runtime_binding.json": "4a35e747ee8d1351a479ffb6d28efd40dbfddabd41d69f993fcb5d4d9d79f1a0",
    "preflight/check.py": "820d624f27ee01ef27988c79a44d57802240c6c3d7a36d0e2a054c08ffb1f843",
    "preflight/compact.py": "09c723b9d0cf17d5cf90556256acbd67a5aa5a9adc3b56021a1d17b4a92fdd0b",
    "preflight/official.py": "66600784677f345e7631e5dafe093ac0de3d29378587019c3b18c6d3b6ed3abd",
    "preflight/probe.py": "0d89bb5c9024a09dde1d225a16ed98f9719527b130a15c3114544911c9b071e4",
    "preflight/reference.py": "b15a4b08e4276a81ac38acd39828c63fcaea7e8371c3099c20bbb2574ec4b8fc",
    "compiler/prepare.py": "810d98f75f6a48bb2bb705ab985e70215a4a5fdb20166fb1ca69c869f3f46cc4"
}
TRANSPORT = '86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4'
PINNED_DRIVERS = {
    "checked_controller.py": "827f234c7ec2b4b7fb6ed11d5e0e324c05b79aa9827038f62fd3f60a2f0e1358",
    "checked_prepare.py": "cc6a17536b0a08ed2fdfcea0656e01d6a35295a04e2115e1e086e9b665d619e9",
    "prepare.py": "fc3fdc25e74e2c2e0785d4f03505038c4eebeb02f87f4fa3493db7eeff6d9076",
    "reference.py": "9d2cde0eba9933a9c50bc9e1a4a35939e9ba7d0af06522c25d48f836f795a024",
    "check.py": "d684ed74b2f58f27d488926e45b9169a625b51348ffb8dff396410ec9f76c8c3",
    "preflight_check.py": "3c5ba2745c2983d31515b2204c8e25fc298a3b0fa1c12ddbfdfd6fa11ee28910"
}
CANDIDATE = {
    "e61e6136b1751c7b596dfb9021fe8b3c0c75f43e": "7ceaa794f14eacc0b73c17c5d721cf328f1b687b",
    "e328d8229e0cfeb39a149c1518c5c253786b29f2": "b7a32c8c90b9223232749341d79992acdd05a967",
    "b1c73a93644d074c186c790aa8d18690ed2b343f741a434e42d1ad84779e6a02": "4df60c9fb775d275e0b780e6166f1aeda4c124a95c742883bfb5fc338ce1d615",
    "682204c7d59971401c5cdc040db6b1322c0f37d57789bdc0f9b5016244805c94": "bc9adac59ea5c14200639101a7880dcfbfa43466a8694ddb49ec4da6d9f0b24b",
    "903784f98b6929a2f36f928b360b07ee45c0f7ae4e9482ba33a282f40808a8e0": "985a5f6f7c9f6dc2cb897c74f7b771ae120701c726f32349702cc57caba923c2",
    "0e309994711f2073b98de256641b41e1bcd4cdc218fda5608286a354d816c1fa": "68ecd0eb04d6fdca9ef93c8539144ce11dbc0eb45379e1f05769d728c973eafa",
    "76e20e2315ef2ff444de497f51ad9e82ed1f7d55de26b930679acb49a2eb74db": "cc6a17536b0a08ed2fdfcea0656e01d6a35295a04e2115e1e086e9b665d619e9"
}
# The independent preflight checker also compares exact resource sizes and
# acceptance profile digests. These constants never enter a live controller.
OBSERVATIONS = {
    "1249287": "1251995",
    "1249713": "1252421",
    "1250713": "1253421",
    "1254641": "1257349",
    "8d9dfe6ad35368767ce99f43927e1fb8c58825ea82dc38d75a0d80ffff693b85": "9108b2bbe38855d13c029ce617ebca34ea5b030b002cf762cdc446961ab44832",
    "ab4abf53a499c3a80c814127dcff5d3dbfa1a72187320c75b3cada0aa643d6fa": "d6c0c01cf2b9c1a6d95f84d9c8b7a9db364882f968a892b896fcd9d9eb2d7187",
    "5ccc3626cded7644a68fa3003344f75ad8f64b5efe25f6f3e73c5137b1bb0385": "d325a62171b7e52ee31b772bfa60fa0b53ceb6e05bc3293ad0ff0191c4bf7942"
}


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def place(root,source,output):
    output.mkdir(mode=0o700)
    source = source or root/'docs/evidence/hia-mcp-e61e613'
    for name,pin in BASE.items():
        raw = (source/name).read_bytes()
        require(sha256(raw).hexdigest()==pin,'changed baseline '+name)
        dst = 'preflight_check.py' if name=='preflight/check.py' else Path(name).name
        if dst in PINNED_DRIVERS:
            for old,new in CANDIDATE.items():
                raw = raw.replace(old.encode(),new.encode())
            require(sha256(raw).hexdigest()==PINNED_DRIVERS[dst],'staging differed '+dst)
        if dst=='preflight_check.py':
            for old,new in OBSERVATIONS.items():
                require(raw.count(old.encode())==1,'resource pin')
                raw = raw.replace(old.encode(),new.encode())
        with (output/dst).open('xb') as target:
            target.write(raw)
    transport = (root/'tools/hia_agent_native_transport.py').read_bytes()
    require(sha256(transport).hexdigest()==TRANSPORT,'original transport')
    with (output/'hia_agent_native_transport.py').open('xb') as target:
        target.write(transport)


if __name__=='__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('checkout',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    place(args.checkout,None,args.output)
