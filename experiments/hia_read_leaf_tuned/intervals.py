"""Conservative simultaneous bounds for the eight reported paired comparisons."""
import json
from math import comb
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare_tuned as bench
import match
from common import run, require


def calculate():
    pair_count = 8
    results = []
    for name,baseline,verify in (("results","lane",bench.summarize),("matched","port",match.summarize)):
        path = HERE/name/"measurements.json"
        report = json.loads(path.read_bytes())
        for pop,record in report["workloads"].items():
            summary = verify(record["raw"],record["population"],report["cpu"])
            require(summary==record["summary"],"wrong paired statistics")
            for lang in ("rs","cpp"):
                key = "tuned_over_"+baseline+"_"+lang
                data = summary["elapsed_ns"]["ratios"][key]
                values = data["process_ratios"]
                n = len(values)
                def tail(k):
                    return 2*sum(comb(n,i) for i in range(k))/(1<<n)
                rank = max(r for r in range(1,n//2+1) if pair_count*tail(r)<=0.05)
                rows = sorted(values)
                results.append({"trial":name,"sample_sha256":run.digest(path.read_bytes()),
                                "population":pop,"ratio":key,"median":median(values),"processes":n,
                                "sign_interval":data["sign_interval"],
                                "round_medians":[median(values[i:i+6]) for i in range(0,n,6)],
                                "joint_sign_bounds":{"lower":rows[rank-1],"upper":rows[-rank],
                                                     "ranks":[rank,n+1-rank],"family_failure_bound":pair_count*tail(rank)}})
    require(len(results)==pair_count,"incomplete comparisons")
    return results


if __name__=="__main__":
    print(json.dumps({"assumption":"independent process medians within each endpoint with common continuous median",
                      "method":"exact two-sided sign intervals, Bonferroni across eight endpoints",
                      "comparisons":calculate()},indent=2,sort_keys=True))
