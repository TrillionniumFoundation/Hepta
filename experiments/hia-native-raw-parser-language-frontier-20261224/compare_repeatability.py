"""Compare numeric audit outputs across JavaScript engines."""
import json
import math
import pathlib
import sys

def compare(expected, actual, path=""):
    if type(expected) is not type(actual):
        raise ValueError(f"{path}: type differs")
    if isinstance(expected, dict):
        if expected.keys() != actual.keys():
            raise ValueError(f"{path}: key roster differs")
        return [r for k in expected for r in compare(expected[k], actual[k], path + "/" + k)]
    if isinstance(expected, list):
        if len(expected) != len(actual):
            raise ValueError(f"{path}: length differs")
        return [r for i,(a,b) in enumerate(zip(expected, actual)) for r in compare(a,b,path+f"/{i}")]
    if expected == actual:
        return []
    # Only allow final floating-point rounding variation in geometric means.
    field=path.rsplit("/",1)[-1]
    if field in {"geometric_mean_ratios","geom_campaign_medians"} and isinstance(expected,float) and math.isfinite(expected) and math.isfinite(actual) and math.isclose(expected,actual,rel_tol=1e-14,abs_tol=1e-14):
        return [{"path":path,"expected":expected,"actual":actual,"absolute_difference":abs(expected-actual)}]
    raise ValueError(f"{path}: value differs")

if __name__ == "__main__":
    a,b=(json.loads(pathlib.Path(p).read_bytes()) for p in sys.argv[1:3])
    changes=compare(a,b)
    print(json.dumps({"status":"PASS","exact_except_geometric_mean_rounding":changes,"max_absolute_difference":max((r["absolute_difference"] for r in changes),default=0)},indent=2))
