"""SIAD v1.0.0 selector. q <= C+1 known a priori, LRU/RR only.
Integer outward RR bounds; exact rational confidence calculations.
No free trace metadata. Underlying word fixed, ideal independent uniform samples.
"""
from fractions import Fraction as F
from math import isqrt, comb
from random import Random
from collections import OrderedDict

SCALE=1<<32
class Budget(Exception): pass
class Reader:
    def __init__(self,get,N,b,memo=True):
        self.get=get; self.N=N;self.b=b;self.memo=memo;self.values={};self.nominal=0;self.charged=0
    def read(self,positions):
        positions=list(positions); need=len(set(positions)-self.values.keys()) if self.memo else len(positions)
        if self.charged+need>self.b:raise Budget
        result=[]
        for i in positions:
            assert 0<=i<self.N
            self.nominal+=1
            if not self.memo or i not in self.values:
                self.values[i]=self.get(i);self.charged+=1
            result.append(self.values[i])
        return result

def lru(w,C):
    s=OrderedDict();m=0
    for x in w:
        if x not in s:
            m+=1
            if len(s)==C:s.popitem(last=False)
        s[x]=None;s.move_to_end(x)
    return m

def split(w,C):
    seen=set()
    for i,x in enumerate(w):
        seen.add(x)
        if len(seen)==C:return i+1,seen
    return len(w),seen

def backward(w,C,labels,scale=SCALE):
    # Full initial cache described by its missing label. Return integer bounds.
    labels=list(labels);assert len(labels)<=C+1
    labels.extend(object() for _ in range(C+1-len(labels)))
    lo=dict.fromkeys(labels,0);hi=lo.copy();sl=sh=0
    for x in reversed(w):
        a=scale+(sl-lo[x])//C;b=scale+(sh-hi[x]+C-1)//C
        sl+=a-lo[x];sh+=b-hi[x];lo[x]=a;hi[x]=b
    return lo,hi

def rr_cold(w,C,scale=SCALE):
    labs=set(w);assert len(labs)<=C+1
    if len(labs)<=C:return F(len(labs)),F(len(labs))
    t,seen=split(w,C);missing=next(iter(labs-seen))
    lo,hi=backward(w[t:],C,labs,scale)
    return C+F(lo[missing],scale),C+F(hi[missing],scale)

def block_gap(w,C,cold=False):
    L=len(w);d=len(set(w));lc=lru(w,C)
    if cold:
        a,b=rr_cold(w,C);return F(lc)-b,F(lc)-a
    # Warm prefix to C distinct: at most C vacancy fills + C expected
    # missing-target transfers. After that all states are full.
    t,_=split(w,C);a=F(0);b=F(min(t,2*C))
    if t<L:
        lo,hi=backward(w[t:],C,set(w));a+=F(min(lo.values()),SCALE);b+=F(max(hi.values()),SCALE)
    return max(F(-L),lc-min(d,C)-b),min(F(L),lc-a)

def logup(x):
    h=0
    while 2**h<x:h+=1
    return h # ln(x) <= log2(x) <= h

def sqrtup(x):
    p=1<<32; y=(x.numerator*p*p+x.denominator-1)//x.denominator
    z=isqrt(y);return F(z+(z*z<y),p)

def radius(xs,alpha,variance=True):
    n=len(xs);assert n>=2
    # All xs in [-1,1]. One-sided empirical Bernstein, or Hoeffding.
    if not variance:return sqrtup(F(2*logup(1/alpha),n))
    mean=sum(xs,F(0))/n;v=sum((x-mean)**2 for x in xs)/(n-1);h=logup(2/alpha)
    return sqrtup(2*v*h/n)+F(14*h,3*(n-1))

def binom_le(n,k,p,alpha):
    a,b=p.numerator,p.denominator
    num=sum(comb(n,j)*a**j*(b-a)**(n-j) for j in range(k+1))
    return F(num,b**n)<=alpha

def select(get,N,C,eps,delta=F(1,20),budget=None,seed=0,*,memo=True,run_test=True,det=True,blocks=True,variance=True,adaptive=True):
    eps=F(eps);delta=F(delta);assert N>0 and C>=2 and 0<eps<1 and 0<delta<1
    b=N if budget is None else min(budget,N);r=Reader(get,N,b,memo);rng=Random(seed)
    def out(a,mode):return dict(action=a,mode=mode,distinct=len(r.values),nominal=r.nominal,charged=r.charged,budget=b)
    if F(2,C+1)<=eps:return out('RR','ZERO')
    # Five prespecified looks. Half of delta assigned to run test.
    if run_test and N>1:
        p0=(eps*N*F(C+1,2)-1)/(N-1)
        if 0<p0<1:
            k=n=0
            try:
                for target in (32,64,128,256,512):
                    for _ in range(target-n):
                        i=rng.randrange(N-1);a,z=r.read((i,i+1));k+=a!=z;n+=1
                    if (adaptive or target==512) and binom_le(n,k,p0,delta/10):return out('RR','RUN')
            except Budget:pass
    # Read a deterministic prefix and count confirmed noncompulsory LRU misses.
    if det:
        m=min(N, max(1,min(2048,N//16)),max(1,b//2))
        try:
            w=r.read(range(m));low=lru(w,C)-len(set(w));upper=F(2*N,C+1)
            if low>=upper-eps*N:return out('RR','PREFIX')
        except Budget:pass
    # One fixed partition, with-replacement IID indices and memoized observations.
    # Gap endpoint means enclose true whole-word gap; half delta, 2 sides, 5 looks.
    if blocks=='multilevel':
        from multilevel import adaptive_multilevel
        action,details=adaptive_multilevel(r,N,C,eps,delta/2,rng,variance)
        if action:return {**out(action,'MULTILEVEL'),**details}
    elif blocks:
        L=max(32,4*C);M=(N+L-1)//L;P=M*L;ls=[];us=[];cache={}
        try:
            for target in (8,16,32,64,128):
                for _ in range(target-len(ls)):
                    j=rng.randrange(M);w=r.read(range(j*L,min((j+1)*L,N)))
                    if j not in cache:cache[j]=block_gap(w,C,cold=(j==0))
                    a,z=cache[j];ls.append(a/L);us.append(z/L)
                if adaptive or target==128:
                    alpha=delta/20;lower=(sum(ls,F(0))/len(ls)-radius(ls,alpha,variance))*P/N
                    upper=(sum(us,F(0))/len(us)+radius(us,alpha,variance))*P/N
                    if lower>=-eps:return out('RR','BLOCK')
                    if upper<=eps:return out('LRU','BLOCK')
        except Budget:pass
    if b==N:
        # Read missing positions only; previously charged no-memo reads can exhaust budget.
        try:r.read(i for i in range(N) if i not in r.values)
        except Budget:return out(None,'UNCERTIFIED')
        w=[r.values[i] for i in range(N)];lc=lru(w,C);a,z=rr_cold(w,C,max(SCALE,(eps.denominator+eps.numerator-1)//eps.numerator))
        if F(lc)-a<=eps*N:return out('LRU','FULL')
        if z-F(lc)<=eps*N:return out('RR','FULL')
        raise AssertionError("outward precision insufficient")
    return out(None,'UNCERTIFIED')
