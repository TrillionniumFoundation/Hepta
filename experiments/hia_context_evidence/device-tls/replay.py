"""Two fixture devices using loopback mTLS. No discovery, installation or target execution."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import ssl
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "device-persist"
ROOT = "f11669674afeb8f47fd73abb28e9475cd94f631c6bbdc6e42860add8211562f5"
START = 1798286400
LIMIT = 32768
ADDR = "127.0.0.1"
TARGETS = ("aarch64-linux-android", "arm64-apple-ios16")
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode


def digest(raw):
    return sha256(raw).hexdigest()


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def pinned(path, expected):
    data = path.read_bytes()
    assert path.resolve(strict=True) == path and digest(data) == expected
    return data


packets = json.loads(pinned(HERE.parent/"device-upgrade/public.json",
                           "f9fca41dd5452c4f955d2958d665378b2dbb33fe8dec6fde907b13fb4195e6f0"))["records"]
grants = json.loads(pinned(OLD/"approvals.json",
                          "6aa90c1cd3aaf4ccf37702578fea0de11edad915422c191bd120f8f19ccf9400"))


def identity(name):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])


def certificates(directory):
    """Ephemeral private test CA. Wall clock only for TLS, never for historical approvals."""
    authority = ed25519.Ed25519PrivateKey.generate()
    issuer = identity("HIA loopback development only")
    now = datetime.now(timezone.utc)

    def issue(key, name, role=None):
        crt = (x509.CertificateBuilder().subject_name(name).issuer_name(issuer)
               .public_key(key.public_key()).serial_number(x509.random_serial_number())
               .not_valid_before(now - timedelta(minutes=1)).not_valid_after(now + timedelta(hours=1))
               .add_extension(x509.BasicConstraints(ca=role is None, path_length=0 if role is None else None),
                              critical=True)
               .add_extension(x509.KeyUsage(True, False, False, False, False, role is None,
                                          role is None, False, False), critical=True)
               .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
               .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(authority.public_key()),
                              critical=False))
        if role is not None:
            crt = crt.add_extension(x509.ExtendedKeyUsage([role]), critical=False)
            if role == ExtendedKeyUsageOID.SERVER_AUTH:
                crt = crt.add_extension(x509.SubjectAlternativeName([x509.DNSName("review.invalid")]),
                                        critical=False)
        return crt.sign(authority, algorithm=None)

    ca = issue(authority, issuer).public_bytes(serialization.Encoding.PEM).decode()

    def endpoint(name, server=False):
        key = ed25519.Ed25519PrivateKey.generate()
        cert = issue(key, identity(name), ExtendedKeyUsageOID.SERVER_AUTH if server else ExtendedKeyUsageOID.CLIENT_AUTH)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
        ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_3
        ctx.verify_mode = ssl.CERT_REQUIRED
        ctx.load_verify_locations(cadata=ca)
        if server:
            ctx.num_tickets = 0
        else:
            ctx.check_hostname = True
            ctx.hostname_checks_common_name = False
        # The short-lived combined PEM is never included in the output.
        file = directory / "ephemeral.pem"
        try:
            with file.open("xb") as stream:
                stream.write(cert.public_bytes(serialization.Encoding.PEM))
                stream.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                               serialization.NoEncryption()))
            ctx.load_cert_chain(str(file))
        finally:
            file.unlink(missing_ok=True)
        return ctx, digest(cert.public_bytes(serialization.Encoding.DER))

    return endpoint("receiver", True), {target: endpoint("publisher-"+str(i)) for i,target in enumerate(TARGETS)}


def receive(stream, n):
    if not 0 < n <= LIMIT:
        raise ValueError("frame")
    data = bytearray()
    while len(data) < n:
        part = stream.recv(n - len(data))
        if not part:
            raise EOFError
        data.extend(part)
    return bytes(data)


def read_frame(stream):
    n = struct.unpack("!I", receive(stream, 4))[0]
    body = receive(stream, n)
    data = json.loads(body)
    if type(data) is not dict or wire(data) != body:
        raise ValueError("format")
    return data


def send_frame(stream, data):
    body = wire(data)
    assert 0 < len(body) <= LIMIT
    stream.sendall(struct.pack("!I", len(body)) + body)


def check_offline(root, target, folder, now, grant=None, provision=False):
    validator = OLD / "state.py"
    pinned(validator, "289c2623222c6f492a138c74081330b78e27fca86cc70e62be25cdde536cf4ce")
    action = "approve" if grant is not None else ("provision" if provision else "status")
    cmd = [sys.executable, "-I", "-B", validator, "--checkout", root, "--root-sha256", ROOT,
           "--target", target, "--fixture-time", str(START+now), "--operation", action]
    p = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=50, input=wire(grant) if grant else b"",
                       close_fds=True, env={"PATH":"/usr/bin:/bin", "LC_ALL":"C.UTF-8"})
    assert p.returncode in (0, 2) and not p.stderr, p.stderr[-220:]
    reply = json.loads(p.stdout)
    assert reply["ok"] == (p.returncode == 0)
    if reply["ok"]:
        assert reply["executed"] is False
    return reply


def transport(root, target, folder, offset, message, client, server, sender_pin, drop):
    def admit(stream):
        assert stream.version() == "TLSv1.3"
        body = read_frame(stream)
        if digest(stream.getpeercert(binary_form=True)) != sender_pin:
            return dict(ok=False, reason="publisher")
        if set(body) != {"target", "approval", "packet"} or body["target"] != target:
            return dict(ok=False, reason="route")
        grant = body["approval"]
        packet = body["packet"]
        if not any(wire(grant) == wire(item) for item in grants[target].values()):
            return dict(ok=False, reason="unknown_fixture")
        version = str(grant["body"]["version"])
        if (digest(wire(packet)) != grant["body"]["historical_envelope"]
                or wire(packet) != wire(packets[target]["packets"][version])):
            return dict(ok=False, reason="envelope")
        # The separate offline process re-opens and verifies the same pinned packet.
        result = check_offline(root, target, folder, offset, grant)
        if not result["ok"]:
            return result
        return dict(ok=True, outcome=result["outcome"], watermark=result["state"]["watermark"],
                    sequence=result["state"]["sequence"], executed=False)

    def serve(sock):
        raw, addr = sock.accept()
        with raw:
            assert addr[0] == ADDR
            raw.settimeout(60)
            with server[0].wrap_socket(raw, server_side=True) as conn:
                reply = admit(conn)
                if not drop:
                    send_frame(conn, reply)
                return reply

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock, ThreadPoolExecutor(1) as io:
        sock.settimeout(15)
        sock.bind((ADDR, 0))
        sock.listen(1)
        pending = io.submit(serve, sock)
        with socket.create_connection(sock.getsockname(), timeout=60) as raw:
            with client[0].wrap_socket(raw, server_hostname="review.invalid") as conn:
                assert conn.version() == "TLSv1.3"
                assert digest(conn.getpeercert(binary_form=True)) == server[1]
                send_frame(conn, message)
                try:
                    received = read_frame(conn)
                except EOFError:
                    received = None
        result = pending.result(timeout=60)
        assert received == (None if drop else result)
        return received, result


def run_device(root, target, server, clients):
    other = next(x for x in TARGETS if x != target)
    with TemporaryDirectory(prefix=".run-", dir=OLD) as folder:
        initial = check_offline(root, target, folder, 1, provision=True)
        assert initial["ok"] and initial["state"]["sequence"] == 0
        history = []
        prior = initial["state"]

        def exchange(label, now, grant_name, expect, state, *, publisher=target, route=target,
                     packet_target=target, drop=False):
            nonlocal prior
            grant = grants[target][grant_name]
            payload = packets[packet_target]["packets"][str(grant["body"]["version"])]
            body = dict(target=route, approval=grant, packet=payload)
            received, reply = transport(root, target, folder, now, body, clients[publisher],
                                        server, clients[target][1], drop)
            outcome = reply["outcome"] if reply["ok"] else reply["reason"]
            assert outcome == expect, (label, outcome)
            # Recovery is a fresh, independent read. An EOF alone never implies success.
            observed = check_offline(root, target, folder, now)
            assert observed["ok"] and observed["outcome"] == "observed"
            cur = observed["state"]
            actual = [cur[k] for k in ("sequence", "current_version", "highest_version")]
            assert actual == state, (label, actual)
            if reply["ok"]:
                assert reply["sequence"] == state[0] and reply["watermark"] == cur["watermark"]
                assert cur["approval_sha256"] == digest(wire(grant))
            if outcome != "committed":
                assert cur == prior
            prior = cur
            history.append(dict(case=label, offset=now, input_sha256=digest(wire(body)),
                                outcome=outcome, delivered=received is not None, observed=actual,
                                watermark=cur["watermark"]))

        empty, one, two, back = [0, None, 0], [1, 1, 1], [2, 2, 2], [3, 1, 2]
        exchange("other_publisher", 1, "first", "publisher", empty, publisher=other)
        exchange("wrong_route", 1, "first", "route", empty, route=other)
        exchange("different_object", 1, "first", "envelope", empty, packet_target=other)
        exchange("lose_receipt", 2, "first", "committed", one, drop=True)
        exchange("reconnect", 3, "first", "already_committed", one)
        exchange("expired", 4, "short_lived", "release_time", one)
        exchange("advance", 5, "second", "committed", two)
        exchange("stale", 6, "first", "sequence", two)
        exchange("semantic_change", 7, "wrong_arithmetic", "baseline_equivalence", two)
        exchange("authorized_rollback", 8, "rollback", "committed", back)
        exchange("idempotent_rollback", 9, "rollback", "already_committed", back)
        exchange("old_approval", 10, "first", "sequence", back)
        return history


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--checkout", required=True, type=Path)
    root = parser.parse_args().checkout.resolve(strict=True)
    with TemporaryDirectory(prefix="hia-fixture-ca-") as tmp:
        server, clients = certificates(Path(tmp))
        assert len({server[1], *(ctx[1] for ctx in clients.values())}) == 3
        assert not any(Path(tmp).iterdir())
    with ThreadPoolExecutor(2) as pool:
        futures = {t: pool.submit(run_device, root, t, server, clients) for t in TARGETS}
        result = {t: f.result() for t, f in futures.items()}
    print(json.dumps(dict(protocol="TLSv1.3", mode="loopback-fixtures", records=result, root=ROOT,
                          discovery=False, mobile_hardware=False, executed=False),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    if not __debug__ or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise SystemExit("run with python3 -I -B without -O")
    main()
