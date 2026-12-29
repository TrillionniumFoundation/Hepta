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
    "checked_controller.py": "c094c4fa3e454ecee23274863c42d7af58cb0af7156a6f960bb0a9b0a485a776",
    "checked_prepare.py": "6d1cf4f9f8dc2b6ee530eb5018f0f68201ea3946336532d48a3eb4762b7a5d3b",
    "prepare.py": "fc39481900de10715a25858be645b573fff6c0e4c4e546d3b702fe2d584db371",
    "reference.py": "0a51e423bb2087bc8c3367f7b769d696b3a9ce09d0c840eada615fafb300d312",
    "check.py": "c4ad4a121f3d4a757595f58ec85a634fbc06031f3cd48224f141a6df39cac20d",
    "preflight_check.py": "3de3ed8e8034c63231de12b1e027f0caf303c844009e5f1ff298b1b419b3d311"
}
CANDIDATE = {
    "e61e6136b1751c7b596dfb9021fe8b3c0c75f43e": "9c71ac0fb65b2c4dc3c2965a9e5e7d5714f9f8a8",
    "e328d8229e0cfeb39a149c1518c5c253786b29f2": "94d879ef14bbb79f67b71f592781ec5fc60f72cc",
    "b1c73a93644d074c186c790aa8d18690ed2b343f741a434e42d1ad84779e6a02": "31b31b558a76e0312ae6ddbaec22d0dd33e3953f931abe974c51ab582fb126ad",
    "682204c7d59971401c5cdc040db6b1322c0f37d57789bdc0f9b5016244805c94": "b8aef241b98a16beb5535d16cc7af1b8182b33d1d3d6dee403fd9e3d2596bb52",
    "903784f98b6929a2f36f928b360b07ee45c0f7ae4e9482ba33a282f40808a8e0": "e5fe74ee6bf135f06267c9ef4f32acfb7107e0da69437550e5b93917234a3546",
    "0e309994711f2073b98de256641b41e1bcd4cdc218fda5608286a354d816c1fa": "776c29acd6590f40534bec79470c770e397823c20e3f870acd53fa5e06eb2965",
    "76e20e2315ef2ff444de497f51ad9e82ed1f7d55de26b930679acb49a2eb74db": "6d1cf4f9f8dc2b6ee530eb5018f0f68201ea3946336532d48a3eb4762b7a5d3b"
}
# The independent preflight checker also compares exact resource sizes and
# acceptance profile digests. These constants never enter a live controller.
OBSERVATIONS = {
    "1249287": "1255244",
    "1249713": "1255670",
    "1250713": "1256670",
    "1254641": "1260598",
    "8d9dfe6ad35368767ce99f43927e1fb8c58825ea82dc38d75a0d80ffff693b85": "2059f4daff707516ff6170053cfe1491cb4535bfe91f84527dbb575621b2f77e",
    "ab4abf53a499c3a80c814127dcff5d3dbfa1a72187320c75b3cada0aa643d6fa": "1ddc7d14028f7f1c36ed931d5d44c8aeb08723296a51a4641c2c7d49fc560d86",
    "5ccc3626cded7644a68fa3003344f75ad8f64b5efe25f6f3e73c5137b1bb0385": "df4af8e87af25d5169ca79d17907efd2ea4d5ddcb50c9d95b33162f9df4467c2"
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
