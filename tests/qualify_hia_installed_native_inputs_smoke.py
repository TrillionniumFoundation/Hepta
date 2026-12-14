"""Focused integration controls for the opt-in installed-input transport.

The complete release qualification is separate. This driver exercises the
unchanged native exporter with real source bytes and an actual private mount
namespace, then checks rejection of source/map/profile faults.
"""
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import traceback

PROFILE_FILE = Path(sys.argv[1]).absolute()
EXPORTER = Path(sys.argv[2]).absolute()
OUT = Path(sys.argv[3]).absolute()
require_new = not OUT.exists()
if not require_new:
    raise SystemExit("new smoke evidence directory required")
OUT.mkdir(mode=0o700)
spec = importlib.util.spec_from_file_location("profile_under_test", PROFILE_FILE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
m = module
results = []

def check(name, function):
    try:
        detail = function()
        results.append({"id": name, "passed": True, "detail": detail})
        print("PASS", name, flush=True)
    except BaseException:
        results.append({"id": name, "passed": False, "error": traceback.format_exc()})
        print("FAIL", name, flush=True)
        raise

def refuses(function):
    try:
        function()
    except (ValueError, OSError, UnicodeError):
        return True
    raise AssertionError("invalid input was accepted")

source = OUT / "original-source"
source.mkdir(mode=0o700)
(source / "nested").mkdir(mode=0o700)
m.create(source / "nested/unit.hepta", b"; immutable actual source fixture\n")
owned = OUT / "owned"
owned.mkdir(mode=0o700)
for name in ("project", "bin"):
    (owned / name).mkdir(mode=0o700)
exporter_raw, exporter_identity = m.capture(EXPORTER, m.MAX_FILE, mode=0o500)
m.create(owned / "bin/hia-cold-source-export", exporter_raw, 0o500)
packet = m.make_source_manifest({"nested/unit.hepta": m.pin((source / "nested/unit.hepta").read_bytes())})
m.create(OUT / "source.manifest.hiasxm", packet)
evidence = OUT / "export-evidence"
evidence.mkdir(mode=0o700)

def native_copy():
    row = m.native_export(owned / "bin/hia-cold-source-export", source, owned / "project", packet, 0, evidence)
    result = m.capture(owned / "project/source/nested/unit.hepta", mode=0o400)[0]
    assert result == (source / "nested/unit.hepta").read_bytes()
    assert os.stat(owned / "project/source/nested/unit.hepta").st_ino != os.stat(source / "nested/unit.hepta").st_ino
    return row

def native_verify():
    return m.native_export(owned / "bin/hia-cold-source-export", owned / "project/source",
                           owned / "project", packet, 1, evidence)

def native_refuses(extra=False):
    victim = owned / "project/source/nested/unit.hepta"
    original = victim.read_bytes()
    changed = victim.with_name("extra.hepta") if extra else victim
    if not extra:
        os.chmod(changed, 0o600)
        changed.write_bytes(original + b"changed")
        os.chmod(changed, 0o400)
    else:
        m.create(changed, b"extra")
    descriptors = [m.open_directory(owned / "project/source"),
                   m.open_directory(owned / "project"), m.sealed(packet)]
    wire, expected = m.export_request(1, *descriptors, packet)
    request = m.sealed(wire)
    try:
        child = subprocess.run([str(owned / "bin/hia-cold-source-export")], stdin=request,
                               capture_output=True, pass_fds=(*descriptors, request),
                               env={"PATH": ""}, timeout=10)
        assert child.returncode != 0 and child.stdout != expected
        m.create(OUT / ("extra" if extra else "changed"), child.stdout)
        return {"returncode": child.returncode, "stdout": m.pin(child.stdout), "stderr": m.pin(child.stderr)}
    finally:
        os.close(request)
        for descriptor in descriptors:
            os.close(descriptor)
        if extra:
            changed.unlink()
        else:
            os.chmod(changed, 0o600)
            changed.write_bytes(original)
            os.chmod(changed, 0o400)

def isolated_native_verify():
    output = OUT / "isolated-output"
    output.mkdir(mode=0o700)
    descriptors = [m.open_directory(owned / "project/source"),
                   m.open_directory(owned / "project"), m.sealed(packet)]
    wire, expected = m.export_request(1, *descriptors, packet)
    request = m.sealed(wire)
    try:
        raw = m.isolated_run(owned, output, ["/installed/bin/hia-cold-source-export"],
                             [str(source), str(EXPORTER)], "verify",
                             stdin=request, pass_fds=(*descriptors, request))
        assert raw == expected
        proof = m.read_json((output / "verify.isolation.json").read_bytes())
        assert proof["passed"] and set(proof["original_inputs_unavailable"]) == {str(source), str(EXPORTER)}
        return proof
    finally:
        os.close(request)
        for descriptor in descriptors:
            os.close(descriptor)

try:
    check("native_source_copy_has_own_inodes", native_copy)
    check("native_source_complete_verify_from_owned_input", native_verify)
    check("native_source_changed_bytes_rejected", lambda: native_refuses(False))
    check("native_source_extra_file_rejected", lambda: native_refuses(True))
    check("manifest_trailing_bytes_rejected", lambda: refuses(lambda: m.source_manifest(packet + b"x")))
    check("manifest_parent_path_rejected", lambda: refuses(lambda: m.make_source_manifest({"../escape": m.pin(b"x")})))
    def wrong_manifest():
        m.create(owned / "installation.json", m.json_bytes({"schema": m.SCHEMA, "profile": m.PROFILE}))
        return refuses(lambda: m.verify(owned, "1" * 64))
    check("external_installation_commitment_required", wrong_manifest)
    check("native_owned_inputs_with_original_paths_unavailable", isolated_native_verify)
    assert m.capture(EXPORTER, m.MAX_FILE, mode=0o500) == (exporter_raw, exporter_identity)
    result = {"schema": "hepta.audit.installed-native-inputs-smoke.v1", "passed": True,
              "profile_source": m.pin(PROFILE_FILE.read_bytes()), "exporter": m.pin(exporter_raw),
              "cases": results, "complete_release_rebuilt": False, "original_exporter_unchanged": True}
except BaseException:
    result = {"schema": "hepta.audit.installed-native-inputs-smoke.v1", "passed": False,
              "profile_source": m.pin(PROFILE_FILE.read_bytes()), "exporter": m.pin(exporter_raw),
              "cases": results, "complete_release_rebuilt": False, "error": traceback.format_exc()}
    raise
finally:
    m.create(OUT / "RESULT.json", m.json_bytes(result))
