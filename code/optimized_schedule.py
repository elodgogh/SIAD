"""Conservative revised E schedule for q=C+1. Exact rational arithmetic."""
from fractions import Fraction as F
from math import isqrt
import json

def ceil(x): return -(-x.numerator//x.denominator)
def envelope(L,C):
    T=L-C-1
    if T<=0:return F(0)
    return min(F(T),F(2*T+C-1,C+1))
def schedule(C,eps,K=128,improved=False,detail=False):
    q=C+1; B=2*C+q if not improved else 2*C+1
    L=1<<(C.bit_length()-1); lengths=[]
    while L<F(16*B)/eps:
        L*=2;lengths.append(L)
    if improved:
        ds=[(min(F(C),2*envelope(L//2,C))+min(F(B),envelope(L,C)))/(2*L) for L in lengths]
    else:ds=[min(F(2,q),F(B,L)) for L in lengths]
    ts=[isqrt(L-1)+1 for L in lengths]; S=sum(d*t for d,t in zip(ds,ts)); ns=[ceil(K*S*d/(eps**2*t)) for d,t in zip(ds,ts)]
    s=ceil(F(K,C)/eps**2); A=2*s*(q+1); R=sum(n*L for n,L in zip(ns,lengths))
    result=dict(C=C,eps=str(eps),K=K,improved=improved,L_top=lengths[-1],levels=len(lengths),A=A,R=R,total=A+R)
    if detail:result.update(lengths=lengths,ns=ns,s=s,cut=ceil(F(8*q)/eps),ds=ds)
    return result
if __name__=='__main__':
    rows=[schedule(64,F(1,512),K,i) for i in [False,True] for K in [128,86,71]]
    print(json.dumps(rows,indent=2))
