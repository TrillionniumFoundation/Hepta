"""Original pinned compiler fixtures from exact #1533 source, no generated code executed."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,sys
from pathlib import Path
from source_custody import argument,verify_checkout,owner_guard
def main():
    a=argparse.ArgumentParser();a.add_argument("checkout",type=Path);a.add_argument("output",type=Path);argument(a);n=a.parse_args();r=n.checkout.resolve();identity=verify_checkout(r,n.source_profile);sys.dont_write_bytecode=True;sys.path.insert(0,str(r));owner_guard()
    from tools.hia_selfhost_cases import backward_bytesum_source
    from tools.qualify_hia_selfhost import invalid_sources
    sample=(r/"examples/hia_bootstrap/bytesum.hepta").read_bytes();full=(r/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
    rows={"bytesum.hepta":sample,"backward.hepta":backward_bytesum_source(sample),"unknown-opcode.hepta":invalid_sources(sample)["unknown-opcode"],"selfhost.hepta":full}
    expected={"bytesum.hepta":"74bbcc3a6e0ac0962ec32017f4d8c971c91bca0f53c3de7846d65de6194ce4ae","backward.hepta":"86830c0946c115af65b93655461cdeb28fc6593af1c96e493a33174eabb13566","unknown-opcode.hepta":"bd8b90e31a0742605996072b16c0aa12bc6fc217aea86c0cc5ddec8a4470f683","selfhost.hepta":"30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"}
    assert {k:hashlib.sha256(v).hexdigest() for k,v in rows.items()}==expected
    owner_guard();assert verify_checkout(r,n.source_profile)==identity
    n.output.mkdir(exist_ok=False)
    for k,b in rows.items():(n.output/k).write_bytes(b)
    print(json.dumps(expected,sort_keys=True))
if __name__=="__main__":main()
