"""Independent lexical opportunity count on exact valid source, not runtime profiling."""
import argparse,json,hashlib
from collections import Counter
from pathlib import Path
WORD=set(b'-.0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijklmnopqrstuvwxyz')
PUNCT=set(b'\n(),:={}->[]')
def lexical(raw):
    i=0;n=len(raw);digits=[];keywords=Counter();fast_identifier=0;tokens=0
    while True:
        while i<n and raw[i]==32:i+=1
        if i==n:break
        c=raw[i];tokens+=1
        if c in PUNCT or (c==95 and (i+1==n or raw[i+1] not in WORD)):i+=1;continue
        quoted=c==34
        if quoted:i+=1
        start=i
        if not quoted and 48<=c<=57:
            while i<n and 48<=raw[i]<=57:i+=1
            digits.append(i-start);continue
        while i<n and raw[i] in WORD:i+=1
        if i==start:raise ValueError(("unexpected malformed lexical fixture",i))
        token=raw[start:i]
        if quoted:
            if i>=n or raw[i]!=34:raise ValueError(("malformed quote",i))
            i+=1
        if len(token)>=2 and token[0] in b'vfb' and 48<=token[1]<=57:fast_identifier+=1
        else:keywords[len(token)]+=1
    return {"source_sha256":hashlib.sha256(raw).hexdigest(),"bytes":n,"tokens":tokens,
        "decimal_tokens":len(digits),"decimal_digits":sum(digits),
        "original_loads_accepted_digits_only":3*sum(digits),"cached_loads_accepted_digits_only":sum(digits),
        "accepted_digit_loads_removed_per_scan":2*sum(digits),"keyword_calls":sum(keywords.values()),
        "keyword_len_ge_8":sum(v for l,v in keywords.items() if l>=8),"numeric_identifier_fast_path":fast_identifier}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    paths=("examples/hia_bootstrap/selfhost.hepta","experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta","examples/hia_bootstrap/bytesum.hepta")
    a.output.write_text(json.dumps({"scope":"one complete lexical scan of each input; accepted digits only, not dynamic counts or timing","workloads":{x:lexical((a.root/x).read_bytes()) for x in paths}},indent=2,sort_keys=True)+"\n")
