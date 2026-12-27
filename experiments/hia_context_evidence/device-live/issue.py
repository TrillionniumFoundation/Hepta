"""Generate fresh review-only challenges, with the controller private key in memory."""
import base64
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec
import json
import os
from pathlib import Path
import secrets
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from receive import sha,wire,KIT


def b64(b):
    return base64.b64encode(b).decode()


def issue(bundle):
    assert sha(bundle)==KIT
    key=ec.generate_private_key(ec.SECP256R1())
    public=key.public_key().public_bytes(serialization.Encoding.PEM,
                                         serialization.PublicFormat.SubjectPublicKeyInfo)
    now=int(time.time())
    def frame(endpoint):
        body=dict(scope="hia.signed-object-review.v1",peer=endpoint,issue=now,until=now+600,
                  nonce=secrets.token_hex(32),sha256=KIT)
        return dict(body=body,signature=b64(key.sign(wire(body),ec.ECDSA(hashes.SHA256()))),
                    public=b64(public))
    return dict(controller=sha(public),offers={name:frame(name) for name in "abcd"})


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(issue(Path(sys.argv[1]).read_bytes()),indent=2,sort_keys=True))
