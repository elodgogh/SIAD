"""Sampled-branch regression: real schedules (no monkeypatches); finite smoke checks only."""
from fractions import Fraction as F
from pathlib import Path
import json
from optimized_schedule import schedule
from revised_E import revised_select,hybrid_select
from E_confidence_fix import confidence_repetitions
from accps import lru,rr_cold
ROOT=Path(__file__).resolve().parents[1]

def main():
    z=[]
    for C in range(2,257):
        p=schedule(C,F(1,8*C),71,True,True)
        for L,n,D in zip(p['lengths'],p['ns'],p['ds']):
            if not n:
                assert D==0 and L<=C+1
                z.append([C,L])
    assert z==[[2**k-1,2**k] for k in range(2,9)]
    results=[]
    cases=[(3,None,'constant'),(3,None,'cyclic'),(7,None,'constant'),(3,F(1,4),'constant'),(2,None,'constant')]
    for C,delta,kind in cases:
        eps=F(1,C); K=71 if delta is None else 86
        b=schedule(C,eps,K,True)['total']*confidence_repetitions(delta)
        N=b+1
        w=[0]*N if kind=='constant' else [i%(C+1) for i in range(N)]
        r=revised_select(w.__getitem__,N,C,eps,seed=3,delta=delta)
        assert r['mode']=='E_SAMPLED' and r['nominal']<=b and r['distinct']<=b
        a,h=rr_cold(w,C); l=lru(w,C)
        hi=max(F(0),F(l)-a if r['action']=='LRU' else h-F(l))/N
        assert hi<=eps
        results.append(dict(C=C,delta=str(delta),epsilon=str(eps),kind=kind,N=N,regret_upper=str(hi),**r))
        print(C,delta,kind,r['mode'],r['nominal'],r['distinct'],flush=True)
    (ROOT/'generated').mkdir(exist_ok=True)
    (ROOT/'generated'/'sampled_branch_regression.json').write_text(json.dumps({'zero_levels':z,'cases':results},indent=2))
if __name__=='__main__':main()
