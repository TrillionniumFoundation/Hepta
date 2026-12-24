from pathlib import Path
from hashlib import sha256
import os
from tools import hia_selfhost_contract as c

def candidate(root=c.ROOT):
    root=Path(root)
    paths=c._source_paths(root)
    if os.name!='posix':
        return {path:sha256((root/path).read_bytes()).hexdigest() for path in paths}
    prefix=os.fspath(root)
    return {path:sha256(Path(os.path.join(prefix,path)).read_bytes()).hexdigest() for path in paths}
