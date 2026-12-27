"""Choose published module entries for the two cases where the first function was a helper."""
import json
from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(Path(__file__).resolve().parent))
import explicit
for name,fn in [("examples/hia_read_bias_constructor/read_bias_q48.hepta","program_read_bias"),
                ("examples/hia_maxmargin_q53/reference/affine159.hepta","affine159_q96")]:
    record=explicit.visit(name, override=fn)
    assert record["status"]=="PASS" and record["borrowed"]==[(fn,1048576)]
    print(json.dumps(record,sort_keys=True))
