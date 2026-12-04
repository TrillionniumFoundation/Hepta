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


# Exact development VM successor; restore the whole retention source before
# applying either existing historical relation. Current execution uses this file.
BLOCK_VM_PIN = {"bytes":41903,"sha256":"878e2bbaea75d68191535e4aad97cae98062cbed65e99176fa125dbb1e7dc884"}
BLOCK_VM_OFFSET = 5011
BLOCK_VM_BEFORE_HEX = '636c61737320564d456e7472793a0a20202020646566205f5f696e69745f5f2873656c662c2070726f6772616d293a0a202020202020202073656c662e70726f6772616d2c2073656c662e63616c6c73203d2070726f6772616d2c20300a202020202020202066726f6d2068657074612e6869615f70726f6772616d5f72756e74696d655f646973706174636820696d706f727420707265706172655f72756e74696d655f64697370617463680a202020202020202073656c662e6469737061746368203d20707265706172655f72756e74696d655f64697370617463682870726f6772616d290a20202020646566205f5f63616c6c5f5f2873656c662c20736f757263652c2073697a652c206f75747075742c2063617061636974792c2073746174652c20657874656e74293a0a2020202020202020696d706f7274206374797065730a202020202020202066726f6d2068657074612e6869615f70726f6772616d5f72756e74696d6520696d706f7274205f4d616368696e652c205f4f776e65722c205f566965770a2020202020202020726177203d206374797065732e737472696e675f617428736f757263652c2073697a65290a20202020202020206f776e657273203d205b5f4f776e657228692b312c206279746561727261792864617461292920666f7220692c206461746120696e20656e756d657261746528280a2020202020202020202020207261772c206374797065732e737472696e675f6174286f75747075742c206361706163697479292c206374797065732e737472696e675f61742873746174652c20657874656e742929295d0a202020202020202066726f6d2068657074612e6869615f70726f6772616d5f72756e74696d655f646973706174636820696d706f72742066726573685f6d616368696e650a20202020202020206d616368696e65203d2066726573685f6d616368696e652873656c662e70726f6772616d2c2028345f3030305f3030302c203136203c3c2032302c204e6f6e652c20313238292c2073656c662e6469737061746368290a2020202020202020636f6465203d206d616368696e652e696e766f6b65286d616368696e652e66756e6374696f6e735b226630225d2c0a2020202020202020202020202020202020202020202020202020202020205b5f56696577286f776e65722c206920213d20302920666f7220692c206f776e657220696e20656e756d6572617465286f776e657273295d295b305d0a20202020202020206966206279746573286f776e6572735b305d2e646174612920213d207261773a0a202020202020202020202020726169736520417373657274696f6e4572726f722822696e646570656e64656e7420564d206368616e6765642074686520726561642d6f6e6c79207265717565737422290a20202020202020206374797065732e6d656d6d6f7665286f75747075742c206279746573286f776e6572735b315d2e64617461292c206361706163697479290a20202020202020206374797065732e6d656d6d6f76652873746174652c206279746573286f776e6572735b325d2e64617461292c20657874656e74290a202020202020202073656c662e63616c6c73202b3d20310a202020202020202072657475726e20636f64650a'
BLOCK_VM_AFTER_HEX = '636c61737320564d456e7472793a0a20202020646566205f5f696e69745f5f2873656c662c2070726f6772616d293a0a202020202020202066726f6d2074657374732e6869615f696e646570656e64656e745f766d20696d706f727420707265706172655f696e646570656e64656e745f72756e74696d650a202020202020202073656c662e70726f6772616d2c2073656c662e6d616368696e65203d20707265706172655f696e646570656e64656e745f72756e74696d652870726f6772616d290a202020202020202073656c662e63616c6c73203d20300a20202020646566205f5f63616c6c5f5f2873656c662c20736f757263652c2073697a652c206f75747075742c2063617061636974792c2073746174652c20657874656e74293a0a2020202020202020696d706f7274206374797065730a202020202020202066726f6d2068657074612e6869615f70726f6772616d5f72756e74696d6520696d706f7274205f4f776e65722c205f566965770a2020202020202020726177203d206374797065732e737472696e675f617428736f757263652c2073697a65290a20202020202020206f776e657273203d205b5f4f776e657228692b312c206279746561727261792864617461292920666f7220692c206461746120696e20656e756d657261746528280a2020202020202020202020207261772c206374797065732e737472696e675f6174286f75747075742c206361706163697479292c206374797065732e737472696e675f61742873746174652c20657874656e742929295d0a20202020202020206d616368696e65203d2073656c662e6d616368696e652873656c662e70726f6772616d2c20345f3030305f3030302c203136203c3c2032302c204e6f6e652c20313238290a2020202020202020636f6465203d206d616368696e652e696e766f6b65286d616368696e652e66756e6374696f6e735b226630225d2c0a2020202020202020202020202020202020202020202020202020202020205b5f56696577286f776e65722c206920213d20302920666f7220692c206f776e657220696e20656e756d6572617465286f776e657273295d295b305d0a20202020202020206966206279746573286f776e6572735b305d2e646174612920213d207261773a0a202020202020202020202020726169736520417373657274696f6e4572726f722822696e646570656e64656e7420564d206368616e6765642074686520726561642d6f6e6c79207265717565737422290a20202020202020206374797065732e6d656d6d6f7665286f75747075742c206279746573286f776e6572735b315d2e64617461292c206361706163697479290a20202020202020206374797065732e6d656d6d6f76652873746174652c206279746573286f776e6572735b325d2e64617461292c20657874656e74290a202020202020202073656c662e63616c6c73202b3d20310a202020202020202072657475726e20636f64650a'


def _integration_predecessor(raw):
    if pin(raw) in (BLOCK_VM_PIN, RETENTION_PIN, CURRENT_PIN):
        return raw
    from tests.hia_branch_integration_history import predecessor
    return predecessor(OBSERVER, raw, root=Path(__file__).resolve().parents[1])


def _block_vm_predecessor(raw):
    raw = _integration_predecessor(raw)
    if pin(raw) == RETENTION_PIN:
        return raw
    if pin(raw) != BLOCK_VM_PIN:
        raise ValueError("unreviewed independent VM observer source")
    before, after = bytes.fromhex(BLOCK_VM_BEFORE_HEX), bytes.fromhex(BLOCK_VM_AFTER_HEX)
    offset = BLOCK_VM_OFFSET
    if raw[offset:offset + len(after)] != after:
        raise ValueError("independent VM observer replacement differs")
    restored = raw[:offset] + before + raw[offset + len(after):]
    if (pin(restored) != RETENTION_PIN
            or restored[:offset] + after + restored[offset + len(before):] != raw):
        raise ValueError("independent VM observer inverse or whole replay differs")
    return restored


def _retention_predecessor(raw):
    raw = _integration_predecessor(raw)
    if pin(raw) == BLOCK_VM_PIN:
        raw = _block_vm_predecessor(raw)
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
