"""Local Linux adapter for an existing trusted, operator-bound f0 owner.

Only the embedding application supplies the two pins. Never construct either
pin from a peer request. No MCP registration, CLI, environment selector or
caller-supplied files, functions, destinations, arguments or request IDs.
"""
from enum import IntEnum
from hashlib import sha256
from pathlib import Path
import ctypes
import fcntl
import json
import os
import stat
import sys
from threading import Lock


class Refused(ValueError):
    """The local policy or its receipt check failed. Do not repeat an invocation."""


class _Op(IntEnum):
    ACQUIRE = 1
    LOOKUP = 2
    INVOKE = 3
    RELEASE = 4
    CLOSE = 5


_lock = Lock()
_loaded = None


def _require(ok, reason):
    if not ok:
        raise Refused(reason)


def _library(pin):
    global _loaded
    _require(sys.platform == 'linux' and os.uname().machine == 'x86_64', 'local Linux x86-64 only')
    _require(type(pin) is bytes and len(pin) == 32, 'library pin')
    with _lock:
        if _loaded is not None:
            _require(_loaded[0] == pin, 'different local library')
            return _loaded[1]
        path = Path(__file__).resolve().with_name('libhia_local_f0.so')
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as source:
            st = os.fstat(fd)
            _require(stat.S_ISREG(st.st_mode) and st.st_uid == os.geteuid() and st.st_nlink == 1
                     and st.st_mode & 0o222 == 0 and 0 < st.st_size <= 8 * 1024 * 1024,
                     'fixed local library ownership and mode')
            image = source.read(st.st_size + 1)
            _require(len(image) == st.st_size and sha256(image).digest() == pin, 'local library bytes')
        # Pin exactly the verified bytes, retaining this descriptor for the lifetime
        # of the library so a later dlopen cannot reuse the same descriptor path.
        sealed = os.memfd_create('hia-local-f0', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        try:
            _require(os.write(sealed, image) == len(image), 'sealed library size')
            # CPython may omit these Linux uapi constants. On x86-64 linux/fcntl.h
            # uses 1024+9 and 1024+10. Require WRITE, GROW, SHRINK and SEAL.
            fcntl.fcntl(sealed, getattr(fcntl, 'F_ADD_SEALS', 1033), 0x0F)
            flags = fcntl.fcntl(sealed, getattr(fcntl, 'F_GET_SEALS', 1034))
            _require(flags & 0x0F == 0x0F, 'immutable local image')
            native = ctypes.CDLL(f'/proc/{os.getpid()}/fd/{sealed}', mode=os.RTLD_LOCAL | os.RTLD_NOW)
            entry = native.hia_local_f0_v1
        except BaseException:
            os.close(sealed)
            raise
        entry.argtypes = [ctypes.c_uint32, ctypes.c_uint32] + [ctypes.c_char_p, ctypes.c_size_t] * 3
        entry.restype = ctypes.c_int32
        _loaded = (pin, entry, sealed)
        return entry


class LocalF0:
    """One in-process adapter per trusted owner. An existing grant is required."""

    def __init__(self, owner, *, enabled=False, session_sha256=None, library_sha256=None):
        _require(enabled is True, 'local f0 disabled')
        from hepta.hia_owned_leases import OwnedSlotLeases
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_agent_store import wire
        _require(type(owner) is OwnedSlotLeases and type(owner.service) is HIAAgentService
                 and owner.owner == 'f0-session' and owner.store is owner.service.store,
                 'trusted in-process owner required')
        _require(type(session_sha256) is bytes and len(session_sha256) == 32, 'session pin')
        self._binding = owner.binding.encode()
        self._owner = owner
        self._wire = wire
        self._pin = session_sha256
        self._entry = _library(library_sha256)
        self._checks = []
        self._check(_Op.LOOKUP)
        self._proofs()

    @property
    def checks(self):
        return tuple(self._checks)

    def _check(self, op, result=None):
        _require(type(op) is _Op and self._owner.owner == 'f0-session'
                 and self._owner.binding.encode() == self._binding, 'changed owner')
        raw = None if result is None else self._wire(result)
        accepted = self._entry(1, int(op), self._pin, len(self._pin), self._binding, len(self._binding),
                               raw, 0 if raw is None else len(raw))
        expected = int(op) if raw is None else int(op) + 256
        _require(accepted == expected, 'Rust local f0 policy refused binding or result')
        self._checks.append(accepted)

    def _session(self):
        return json.loads(self._binding)['session']

    def _proofs(self):
        """Reconcile original artifacts. Authorization stays with the owner and service."""
        s = self._session()
        store = self._owner.store
        with store.lock:
            ev, _ = store.get_json(s['evaluation'], kind='evaluation-receipt')
            built, _ = store.get_json(ev['build_receipt'], kind='build-receipt')
            proofs = [store.get_json(ref, kind='verification-receipt')[0]
                      for ref in ev['verification_receipts']]
            image, _ = store.get(s['artifact'], kind='native')
        _require(ev['schema'] == 'hepta.hia.agent.evaluation.v1'
                 and built['schema'] == 'hepta.hia.agent.build.v1'
                 and ev['candidate_artifact'] == built['native_artifact'] == s['artifact']
                 and sha256(image).hexdigest() == s['artifact']['sha256'] and len(image) == 719784
                 and ev['termination_confirmed'] is ev['planned_workload_complete'] is ev['report_complete'] is True
                 and ev['outcome'] == 'unchanged' and ev['adopted'] is False
                 and built['core_sha256'] == ev['candidate_core_sha256'] == ev['baseline_core_sha256']
                 and built['output_kind'] == 'shared'
                 and built['verification_receipts'] == ev['verification_receipts'][:1]
                 and self._owner.service.identities == s['installation']
                 and all(doc['context'] == ev['context'] and doc['installation'] == s['installation']
                         for doc in (ev, built, *proofs)), 'original compiler and evaluation')
        checks = [test for proof in proofs for test in proof['checks']]
        _require(len(proofs) == 2 and len(checks) == 3 and
                 all(proof['schema'] == 'hepta.hia.agent.verification.v1'
                     and proof['candidate'] == built['candidate'] for proof in proofs)
                 and {x['claim'] for x in checks} == {'core_admission', 'behavior_equivalence', 'encoding_check'}
                 and all(row['status'] == 'proved' and row['execution_authority_granted'] is False
                         for row in checks), 'original claims')

    def _verified(self, op, result):
        _require(type(result) is dict, 'owner result absent')
        self._check(op, result)
        return result

    def acquire(self):
        self._check(_Op.ACQUIRE)
        s = self._session()
        result = self._owner.acquire('hold', s['slot'], expected_generation='1',
                                     expected_artifact=s['artifact'])
        return self._verified(_Op.ACQUIRE, result)

    def lookup(self):
        self._check(_Op.LOOKUP)
        return self._verified(_Op.LOOKUP, self._owner.lookup('hold'))

    def invoke(self):
        self._check(_Op.INVOKE)
        self._proofs()
        result = self._owner.invoke('hold', 'call1', 'f0', self._session()['arguments'])
        self._verified(_Op.INVOKE, result)
        held = self.lookup()['lease']
        with self._owner.store.lock:
            for index, item in enumerate(result['buffers']):
                raw, meta = self._owner.store.get(item['artifact'], kind='invocation-buffer')
                _require(len(raw) == item['byte_length'] and sha256(raw).hexdigest() == item['sha256']
                         and meta == dict(lease=held['id'], generation='1', artifact=held['artifact'],
                                          function='f0', argument=index, termination_confirmed=True),
                         'retained buffer lineage')
        return result

    def release(self):
        self._check(_Op.RELEASE)
        return self._verified(_Op.RELEASE, self._owner.release('hold'))

    def close(self):
        self._check(_Op.CLOSE)
        _require(self.lookup()['state'] == 'released', 'explicit release required before close')
        s = self._session()
        expected = dict(target_slot=s['slot'], expected_generation='1', expected_artifact=s['artifact'])
        return self._verified(_Op.CLOSE, self._owner.close(expected_acquisitions={'hold': expected}))
