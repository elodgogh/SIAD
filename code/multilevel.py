"""Finite-partition, paired LRU/RR multilevel confidence intervals.
Known alphabet bound C+1. Confidence stages fixed in advance; adaptive level choice.
"""
from fractions import Fraction as F
from math import isqrt
from accps import rr_cold,lru,logup,sqrtup,Budget
from optimized_schedule import envelope

LOOKS=(2,4,8,16,32,64,128,256)

def excess(w,C):
    d=len(set(w));a,b=rr_cold(w,C);return F(lru(w,C)-d),a-d,b-d

def correction(w,C,L):
    a=w[:L//2];b=w[L//2:];l,x,y=excess(w,C);la,xa,ya=excess(a,C);lb,xb,yb=excess(b,C)
    rrlo=(x-ya-yb)/L;rrhi=(y-xa-xb)/L;dl=(l-la-lb)/L
    return rrlo,rrhi,dl-rrhi,dl-rrlo

def limits(C,L):
    rlo=-min(F(C),2*envelope(L//2,C))/L;rhi=min(F(2*C+1),envelope(L,C))/L
    lmax=F(min(C+1,max(0,L-C-1)),L)
    return rlo,rhi,-rhi,lmax-rlo

def radius(xs,alpha,width,variance):
    n=len(xs);assert n>=2
    if width==0:return F(0)
    if not variance:return width*sqrtup(F(logup(1/alpha),2*n))
    mean=sum(xs,F(0))/n;v=sum((x-mean)**2 for x in xs)/(n-1);h=logup(2/alpha)
    return sqrtup(2*v*h/n)+F(7*h,3*(n-1))*width

class Level:
    def __init__(self,C,L,P):
        self.L=L;self.M=P//L;self.known=limits(C,L);self.bounds=list(self.known);self.samples=[];self.cache={};self.look=0;self.blocked=False
    def tighten(self,alpha,variance,stat=False):
        # Finite census bounds (even if an adaptive budget interrupt occurred).
        for a,b in [(0,1),(2,3)]:
            lo,hi=self.known[a],self.known[b];m=self.M-len(self.cache)
            clo=(sum((x[a] for x in self.cache.values()),F(0))+m*lo)/self.M
            chi=(sum((x[b] for x in self.cache.values()),F(0))+m*hi)/self.M
            self.bounds[a]=max(self.bounds[a],clo);self.bounds[b]=min(self.bounds[b],chi)
            if stat and len(self.samples)>=2:
                xs=[s[a] for s in self.samples];ys=[s[b] for s in self.samples];n=len(xs)
                self.bounds[a]=max(self.bounds[a],sum(xs,F(0))/n-radius(xs,alpha,hi-lo,variance))
                self.bounds[b]=min(self.bounds[b],sum(ys,F(0))/n+radius(ys,alpha,hi-lo,variance))
    def draw(self,reader,N,C,rng,alpha,variance):
        target=LOOKS[self.look];complete=True
        try:
            while len(self.samples)<target and len(self.cache)<self.M:
                j=rng.randrange(self.M)
                if j not in self.cache:
                    w=reader.read(range(j*self.L,min((j+1)*self.L,N)))
                    raw=correction(w,C,self.L);z=[]
                    for a,b in [(0,1),(2,3)]:
                        lo,hi=max(raw[a],self.known[a]),min(raw[b],self.known[b]);assert lo<=hi
                        z.extend((lo,hi))
                    self.cache[j]=tuple(z)
                self.samples.append(self.cache[j])
        except Budget:
            complete=False;self.blocked=True
        self.tighten(alpha,variance,stat=complete and len(self.samples)==target)
        self.look+=1
        if len(self.cache)==self.M or self.look==len(LOOKS):self.blocked=True


def adaptive_multilevel(reader,N,C,eps,delta,rng,variance=True):
    # Choose the smallest dyadic padded word containing N, with base <= C.
    base=1<<(C.bit_length()-1);P=base
    while P<N:P*=2
    levels=[];L=base
    while L<P:L*=2;levels.append(Level(C,L,P))
    if not levels:return 'LRU',{'rr_interval':['0','0'],'gap_interval':['0','0'],'stages':0}
    alpha=delta/(4*len(levels)*len(LOOKS));stages=0
    def bounds():
        return [sum((l.bounds[i] for l in levels),F(0))*P/N for i in range(4)]
    while True:
        a,b,glo,ghi=bounds();info={'rr_interval':[str(max(F(0),a)),str(min(F(2,C+1),b))],'gap_interval':[str(glo),str(ghi)],'stages':stages}
        # If intersection is empty, do not claim a certificate (failure event).
        if a>b or glo>ghi:return None,info
        if glo>=-eps:return 'RR',info
        if ghi<=eps:return 'LRU',info
        candidates=[l for l in levels if not l.blocked]
        if not candidates:return None,info
        # Width-driven allocation, data-dependent but covered by simultaneous intervals.
        l=max(candidates,key=lambda x:(x.bounds[3]-x.bounds[2])/max(1,isqrt(x.L)))
        l.draw(reader,N,C,rng,alpha,variance);stages+=1
