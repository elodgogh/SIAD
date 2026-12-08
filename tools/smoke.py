"""Small deterministic checks for SIAD v1.0.0."""
from pathlib import Path
import sys,csv
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'code'))
from closeout import run
from verify_closeout import rr_exact,canonical
from accps import rr_cold
for C in (2,3):
    for n in range(1,5):
        for w in canonical(n,C+1):
            lo,hi=rr_cold(w,C)
            assert lo<=rr_exact(w,C)<=hi
with (ROOT/'results'/'runs.csv').open(newline='') as f:
    expected=[r for r in csv.DictReader(f) if (r['C'],r['N'],r['family'],r['realization'])==('4','4096','constant','0')]
actual=run((4,4096,'constant',0))
assert len(expected)==len(actual)==20
for a,b in zip(expected,actual):
    assert all(a[k]==str(b[k]) for k in a if k!='runtime_s'), (a,b)
print('PASS: exact small-word RR checks and 20 primary records (excluding timing)')
