"""Independent exact finite-state DP for the frozen gate (small words).
Finite falsification tests only; no universal or independent human certification.
"""
from fractions import Fraction as F
from itertools import product
from functools import lru_cache
from pathlib import Path
from math import comb
import json, csv
from accps import rr_cold, lru, binom_le, Reader, Budget, select
from optimized_schedule import schedule
ROOT=Path(__file__).resolve().parents[1]
@lru_cache(None)
def rr_exact(w,C,s=()):
    if not w:return F(0)
    x=w[0];rest=w[1:]
    if x in s:return rr_exact(rest,C,s)
    if len(s)<C:return 1+rr_exact(rest,C,tuple(sorted(s+(x,))))
    return 1+sum((rr_exact(rest,C,tuple(sorted((set(s)-{y})|{x}))) for y in s),F(0))/C

def canonical(n,q):
    def go(w,m):
        if len(w)==n:yield tuple(w);return
        for x in range(min(q,m+2)):
            yield from go(w+[x],max(m,x))
    yield from go([], -1)

def main():
    count={'words':0,'rr_interval':0,'run_contraction':0,'run_bound':0,'prefix_checks':0,'prefix_certificates':0,'full_read':0,'binomial_exact_checks':0,'reader_budget':0,'experiment_rows':0}
    for C in (2,3,4):
      for n in range(1,9):
        for w in canonical(n,C+1):
            v=rr_exact(w,C);a,z=rr_cold(w,C);lr=lru(w,C);count['words']+=1
            assert a<=v<=z and z-a<=F(n,1<<32);count['rr_interval']+=1
            c=tuple(x for i,x in enumerate(w) if not i or x!=w[i-1]);assert rr_exact(c,C)==v and lru(c,C)==lr;count['run_contraction']+=1
            assert v-len(set(w))<=F(2*len(c),C+1);count['run_bound']+=1
            for eps in (F(1,8*C),F(1,2*C),F(1,C)):
                for i in range(1,n+1):
                    e=lru(w[:i],C)-len(set(w[:i]));assert e<=lr-len(set(w));count['prefix_checks']+=1
                    if e>=F(2*n,C+1)-eps*n:assert max(F(0),v-lr)<=eps*n;count['prefix_certificates']+=1
                o=select(w.__getitem__,n,C,eps,run_test=False,det=False,blocks=False)
                assert o['action'] and o['distinct']<=n and max(F(0),v-lr if o['action']=='RR' else lr-v)<=eps*n;count['full_read']+=1
      rr_exact.cache_clear()
    # Compare the exact binomial test to an independent recurrence and verify size at p0.
    for p in (F(1,64),F(1,16),F(1,4),F(1,2),F(3,4)):
      for n in (32,64,128,256,512):
        prob=(1-p)**n;cdf=F(0);reject_mass=F(0);alpha=F(1,200)
        for k in range(n+1):
            cdf+=prob;reject=binom_le(n,k,p,alpha);assert reject==(cdf<=alpha)
            if reject:reject_mass+=prob
            if k<n:prob*=F(n-k,k+1)*p/(1-p)
            count['binomial_exact_checks']+=1
        assert cdf==1 and reject_mass<=alpha
    for b in range(8):
        seen=[];reader=Reader(lambda i:seen.append(i) or i,8,b)
        for pos in [(0,1),(1,2),(2,2),(3,4,5),(0,6,7)]:
            old=(reader.charged,len(seen),reader.nominal)
            try:reader.read(pos)
            except Budget:assert old==(reader.charged,len(seen),reader.nominal)
            assert reader.charged==len(seen)==len(set(seen))<=b;count['reader_budget']+=1
    rows=list(csv.DictReader((ROOT/'results'/'runs.csv').open()))
    assert len(rows)==3200
    for r in rows:
        assert int(r['distinct'])<=int(r['charged'])<=int(r['budget']);assert int(r['nominal'])>=int(r['distinct'])
        if r['method'] in ('hybrid','E_original'):assert r['action'] and r['possible_violation']=='0'
        if r['method']=='gate' and r['action']:assert r['possible_violation']=='0'
        count['experiment_rows']+=1
    assert schedule(64,F(1,512),128,False)['total']==5605121408
    assert schedule(64,F(1,512),71,True)['total']==1353913600
    assert schedule(64,F(1,512),86,True)['total']==1641981312
    (ROOT/'generated').mkdir(exist_ok=True)
    (ROOT/'generated'/'verification.json').write_text(json.dumps(count,indent=2));print(json.dumps(count,indent=2))
if __name__=='__main__':main()
