"""Capture a pre-change native development tools/list under the original Hepta preflight."""
import json
import os
from pathlib import Path
import sys


HEPTA = 'e61e6136b1751c7b596dfb9021fe8b3c0c75f43e'
BASE = 'ea03612e3814a02c0121e68dab66cd26e2eca0d1'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def run(h,r,binary,pin,d):
    sys.path.insert(0,str(h))
    from tools import hia_candidate_preflight as gate
    from tools.hia_agent_native_transport import MCPStdio
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Python -IB')
    gate.configure_runtime(r,BASE)
    gate.source_identity(h,HEPTA)
    gate.read_pinned(binary,pin,'base binary',512*1024*1024)
    candidate = d/'prepared/candidate.json'
    cfg = d/'prepared/runtime-config.json'
    original = gate.sha256(candidate.read_bytes())
    selected,_,_ = gate.load_candidate(candidate,original,cfg)
    require(selected['schema'] == gate.SCHEMA and selected['source_qualified'] and
            selected['source_pair']['runtime_commit'] == BASE and selected['source_pair']['hepta_commit'] == HEPTA,
            'base selection')
    listing = None
    for index in range(2):
        with MCPStdio([str(binary),'mcp','--runtime-config',str(cfg)],cwd=r) as client:
            now = gate.complete_tools({'tools':client.list_tools()})
            require(listing is None or gate.canonical(now) == gate.canonical(listing),'catalog drift')
            listing = now
        require(client.process.returncode == 0,'base controller')
    contract = gate.hia_mcp_catalog.make_contract(listing)
    gate.ToolContract(contract).verify_integrity()
    hia = [t for t in listing if t['name'].startswith('hia_')]
    subset = r/'deploy/contracts/hepta-hia-agent-native-v1.json'
    gate.ToolContract.load(subset,'8cad7615b46fd308b465f2b767d0c487ea29e86768a780202c9f30f07ed95c43').verify(hia)
    require(not list((d/'controller/jobs').glob('*.json')) and len(listing) == 126 and len(hia) == 12,
            'base listing')
    gate.read_pinned(binary,pin,'base binary after capture',512*1024*1024)
    raw = gate.json_bytes(contract)
    with (d/'base-contract.json').open('xb') as stream:
        stream.write(raw)
    public = dict(schema='hepta.audit.native-stdio-reference.v1',runtime=BASE,hepta=HEPTA,base_binary_sha256=pin,
                  catalog_sha256=contract['catalog_sha256'],file_sha256=gate.sha256(raw),count=len(listing),
                  hia_count=len(hia),repeated_list_equal=True,production=False,
                  tool_digests={x['name']:gate.sha256(gate.canonical(x)) for x in contract['tools']})
    with (d/'reference.json').open('xb') as stream:
        stream.write(gate.json_bytes(public))
    print(gate.sha256((d/'reference.json').read_bytes()),contract['catalog_sha256'],gate.sha256(raw))


if __name__ == '__main__':
    os.umask(0o077)
    run(*(Path(x).resolve(strict=True) for x in sys.argv[1:4]),sys.argv[4],Path(sys.argv[5]).resolve(strict=True))
