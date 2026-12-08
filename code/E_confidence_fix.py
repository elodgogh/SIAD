"""Conservative exact repetition count for the E selector (no float log).
For 0 < delta < 1/2, m=8 ceil(log2(1/delta))+1 is odd and >=8 ln(1/delta).
"""
from fractions import Fraction

def confidence_repetitions(delta):
    if delta is None:
        return 1
    d=Fraction(delta)
    if not 0<d<Fraction(1,2):
        raise ValueError('delta must satisfy 0 < delta < 1/2')
    p,q=d.numerator,d.denominator
    h=max(0,q.bit_length()-p.bit_length())
    if (p<<h)<q:
        h+=1
    assert (p<<h)>=q and (p<<(h-1))<q
    return 8*h+1
