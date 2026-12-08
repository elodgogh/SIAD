"""Revised E sampler, restricted to known q <= C+1.
Preserves the forward scan, abort action and majority protocol; replaces
signed RR range/variance allocation and proof constants.
"""
from fractions import Fraction as F
from random import Random
from functools import lru_cache
from optimized_schedule import schedule
from rr_minimal import rr_minimal
from E_confidence_fix import confidence_repetitions
from accps import lru,select

class Cap(Exception):pass
@lru_cache(maxsize=256)
def excess(w,C):return rr_minimal(w,C)-len(set(w))

def scan(get,N,i,C,L):
    x=get(i);seen=set()
    for j in range(i+1,min(N,i+L+1)):
        y=get(j)
        if y==x:return int(len(seen)>=C)
        seen.add(y)
    return 0

def revised_select(get,N,C,eps,seed=0,delta=None,improved=True):
    eps=F(eps);assert 0<eps<=F(1,C)
    K=(71 if delta is None else 86) if improved else 128
    p=schedule(C,eps,K,improved,detail=True);reps=confidence_repetitions(delta)
    budget=reps*p['total'];values={};calls=0
    def read(i):
        nonlocal calls
        calls+=1
        if i not in values:values[i]=get(i)
        return values[i]
    if N<p['L_top'] or budget>=N:
        # outward-precision, epsilon-optimal full read; exact RR arithmetic not needed
        result=select(get,N,C,eps,run_test=False,det=False,blocks=False)
        return {**result,'planned_sample_budget':budget,'hard_budget':N}
    rng=Random(seed);P=((N+p['L_top']-1)//p['L_top'])*p['L_top'];votes=[];aborts=0
    for _ in range(reps):
        begin=calls
        def capped(i):
            if calls-begin>=p['A']:raise Cap
            return read(i)
        try:zl=F(sum(scan(capped,N,rng.randrange(N),C,p['cut']) for _ in range(p['s'])),p['s'])
        except Cap:aborts+=1;votes.append('RR');continue
        zr=F(0)
        for L,n,D in zip(p['lengths'],p['ns'],p['ds']):
            # Zero-width correction levels are identically zero here: both
            # endpoints are zero under the signed envelope, not merely equal.
            if n==0:
                assert D==0 and improved and L<=C+1
                continue
            total=F(0)
            for _ in range(n):
                j=rng.randrange(P//L)*L
                a=tuple(read(i) for i in range(j,min(j+L//2,N)))
                b=tuple(read(i) for i in range(j+L//2,min(j+L,N)))
                total+=excess(a+b,C)-excess(a,C)-excess(b,C)
            zr+=total/(n*L)
        zr*=F(P,N);votes.append('LRU' if zl<=zr else 'RR');assert calls-begin<=p['total']
    assert calls<=budget
    return dict(action='LRU' if votes.count('LRU')>reps//2 else 'RR',mode='E_SAMPLED',nominal=calls,distinct=len(values),charged=len(values),hard_budget=budget,planned_sample_budget=budget,aborts=aborts)

def hybrid_select(get,N,C,eps,seed=0,delta=None,pre_budget=8192):
    """Mandatory selector preserving E asymptotic bound, assuming parent lemmas.
    Expected: split epsilon; HP: split delta. Fresh independent randomness in model.
    Concrete PRNG seeds are domain separated, not a proof of independence.
    """
    eps=F(eps);tol=eps/2 if delta is None else eps;alpha=eps/2 if delta is None else F(delta)/2
    assert 0<eps<=F(1,C)
    K=71 if delta is None else 86
    B=schedule(C,tol,K,True)['total']*confidence_repetitions(None if delta is None else alpha)
    cap=min(N,B,pre_budget);seen={};nom=0
    def get_cached(i):
        nonlocal nom
        nom+=1
        if i not in seen:seen[i]=get(i)
        return seen[i]
    rng=Random(seed);early=select(get_cached,N,C,tol,alpha,cap,rng.getrandbits(128),blocks=False)
    base=None
    if early['action'] is None:base=revised_select(get_cached,N,C,tol,rng.getrandbits(128),None if delta is None else alpha)
    action=early['action'] if base is None else base['action'];assert action is not None
    assert len(seen)<=min(N,cap+min(N,B))
    return dict(action=action,mode=early['mode'] if base is None else base['mode'],distinct=len(seen),nominal=early['nominal']+(0 if base is None else base['nominal']),charged=len(seen),hard_budget=min(N,cap+min(N,B)),early=early,baseline=base)
