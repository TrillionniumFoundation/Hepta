"""One-shot local development signing fixtures. No key serialization or external inputs."""
from base64 import b64encode
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
import delivery as d

NOW = 1798286400  # The fixture clock is fixed. Real receivers use time.time.


def keys():
    private = {role: Ed25519PrivateKey.generate() for role in ("release","rollback")}
    public = {role: key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
              for role,key in private.items()}
    root = d.wire(dict(schema="root.v1", channel=d.CHANNEL, algorithm="Ed25519",
                       roles=public, issued=NOW-3600, expires=NOW+3*86400))
    return root, private


def sign(private, role, body):
    return dict(role=role, body=body, signature=private[role].sign(d.signed_bytes(role, body)).hex())


def packet(signed, raw):
    return d.wire(dict(signed=signed, package=b64encode(raw).decode("ascii")))


def sign_package(private, pinned, target, version, *, issued=NOW-60, expires=NOW+3600):
    data = d.members(pinned, target, version)
    raw = d.pack(data)
    return packet(sign(private, "release", d.claims(target, version, data, raw, issued, expires)), raw)


def fixture():
    # Public output only. The three versions deliberately carry the same machine code.
    root, private = keys()
    pinned = d.assets()
    statements = {target: {} for target in d.PLATFORMS}
    trust = d.Trust(root,d.sha(root))
    for target in d.PLATFORMS:
        state = d.State()
        for v in ([1,2,3] if target == d.ANDROID else [2]):
            raw = sign_package(private, pinned, target, v)
            statements[target][str(v)] = d.parse(raw)["signed"]
            state = d.advance(trust,pinned,target,state,"activate",raw,None,NOW)
            if target == d.ANDROID and v == 2:
                grant = sign(private, "rollback",
                             d.permission(target, state, state.previous, NOW, NOW+240))
    return root, d.wire(dict(releases=statements, rollback=grant))


def load_signed(root_pin):
    directory = Path(__file__).resolve().parent
    root = (directory/"root.json").read_bytes()
    d.Trust(root, root_pin)
    signed = d.parse((directory/"statements.json").read_bytes())
    d.keys(signed, "releases","rollback")
    pinned = d.assets()
    releases = {}
    for target in d.PLATFORMS:
        releases[target] = {v: packet(signed["releases"][target][str(v)],
                                      d.pack(d.members(pinned,target,v)))
                            for v in ([1,2,3] if target == d.ANDROID else [2])}
    return root, releases, d.wire(signed["rollback"])
