"""Regenerate the article's three vector figures from the frozen results."""
from pathlib import Path
import csv, collections, math, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'generated'/'figures'; OUT.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'font.family':'DejaVu Sans','axes.labelsize':10,'axes.titlesize':11})
blue='#275d85'; teal='#287d78'; gray='#777777'
fig,ax=plt.subplots(figsize=(7.1,2.4)); ax.set_xlim(0,100); ax.set_ylim(0,34); ax.axis('off')
for i in range(13):
    seen=i in (1,4,7,10)
    x=2+i*7.4
    ax.add_patch(FancyBboxPatch((x,25),6.2,5.3,boxstyle='round,pad=.15',facecolor=blue if seen else '#f0f2f3',edgecolor=blue if seen else '#a7afb5',linewidth=.8))
    ax.text(x+3.1,27.65,str((i*3+1)%5) if seen else '?',ha='center',va='center',color='white' if seen else '#555')
ax.text(50,33,'Fixed request word  $w\in\Sigma^N$',ha='center',va='center',weight='bold')
for x in [2+i*7.4+3.1 for i in [1,4,7,10]]: ax.annotate('',xy=(50,19),xytext=(x,25),arrowprops=dict(arrowstyle='-',color=blue,lw=.8))
ax.add_patch(FancyBboxPatch((28,10),44,9,boxstyle='round,pad=.35',facecolor='#e7f0f6',edgecolor=blue))
ax.text(50,15.8,'Selector with hard query budget $b$',ha='center',weight='bold'); ax.text(50,12.7,'Query history and known $N,C,q$',ha='center',fontsize=9)
ax.annotate('',xy=(50,6),xytext=(50,10),arrowprops=dict(arrowstyle='->',color=blue))
ax.text(50,3.8,'One policy for the complete word',ha='center',weight='bold'); ax.text(50,.6,'Regret relative to the best portfolio member',ha='center',fontsize=9)
fig.savefig(OUT/'model.pdf',bbox_inches='tight',pad_inches=.05);plt.close(fig)
x=np.geomspace(1,1e4,300); f=12+2*np.log(x)
fig,ax=plt.subplots(figsize=(6.3,3.0)); ax.plot(x,f,label=r'Finite horizon $12+2\ln(L/C)$',color=blue,lw=2)
for C,ls in [(64,'--'),(1024,':'),(65536,'-.')]:
    h=2*math.fsum(1/i for i in range(1,C+1)); ax.axhline(h,color=gray,ls=ls,lw=1.2,label=f'Uniform $2H_C$, C={C:,}')
ax.set_xscale('log');ax.set_xlabel('$L/C$');ax.set_ylabel('Discrepancy bound / $C$');ax.grid(axis='y',alpha=.16);ax.legend(fontsize=8,frameon=False,loc='upper left');fig.tight_layout();fig.savefig(OUT/'horizon.pdf');plt.close(fig)
with (ROOT/'results/runs.csv').open() as f: rows=list(csv.DictReader(f))
h=[r for r in rows if r['method']=='hybrid' and float(r['cap_fraction'])==1.0]; assert len(rows)==3200 and len(h)==320
families=list(dict.fromkeys(r['family'] for r in h));print(families)
by=collections.defaultdict(list);caps=collections.defaultdict(list)
for r in h: by[r['family']].append(r);caps[int(r['C'])].append(r)
frac=lambda group:100*np.mean([int(r['distinct'])/int(r['N']) for r in group])
early=lambda group:sum(r['mode'] in ('RUN','PREFIX') for r in group)
assert early(h)==76
fig,(a,b)=plt.subplots(1,2,figsize=(8,4.0),gridspec_kw={'width_ratios':[1.6,1]}); yy=np.arange(len(families)); labels=[s.replace('_',' ').replace('-',' ').capitalize() for s in families]
a.barh(yy,[frac(by[s]) for s in families],color=[teal if early(by[s]) else '#a9b5be' for s in families]);a.set_yticks(yy,labels,fontsize=8);a.invert_yaxis();a.set_xlim(0,125);a.axvline(100,color=gray,ls='--',lw=1);a.set_xticks([0,25,50,75,100]);a.set_xlabel('Mean distinct reads (%)');a.set_title('(a) By mechanism',loc='left')
for i,s in enumerate(families):a.text(frac(by[s])+1.5,i,f'{early(by[s])}/32',va='center',fontsize=8)
cc=sorted(caps); b.bar(range(len(cc)),[frac(caps[c]) for c in cc],color=blue,width=.64);b.axhline(100,color=gray,ls='--',lw=1);b.set_ylim(0,110);b.set_xticks(range(len(cc)),cc);b.set_xlabel('Cache capacity $C$');b.set_ylabel('Mean distinct reads (%)');b.set_title('(b) By capacity',loc='left');b.grid(axis='y',alpha=.15)
for i,c in enumerate(cc):b.text(i,frac(caps[c])+2,f'{frac(caps[c]):.1f}',ha='center',fontsize=8)
fig.tight_layout();fig.savefig(OUT/'primary_results.pdf',bbox_inches='tight');plt.close(fig)
g=[r for r in rows if r['method']=='gate']; print('hybrid mean fraction',frac(h),'early',early(h),'violations',sum(int(r['possible_violation']) for r in h),'gate',early(g),len(g))
