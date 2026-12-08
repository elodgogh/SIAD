"""Scalar RR expectation on at most C+1 distinct labels. Exact arithmetic by default."""
from fractions import Fraction as F

def rr_minimal(w,C,exact=True):
    labels=set(w)
    if len(labels)<=C:return F(len(labels)) if exact else float(len(labels))
    assert len(labels)==C+1
    zero=F(0) if exact else 0.; one=F(1) if exact else 1.
    resident=set(); it=iter(w)
    for x in it:
        resident.add(x)
        if len(resident)==C:break
    missing=next(iter(labels-resident)); a={x:zero for x in labels};a[missing]=one
    offset=zero; cost=C*one; tick=0
    for x in it:
        p=a[x]+offset
        cost+=p;offset+=p/C;a[x]=-offset
        if not exact:
            tick+=1
            if tick==C:
                for y in a:a[y]+=offset
                offset=0.;tick=0
    return cost
