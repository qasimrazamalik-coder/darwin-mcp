"""Compare paired timings from a declared-equivalent experiment; execute no input."""
import argparse
from fractions import Fraction
from math import comb
from pathlib import Path
import json
import re
import statistics

DIGEST=re.compile(r"sha256:[0-9a-f]{64}\Z")
MAX_BYTES=1<<20
EVIDENCE={"workload","environment","result"}

def shape(value,keys):
    if not isinstance(value,dict) or set(value)!=set(keys):
        raise ValueError("expected keys: "+", ".join(sorted(keys)))
    return value

def duplicate_checked(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key]=value
    return result

def endpoint(values):
    shape(values,EVIDENCE|{"label"})
    if any(not isinstance(values[k],str) or not DIGEST.fullmatch(values[k]) for k in EVIDENCE):
        raise ValueError("invalid evidence digest")
    if not isinstance(values["label"],str) or not values["label"].strip() or len(values["label"])>80:
        raise ValueError("invalid endpoint label")

def exact_tail(wins,n):
    return Fraction(sum(comb(n,k) for k in range(wins,n+1)),2**n)

def compare(raw,minimum_effect_pct=5):
    shape(raw,{"schema_version","baseline","candidate","pairs"})
    if type(raw["schema_version"]) is not int or raw["schema_version"]!=1:
        raise ValueError("unsupported schema")
    if type(minimum_effect_pct) is not int or not 1<=minimum_effect_pct<=50:
        raise ValueError("minimum effect must be an integer between 1 and 50")
    base,candidate=raw["baseline"],raw["candidate"]
    endpoint(base); endpoint(candidate)
    if base["label"]==candidate["label"]:
        raise ValueError("endpoint labels must differ")
    pairs=raw["pairs"]
    if not isinstance(pairs,list) or not 1<=len(pairs)<=1000:
        raise ValueError("provide 1–1000 paired trials")
    seen=set(); ratios=[]; order={"AB":0,"BA":0}
    for row in pairs:
        shape(row,{"id","order","baseline_ns","candidate_ns"})
        key=row["id"]
        if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",key) or key in seen:
            raise ValueError("trial IDs must be unique and match [A-Za-z0-9_.-]{1,64}")
        seen.add(key)
        if row["order"] not in ("AB","BA"):
            raise ValueError("order must be AB or BA")
        order[row["order"]]+=1
        a,b=row["baseline_ns"],row["candidate_ns"]
        if any(type(t) is not int or not 1<=t<=10**15 for t in (a,b)):
            raise ValueError("timings must be positive integer nanoseconds, at most 10^15")
        ratios.append(Fraction(b,a))
    out={"schema_version":1,"verdict":"INCONCLUSIVE","pairs":len(ratios),"orders":order,
         "minimum_effect_pct":minimum_effect_pct,"equivalence":"declared and compared, not independently verified"}
    mismatch=sorted(k for k in EVIDENCE if base[k]!=candidate[k])
    if mismatch:
        return out|{"verdict":"BLOCKED","reason":"declared evidence differs","mismatch":mismatch}
    out["median_ratio"]=round(float(statistics.median(ratios)),8)
    if len(ratios)<8 or min(order.values())<len(ratios)//3:
        return out|{"reason":"need at least eight pairs and both orders represented by at least floor(n/3) trials"}
    upper=Fraction(100+minimum_effect_pct,100)
    lower=Fraction(100-minimum_effect_pct,100)
    slower=sum(r>upper for r in ratios)
    faster=sum(r<lower for r in ratios)
    # At-threshold ties count as non-supporting, so evidence calls are conservative.
    p_slow,p_fast=exact_tail(slower,len(ratios)),exact_tail(faster,len(ratios))
    out.update(faster_pairs=faster,slower_pairs=slower,p_faster=float(p_fast),p_slower=float(p_slow),
               decision_alpha_per_direction=0.025)
    if p_slow<=Fraction(1,40): out["verdict"]="REGRESSION"
    elif p_fast<=Fraction(1,40): out["verdict"]="IMPROVEMENT"
    else: out["reason"]="insufficient directional evidence above the practical threshold"
    return out

def main():
    p=argparse.ArgumentParser(prog="darwin-compare",description=__doc__)
    p.add_argument("report",type=Path)
    p.add_argument("--minimum-effect-pct",type=int,default=5)
    args=p.parse_args()
    try:
        if not args.report.is_file():
            raise ValueError("report must be a regular file")
        with args.report.open("rb") as f: data=f.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES: raise ValueError("report exceeds 1 MiB")
        result=compare(json.loads(data,object_pairs_hook=duplicate_checked),args.minimum_effect_pct)
    except (OSError, ValueError, RecursionError) as e:
        p.exit(2,"darwin-compare: "+str(e)+"\n")
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))
    return {"REGRESSION":1,"BLOCKED":3,"INCONCLUSIVE":4}.get(result["verdict"],0)

if __name__=="__main__":
    raise SystemExit(main())
