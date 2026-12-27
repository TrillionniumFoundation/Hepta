"""Cross-check the signed demonstration with the project's checked-in HIA policy code."""
from hashlib import sha256
import argparse
import json
import os
from pathlib import Path
import runpy
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import delivery as d
import development as dev

HEAD = "0ef53ce37e3faf910b85c13d7d74c731cc16f481"
TREE = "08ef1fea0410af5918d8a59e13a2706a6dd456aa"
INVENTORY = "2c964bbcd49a20bcf60449404814e1987cb05342c729d01ea32c193999c83079"
HELPER = "24d88246cac15b63ec93203cf8789742cd801f7dc12c335aba81becddbbd1a87"


def guard(root):
    d.require(sys.flags.isolated and sys.dont_write_bytecode and __debug__, "isolation")
    d.require(not any(k.startswith(("HEPTA_", "HIA_")) and v for k,v in os.environ.items()), "selector")
    for key in list(os.environ):
        if key.startswith("GIT_"):
            del os.environ[key]
    os.environ.update(PATH="/usr/bin:/bin", GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1",
                      GIT_NO_REPLACE_OBJECTS="1", LC_ALL="C")
    sys.pycache_prefix = os.devnull
    helper = root/"tools/hia_core_source_identity.py"
    d.require(not helper.is_symlink() and d.sha(helper.read_bytes()) == HELPER, "checker")
    check = runpy.run_path(str(helper))["_source_state"]
    def verify():
        info = check()
        d.require((info["head"],info["tree"],info["status"]) == (HEAD,TREE,"")
                  and d.sha(d.wire(info["files"])) == INVENTORY, "checkout")
    verify()
    sys.path.insert(0, str(root))
    return verify


def check(checkout, pin):
    verify = guard(checkout)
    from tests import test_hia_release_install as installer, test_hia_release_selection as selector
    root, packets, grant = dev.load_signed(pin)
    trust, pinned = d.Trust(root,pin), d.assets()
    vm_reports = []
    for target in d.PLATFORMS:
        for version,packet in packets[target].items():
            approved = d.receive(pinned,trust,target,packet,dev.NOW)
            entries = installer.reference_unpack(approved.raw)
            assert entries == {k.encode():(0o400,v) for k,v in d.members(pinned,target,version).items()}
            # f0 / phase 2 runs the actual package parser with the object as readbuf data.
            code, observed = installer.observe(approved.raw,installer.fields(p0=2),
                                               workspace_offsets=range(24,32))
            assert code == 0 and struct.unpack("<Q", observed)[0] == len(entries)
            vm_reports.append(dict(target=target, version=version, entries=len(entries),
                                   package_sha256=approved.digest, hia_parser_status=code))

    state = d.State()
    records = []
    prior = []
    for version,action,permit in [(1,"activate",None),(2,"activate",None),
                                  (1,"rollback",grant),(3,"activate",None)]:
        p = packets[d.ANDROID][version]
        nxt = d.advance(trust,pinned,d.ANDROID,state,action,p,permit,dev.NOW)
        old = state.sequence
        op = 1 if action == "activate" else 2
        w = selector.fields(p0=4, p8=op, p16=old, p24=old)
        if old:
            w[128:192] = state.current.digest.encode()
            w[256:448] = state.record
        w[192:256] = nxt.current.digest.encode()
        code, prefix = selector.observe(b"x",w,workspace_offsets=range(448,608))
        assert code == 0 and prefix == nxt.record[:160]
        assert selector.unpack_state(nxt.record) == (old+1,nxt.current.digest,state.cursor()[1],op)
        # The native adapter normally supplies the checksum. Here hashlib supplies it.
        work = selector.fields(p0=3,p32=1,p72=192)
        work[256:448] = nxt.record
        digest = sha256(prefix).digest()
        assert selector.observe(digest,work)[0] == 0
        if old == 2:
            changed = bytearray(w)
            changed[192:256] = b"f"*64
            assert selector.observe(b"x",changed)[0] == 20
            stale = bytearray(w)
            struct.pack_into("<Q",stale,16,old-1)
            assert selector.observe(b"x",stale)[0] == 19
            assert selector.observe(bytes(32),work)[0] == 11
        prior.append(nxt)
        records.append(dict(action=action, prefix_equal=True, checksum_equal=True, **nxt.summary()))
        state = nxt

    assert installer.observe(prior[0].current.raw+b"x",installer.fields(p0=2))[0] == 16
    assert installer.observe(prior[0].current.raw[:-1],installer.fields(p0=2))[0] == 16
    verify()
    return dict(hepta=HEAD, inventory_sha256=INVENTORY,
                install_policy_sha256=d.sha(installer.POLICY.read_bytes()),
                selection_policy_sha256=d.sha(selector.POLICY.read_bytes()),
                hiarel01=vm_reports, hiasel01=records,
                official_policy_negative_codes=dict(trailing=16,truncated=16,stale=19,
                                                    wrong_previous=20,bad_checksum=11),
                hia_vm_policy=True, native_installer=False, payload_executed=False,
                cryptography_in_hia=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout",required=True,type=Path)
    parser.add_argument("--root-sha256",required=True)
    args = parser.parse_args()
    print(json.dumps(check(args.checkout.resolve(),args.root_sha256),indent=2,sort_keys=True))
