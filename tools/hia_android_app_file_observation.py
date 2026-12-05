"""Exact ADB app-file observations, without changing raw owner receipts.

Some Android exec-out versions return zero for an absent remote cat target.
Only one complete target-bound diagnostic is absence. JSON/frame parsing and
all process ownership, connection and business-outcome rules remain elsewhere.
"""
from __future__ import annotations

import re


def missing_diagnostic(name):
    if type(name) is not str or re.fullmatch(r"[A-Za-z0-9_.-]+", name) is None:
        raise ValueError("one ordinary app file name required")
    return ("cat: files/" + name + ": No such file or directory\n").encode("ascii")


def app_file_output(name, stdout, stderr, returncode, *, missing=False):
    """Project exact original streams; do not normalize their exit code/bytes."""
    diagnostic = missing_diagnostic(name)
    if type(stdout) is not bytes or type(stderr) is not bytes or type(returncode) is not int:
        raise ValueError("complete original app-file stream and integer exit required")
    if type(missing) is not bool:
        raise ValueError("exact optional-file policy required")
    absent = ((returncode in (0, 1) and stdout == diagnostic and stderr == b"")
              or (returncode == 1 and stdout == b"" and stderr == diagnostic))
    if absent:
        if not missing:
            raise ValueError("required app file is explicitly absent")
        return None
    if returncode != 0 or stderr != b"":
        raise ValueError("unrecognized or incomplete app-file observation")
    # Nonmatching output remains complete data and must pass its original
    # parser. No substring, trimming, JSON repair or unknown-to-absence rule.
    return stdout


def read_app_file(gate, name, *, missing=False, seconds=15):
    missing_diagnostic(name)
    out, err, record = gate.adb("read-" + name,
        ["exec-out", "run-as", "org.hepta.directarm64.v9", "cat", "files/" + name],
        seconds=seconds, allowed=(0, 1) if missing else (0,))
    return app_file_output(name, out, err, record["returncode"], missing=missing)


def gate_type(original):
    """Retain the entire original owner; only replace file-output projection."""
    class AppFileGate(original.Gate):
        def file(self, name, *, missing=False, seconds=15):
            return read_app_file(self, name, missing=missing, seconds=seconds)
    return AppFileGate
