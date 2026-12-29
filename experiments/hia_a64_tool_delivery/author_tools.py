"""HIA control for a bounded catalog of original buffer/cursor programs."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
PROFILE=HERE.parent/"hia_a64_scalar_delivery"
sys.path[:0]=[str(HERE),str(PROFILE)]
import author_profile as prior
from author_profile import gate,message,receipt,need,pin,cold,canonical,job,render
from job_plan import CLI,flow

TOOLS={"a":("arm64_scalar_packet",0),"b":("arm64_scalar_lowering",2480),
       "c":("arm64_encoding",40),"d":("arm64_object_container",4104)}

def controller(rows,metadata,config,catalog):
    from tools.generate_hia_worker_request import hash_program
    need(pin(Path(prior.__file__).read_bytes())=="845b84677c5f3de8f76ad00af84756989d71c1d1e599c6164b9743a675af1c74","controller basis")
    need(list(rows)==[chr(97+i) for i in range(len(rows))] and 1<=len(rows)<=12,"bounded catalog")
    shared=prior.author.old.POLICY
    code=shared[:shared.index("def permit(")].replace("return claim(s,o)","return claim(s,o,w)")
    control=prior.POLICY
    # Hash the complete source, then compare both digest fields with the
    # selected catalog row. The table starts above the largest source.
    ops=control[:control.index("    if ((byte(s,4)-97)")]
    ops+="    return copy(s,262,o,1,n)\n\n"
    ops+=control[control.index("def finalize("):control.index("def pair(")]
    ops=ops.replace("key > 100","key > "+str(96+len(rows)))
    ops=ops.replace("length(s) > 4358","length(s) > 250262")
    for before,after in (("4096","250000"),("4160","250064"),("4224","250128")):
        ops=ops.replace(before,after)
    code+=ops+shared[shared.index("def publish("):shared.index("def reopen(")]
    bindings=""
    for body,source,image in rows.values():
        need(1<=len(source)<=250000 and len(image)<=261000,"body and publication limits")
        bindings+=pin(body)+pin(source)+pin(image)
    words=dict(table=bindings,load_profile=pin(metadata)+pin(config)+pin(catalog),
               exit_head='{"cancelled":false,"exit_code":',bytes_head=',"output_bytes":',
               output_hash=',"output_complete":true,"output_sha256":"',request_hash='","request_sha256":"',
               ending='","timed_out":false}')
    for name,text in words.items():
        code+=f"\ndef {name}(o:mutbuf, at:u64) -> u64:\n"
        for i in range(0,len(text),8):
            chunk=text[i:i+8].encode("ascii")
            code+=f"    word(o,at+{i},{int.from_bytes(chunk,'little')})\n"
        code+=f"    return at+{len(text)}\n"
    return render(code+"\n"+hash_program())


def adapter(pins):
    original=(PROFILE/"queue.sh").read_bytes()
    need(pin(original)=="449366c86247ad2e40f2e601eb1f4fa2e8a451d16b83bb5e6d1ea99b09a6a36e","reviewed file operations")
    source=original.decode()
    source=source[:source.index('if [ "$1" = verify ]')]+source[source.index('if [ "$1" = probe ]'):]
    source=source.replace('case "$label" in a|b|c|d)', 'case "$label" in '+"|".join(TOOLS)+')')
    source=source.replace("invoke ./q-gate ","invoke ./m1 ").replace("invoke ./q-control ","invoke ./m3 ")
    source=source.replace('cat "$label.receipt" "$label.out" >> q-frame',
        'if [ "$op" = restore ]; then output=$label.artifact; else output=$label.out; fi\n'
        '            cat "$label.receipt" "$output" >> q-frame')
    source=source.replace('if [ "$command" = L ]; then','if [ "$command" = L ] && [ "$op" = read ]; then')
    for k,v in pins.items():
        source=source.replace("@"+k.upper()+"@",v)
    need("@" not in source,"bound arguments")
    return source.encode()
