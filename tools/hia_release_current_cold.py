"""Project the full installation source frame into its exact current Core domain."""
from hashlib import sha256
from pathlib import Path
from tools.hia_release_source_plan import read_regular

PROJECTOR = 'examples/hia_bootstrap/source_current_release_inventory.hepta'

def inventory_binding(root):
    from tools import hia_selfhost_contract as contract
    from tools import generate_hia_current_release_inventory as inventory
    root = Path(root)
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise ValueError('canonical current Core root required')
    paths = inventory.checked_paths(tuple(sorted((*contract._source_paths(root), contract.CONTRACT_PATH))))
    if len(paths) > 4096:
        raise ValueError('original complete inventory bound exceeded')
    raw, _ = read_regular(root / PROJECTOR, 64 << 20)
    if raw != inventory.generate(paths):
        raise ValueError('current Core inventory projector differs from its complete path domain')
    support, _ = read_regular(root / contract.CONTRACT_PATH, 64 << 20)
    if inventory.support_paths(support) != paths:
        raise ValueError('current support and projector source domains differ')
    return {'path': PROJECTOR, 'paths': paths, 'count': len(paths), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def project_cold_policy(source, source_count):
    if type(source) is not str or type(source_count) is not int or not 1 <= source_count <= 4096:
        raise ValueError('explicit complete current Core domain required')
    old = '''    if phase == 4306:
        return launch(o, w, get(w, 1531024), get(w, 144), 3, 0, 4307)
'''
    new = '''    if phase == 4306:
        put(w, 1531040, get(w, 144))
        return capture_request(o, w, capture_kit(s, w, C_CURRENT_INVENTORY_POLICY, L_CURRENT_INVENTORY_POLICY, C_PACKER_ROLE, L_PACKER_ROLE, MAGIC_KIT), 4314)
    if phase == 4314:
        return launch(o, w, get(w, 120), get(w, 144), 3, 0, 4315)
    if phase == 4315:
        put(w, 1531048, get(w, 144))
        return call(o, w, 4316, 91, get(w, 144), 320, 0, 0, 0, 0, 0)
    if phase == 4316:
        return launch(o, w, get(w, 1531048), get(w, 1531040), 3, 0, 4317)
    if phase == 4317:
        put(w, 1531056, get(w, 144))
        return call(o, w, 4318, 3, get(w, 1531048), 0, 0, 0, 0, 0, 0)
    if phase == 4318:
        return launch(o, w, get(w, 1531024), get(w, 1531056), 3, 0, 4307)
'''
    check = 'get(w, 49192) != get(w, 80)'
    if source.count(old) != 1 or source.count(check) != 1:
        raise ValueError('original complete cold admission policy differs')
    if any('if phase == ' + str(n) + ':' in source for n in range(4314, 4319)):
        raise ValueError('current cold projection phases are already occupied')
    return source.replace(old, new, 1).replace(check, 'get(w, 49192) != ' + str(source_count), 1)
