"""Emit both verified ARM64 objects and embed the exact expected text in the test oracle."""
import json
import sys
from pathlib import Path
from hashlib import sha256


root, dest = (Path(p).resolve() for p in sys.argv[1:])
suite = root / "experiments/hia_scan_mobile"
sys.path.insert(0, str(suite))
from suite import ANDROID, programs, emit_scan_object, publish_scan_object, require

proof = json.loads((suite / "build.json").read_bytes())["android"]["receipts"]
dest.mkdir(mode=0o700)
header = []
table = []
for key, program, exports in programs():
    options = dict(target=ANDROID, foreign_buffer_exports=exports)
    image = emit_scan_object(program, **options)
    path = dest / (key + ".o")
    receipt = publish_scan_object(image, program=program, output=path, **options)
    require(receipt == proof[key] and path.read_bytes() == image.data, "different published object")
    for row, (symbol, raw) in zip(receipt["functions"], image.functions, strict=True):
        require(row["name"] == symbol and sha256(raw).hexdigest() == row["sha256"], "wrong text")
        header.append("extern uint64_t %s(const uint8_t *, uint64_t);" % symbol)
        header.append("static const unsigned char text_%s[] = {%s};" % (symbol, ",".join(map(str, raw))))
        byte = row["equal_byte"] if row["equal_byte"] is not None else -1
        table.append("{%s,text_%s,%d,%d,%d}" % (symbol, symbol, len(raw), row["extent"], byte))
require(len(table) == 18, "function domain")
header.append("static const struct function functions[] = {" + ",".join(table) + "};")
(dest / "table.h").write_text("\n".join(header) + "\n")
for path in sorted(dest.iterdir()):
    print(path.name, path.stat().st_size, sha256(path.read_bytes()).hexdigest())
