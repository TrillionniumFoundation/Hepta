"""Negative controls for the independent catalog word/domain proof, never execute images."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
import json,re,subprocess,sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_shape import check_chunk,sha

def main(root):
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    rows=[]
    def refuse(name,raw,source,module):
        # First prove that this is syntactically and semantically admitted Core,
        # and not merely a parser rejection. Then the exact data proof fails.
        checked=assemble_program(source)
        try:check_chunk(raw,source,module)
        except AssertionError:rows.append({"name":name,"mutated_core_sha256":checked.sha256,"admitted_Core":True,"exact_catalog_proof_refused":True})
        else:raise ValueError("mutated catalog admitted: "+name)
    raw=(root/"docs/hia-opcode-catalog.v9.json").read_bytes()[3*8192:]
    source=(HERE/"chunks/catalog-v9-3.hepta").read_bytes()
    word=re.search(rb'(w0:u64 = const\(\) \{"value":)([0-9]+)',source)
    assert word
    mutated=source[:word.start(2)]+str(int(word.group(2))^1).encode()+source[word.end(2):]
    refuse("changed_exact_word",raw,mutated,"opcode_catalog_v9_chunk_3")
    refuse("nonzero_invalid_return",raw,source.replace(b'zero:u64 = const() {"value":0}',b'zero:u64 = const() {"value":1}',1),"opcode_catalog_v9_chunk_3")
    refuse("changed_length",raw,source.replace(b'value:u64 = const() {"value":999}',b'value:u64 = const() {"value":998}',1),"opcode_catalog_v9_chunk_3")
    raw=(root/"docs/hia-opcode-catalog.v8.json").read_bytes()[:8192]
    source=(HERE/"chunks/catalog-v8-0.hepta").read_bytes()
    refuse("changed_unsigned_dispatch_partition",raw,source.replace(b'pivot_0:u64 = const() {"value":512}',b'pivot_0:u64 = const() {"value":511}',1),"opcode_catalog_v8_chunk_0")
    optimized=[]
    for name in ("author.py","check_shape.py","qualify.py"):
        result=subprocess.run([sys.executable,"-O","-B",str(HERE/name),"--help"],capture_output=True,timeout=10)
        assert result.returncode!=0 and b"qualification requires active assertions" in result.stderr and result.stdout==b""
        optimized.append(name)
    print(json.dumps({"structural_mutations":rows,"optimized_interpreter_refused":optimized,
                      "native_execution_in_this_test":False},sort_keys=True,indent=2))
if __name__=="__main__":main(Path(sys.argv[1]).resolve(strict=True))
