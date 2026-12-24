"""Conservative lexical shape counts, not a dynamic call profile."""
import argparse,json,re
from collections import Counter
from hashlib import sha256
from pathlib import Path
paths=("examples/hia_bootstrap/selfhost.hepta","experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta","examples/hia_bootstrap/bytesum.hepta")
p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
result=[]
for name in paths:
    raw=(a.root/name).read_bytes();body=raw.split(b"\n",1)[1]
    numeric=re.findall(rb"\bv[0-9]+\b",body);words=re.findall(rb"[A-Za-z_][A-Za-z_0-9]*",body)
    repeated=Counter();distinct=Counter()
    functions=re.split(rb"(?m)^fn ",body)[1:]
    for f in functions:
        c=Counter(re.findall(rb"\bv[0-9]+\b",f))
        for k,n in c.items():repeated[len(k)]+=n-1;distinct[len(k)]+=1
    result.append({"path":name,"sha256":sha256(raw).hexdigest(),"numeric_ssa_spellings":len(numeric),"numeric_ssa_length_counts":dict(sorted(Counter(map(len,numeric)).items())),"numeric_ssa_at_most_four":sum(len(n)<=4 for n in numeric),"per_function_repeated_numeric_spelling_counts":dict(sorted(repeated.items())),"per_function_distinct_numeric_spelling_counts":dict(sorted(distinct.items())),"body_word_spellings":len(words),"body_word_length_counts":dict(sorted(Counter(map(len,words)).items()))})
a.output.write_text(json.dumps({"scope":"lexical shape counts, not native execution frequency; repeated spellings and non-identifier words included","rows":result},indent=2,sort_keys=True)+"\n")
