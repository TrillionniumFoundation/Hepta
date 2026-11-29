"""Exact data-only metadata-lifetime history for retained observer source controls.

The current observer executes its current body. This separate view supplies only
the complete predecessor bytes to the unchanged historical source assertions.
"""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
from tests import hia_runtime_dispatch_source_history as prior

SELF = "tests/hia_bootstrap_observer_recovery_history.py"
OBSERVER = prior.OBSERVER
FIXTURE = "tests/fixtures/hia_bootstrap_observer_metadata_successor_v1.json"
FIXTURE_PIN = {'bytes': 29917, 'sha256': 'ce3faed85a11daec85473f42ebc2635f95f8fca0ed2f9bd9de1f456e5634e39e'}
CURRENT_PIN = {'bytes': 41424, 'sha256': 'aed9d9ca8b9b7d7cf8e1ff1a6993c7198ac14411182f797a21a4c27a3c8cb188'}
PRIOR_PIN = {'bytes': 41108, 'sha256': '61e98ae538188289d87d2168000af4ab51949606a3ddf8976f20d67cb05c4c62'}
READER_PIN = {"bytes": 4743, "sha256": "6dbb1a3eb0f6790193335164a5992a35901d3a256be979644cd57f21fad2fa13"}
# Exact successor: only the observer-owned exception-root release is inserted.
# The fixed metadata predecessor relation and fixture remain unchanged.
RETENTION_PIN = {'bytes': 42014, 'sha256': '9ea37aa0509672dfd93c4d689633231299d1ee3158719c1d9a9d24caab3bd133'}
RETENTION_OFFSET = 2816
RETENTION_INSERT_HEX = '20202020202020202320546865206f62736572766572206f776e7320746865736520657863657074696f6e20636174616c6f67207265666572656e6365732e2052656c65617365207468656d0a202020202020202023206166746572207365616c696e672c207768696c65206561636820576f726c64206973207374696c6c206f776e65642c20736f2074686569722074726163656261636b730a2020202020202020232063616e6e6f74206c65617665206f74686572776973652d6465616420576f726c647320746f20616e20616c6c6f636174696f6e2d646570656e64656e74206379636c69630a20202020202020202320636f6c6c656374696f6e206f726465722e2054686520657863657074696f6e73207468656d73656c7665732c2074686569722074726163656261636b2f636f6e746578742f0a202020202020202023206361757365206669656c64732c20616e642065766572792065787465726e616c2f70726f7669646572207265666572656e6365207374617920756e746f75636865642e0a2020202020202020666f7220776f726c6420696e2073656c662e5f776f726c64733a0a202020202020202020202020776f726c642e6572726f725f6e616d6573203d205b5d0a202020202020202020202020776f726c642e6f75746572203d204e6f6e650a202020202020202020202020776f726c642e7365636f6e645f6f75746572203d204e6f6e650a202020202020202020202020776f726c642e67656e657261746f725f6572726f72203d204e6f6e650a202020202020202064656c20776f726c640a'


def _retention_predecessor(raw):
    if pin(raw) == CURRENT_PIN:
        return raw
    if pin(raw) != RETENTION_PIN:
        raise ValueError("unreviewed observer retention source")
    inserted = bytes.fromhex(RETENTION_INSERT_HEX)
    offset = RETENTION_OFFSET
    if raw[offset:offset + len(inserted)] != inserted:
        raise ValueError("observer retention insertion differs")
    restored = raw[:offset] + raw[offset + len(inserted):]
    if (pin(restored) != CURRENT_PIN
            or restored[:offset] + inserted + restored[offset:] != raw):
        raise ValueError("observer retention inverse or complete replay differs")
    return restored


_SELF_PATH = Path(__file__).absolute()
_SELF_BYTES = _SELF_PATH.read_bytes()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _capture(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or path.resolve() != path:
        raise ValueError("metadata history needs a physical regular source")
    raw = path.read_bytes()
    after = path.lstat()
    if prior._stamp(before) != prior._stamp(after):
        raise ValueError("metadata history source changed during capture")
    return raw, prior._stamp(after)


def _unchanged(captures):
    if _SELF_PATH.read_bytes() != _SELF_BYTES:
        raise ValueError("executed metadata history source changed")
    if pin(Path(prior.__file__).read_bytes()) != READER_PIN:
        raise ValueError("executed predecessor history differs")
    for path, expected in captures.items():
        if _capture(path) != expected:
            raise ValueError("metadata history physical input changed")


def _restore(raw, frozen):
    raw = _retention_predecessor(raw)
    if pin(raw) != CURRENT_PIN or pin(frozen) != FIXTURE_PIN:
        raise ValueError("unreviewed metadata observer relation")
    def pairs(rows):
        answer = {}
        for key, value in rows:
            if key in answer:
                raise ValueError("duplicate metadata history field")
            answer[key] = value
        return answer
    value = json.loads(frozen, object_pairs_hook=pairs)
    if (type(value) is not dict or set(value) != {
            "schema", "path", "base_commit", "source_commit", "prior", "current", "splice"}
            or value["schema"] != "hepta.hia.bootstrap-observer-metadata-successor.v1"
            or value["path"] != OBSERVER or value["prior"] != PRIOR_PIN
            or value["current"] != CURRENT_PIN
            or value["base_commit"] != "6b919153044d0a0b386852c97bfca34093ac4899"
            or value["source_commit"] != "d54e1ed11464ed0bf0a3814005461edf65036b87"):
        raise ValueError("metadata history complete domain differs")
    row = value["splice"]
    if (type(row) is not dict or set(row) != {"offset", "prior_hex", "current_hex"}
            or type(row["offset"]) is not int or row["offset"] < 0):
        raise ValueError("metadata history splice differs")
    offset = row["offset"]
    before, after = bytes.fromhex(row["prior_hex"]), bytes.fromhex(row["current_hex"])
    if (before.hex() != row["prior_hex"] or after.hex() != row["current_hex"]
            or before == after or raw[offset:offset + len(after)] != after):
        raise ValueError("metadata history complete current splice differs")
    restored = raw[:offset] + before + raw[offset + len(after):]
    if (pin(restored) != PRIOR_PIN
            or restored[:offset] + after + restored[offset + len(before):] != raw):
        raise ValueError("metadata history inverse or full replay differs")
    return restored


def _prepare(root):
    root = Path(root).resolve(strict=True)
    captures = {}
    def take(name):
        path = root / name
        actual = _capture(path)
        if path in captures and captures[path] != actual:
            raise ValueError("metadata history input changed between reads")
        captures[path] = actual
        return actual[0]
    physical = take(OBSERVER)
    if take(SELF) != _SELF_BYTES or pin(take(prior.SELF)) != READER_PIN:
        raise ValueError("selected metadata reader differs from executing source")
    predecessor = _restore(physical, take(FIXTURE))
    retained = prior._prior(predecessor, take(prior.FIXTURE))
    _unchanged(captures)
    return retained, captures


@contextmanager
def observer_source_view(root):
    root = Path(root).resolve(strict=True)
    physical, unused_stamp = _capture(root / OBSERVER)
    if pin(physical) in (prior.CURRENT_PIN, prior.PRIOR_PIN):
        with prior.observer_source_view(root) as view:
            yield view
        return
    retained, captures = _prepare(root)
    with TemporaryDirectory(prefix="hia-metadata-observer-prior-") as directory:
        stage = Path(directory).resolve()
        target = stage / OBSERVER
        target.parent.mkdir(parents=True)
        target.write_bytes(retained)
        saved = _capture(target)
        try:
            yield stage
        finally:
            if _capture(target) != saved:
                raise ValueError("metadata retained source view changed")
            _unchanged(captures)
