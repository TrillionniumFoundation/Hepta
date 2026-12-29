"""Explicit source-plan inputs for the unchanged native release protocol."""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import json
import os
import re
import stat

SCHEMA = 'hepta.hia.release-source-plan.v1'
MAX_PLAN_BYTES = 16384
MAX_STAGES = 31
BOOT = 'examples/hia_bootstrap/'
_MEMBER = re.compile(r'examples/hia_bootstrap/[A-Za-z0-9][A-Za-z0-9_.-]*\.tsv\Z')
_STAGE = re.compile(r'examples/hia_bootstrap/release_stage_[A-Za-z0-9][A-Za-z0-9_]*\.hiastd\Z')
_STAT = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns')

def _identity(value):
    return tuple(getattr(value, name) for name in _STAT)

def _canonical(path):
    path = Path(path)
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError('canonical absolute path required')
    return path

def read_regular(path, limit=MAX_PLAN_BYTES):
    """Read a complete bounded file without following aliases or blocking on FIFO."""
    path = _canonical(path)
    before = path.lstat()
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or before.st_uid not in (0, os.geteuid()) or before.st_mode & 0o022
            or type(limit) is not int or not 0 <= before.st_size <= limit):
        raise ValueError('ordinary bounded source-plan file required')
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        if _identity(os.fstat(fd)) != _identity(before):
            raise ValueError('opened file identity differs')
        chunks, remaining = [], before.st_size
        while remaining:
            block = os.read(fd, min(65536, remaining))
            if not block:
                raise ValueError('source-plan file was truncated')
            chunks.append(block)
            remaining -= len(block)
        if os.read(fd, 1) or not (_identity(os.fstat(fd)) == _identity(path.lstat()) == _identity(before)):
            raise ValueError('source-plan file changed during reading')
        return b''.join(chunks), _identity(before)
    finally:
        os.close(fd)

def _pairs(rows):
    result = {}
    for key, value in rows:
        if key in result:
            raise ValueError('duplicate source-plan field')
        result[key] = value
    return result

@dataclass(frozen=True)
class SourcePlan:
    member_recipe: str
    stage_paths: tuple[str, ...]

    def document(self):
        return {'schema': SCHEMA, 'member_recipe': self.member_recipe, 'stage_paths': list(self.stage_paths)}

def parse(raw):
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_PLAN_BYTES:
        raise ValueError('source-plan byte extent differs')
    try:
        value = json.loads(raw, object_pairs_hook=_pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError('non-finite source plan')))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError('source-plan JSON differs') from exc
    if (type(value) is not dict or set(value) != {'schema', 'member_recipe', 'stage_paths'}
            or value['schema'] != SCHEMA or type(value['member_recipe']) is not str
            or _MEMBER.fullmatch(value['member_recipe']) is None
            or type(value['stage_paths']) is not list or not 1 <= len(value['stage_paths']) <= MAX_STAGES):
        raise ValueError('explicit source-plan fields differ')
    stages = value['stage_paths']
    if any(type(path) is not str or _STAGE.fullmatch(path) is None for path in stages):
        raise ValueError('source-plan stage namespace differs')
    if len(stages) != len(set(stages)):
        raise ValueError('duplicate source-plan stage')
    return SourcePlan(value['member_recipe'], tuple(stages))

def load(path):
    return parse(read_regular(path)[0])

@contextmanager
def configured_owner(owner, root, plan_path=None, *, current_core_inventory=False):
    if type(current_core_inventory) is not bool:
        raise ValueError('current Core inventory selection must be explicit')
    if plan_path is None:
        if current_core_inventory:
            raise ValueError('current Core inventory requires an explicit source plan')
        yield None
        return
    original_read = read_regular(plan_path)
    plan = parse(original_read[0])
    old = owner.RELEASE_DAGS, owner.TEXT, owner.POLICY
    try:
        owner.RELEASE_DAGS = tuple(path[len(BOOT + 'release_stage_'):-len('.hiastd')] for path in plan.stage_paths)
        owner.TEXT = dict(owner.TEXT, RECIPE_PATH=plan.member_recipe.encode('ascii'))
        if current_core_inventory:
            from tools.hia_release_current_cold import inventory_binding, project_cold_policy
            binding = inventory_binding(root)
            owner.TEXT['CURRENT_INVENTORY_POLICY'] = b'source_current_release_inventory.hepta'
            owner.POLICY = project_cold_policy(owner.POLICY, binding['count'])
        yield plan
    finally:
        owner.RELEASE_DAGS, owner.TEXT, owner.POLICY = old
        if read_regular(plan_path) != original_read:
            raise ValueError('complete source-plan bytes or identity changed')

def output_directory(root, plan_path, supplied, *, checking=False):
    root = _canonical(root)
    if supplied is None:
        return root / BOOT
    if plan_path is None:
        raise ValueError('external author output requires an explicit source plan')
    load(plan_path)
    destination = _canonical(supplied)
    value = destination.lstat()
    if (not stat.S_ISDIR(value.st_mode) or value.st_uid != os.geteuid() or value.st_mode & 0o022
            or destination == root or root in destination.parents or destination in root.parents):
        raise ValueError('independent author output directory required')
    if not checking and any(destination.iterdir()):
        raise ValueError('external author output directory must be empty')
    return destination

def write_author_output(path, raw, *, checking=False, exclusive=False):
    path = Path(path)
    if type(raw) is not bytes or not raw:
        raise ValueError('complete nonempty author bytes required')
    if checking:
        if read_regular(path, 64 << 20)[0] != raw:
            raise ValueError('author output differs: ' + str(path))
        return
    if not exclusive:
        path.write_bytes(raw)
        return
    if not path.is_absolute() or path.parent.resolve(strict=True) != path.parent:
        raise ValueError('canonical external output parent required')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(fd, raw[offset:])
            if written <= 0:
                raise OSError('short author output write')
            offset += written
        os.fsync(fd)
    finally:
        os.close(fd)
    if read_regular(path, 64 << 20)[0] != raw:
        raise ValueError('complete external author output readback differs')
