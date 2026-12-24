"""Independent source-proof mutation controls; no native images executed."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
import copy,json,subprocess,sys
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from check_shape import check_all,proof

def main(root):
    from hashlib import sha256
    p,original,rows,feats,src=check_all(root)
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    document=assemble_program(src).as_dict();results=[]
    def refuse(name,function,change):
        changed=copy.deepcopy(document);f=next(f for f in changed["functions"] if f["name"]==function)
        change(f["blocks"][0]["ops"])
        wire=render_assembly(assemble_program(render_assembly_document(changed))).encode()
        admitted=assemble_program(wire)
        try:proof(wire,rows,feats)
        except AssertionError:results.append({"name":name,"core_admitted":True,"proof_refused":True,"core_sha256":admitted.sha256})
        else:raise ValueError("mutation admitted by metadata proof: "+name)
    def render_assembly_document(doc):
        # Hosted renderer is a source-only mutation author, never machine code.
        from hepta.hia_program import verify_program
        return render_assembly(verify_program(doc))
    def lit(i,value):
        def edit(ops):
            assert ops[i]["op"]=="const";ops[i]["attrs"]["value"]=value(ops[i]["attrs"]["value"])
        return edit
    refuse("unknown_schema_returns_known_code","schema_code",lit(0,lambda _:1))
    refuse("allow_high_padding_bit","schema_code",lit(7,lambda v:v^(1<<63)))
    refuse("changed_feature_result","feature_supported",lit(-2,lambda _:0))
    refuse("changed_composite_mapping","composite_core_code",lit(3,lambda v:v+1))
    refuse("changed_profile_byte_length","profile_byte_length",lit(3,lambda v:v-1))
    refuse("changed_profile_text_word","profile_word",lit(6,lambda v:v^1))
    def swap(ops):
        assert ops[0]["op"]=="call"
        ops[0]["args"][1],ops[0]["args"][2]=ops[0]["args"][2],ops[0]["args"][1]
    refuse("raw_feature_gate_miswired_schema_words","schema_supports_feature",swap)
    optimized=[]
    for name in ("author.py","check_shape.py","qualify.py"):
        child=subprocess.run([sys.executable,"-O","-B",str(HERE/name),"--help"],capture_output=True,timeout=10)
        assert child.returncode!=0 and child.stdout==b"" and b"qualification requires active assertions" in child.stderr
        optimized.append(name)
    print(json.dumps({"actual_source_mutations":results,"optimized_interpreter_refused":optimized,"native_execution_in_this_test":False},sort_keys=True,indent=2))
if __name__=="__main__":main(Path(sys.argv[1]).resolve(strict=True))
